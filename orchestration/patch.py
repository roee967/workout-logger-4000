"""Apply user corrections to an existing structured workout draft."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from C_structuring.pydantic_schemas import WorkoutSession
from config import config
from openai import OpenAI

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
PATCH_CONFIG_FILE = Path(__file__).with_name("patch_config.json")


class PatchError(Exception):
    """The correction model did not return a usable structured workout."""


def load_patch_config(path: Path) -> dict[str, Any]:
    try:
        settings = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise PatchError(f"Patch config file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise PatchError(f"Invalid JSON in patch config {path}: {error}") from error
    except OSError as error:
        raise PatchError(f"Could not read patch config {path}: {error}") from error
    if not isinstance(settings, dict):
        raise PatchError("Patch config must contain a JSON object.")

    allowed_keys = {"model", "prompt_file", "temperature", "top_p", "max_tokens"}
    unknown_keys = set(settings) - allowed_keys
    if unknown_keys:
        raise PatchError(f"Unknown patch config keys: {', '.join(sorted(unknown_keys))}")
    model = settings.get("model", config.OPENROUTER_MODELS.GPT_4o_mini.value)
    prompt_file = settings.get("prompt_file", "orchestration/prompts/patch_system.txt")
    temperature = settings.get("temperature", 0.0)
    top_p = settings.get("top_p")
    max_tokens = settings.get("max_tokens")
    if not isinstance(model, str) or not model.strip():
        raise PatchError("Patch config 'model' must be a non-empty string.")
    if not isinstance(prompt_file, str) or not prompt_file.strip():
        raise PatchError("Patch config 'prompt_file' must be a non-empty path.")
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
        raise PatchError("Patch config 'temperature' must be a number.")
    if top_p is not None and (
        isinstance(top_p, bool) or not isinstance(top_p, (int, float))
    ):
        raise PatchError("Patch config 'top_p' must be a number or null.")
    if max_tokens is not None and (
        isinstance(max_tokens, bool) or not isinstance(max_tokens, int)
    ):
        raise PatchError("Patch config 'max_tokens' must be an integer or null.")
    if not 0 <= temperature <= 2:
        raise PatchError("Patch config 'temperature' must be between 0 and 2.")
    if top_p is not None and not 0 < top_p <= 1:
        raise PatchError("Patch config 'top_p' must be greater than 0 and at most 1.")
    if max_tokens is not None and max_tokens <= 0:
        raise PatchError("Patch config 'max_tokens' must be a positive integer.")

    prompt_path = Path(prompt_file)
    if not prompt_path.is_absolute():
        prompt_path = PROJECT_ROOT / prompt_path
    try:
        prompt_text = prompt_path.read_text(encoding="utf-8-sig")
    except OSError as error:
        raise PatchError(f"Could not read patch system prompt {prompt_path}: {error}") from error
    if not prompt_text.strip():
        raise PatchError(f"Patch system prompt is empty: {prompt_path}")
    return {
        "model": model,
        "prompt_file": prompt_path,
        "system_prompt": prompt_text,
        "temperature": float(temperature),
        "top_p": float(top_p) if top_p is not None else None,
        "max_tokens": max_tokens,
    }


def _current_draft_json(current_draft: str | dict[str, Any]) -> str:
    if isinstance(current_draft, str):
        WorkoutSession.model_validate_json(current_draft)
        return current_draft
    session = WorkoutSession.model_validate(current_draft)
    return json.dumps(
        session.model_dump(mode="json"),
        ensure_ascii=False,
        indent=2,
    )


def patch_workout(
    current_draft: str | dict[str, Any],
    user_correction_instruction: str,
    *,
    client: OpenAI | None = None,
    model_id: str | None = None,
    config_file: Path | None = None,
) -> WorkoutSession:
    """Return a schema-validated correction without invoking transcript layers."""
    if not user_correction_instruction.strip():
        raise ValueError("Correction instruction must not be empty.")
    if not config.OPENROUTER_API_KEY and client is None:
        raise PatchError(
            "OPEN_ROUTER_API_KEY is missing. Add it to the project .env file "
            "or environment."
        )

    settings = load_patch_config(config_file or PATCH_CONFIG_FILE)
    draft_json = _current_draft_json(current_draft)
    schema = WorkoutSession.model_json_schema()
    active_client = client or OpenAI(
        base_url=OPENROUTER_BASE_URL,
        api_key=config.OPENROUTER_API_KEY,
    )
    request: dict[str, Any] = {
        "model": model_id or settings["model"],
        "messages": [
            {"role": "system", "content": settings["system_prompt"]},
            {
                "role": "user",
                "content": (
                    "CURRENT_DRAFT_JSON:\n"
                    f"{draft_json}\n\n"
                    "USER_CORRECTION_INSTRUCTION:\n"
                    f"{user_correction_instruction}"
                ),
            },
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "WorkoutSession",
                "strict": True,
                "schema": schema,
            },
        },
        "temperature": settings["temperature"],
    }
    if settings["top_p"] is not None:
        request["top_p"] = settings["top_p"]
    if settings["max_tokens"] is not None:
        request["max_tokens"] = settings["max_tokens"]
    response = active_client.chat.completions.create(**request)
    if not response.choices:
        raise PatchError("The correction model returned no response.")

    raw_response = response.choices[0].message.content
    if not isinstance(raw_response, str) or not raw_response.strip():
        raise PatchError("The correction model returned no structured workout.")
    return WorkoutSession.model_validate_json(raw_response)
