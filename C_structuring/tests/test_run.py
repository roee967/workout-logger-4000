from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from C_structuring import run
from C_structuring.pydantic_schemas import WorkoutSession


class StructuringRunTests(unittest.TestCase):
    def test_reference_datetime_is_separate_context_for_structuring(self) -> None:
        session = WorkoutSession(
            session_date="2026-01-01",
            session_name="Upper Body Strength",
            session_place=None,
            session_template=None,
            exercises=[],
            session_notes=None,
        )
        client = Mock()
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=session.model_dump_json())
                )
            ],
            usage=None,
        )
        reference_datetime = datetime(
            2026,
            1,
            1,
            23,
            0,
            tzinfo=timezone(timedelta(hours=2)),
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            with (
                patch.object(run, "OpenAI", return_value=client),
                patch.object(run.config, "OPENROUTER_API_KEY", "test-key"),
                patch.object(run, "RUNS_DIR", Path(temp_dir) / "runs"),
            ):
                result = run.run_structuring(
                    "I trained today.",
                    reference_datetime=reference_datetime,
                )
                manifest = json.loads(
                    result.manifest_path.read_text(encoding="utf-8")
                )

        request = client.chat.completions.create.call_args.kwargs
        self.assertIn(
            "2026-01-01T23:00:00+02:00",
            request["messages"][1]["content"],
        )
        self.assertIn(
            "2-8 words",
            request["messages"][0]["content"],
        )
        self.assertEqual(result.session, session)
        self.assertEqual(
            manifest["reference_datetime"],
            "2026-01-01T23:00:00+02:00",
        )


if __name__ == "__main__":
    unittest.main()
