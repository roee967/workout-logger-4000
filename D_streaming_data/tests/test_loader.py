from __future__ import annotations

import unittest
from contextlib import contextmanager
from typing import Any
from unittest.mock import patch

from C_structuring.pydantic_schemas import (
    ExerciseEntry,
    SetEntry,
    WorkoutSession,
)
from D_streaming_data import loader


class FakeCursor:
    def __init__(self, row: dict[str, Any] | None = None) -> None:
        self.row = row
        self.rowcount = 1

    def fetchone(self) -> dict[str, Any] | None:
        return self.row


class FakeConnection:
    def __init__(self, rows: list[dict[str, Any] | None]) -> None:
        self.rows = iter(rows)
        self.executed: list[tuple[str, tuple[Any, ...] | None]] = []

    def execute(
        self,
        query: str,
        parameters: tuple[Any, ...] | None = None,
    ) -> FakeCursor:
        self.executed.append((query, parameters))
        return FakeCursor(next(self.rows, None))


def workout(*, reps: int) -> WorkoutSession:
    return WorkoutSession(
        session_date="2026-11-30",
        session_name="Strength",
        session_place="gym",
        session_template=None,
        exercises=[
            ExerciseEntry(
                verbatim_raw_text="bench press",
                exercise_name="bench press",
                sets=[
                    SetEntry(
                        rep_count=reps,
                        duration_seconds=None,
                        weight_kg=40.0,
                    )
                ],
                notes=None,
            )
        ],
        session_notes=None,
    )


class LoaderTests(unittest.TestCase):
    def test_start_run_inserts_each_pipeline_stage(self) -> None:
        connection = FakeConnection([])

        @contextmanager
        def fake_transaction():
            yield connection

        with patch.object(loader, "_transaction", fake_transaction):
            loader.start_run(
                run_id="run-id",
                draft_id="draft-id",
                source_kind="single",
                telegram_chat_id=123,
                telegram_msg_id=456,
                bot_summary_msg_id=789,
            )

        self.assertEqual(len(connection.executed), 5)
        stage_inserts = [
            parameters
            for query, parameters in connection.executed
            if "INSERT INTO public.pipeline_stages" in query
        ]
        self.assertEqual(
            stage_inserts,
            [("run-id", "stt"), ("run-id", "refinement"), ("run-id", "structuring")],
        )
        self.assertEqual(
            connection.executed[-1][1],
            ("draft-id", "run-id", 123, 456, 789),
        )

    def test_committing_an_already_committed_draft_returns_existing_workout(self) -> None:
        connection = FakeConnection(
            [{"status": "committed"}, {"id": "existing-workout"}]
        )

        @contextmanager
        def fake_transaction():
            yield connection

        with patch.object(loader, "_transaction", fake_transaction):
            workout_id = loader.commit_draft("draft-id")

        self.assertEqual(workout_id, "existing-workout")
        self.assertEqual(len(connection.executed), 2)
        self.assertTrue(
            all("INSERT INTO public.workouts" not in query for query, _ in connection.executed)
        )

    def test_correction_saves_prior_and_final_jsonb(self) -> None:
        original = workout(reps=8).model_dump(mode="json")
        corrected = workout(reps=10)
        connection = FakeConnection(
            [{"draft_json": original, "status": "pending"}]
        )

        @contextmanager
        def fake_transaction():
            yield connection

        with patch.object(loader, "_transaction", fake_transaction):
            loader.record_correction("draft-id", "It was ten reps.", corrected)

        insert_query, insert_parameters = connection.executed[1]
        self.assertIn("INSERT INTO public.correction_history", insert_query)
        self.assertEqual(insert_parameters[2].obj, original)
        self.assertEqual(insert_parameters[3], "It was ten reps.")
        self.assertEqual(
            insert_parameters[4].obj,
            corrected.model_dump(mode="json"),
        )

    def test_correction_rejects_a_draft_changed_since_it_was_read(self) -> None:
        original = workout(reps=8).model_dump(mode="json")
        connection = FakeConnection(
            [{"draft_json": original, "status": "pending"}]
        )

        @contextmanager
        def fake_transaction():
            yield connection

        with (
            patch.object(loader, "_transaction", fake_transaction),
            self.assertRaisesRegex(ValueError, "changed while the correction"),
        ):
            loader.record_correction(
                "draft-id",
                "Change the reps.",
                workout(reps=10),
                expected_draft=workout(reps=7).model_dump(mode="json"),
            )

        self.assertEqual(len(connection.executed), 1)


if __name__ == "__main__":
    unittest.main()
