#!/usr/bin/env python3
"""Extract a structured workout session from a refined transcript."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LAYER_C_DIR = Path(__file__).resolve().parent
RUNS_DIR = LAYER_C_DIR / "runs"
DEFAULT_PROMPT_FILE = LAYER_C_DIR / "sys_prompts" / "sp_v1"
DEFAULT_CONFIG_FILE = LAYER_C_DIR / "run_config.json"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
SLUG_PATTERN = re.compile(r"[^a-z0-9]+")

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import config
from C_structuring.pydantic_schemas import WorkoutSession
from openai import APIError, OpenAI
from pydantic import ValidationError


class StructuringError(Exception):
    """Raised when a structuring request cannot be prepared or validated."""


@dataclass(frozen=True)
class StructuringRun:
    run_dir: Path
    session: WorkoutSession
    output_path: Path
    manifest_path: Path


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return str(path.resolve())


def make_run_directory(slug: str) -> Path:
    timestamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
    base_name = f"{timestamp}_{slug}"
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    run_dir = RUNS_DIR / base_name
    suffix = 2
    while True:
        try:
            run_dir.mkdir()
            return run_dir
        except FileExistsError:
            run_dir = RUNS_DIR / f"{base_name}_{suffix:02d}"
            suffix += 1


def write_manifest(path: Path, manifest: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_run_config(path: Path) -> dict[str, Any]:
    try:
        raw_config = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise StructuringError(f"Run config file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise StructuringError(f"Invalid JSON in run config {path}: {error}") from error
    except OSError as error:
        raise StructuringError(f"Could not read run config {path}: {error}") from error

    if not isinstance(raw_config, dict):
        raise StructuringError(f"Run config must contain a JSON object: {path}")

    allowed_keys = {"model", "prompt_file", "temperature", "top_p", "max_tokens"}
    unknown_keys = set(raw_config) - allowed_keys
    if unknown_keys:
        raise StructuringError(
            f"Unknown run config keys: {', '.join(sorted(unknown_keys))}"
        )

    defaults: dict[str, Any] = {
        "model": config.OPENROUTER_MODELS.GPT_4o_mini.value,
        "prompt_file": DEFAULT_PROMPT_FILE,
        "temperature": 0.0,
        "top_p": None,
        "max_tokens": None,
    }
    if "model" in raw_config:
        model = raw_config["model"]
        if not isinstance(model, str) or not model.strip():
            raise StructuringError("Run config 'model' must be a non-empty string.")
        defaults["model"] = model
    if "prompt_file" in raw_config:
        prompt_file = raw_config["prompt_file"]
        if not isinstance(prompt_file, str) or not prompt_file.strip():
            raise StructuringError("Run config 'prompt_file' must be a non-empty path.")
        defaults["prompt_file"] = Path(prompt_file)
    if "temperature" in raw_config:
        temperature = raw_config["temperature"]
        if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
            raise StructuringError("Run config 'temperature' must be a number.")
        defaults["temperature"] = float(temperature)
    if "top_p" in raw_config:
        top_p = raw_config["top_p"]
        if top_p is not None and (
            isinstance(top_p, bool) or not isinstance(top_p, (int, float))
        ):
            raise StructuringError("Run config 'top_p' must be a number or null.")
        defaults["top_p"] = float(top_p) if top_p is not None else None
    if "max_tokens" in raw_config:
        max_tokens = raw_config["max_tokens"]
        if max_tokens is not None and (
            isinstance(max_tokens, bool) or not isinstance(max_tokens, int)
        ):
            raise StructuringError("Run config 'max_tokens' must be an integer or null.")
        defaults["max_tokens"] = max_tokens
    return defaults


def resolve_run_settings(args: argparse.Namespace) -> dict[str, Any]:
    config_path = args.config_file
    if not config_path.is_absolute():
        config_path = PROJECT_ROOT / config_path
    settings = load_run_config(config_path)
    cli_values = {
        "model": args.model,
        "prompt_file": args.prompt_file,
        "temperature": args.temperature,
        "top_p": args.top_p,
        "max_tokens": args.max_tokens,
    }
    for key, value in cli_values.items():
        if value is not None:
            settings[key] = value
    prompt_file = settings["prompt_file"]
    if not prompt_file.is_absolute():
        settings["prompt_file"] = PROJECT_ROOT / prompt_file
    settings["config_file"] = config_path
    return settings


def mark_failed(
    manifest_path: Path,
    manifest: dict[str, Any],
    error_type: str,
    error_message: str | None = None,
    error_details: list[dict[str, Any]] | None = None,
) -> None:
    manifest.update(
        {
            "status": "failed",
            "completed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "error_type": error_type,
        }
    )
    if error_message:
        manifest["error_message"] = error_message
    if error_details:
        manifest["validation_errors"] = error_details
    write_manifest(manifest_path, manifest)


def run_structuring(
    transcript: str,
    *,
    model_id: str | None = None,
    prompt_file: Path | None = None,
    temperature: float | None = None,
    top_p: float | None = None,
    max_tokens: int | None = None,
    recording_id: str | None = None,
    source_path: Path | None = None,
    slug: str | None = None,
    config_file: Path | None = None,
    reference_datetime: datetime | None = None,
) -> StructuringRun:
    if not transcript.strip():
        raise StructuringError("Input transcript is empty.")
    active_config_file = config_file or DEFAULT_CONFIG_FILE
    if not active_config_file.is_absolute():
        active_config_file = PROJECT_ROOT / active_config_file
    settings = load_run_config(active_config_file)
    model_id = settings["model"] if model_id is None else model_id
    prompt_file = prompt_file or settings["prompt_file"]
    temperature = settings["temperature"] if temperature is None else temperature
    top_p = settings["top_p"] if top_p is None else top_p
    max_tokens = settings["max_tokens"] if max_tokens is None else max_tokens
    if not prompt_file.is_absolute():
        prompt_file = PROJECT_ROOT / prompt_file
    reference_datetime = (reference_datetime or datetime.now().astimezone()).astimezone()

    if not config.OPENROUTER_API_KEY:
        raise StructuringError(
            "OPEN_ROUTER_API_KEY is missing. Add it to the project .env file or environment."
        )
    if not model_id.strip():
        raise StructuringError("Model ID must not be empty.")
    if not 0 <= temperature <= 2:
        raise StructuringError("Temperature must be between 0 and 2.")
    if top_p is not None and not 0 < top_p <= 1:
        raise StructuringError("top-p must be greater than 0 and at most 1.")
    if max_tokens is not None and max_tokens <= 0:
        raise StructuringError("max-tokens must be a positive integer.")
    if not prompt_file.is_file():
        raise StructuringError(f"Prompt file not found: {prompt_file}")

    try:
        prompt_text = prompt_file.read_text(encoding="utf-8-sig")
    except OSError as error:
        raise StructuringError(f"Could not read prompt file {prompt_file}: {error}") from error
    if not prompt_text.strip():
        raise StructuringError(f"Prompt file is empty: {prompt_file}")

    schema = WorkoutSession.model_json_schema()
    schema_text = json.dumps(schema, ensure_ascii=False, sort_keys=True)
    run_label = slug or recording_id or (
        source_path.stem if source_path else "transcript"
    )
    normalized_slug = SLUG_PATTERN.sub("-", run_label.casefold()).strip("-")[:40]
    run_dir = make_run_directory(normalized_slug or "transcript")
    input_path = run_dir / "input.txt"
    system_prompt_path = run_dir / "system_prompt.txt"
    raw_response_path = run_dir / "raw_response.txt"
    output_path = run_dir / "structured_output.json"
    manifest_path = run_dir / "manifest.json"

    input_path.write_text(transcript, encoding="utf-8")
    system_prompt_path.write_text(prompt_text, encoding="utf-8")
    manifest: dict[str, Any] = {
        "run_id": run_dir.name,
        "status": "started",
        "started_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "recording_id": recording_id,
        "input_source": project_path(source_path) if source_path else "cli_text",
        "input_sha256": hashlib.sha256(transcript.encode("utf-8")).hexdigest(),
        "reference_datetime": reference_datetime.isoformat(timespec="seconds"),
        "model_id": model_id,
        "provider": "OpenRouter",
        "api_base_url": OPENROUTER_BASE_URL,
        "prompt_file": project_path(prompt_file),
        "prompt_sha256": file_hash(prompt_file),
        "system_prompt_sha256": hashlib.sha256(prompt_text.encode("utf-8")).hexdigest(),
        "config_file": project_path(active_config_file),
        "config_sha256": file_hash(active_config_file),
        "schema_name": "WorkoutSession",
        "schema_file": project_path(LAYER_C_DIR / "pydantic_schemas.py"),
        "schema_sha256": hashlib.sha256(schema_text.encode("utf-8")).hexdigest(),
        "generation_parameters": {
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
        },
        "files": {
            "input": input_path.name,
            "system_prompt": system_prompt_path.name,
            "raw_response": raw_response_path.name,
            "structured_output": output_path.name,
        },
    }
    write_manifest(manifest_path, manifest)

    request: dict[str, Any] = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": prompt_text},
            {
                "role": "user",
                "content": (
                    "Reference date and time (local): "
                    f"{reference_datetime.isoformat(timespec='seconds')}.\n"
                    "Use this only to resolve relative dates stated in the transcript. "
                    "Do not treat it as workout content.\n\n"
                    "Extract the workout session from this transcript:\n\n"
                    + transcript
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
        "temperature": temperature,
    }
    if top_p is not None:
        request["top_p"] = top_p
    if max_tokens is not None:
        request["max_tokens"] = max_tokens

    client = OpenAI(base_url=OPENROUTER_BASE_URL, api_key=config.OPENROUTER_API_KEY)
    try:
        response = client.chat.completions.create(**request)
    except APIError as error:
        mark_failed(manifest_path, manifest, type(error).__name__, str(error))
        raise

    if not response.choices:
        error = StructuringError(f"OpenRouter returned no choices. Run details: {run_dir}")
        mark_failed(manifest_path, manifest, "EmptyModelResponse", str(error))
        raise error

    raw_response = response.choices[0].message.content
    if not isinstance(raw_response, str) or not raw_response.strip():
        error = StructuringError(
            f"OpenRouter returned no structured content. Run details: {run_dir}"
        )
        mark_failed(manifest_path, manifest, "EmptyModelResponse", str(error))
        raise error

    raw_response_path.write_text(raw_response, encoding="utf-8")
    try:
        session = WorkoutSession.model_validate_json(raw_response)
    except ValidationError as error:
        validation_errors = error.errors(include_input=False, include_context=False)
        mark_failed(
            manifest_path,
            manifest,
            "ValidationError",
            "Model response did not match the WorkoutSession schema.",
            validation_errors,
        )
        raise StructuringError(
            f"Model response did not match the WorkoutSession schema. "
            f"See validation_errors in {manifest_path}"
        ) from error

    structured_json = json.dumps(
        session.model_dump(mode="json"),
        ensure_ascii=False,
        indent=2,
    )
    output_path.write_text(structured_json + "\n", encoding="utf-8")
    usage = getattr(response, "usage", None)
    manifest.update(
        {
            "status": "completed",
            "completed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "response_id": getattr(response, "id", None),
            "response_model": getattr(response, "model", None),
            "usage": {
                "prompt_tokens": getattr(usage, "prompt_tokens", None),
                "completion_tokens": getattr(usage, "completion_tokens", None),
                "total_tokens": getattr(usage, "total_tokens", None),
            },
            "raw_response_sha256": file_hash(raw_response_path),
            "structured_output_sha256": file_hash(output_path),
        }
    )
    write_manifest(manifest_path, manifest)
    return StructuringRun(run_dir, session, output_path, manifest_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "input_file",
        nargs="?",
        type=Path,
        help="Path to a refined transcript text file (may also be passed with --input).",
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="Path to a refined transcript text file (alternative to positional input).",
    )
    parser.add_argument(
        "--text",
        help="Transcript text (alternative to a file; useful when called from a pipeline).",
    )
    parser.add_argument("--recording-id", help="Optional ID, e.g. audio_2.")
    parser.add_argument("--slug", help="Short label for the run-folder name.")
    parser.add_argument(
        "--config-file",
        type=Path,
        default=DEFAULT_CONFIG_FILE,
        help="JSON defaults file (default: C_structuring/run_config.json).",
    )
    parser.add_argument("--model", help="OpenRouter model ID (overrides the run config).")
    parser.add_argument(
        "--prompt-file",
        type=Path,
        help="System prompt file (overrides the run config).",
    )
    parser.add_argument("--temperature", type=float, help="Sampling temperature (0 to 2).")
    parser.add_argument("--top-p", type=float, help="Optional nucleus-sampling value (>0 to 1).")
    parser.add_argument("--max-tokens", type=int, help="Optional positive response token limit.")
    args = parser.parse_args()

    file_sources = [path for path in (args.input_file, args.input) if path is not None]
    if len(file_sources) > 1:
        parser.error("provide the transcript path once, either positionally or with --input")
    if args.text is not None and file_sources:
        parser.error("use either a transcript file or --text, not both")
    if args.text is None and not file_sources:
        parser.error("provide a transcript path or --text")
    args.input = file_sources[0] if file_sources else None
    return args


def main() -> int:
    args = parse_args()
    try:
        settings = resolve_run_settings(args)
        source_path = args.input
        if source_path:
            source_path = (
                source_path if source_path.is_absolute() else PROJECT_ROOT / source_path
            )
            try:
                transcript = source_path.read_text(encoding="utf-8-sig")
            except OSError as error:
                raise StructuringError(
                    f"Could not read input file {source_path}: {error}"
                ) from error
        else:
            transcript = args.text
        result = run_structuring(
            transcript,
            model_id=settings["model"],
            prompt_file=settings["prompt_file"],
            temperature=settings["temperature"],
            top_p=settings["top_p"],
            max_tokens=settings["max_tokens"],
            recording_id=args.recording_id,
            source_path=source_path,
            slug=args.slug,
            config_file=settings["config_file"],
        )
        print(f"Structured workout: {result.output_path}")
        print(f"Run manifest: {result.manifest_path}")
        return 0
    except StructuringError as error:
        print(f"Structuring error: {error}", file=sys.stderr)
        return 2
    except APIError as error:
        print(f"OpenRouter request failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
