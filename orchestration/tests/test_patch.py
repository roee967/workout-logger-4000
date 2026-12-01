from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from C_structuring.pydantic_schemas import (
    ExerciseEntry,
    SetEntry,
    WorkoutSession,
)
from orchestration.patch import PatchError, patch_workout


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


class PatchTests(unittest.TestCase):
    def test_patch_sends_existing_draft_and_instruction_as_structured_input(self) -> None:
        current_draft = workout(reps=8).model_dump_json(ensure_ascii=False)
        corrected = workout(reps=10)
        create = Mock(
            return_value=SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content=corrected.model_dump_json())
                    )
                ]
            )
        )
        client = Mock()
        client.chat.completions.create = create

        result = patch_workout(
            current_draft,
            "The set was ten reps, not eight.",
            client=client,
        )

        self.assertEqual(result, corrected)
        request = create.call_args.kwargs
        self.assertEqual(
            request["response_format"]["json_schema"]["schema"],
            WorkoutSession.model_json_schema(),
        )
        user_content = request["messages"][1]["content"]
        self.assertIn(current_draft, user_content)
        self.assertIn("The set was ten reps, not eight.", user_content)
        self.assertNotIn("transcript", user_content.casefold())

    def test_patch_rejects_empty_model_response(self) -> None:
        client = Mock()
        client.chat.completions.create.return_value = SimpleNamespace(choices=[])

        with self.assertRaisesRegex(PatchError, "no response"):
            patch_workout(
                workout(reps=8).model_dump(mode="json"),
                "Change the reps to ten.",
                client=client,
            )

    def test_patch_rejects_empty_instruction_before_calling_model(self) -> None:
        client = Mock()

        with self.assertRaisesRegex(ValueError, "must not be empty"):
            patch_workout(
                workout(reps=8).model_dump(mode="json"),
                "   ",
                client=client,
            )

        client.chat.completions.create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
