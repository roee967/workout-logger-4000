from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from B_transcript_refinement import refine


class RefinementConfigTests(unittest.TestCase):
    def test_run_refinement_uses_config_for_default_model_parameters(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            prompt_file = temp_path / "prompt.md"
            prompt_file.write_text("Test refinement prompt.", encoding="utf-8")
            config_file = temp_path / "run_config.json"
            config_file.write_text(
                json.dumps(
                    {
                        "model": "provider/test-model",
                        "prompt_file": str(prompt_file),
                        "temperature": 0.4,
                        "top_p": 0.8,
                        "max_tokens": 123,
                    }
                ),
                encoding="utf-8",
            )
            client = Mock()
            client.chat.completions.create.return_value = SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="Clean workout transcript.")
                    )
                ],
                usage=None,
                id="response-id",
                model="provider/test-model",
            )
            with (
                patch.object(refine, "OpenAI", return_value=client),
                patch.object(refine.config, "OPENROUTER_API_KEY", "test-key"),
                patch.object(refine, "RUNS_DIR", temp_path / "runs"),
                patch.object(refine, "read_few_shot_examples", return_value=([], "")),
            ):
                refine.run_refinement(
                    "Raw workout transcript.",
                    config_file=config_file,
                )

        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["model"], "provider/test-model")
        self.assertEqual(request["temperature"], 0.4)
        self.assertEqual(request["top_p"], 0.8)
        self.assertEqual(request["max_tokens"], 123)
        self.assertEqual(
            request["messages"][0]["content"],
            "Test refinement prompt.",
        )


if __name__ == "__main__":
    unittest.main()
