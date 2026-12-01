#!/usr/bin/env python3
"""Refine one transcript with OpenRouter and save a traceable local run."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LAYER_B_DIR = Path(__file__).resolve().parent
RUNS_DIR = LAYER_B_DIR / "runs"
DEFAULT_CONFIG_FILE = LAYER_B_DIR / "run_config.json"
DEFAULT_PROMPT_FILE = LAYER_B_DIR / "prompts" / "refinement" / "prompt3.md"
FEW_SHOT_FILE = LAYER_B_DIR / "few_shot_pair_banks" / "few_shot_examples.json"
FEW_SHOT_SETS_FILE = LAYER_B_DIR / "few_shot_pair_banks" / "few_shot_sets.json"
SPLIT_FILE = LAYER_B_DIR / "benchmark" / "splits" / "initial_v1.json"
DEV_TERMINOLOGY_FILE = (
    LAYER_B_DIR / "benchmark" / "assets" / "terminology_dictionary_dev_v1.json"
)
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
SLUG_PATTERN = re.compile(r"[^a-z0-9]+")

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import config
from openai import APIError, OpenAI


class RefinementError(Exception):
    """Raised when a refinement request cannot be prepared or saved."""


@dataclass(frozen=True)
class RefinementRun:
    run_dir: Path
    refined_text: str
    output_path: Path
    manifest_path: Path


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise RefinementError(f"Required asset not found: {path}") from error
    except json.JSONDecodeError as error:
        raise RefinementError(f"Invalid JSON in {path}: {error}") from error


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return str(path.resolve())


def read_few_shot_examples(
    selected_ids: Sequence[str],
) -> tuple[list[dict[str, Any]], str | None]:
    if len(set(selected_ids)) != len(selected_ids):
        raise RefinementError("Do not select the same few-shot ID more than once.")
    if not selected_ids:
        return [], None

    examples, bank_hash = load_few_shot_bank()
    by_id = {item["example_id"]: item for item in examples}
    unknown_ids = set(selected_ids) - set(by_id)
    if unknown_ids:
        raise RefinementError(f"Unknown few-shot IDs: {sorted(unknown_ids)}")

    split = load_json(SPLIT_FILE)
    development_ids = {item["recording_id"] for item in split["development"]}
    test_ids = {item["recording_id"] for item in split["test"]}
    selected = [by_id[example_id] for example_id in selected_ids]
    for example in selected:
        source_id = example.get("source_recording_id")
        if source_id in test_ids or source_id not in development_ids:
            raise RefinementError(
                f"Few-shot example {example['example_id']} is not from development data."
            )
        if not isinstance(example.get("input"), str) or not isinstance(
            example.get("corrected"), str
        ):
            raise RefinementError(
                f"Few-shot example {example['example_id']} needs input and corrected text."
            )
    return selected, bank_hash


def load_few_shot_bank() -> tuple[list[dict[str, Any]], str]:
    data = load_json(FEW_SHOT_FILE)
    if isinstance(data, dict):
        examples = data.get("examples")
    elif isinstance(data, list):
        examples = data
    else:
        examples = None
    if not isinstance(examples, list) or not all(isinstance(item, dict) for item in examples):
        raise RefinementError("Few-shot bank must be an array of example objects.")
    example_ids = [item.get("example_id") for item in examples]
    if any(not isinstance(example_id, str) or not example_id for example_id in example_ids):
        raise RefinementError("Every few-shot example must have a non-empty example_id.")
    if len(set(example_ids)) != len(example_ids):
        raise RefinementError("Few-shot bank contains duplicate example IDs.")
    return examples, file_hash(FEW_SHOT_FILE)


def resolve_few_shot_ids(
    selected_ids: Sequence[str] | None,
    *,
    include_all: bool = False,
    set_name: str | None = None,
) -> list[str]:
    if include_all:
        examples, _ = load_few_shot_bank()
        return [example["example_id"] for example in examples]
    if set_name is not None:
        data = load_json(FEW_SHOT_SETS_FILE)
        sets = data.get("sets") if isinstance(data, dict) else None
        if not isinstance(sets, dict):
            raise RefinementError(
                f"Few-shot sets file must contain a 'sets' object: {FEW_SHOT_SETS_FILE}"
            )
        if set_name not in sets:
            available = ", ".join(sorted(sets)) or "(none)"
            raise RefinementError(
                f"Unknown few-shot set {set_name!r}. Available sets: {available}"
            )
        selected = sets[set_name]
        if not isinstance(selected, dict):
            raise RefinementError(f"Few-shot set {set_name!r} must be an object.")
        example_ids = selected.get("example_ids")
        if (
            not isinstance(example_ids, list)
            or not example_ids
            or not all(isinstance(example_id, str) for example_id in example_ids)
        ):
            raise RefinementError(
                f"Few-shot set {set_name!r} must have a non-empty example_ids array."
            )
        return example_ids
    return list(selected_ids or [])


def read_dev_terminology() -> dict[str, Any]:
    dictionary = load_json(DEV_TERMINOLOGY_FILE)
    split = load_json(SPLIT_FILE)
    development_ids = {item["recording_id"] for item in split["development"]}
    test_ids = {item["recording_id"] for item in split["test"]}
    if dictionary.get("source_split_version") != split.get("split_version"):
        raise RefinementError(
            "The development terminology snapshot is stale; refresh it with "
            "benchmark.py --refresh-dev-dictionary."
        )
    for entry in dictionary.get("entries", []):
        sources = set(entry.get("source_recordings", []))
        if sources & test_ids or not sources <= development_ids:
            raise RefinementError(
                f"Terminology entry {entry.get('term_id')} includes non-development sources."
            )
    return dictionary


def load_run_config(path: Path) -> dict[str, Any]:
    try:
        raw_config = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise RefinementError(f"Run config file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise RefinementError(f"Invalid JSON in run config {path}: {error}") from error
    except OSError as error:
        raise RefinementError(f"Could not read run config {path}: {error}") from error
    if not isinstance(raw_config, dict):
        raise RefinementError(f"Run config must contain a JSON object: {path}")

    allowed_keys = {
        "model",
        "prompt_file",
        "temperature",
        "top_p",
        "max_tokens",
        "few_shot_ids",
        "include_terminology",
    }
    unknown_keys = set(raw_config) - allowed_keys
    if unknown_keys:
        raise RefinementError(
            f"Unknown run config keys: {', '.join(sorted(unknown_keys))}"
        )

    settings: dict[str, Any] = {
        "model": config.OPENROUTER_MODELS.GPT_4o_mini.value,
        "prompt_file": DEFAULT_PROMPT_FILE,
        "temperature": 0.0,
        "top_p": None,
        "max_tokens": None,
        "few_shot_ids": [],
        "include_terminology": False,
    }
    model = raw_config.get("model", settings["model"])
    if not isinstance(model, str) or not model.strip():
        raise RefinementError("Run config 'model' must be a non-empty string.")
    settings["model"] = model

    prompt_file = raw_config.get("prompt_file")
    if prompt_file is not None:
        if not isinstance(prompt_file, str) or not prompt_file.strip():
            raise RefinementError("Run config 'prompt_file' must be a non-empty path.")
        prompt_path = Path(prompt_file)
        settings["prompt_file"] = (
            prompt_path if prompt_path.is_absolute() else PROJECT_ROOT / prompt_path
        )

    temperature = raw_config.get("temperature", settings["temperature"])
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
        raise RefinementError("Run config 'temperature' must be a number.")
    settings["temperature"] = float(temperature)

    top_p = raw_config.get("top_p", settings["top_p"])
    if top_p is not None and (
        isinstance(top_p, bool) or not isinstance(top_p, (int, float))
    ):
        raise RefinementError("Run config 'top_p' must be a number or null.")
    settings["top_p"] = float(top_p) if top_p is not None else None

    max_tokens = raw_config.get("max_tokens", settings["max_tokens"])
    if max_tokens is not None and (
        isinstance(max_tokens, bool) or not isinstance(max_tokens, int)
    ):
        raise RefinementError("Run config 'max_tokens' must be an integer or null.")
    settings["max_tokens"] = max_tokens

    few_shot_ids = raw_config.get("few_shot_ids", [])
    if not isinstance(few_shot_ids, list) or not all(
        isinstance(example_id, str) and example_id for example_id in few_shot_ids
    ):
        raise RefinementError("Run config 'few_shot_ids' must be an array of IDs.")
    settings["few_shot_ids"] = few_shot_ids

    include_terminology = raw_config.get("include_terminology", False)
    if not isinstance(include_terminology, bool):
        raise RefinementError("Run config 'include_terminology' must be true or false.")
    settings["include_terminology"] = include_terminology
    return settings


def build_system_prompt(
    prompt_text: str,
    examples: list[dict[str, Any]],
    terminology: dict[str, Any] | None,
) -> str:
    sections = [prompt_text.strip()]
    if examples:
        sections.extend(["", "## Selected few-shot examples"])
        for example in examples:
            sections.extend(
                [
                    "",
                    f"### {example['example_id']}",
                    "**Input:**",
                    example["input"],
                    "",
                    "**Preferred correction:**",
                    example["corrected"],
                ]
            )

    if terminology:
        sections.extend(
            [
                "",
                "## Development-only workout terminology",
                "Use these as contextual guidance. Preserve the spoken meaning, numbers, units and scope.",
            ]
        )
        for entry in terminology.get("entries", []):
            canonical = entry.get("canonical_term") or "(no single canonical form)"
            aliases = ", ".join(entry.get("aliases", [])) or "(none)"
            sections.append(
                f"- {canonical}; aliases: {aliases}; category: {entry['category']}; "
                f"normalization safety: {entry['normalization_safety']}."
            )
    return "\n".join(sections).strip()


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


def run_refinement(
    transcript: str,
    *,
    model_id: str | None = None,
    prompt_file: Path | None = None,
    few_shot_ids: Sequence[str] | None = None,
    few_shot_selection_mode: str | None = None,
    few_shot_set_name: str | None = None,
    include_terminology: bool | None = None,
    temperature: float | None = None,
    top_p: float | None = None,
    max_tokens: int | None = None,
    config_file: Path | None = None,
    recording_id: str | None = None,
    source_path: Path | None = None,
    slug: str | None = None,
) -> RefinementRun:
    if not transcript.strip():
        raise RefinementError("Input transcript is empty.")
    active_config_file = config_file or DEFAULT_CONFIG_FILE
    if not active_config_file.is_absolute():
        active_config_file = PROJECT_ROOT / active_config_file
    settings = load_run_config(active_config_file)
    model_id = settings["model"] if model_id is None else model_id
    prompt_file = prompt_file or settings["prompt_file"]
    few_shot_ids = list(
        settings["few_shot_ids"] if few_shot_ids is None else few_shot_ids
    )
    include_terminology = (
        settings["include_terminology"]
        if include_terminology is None
        else include_terminology
    )
    temperature = settings["temperature"] if temperature is None else temperature
    top_p = settings["top_p"] if top_p is None else top_p
    max_tokens = settings["max_tokens"] if max_tokens is None else max_tokens
    if not prompt_file.is_absolute():
        prompt_file = PROJECT_ROOT / prompt_file

    if not config.OPENROUTER_API_KEY:
        raise RefinementError(
            "OPEN_ROUTER_API_KEY is missing. Add it to the project .env file or environment."
        )
    if not model_id.strip():
        raise RefinementError("Model ID must not be empty.")
    if not 0 <= temperature <= 2:
        raise RefinementError("Temperature must be between 0 and 2.")
    if top_p is not None and not 0 < top_p <= 1:
        raise RefinementError("top-p must be greater than 0 and at most 1.")
    if max_tokens is not None and max_tokens <= 0:
        raise RefinementError("max-tokens must be a positive integer.")
    if not prompt_file.is_file():
        raise RefinementError(f"Prompt file not found: {prompt_file}")

    try:
        prompt_text = prompt_file.read_text(encoding="utf-8-sig")
    except OSError as error:
        raise RefinementError(f"Could not read prompt file {prompt_file}: {error}") from error
    if not prompt_text.strip():
        raise RefinementError(f"Prompt file is empty: {prompt_file}")

    examples, few_shot_hash = read_few_shot_examples(few_shot_ids)
    terminology = read_dev_terminology() if include_terminology else None
    system_prompt = build_system_prompt(prompt_text, examples, terminology)
    normalized_slug = SLUG_PATTERN.sub("-", (slug or recording_id or (
        source_path.stem if source_path else "transcript"
    )).casefold()).strip("-")[:40] or "transcript"
    run_dir = make_run_directory(normalized_slug)
    input_path = run_dir / "input.txt"
    system_prompt_path = run_dir / "system_prompt.md"
    output_path = run_dir / "refined.txt"
    manifest_path = run_dir / "manifest.json"
    input_path.write_text(transcript, encoding="utf-8")
    system_prompt_path.write_text(system_prompt + "\n", encoding="utf-8")

    manifest: dict[str, Any] = {
        "run_id": run_dir.name,
        "status": "started",
        "started_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "recording_id": recording_id,
        "input_source": project_path(source_path) if source_path else "cli_text",
        "input_sha256": hashlib.sha256(transcript.encode("utf-8")).hexdigest(),
        "model_id": model_id,
        "provider": "OpenRouter",
        "api_base_url": OPENROUTER_BASE_URL,
        "config_file": project_path(active_config_file),
        "config_sha256": file_hash(active_config_file),
        "prompt_file": project_path(prompt_file),
        "prompt_sha256": file_hash(prompt_file),
        "system_prompt_sha256": file_hash(system_prompt_path),
        "few_shot_example_ids": list(few_shot_ids),
        "few_shot_bank_sha256": few_shot_hash,
        "few_shot_selection": {
            "mode": few_shot_selection_mode
            or ("config" if few_shot_ids else "none"),
            "set_name": few_shot_set_name,
        },
        "terminology_included": include_terminology,
        "terminology_version": terminology.get("dictionary_version") if terminology else None,
        "generation_parameters": {
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
        },
        "files": {
            "input": input_path.name,
            "system_prompt": system_prompt_path.name,
            "refined_output": output_path.name,
        },
    }
    write_manifest(manifest_path, manifest)

    request: dict[str, Any] = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "Refine this transcript:\n\n" + transcript},
        ],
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
        manifest["status"] = "failed"
        manifest["error_type"] = type(error).__name__
        manifest["completed_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
        write_manifest(manifest_path, manifest)
        raise

    if not response.choices:
        manifest["status"] = "failed"
        manifest["error_type"] = "EmptyModelResponse"
        write_manifest(manifest_path, manifest)
        raise RefinementError(f"OpenRouter returned no choices. Run details: {run_dir}")
    refined_text = response.choices[0].message.content
    if not isinstance(refined_text, str) or not refined_text.strip():
        manifest["status"] = "failed"
        manifest["error_type"] = "EmptyModelResponse"
        write_manifest(manifest_path, manifest)
        raise RefinementError(f"OpenRouter returned no transcript text. Run details: {run_dir}")

    refined_text = refined_text.strip()
    output_path.write_text(refined_text + "\n", encoding="utf-8")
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
            "output_sha256": hashlib.sha256(refined_text.encode("utf-8")).hexdigest(),
        }
    )
    write_manifest(manifest_path, manifest)
    return RefinementRun(run_dir, refined_text, output_path, manifest_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="Path to a Whisper transcript text file.")
    source.add_argument("--text", help="Transcript text (useful when called from a pipeline).")
    parser.add_argument("--recording-id", help="Optional ID, e.g. audio_2.")
    parser.add_argument("--slug", help="Short label for the run-folder name.")
    parser.add_argument(
        "--config-file",
        type=Path,
        default=DEFAULT_CONFIG_FILE,
        help="JSON defaults file (default: B_transcript_refinement/run_config.json).",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="OpenRouter model ID.",
    )
    parser.add_argument("--prompt-file", type=Path)
    few_shot_selection = parser.add_mutually_exclusive_group()
    few_shot_selection.add_argument(
        "--few-shot",
        nargs="+",
        action="extend",
        default=None,
        metavar="EXAMPLE_ID",
        help="Select one or more development examples by ID.",
    )
    few_shot_selection.add_argument(
        "--all-few-shots",
        action="store_true",
        help="Include every example in the few-shot bank.",
    )
    few_shot_selection.add_argument(
        "--few-shot-set",
        metavar="SET_NAME",
        help="Use a named example set from few_shot_pair_banks/few_shot_sets.json.",
    )
    parser.add_argument(
        "--terminology",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Include the generated development-only terminology snapshot.",
    )
    parser.add_argument("--temperature", type=float)
    parser.add_argument("--top-p", type=float)
    parser.add_argument("--max-tokens", type=int)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        source_path = args.input
        if source_path:
            source_path = source_path if source_path.is_absolute() else PROJECT_ROOT / source_path
            try:
                transcript = source_path.read_text(encoding="utf-8-sig")
            except OSError as error:
                raise RefinementError(f"Could not read input file {source_path}: {error}") from error
        else:
            transcript = args.text
        has_few_shot_override = (
            args.all_few_shots
            or args.few_shot_set is not None
            or args.few_shot is not None
        )
        few_shot_ids = (
            resolve_few_shot_ids(
                args.few_shot,
                include_all=args.all_few_shots,
                set_name=args.few_shot_set,
            )
            if has_few_shot_override
            else None
        )
        if args.all_few_shots:
            few_shot_selection_mode = "all"
        elif args.few_shot_set is not None:
            few_shot_selection_mode = "preset"
        elif args.few_shot:
            few_shot_selection_mode = "explicit"
        elif has_few_shot_override:
            few_shot_selection_mode = "explicit"
        else:
            few_shot_selection_mode = None
        result = run_refinement(
            transcript,
            model_id=args.model,
            prompt_file=args.prompt_file,
            few_shot_ids=few_shot_ids,
            few_shot_selection_mode=few_shot_selection_mode,
            few_shot_set_name=args.few_shot_set,
            include_terminology=args.terminology,
            temperature=args.temperature,
            top_p=args.top_p,
            max_tokens=args.max_tokens,
            config_file=args.config_file,
            recording_id=args.recording_id,
            source_path=source_path,
            slug=args.slug,
        )
        print(f"Refined transcript: {result.output_path}")
        print(f"Run manifest: {result.manifest_path}")
        return 0
    except RefinementError as error:
        print(f"Refinement error: {error}", file=sys.stderr)
        return 2
    except APIError as error:
        print(f"OpenRouter request failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
