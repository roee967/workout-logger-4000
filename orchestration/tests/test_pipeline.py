from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from C_structuring.pydantic_schemas import (
    ExerciseEntry,
    SetEntry,
    WorkoutSession,
)
from orchestration import pipeline


def workout() -> WorkoutSession:
    return WorkoutSession(
        session_date="2026-11-30",
        session_name="Strength",
        session_place="gym",
        session_template=None,
        exercises=[
            ExerciseEntry(
                verbatim_raw_text="bench press, 3 sets",
                exercise_name="bench press",
                sets=[
                    SetEntry(
                        rep_count=8,
                        duration_seconds=None,
                        weight_kg=40.0,
                    )
                ],
                notes=None,
            )
        ],
        session_notes=None,
    )


class PipelineTests(unittest.TestCase):
    def test_text_source_skips_a_and_b_and_uses_original_text_in_c(self) -> None:
        workout_text = "Yesterday: bench press, 3 sets of 8 at 40 kg."
        seen_text: list[str] = []
        with (
            patch.object(pipeline, "start_run") as start_run,
            patch.object(pipeline, "set_stage_status") as set_stage_status,
            patch.object(pipeline, "update_pending_workout") as update_draft,
            patch.object(pipeline, "finish_run") as finish_run,
        ):
            result = pipeline.process_text(
                workout_text,
                structurer=lambda text: seen_text.append(text) or workout(),
            )

        self.assertEqual(start_run.call_args.kwargs["source_kind"], "text")
        self.assertEqual(seen_text, [workout_text])
        self.assertEqual(result.raw_stt, workout_text)
        self.assertEqual(result.refined_text, workout_text)
        self.assertEqual(
            [(call.args[1], call.args[2]) for call in set_stage_status.call_args_list],
            [("stt", "skipped"), ("refinement", "skipped"),
             ("structuring", "running"), ("structuring", "succeeded")],
        )
        self.assertEqual(update_draft.call_args_list[0].kwargs["raw_stt"], workout_text)
        finish_run.assert_called_once_with(result.run_id, "completed")

    def test_run_registration_failure_is_reported_and_logged(self) -> None:
        with (
            patch.object(
                pipeline,
                "start_run",
                side_effect=OSError("database unavailable"),
            ),
            patch.object(pipeline, "record_pipeline_error") as record_error,
        ):
            with self.assertRaises(pipeline.PipelineStageError) as raised:
                pipeline.process_audio(
                    Path("voice.ogg"),
                    transcribe=lambda _: "raw transcript",
                )

        self.assertEqual(raised.exception.result.failed_operation, "start_run")
        self.assertEqual(raised.exception.result.error_type, "OSError")
        record_error.assert_called_once()
        self.assertEqual(record_error.call_args.kwargs["operation"], "start_run")

    def test_single_pipeline_records_successful_stages(self) -> None:
        with (
            patch.object(pipeline, "start_run") as start_run,
            patch.object(pipeline, "set_stage_status") as set_stage_status,
            patch.object(pipeline, "update_pending_workout") as update_draft,
            patch.object(pipeline, "finish_run") as finish_run,
        ):
            result = pipeline.process_audio(
                Path("voice.ogg"),
                transcribe=lambda _: "raw transcript",
                refiner=lambda _: "refined transcript",
                structurer=lambda _: workout(),
            )

        self.assertEqual(result.status, "pending")
        self.assertEqual(result.raw_stt, "raw transcript")
        self.assertEqual(result.refined_text, "refined transcript")
        self.assertIsNotNone(result.draft_json)
        self.assertEqual(start_run.call_args.kwargs["source_kind"], "single")
        self.assertEqual(set_stage_status.call_count, 6)
        self.assertEqual(update_draft.call_count, 3)
        finish_run.assert_called_once_with(result.run_id, "completed")

    def test_batch_keeps_failed_item_and_continues(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            jsonl_path = Path(temp_dir) / "batch.jsonl"
            jsonl_path.write_text(
                "\n".join(
                    (
                        json.dumps({"audio_path": "bad.ogg"}),
                        json.dumps({"audio_path": "good.ogg"}),
                    )
                )
                + "\n",
                encoding="utf-8",
            )

            def transcribe(audio_path: Path) -> str:
                if audio_path.name == "bad.ogg":
                    raise OSError("transcription unavailable")
                return "raw transcript"

            with (
                patch.object(pipeline, "start_run"),
                patch.object(pipeline, "set_stage_status"),
                patch.object(pipeline, "update_pending_workout"),
                patch.object(pipeline, "finish_run"),
                patch.object(pipeline, "record_pipeline_error") as record_error,
            ):
                results = pipeline.process_jsonl(
                    jsonl_path,
                    transcribe=transcribe,
                    refiner=lambda _: "refined transcript",
                    structurer=lambda _: workout(),
                )

        self.assertEqual([result.status for result in results], ["failed", "pending"])
        self.assertEqual(results[0].failed_stage, "stt")
        self.assertEqual(results[0].error_type, "OSError")
        self.assertEqual(results[1].raw_stt, "raw transcript")
        record_error.assert_called_once()
        self.assertEqual(record_error.call_args.kwargs["operation"], "stt")


if __name__ == "__main__":
    unittest.main()
