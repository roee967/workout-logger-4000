#!/usr/bin/env python3
"""Evaluate Layer B transcript refinements against a fixed manual reference split.

This script does not invoke an LLM or evaluate speech-to-text. It compares
saved refined transcript files with the existing Whisper text input and
manually corrected transcript.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import statistics
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any


BENCHMARK_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BENCHMARK_DIR.parents[1]
SPLIT_FILE = BENCHMARK_DIR / "splits" / "initial_v1.json"
FULL_TERMINOLOGY_FILE = (
    PROJECT_ROOT / "B_transcript_refinement" / "terminology" / "terminology_dictionary.json"
)
FEW_SHOT_FILE = (
    PROJECT_ROOT
    / "B_transcript_refinement"
    / "few_shot_pair_banks"
    / "few_shot_examples.json"
)
DEV_TERMINOLOGY_FILE = (
    BENCHMARK_DIR / "assets" / "terminology_dictionary_dev_v1.json"
)
RESULTS_FILE = BENCHMARK_DIR / "results" / "benchmark_results.csv"
SUMMARY_FILE = BENCHMARK_DIR / "results" / "benchmark_summary.csv"
REPORT_FILE = BENCHMARK_DIR / "results" / "benchmark_report.md"
NORMALIZATION_VERSION = "text_norm_v2"
BASELINE_CONFIG_ID = "whisper_input_baseline"
DEFAULT_PROMPT_FILE = (
    PROJECT_ROOT / "B_transcript_refinement" / "prompts" / "refinement" / "prompt3.md"
)
DEFAULT_DEV_TERMINOLOGY_RELATIVE_PATH = (
    "B_transcript_refinement/benchmark/assets/terminology_dictionary_dev_v1.json"
)
GRADE_WEIGHTS = {
    "text_fidelity": 0.35,
    "numeric_fidelity": 0.30,
    "workout_terminology": 0.20,
    "unit_scope": 0.15,
}
PASSING_SCORE = 70.0
REVIEWED_STATUS = "reviewed"
VERSION_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")

HEBREW_NUMBER_PHRASES = {
    ("אחת", "עשרה"): "11",
    ("אחת", "עשר"): "11",
    ("אחד", "עשר"): "11",
    ("אחד", "עשרה"): "11",
    ("שתים", "עשרה"): "12",
    ("שתיים", "עשרה"): "12",
    ("שנים", "עשר"): "12",
    ("שניים", "עשר"): "12",
    ("שלוש", "עשרה"): "13",
    ("שלושה", "עשר"): "13",
    ("ארבע", "עשרה"): "14",
    ("ארבעה", "עשר"): "14",
    ("חמש", "עשרה"): "15",
    ("חמישה", "עשר"): "15",
    ("חמשה", "עשר"): "15",
    ("שש", "עשרה"): "16",
    ("שישה", "עשר"): "16",
    ("שבע", "עשרה"): "17",
    ("שבעה", "עשר"): "17",
    ("שמונה", "עשרה"): "18",
    ("תשע", "עשרה"): "19",
    ("עשרים", "ו", "שתים"): "22",
    ("עשרים", "ו", "שתיים"): "22",
    ("שלושים", "וחמש"): "35",
    ("שלושים", "ו", "חמש"): "35",
    ("שישים", "וחמש"): "65",
    ("שישים", "ו", "חמש"): "65",
}

HEBREW_NUMBER_WORDS = {
    "אחד": "1",
    "אחת": "1",
    "שני": "2",
    "שתי": "2",
    "שניים": "2",
    "שנים": "2",
    "שתיים": "2",
    "שתים": "2",
    "שלוש": "3",
    "שלושה": "3",
    "ארבע": "4",
    "ארבעה": "4",
    "חמש": "5",
    "חמישה": "5",
    "חמשה": "5",
    "שש": "6",
    "שישה": "6",
    "שבע": "7",
    "שבעה": "7",
    "שמונה": "8",
    "תשע": "9",
    "תשעה": "9",
    "עשר": "10",
    "עשרה": "10",
    "עשרים": "20",
    "שלושים": "30",
    "ארבעים": "40",
    "חמישים": "50",
    "שישים": "60",
    "תשעים": "90",
    "חצי": "0.5",
}
HEBREW_TENS = {
    "עשרים": 20,
    "שלושים": 30,
    "ארבעים": 40,
    "חמישים": 50,
    "שישים": 60,
    "שבעים": 70,
    "שמונים": 80,
    "תשעים": 90,
}
HEBREW_SMALL_NUMBERS = {
    word: int(value)
    for word, value in HEBREW_NUMBER_WORDS.items()
    if value.isdigit() and 1 <= int(value) <= 9
}

TOKEN_PATTERN = re.compile(r"\d+(?:\.\d+)?|[^\W_]+", re.UNICODE)
NUMBER_PATTERN = re.compile(r"\d+(?:\.\d+)?$")
REVIEW_FIELDS = (
    "semantic_review_status",
    "introduced_information",
    "omitted_information",
    "numeric_value_changed",
    "exercise_identity_changed",
    "meaning_changed",
    "severity",
    "semantic_notes",
)
SEMANTIC_BOOLEAN_FIELDS = (
    "introduced_information",
    "omitted_information",
    "numeric_value_changed",
    "exercise_identity_changed",
    "meaning_changed",
)

UNIT_PHRASES = [
    (("כל", "יד"), "per_hand"),
    (("כל", "רגל"), "per_leg"),
    (("כל", "צד"), "per_side"),
    (("חזרות",), "reps"),
    (("חזרה",), "reps"),
    (("סטים",), "sets"),
    (("סט",), "sets"),
    (("קילו",), "weight_kilo"),
    (("שניות",), "duration_seconds"),
    (("שניה",), "duration_seconds"),
    (("שנייה",), "duration_seconds"),
    (("דקות",), "duration_minutes"),
    (("דקה",), "duration_minutes"),
]

RESULT_FIELDS = [
    "configuration_id",
    "recording_id",
    "split_version",
    "model_id",
    "model_version",
    "prompt_id",
    "prompt_version",
    "prompt_file",
    "terminology_included",
    "terminology_version",
    "few_shot_example_ids",
    "few_shot_bank_version",
    "generation_parameters",
    "other_addons",
    "run_notes",
    "normalization_version",
    "configuration_fingerprint",
    "candidate_sha256",
    "wer",
    "wer_errors",
    "reference_word_count",
    "cer",
    "cer_errors",
    "reference_character_count",
    "exercise_precision",
    "exercise_recall",
    "exercise_f1",
    "equipment_precision",
    "equipment_recall",
    "equipment_f1",
    "muscle_group_precision",
    "muscle_group_recall",
    "muscle_group_f1",
    "training_method_precision",
    "training_method_recall",
    "training_method_f1",
    "numeric_accuracy",
    "numeric_exact_match",
    "numeric_edit_distance",
    "reference_numeric_count",
    "output_numeric_count",
    "unit_precision",
    "unit_recall",
    "unit_f1",
    *REVIEW_FIELDS,
]

SUMMARY_FIELDS = [
    "refinement_version",
    "model",
    "prompt",
    "components",
    "score_100",
    "status",
    "wer_lower_is_better",
    "numeric_exact_match",
    "workout_terms_f1",
    "unit_scope_f1",
    "semantic_reviews",
    "critical_rows",
]


class BenchmarkError(Exception):
    """Raised when benchmark inputs are incomplete or inconsistent."""


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise BenchmarkError(f"Required file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise BenchmarkError(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise BenchmarkError(f"Expected a JSON object in {path}")
    return value


def resolve_project_path(value: str | Path) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return PROJECT_ROOT / path


def normalize_numeric_token(token: str) -> str:
    if NUMBER_PATTERN.fullmatch(token):
        if "." in token:
            whole, fraction = token.split(".", 1)
            whole = str(int(whole))
            fraction = fraction.rstrip("0")
            return whole if not fraction else f"{whole}.{fraction}"
        return str(int(token))
    return token


def tokenize(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = "".join(
        character
        for character in normalized
        if unicodedata.category(character) not in {"Mn", "Me"}
    )
    raw_tokens = TOKEN_PATTERN.findall(normalized)
    expanded_tokens: list[str] = []
    number_words = set(HEBREW_NUMBER_WORDS) | set(HEBREW_TENS)
    for token in raw_tokens:
        if token.startswith("ו") and token[1:] in number_words:
            expanded_tokens.extend(("ו", token[1:]))
        else:
            expanded_tokens.append(token)

    tokens: list[str] = []
    index = 0
    phrases = sorted(HEBREW_NUMBER_PHRASES, key=len, reverse=True)

    while index < len(expanded_tokens):
        matched = False
        for phrase in phrases:
            end = index + len(phrase)
            if tuple(expanded_tokens[index:end]) == phrase:
                tokens.append(HEBREW_NUMBER_PHRASES[phrase])
                index = end
                matched = True
                break
        if matched:
            continue

        token = expanded_tokens[index]
        if token in HEBREW_TENS and index + 2 < len(expanded_tokens):
            if (
                expanded_tokens[index + 1] == "ו"
                and expanded_tokens[index + 2] in HEBREW_SMALL_NUMBERS
            ):
                value = HEBREW_TENS[token] + HEBREW_SMALL_NUMBERS[expanded_tokens[index + 2]]
                tokens.append(str(value))
                index += 3
                continue

        if index + 2 < len(expanded_tokens) and expanded_tokens[index + 1] == "ו":
            first_number = HEBREW_NUMBER_WORDS.get(token)
            if first_number is None and NUMBER_PATTERN.fullmatch(token):
                first_number = normalize_numeric_token(token)
            if first_number is not None and expanded_tokens[index + 2] == "חצי":
                tokens.append(normalize_numeric_token(str(float(first_number) + 0.5)))
                index += 3
                continue

        tokens.append(HEBREW_NUMBER_WORDS.get(token, normalize_numeric_token(token)))
        index += 1
    return tokens


def edit_distance(left: list[str], right: list[str]) -> int:
    if len(left) < len(right):
        left, right = right, left
    previous = list(range(len(right) + 1))
    for left_index, left_item in enumerate(left, start=1):
        current = [left_index]
        for right_index, right_item in enumerate(right, start=1):
            current.append(
                min(
                    current[-1] + 1,
                    previous[right_index] + 1,
                    previous[right_index - 1] + (left_item != right_item),
                )
            )
        previous = current
    return previous[-1]


def phrase_occurs(tokens: list[str], phrase: tuple[str, ...]) -> bool:
    width = len(phrase)
    return any(tuple(tokens[index : index + width]) == phrase for index in range(len(tokens) - width + 1))


def extract_term_ids(
    text: str,
    entries: list[dict[str, Any]],
    categories: set[str],
) -> set[str]:
    tokens = tokenize(text)
    found: set[str] = set()
    for entry in entries:
        if entry.get("category") not in categories:
            continue
        variants = [entry.get("canonical_term"), *entry.get("aliases", [])]
        for variant in variants:
            if not isinstance(variant, str) or not variant:
                continue
            variant_tokens = tuple(tokenize(variant))
            if variant_tokens and phrase_occurs(tokens, variant_tokens):
                found.add(entry["term_id"])
                break
    return found


def precision_recall_f1(reference: set[str], candidate: set[str]) -> tuple[float, float, float]:
    true_positive = len(reference & candidate)
    precision = true_positive / len(candidate) if candidate else (1.0 if not reference else 0.0)
    recall = true_positive / len(reference) if reference else (1.0 if not candidate else 0.0)
    f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
    return precision, recall, f1


def extract_numbers(tokens: list[str]) -> list[str]:
    return [token for token in tokens if NUMBER_PATTERN.fullmatch(token)]


def extract_units(tokens: list[str]) -> list[str]:
    patterns = sorted(UNIT_PHRASES, key=lambda item: len(item[0]), reverse=True)
    units: list[str] = []
    index = 0
    while index < len(tokens):
        match = next(
            (
                (phrase, label)
                for phrase, label in patterns
                if tuple(tokens[index : index + len(phrase)]) == phrase
            ),
            None,
        )
        if match:
            phrase, label = match
            units.append(label)
            index += len(phrase)
        else:
            index += 1
    return units


def score_text(
    reference: str,
    candidate: str,
    terminology_entries: list[dict[str, Any]],
) -> dict[str, Any]:
    reference_tokens = tokenize(reference)
    candidate_tokens = tokenize(candidate)
    wer_errors = edit_distance(reference_tokens, candidate_tokens)
    reference_characters = list("".join(reference_tokens))
    candidate_characters = list("".join(candidate_tokens))
    cer_errors = edit_distance(reference_characters, candidate_characters)
    reference_numbers = extract_numbers(reference_tokens)
    candidate_numbers = extract_numbers(candidate_tokens)
    number_errors = edit_distance(reference_numbers, candidate_numbers)
    number_denominator = max(len(reference_numbers), len(candidate_numbers), 1)
    numeric_accuracy = 1.0 - (number_errors / number_denominator)

    category_specs = {
        "exercise": {"exercise", "exercise_technique"},
        "equipment": {"equipment"},
        "muscle_group": {"muscle_group", "anatomical_term"},
        "training_method": {"training_method"},
    }
    scores: dict[str, Any] = {
        "wer": wer_errors / max(len(reference_tokens), 1),
        "wer_errors": wer_errors,
        "reference_word_count": len(reference_tokens),
        "cer": cer_errors / max(len(reference_characters), 1),
        "cer_errors": cer_errors,
        "reference_character_count": len(reference_characters),
        "numeric_accuracy": numeric_accuracy,
        "numeric_exact_match": reference_numbers == candidate_numbers,
        "numeric_edit_distance": number_errors,
        "reference_numeric_count": len(reference_numbers),
        "output_numeric_count": len(candidate_numbers),
    }

    for metric_name, categories in category_specs.items():
        reference_terms = extract_term_ids(reference, terminology_entries, categories)
        candidate_terms = extract_term_ids(candidate, terminology_entries, categories)
        precision, recall, f1 = precision_recall_f1(reference_terms, candidate_terms)
        scores[f"{metric_name}_precision"] = precision
        scores[f"{metric_name}_recall"] = recall
        scores[f"{metric_name}_f1"] = f1

    reference_units = Counter(extract_units(reference_tokens))
    candidate_units = Counter(extract_units(candidate_tokens))
    common = sum((reference_units & candidate_units).values())
    unit_precision = common / sum(candidate_units.values()) if candidate_units else (
        1.0 if not reference_units else 0.0
    )
    unit_recall = common / sum(reference_units.values()) if reference_units else (
        1.0 if not candidate_units else 0.0
    )
    unit_f1 = (
        2 * unit_precision * unit_recall / (unit_precision + unit_recall)
        if unit_precision + unit_recall
        else 0.0
    )
    scores["unit_precision"] = unit_precision
    scores["unit_recall"] = unit_recall
    scores["unit_f1"] = unit_f1
    return scores


def load_split(path: Path) -> tuple[dict[str, Any], list[dict[str, str]], list[dict[str, str]]]:
    split = load_json(path)
    development = split.get("development")
    test = split.get("test")
    if not isinstance(development, list) or not isinstance(test, list):
        raise BenchmarkError("Split file must contain development and test arrays.")
    all_records = development + test
    ids = [record.get("recording_id") for record in all_records]
    filenames = [record.get("filename") for record in all_records]
    if any(not value for value in ids + filenames):
        raise BenchmarkError("Each split record requires recording_id and filename.")
    if len(set(ids)) != len(ids) or len(set(filenames)) != len(filenames):
        raise BenchmarkError("The split contains duplicate recording IDs or filenames.")

    transcript_root = PROJECT_ROOT / "A_stt" / "transcripts"
    manual_dir = transcript_root / "ground_truth_manual" / "after_manual"
    stt_dir = transcript_root / "whisper_stt1_baseline"
    expected_names = {record["filename"] for record in all_records}
    actual_manual_names = {path.name for path in manual_dir.glob("*.txt")}
    if actual_manual_names != expected_names:
        missing = sorted(expected_names - actual_manual_names)
        unexpected = sorted(actual_manual_names - expected_names)
        raise BenchmarkError(
            "The fixed split no longer matches after_manual. "
            f"Missing: {missing}; unexpected: {unexpected}. Create a new split version."
        )
    missing_stt = sorted(name for name in expected_names if not (stt_dir / name).is_file())
    if missing_stt:
        raise BenchmarkError(f"Matching baseline STT files are missing: {missing_stt}")
    return split, development, test


def load_text_pair(record: dict[str, str]) -> tuple[str, str]:
    transcript_root = PROJECT_ROOT / "A_stt" / "transcripts"
    stt_text = (transcript_root / "whisper_stt1_baseline" / record["filename"]).read_text(
        encoding="utf-8-sig"
    )
    reference = (
        transcript_root / "ground_truth_manual" / "after_manual" / record["filename"]
    ).read_text(encoding="utf-8-sig")
    return stt_text, reference


def build_dev_dictionary(
    split: dict[str, Any],
    development: list[dict[str, str]],
    full_dictionary: dict[str, Any],
) -> dict[str, Any]:
    development_texts: dict[str, tuple[str, str]] = {}
    for record in development:
        development_texts[record["recording_id"]] = load_text_pair(record)

    entries: list[dict[str, Any]] = []
    for original in full_dictionary.get("entries", []):
        canonical = original.get("canonical_term")
        canonical_in_dev_manual = bool(
            canonical
            and any(
                canonical.casefold() in manual.casefold()
                for _, manual in development_texts.values()
            )
        )
        filtered_aliases = [
            alias
            for alias in original.get("aliases", [])
            if any(
                alias.casefold() in (stt + "\n" + manual).casefold()
                for stt, manual in development_texts.values()
            )
        ]
        if not canonical_in_dev_manual and not filtered_aliases:
            continue

        filtered_sources = []
        terms = ([canonical] if canonical_in_dev_manual else []) + filtered_aliases
        for recording_id, (stt, manual) in development_texts.items():
            corpus = (stt + "\n" + manual).casefold()
            if any(term.casefold() in corpus for term in terms):
                filtered_sources.append(recording_id)

        entries.append(
            {
                "term_id": original["term_id"],
                "canonical_term": canonical if canonical_in_dev_manual else None,
                "aliases": filtered_aliases,
                "category": original["category"],
                "confidence": original["confidence"],
                "normalization_safety": original["normalization_safety"],
                "source_recordings": filtered_sources,
            }
        )

    result = {
        "schema_version": full_dictionary.get("schema_version", 1),
        "source_split_version": split["split_version"],
        "scope": "Development-only terminology extracted from development transcript pairs; held-out test terms and notes are excluded.",
        "entries": entries,
    }
    fingerprint = json.dumps(
        result, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    result["dictionary_version"] = f"dev-{hashlib.sha256(fingerprint).hexdigest()[:12]}"
    return result


def prepare_dev_dictionary(split_path: Path, destination: Path) -> int:
    split, development, _ = load_split(split_path)
    full_dictionary = load_json(FULL_TERMINOLOGY_FILE)
    filtered = build_dev_dictionary(split, development, full_dictionary)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(filtered, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return len(filtered["entries"])


def load_few_shot_examples() -> list[dict[str, Any]]:
    try:
        data = json.loads(FEW_SHOT_FILE.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise BenchmarkError(f"Required few-shot bank not found: {FEW_SHOT_FILE}") from error
    except json.JSONDecodeError as error:
        raise BenchmarkError(f"Invalid few-shot bank JSON: {error}") from error
    if isinstance(data, dict):
        examples = data.get("examples")
    elif isinstance(data, list):
        examples = data
    else:
        examples = None
    if not isinstance(examples, list):
        raise BenchmarkError("Few-shot bank must be an array or an object containing an examples array.")
    if not all(isinstance(example, dict) for example in examples):
        raise BenchmarkError("Each few-shot example must be a JSON object.")
    return examples


def content_version(path: Path) -> str:
    return f"sha256-{hashlib.sha256(path.read_bytes()).hexdigest()[:12]}"


def load_few_shot_sources(
    development_ids: set[str],
    test_ids: set[str],
) -> dict[str, set[str]]:
    examples = load_few_shot_examples()

    sources: dict[str, set[str]] = {}
    for example in examples:
        example_id = example.get("example_id")
        recording_id = example.get("source_recording_id")
        if not example_id or not recording_id:
            raise BenchmarkError("Every few-shot example requires IDs and a source recording.")
        if recording_id in test_ids:
            raise BenchmarkError(
                f"Few-shot example {example_id} comes from held-out test recording {recording_id}."
            )
        if recording_id not in development_ids:
            raise BenchmarkError(
                f"Few-shot example {example_id} source {recording_id} is outside development."
            )
        sources[example_id] = {recording_id}
    return sources


def validate_dev_terminology(
    path: Path,
    development_ids: set[str],
    test_ids: set[str],
    expected_version: str,
    split_version: str,
) -> None:
    dictionary = load_json(path)
    if dictionary.get("dictionary_version") != expected_version:
        raise BenchmarkError(
            f"Terminology version mismatch: manifest expects {expected_version!r}, "
            f"file contains {dictionary.get('dictionary_version')!r}."
        )
    if dictionary.get("source_split_version") != split_version:
        raise BenchmarkError(
            f"Terminology snapshot {path} was not generated from split {split_version!r}."
        )
    for entry in dictionary.get("entries", []):
        sources = set(entry.get("source_recordings", []))
        leaked = sources & test_ids
        if leaked:
            raise BenchmarkError(
                f"Terminology entry {entry.get('term_id')} includes held-out sources: {sorted(leaked)}"
            )
        unknown = sources - development_ids
        if unknown:
            raise BenchmarkError(
                f"Terminology entry {entry.get('term_id')} includes sources outside development: "
                f"{sorted(unknown)}"
            )


def load_run_manifests(
    runs_dir: Path,
    development: list[dict[str, str]],
    test: list[dict[str, str]],
    split_version: str,
    only_config_id: str | None = None,
) -> list[tuple[dict[str, Any], Path]]:
    if not runs_dir.exists():
        return []

    development_ids = {record["recording_id"] for record in development}
    test_ids = {record["recording_id"] for record in test}
    few_shot_sources = load_few_shot_sources(development_ids, test_ids)
    manifests: list[tuple[dict[str, Any], Path]] = []
    seen_config_ids: set[str] = set()

    for manifest_path in sorted(runs_dir.glob("*/manifest.json")):
        if only_config_id and manifest_path.parent.name != only_config_id:
            continue
        manifest = load_json(manifest_path)
        required = (
            "config_id",
            "split_version",
            "model_id",
            "model_version",
            "prompt_id",
            "prompt_version",
            "terminology_included",
            "few_shot_example_ids",
            "generation_parameters",
        )
        missing = [field for field in required if field not in manifest]
        if missing:
            raise BenchmarkError(f"{manifest_path} is missing required fields: {missing}")
        config_id = manifest["config_id"]
        if config_id != manifest_path.parent.name:
            raise BenchmarkError(
                f"config_id {config_id!r} must match its run directory {manifest_path.parent.name!r}."
            )
        if manifest["split_version"] != split_version:
            raise BenchmarkError(
                f"{manifest_path}: split_version must match the active split {split_version!r}."
            )
        if config_id == BASELINE_CONFIG_ID or config_id in seen_config_ids:
            raise BenchmarkError(f"Duplicate or reserved config_id: {config_id}")
        seen_config_ids.add(config_id)
        for field in ("model_id", "model_version", "prompt_id", "prompt_version"):
            if not isinstance(manifest[field], str) or not manifest[field].strip():
                raise BenchmarkError(f"{manifest_path}: {field} must be a non-empty string.")
        prompt_version = manifest["prompt_version"]
        if prompt_version == "auto":
            raise BenchmarkError(
                f"{manifest_path}: prepare this version first to record the prompt content hash."
            )
        if not isinstance(manifest["generation_parameters"], dict):
            raise BenchmarkError(f"{manifest_path}: generation_parameters must be an object.")
        if not isinstance(manifest.get("other_addons", []), list):
            raise BenchmarkError(f"{manifest_path}: other_addons must be an array.")
        if not isinstance(manifest["terminology_included"], bool):
            raise BenchmarkError(f"{manifest_path}: terminology_included must be true or false.")
        if not isinstance(manifest["few_shot_example_ids"], list):
            raise BenchmarkError(f"{manifest_path}: few_shot_example_ids must be an array.")

        selected_ids = manifest["few_shot_example_ids"]
        if not all(isinstance(example_id, str) for example_id in selected_ids):
            raise BenchmarkError(f"{manifest_path}: few_shot_example_ids must contain strings.")
        if len(set(selected_ids)) != len(selected_ids):
            raise BenchmarkError(f"{manifest_path}: duplicate few-shot example IDs.")
        unknown = set(selected_ids) - set(few_shot_sources)
        if unknown:
            raise BenchmarkError(f"{manifest_path}: unknown few-shot IDs: {sorted(unknown)}")
        for example_id in selected_ids:
            sources = few_shot_sources[example_id]
            if sources & test_ids or not sources <= development_ids:
                raise BenchmarkError(
                    f"{manifest_path}: few-shot example {example_id} violates the split."
                )
        if selected_ids and not manifest.get("few_shot_bank_version"):
            raise BenchmarkError(
                f"{manifest_path}: few_shot_bank_version is required when examples are selected."
            )
        if selected_ids and not isinstance(manifest["few_shot_bank_version"], str):
            raise BenchmarkError(
                f"{manifest_path}: few_shot_bank_version must be a string."
            )
        if selected_ids and manifest["few_shot_bank_version"] == "auto":
            raise BenchmarkError(
                f"{manifest_path}: prepare this version first to fingerprint the few-shot bank."
            )
        if selected_ids and manifest["few_shot_bank_version"].startswith("sha256-"):
            if manifest["few_shot_bank_version"] != content_version(FEW_SHOT_FILE):
                raise BenchmarkError(
                    f"{manifest_path}: few-shot bank changed; prepare this version again."
                )

        if manifest["terminology_included"]:
            terminology_version = manifest.get("terminology_version")
            terminology_file = manifest.get("terminology_file")
            if (
                not isinstance(terminology_version, str)
                or not terminology_version
                or not isinstance(terminology_file, str)
                or not terminology_file
            ):
                raise BenchmarkError(
                    f"{manifest_path}: included terminology requires version and terminology_file."
                )
            validate_dev_terminology(
                resolve_project_path(terminology_file),
                development_ids,
                test_ids,
                terminology_version,
                split_version,
            )
        elif manifest.get("terminology_version") or manifest.get("terminology_file"):
            raise BenchmarkError(
                f"{manifest_path}: clear terminology_version/file when terminology_included is false."
            )

        prompt_file = manifest.get("prompt_file")
        if not isinstance(prompt_file, str) or not prompt_file:
            raise BenchmarkError(f"{manifest_path}: prompt_file must point to a readable prompt.")
        if not resolve_project_path(prompt_file).is_file():
            raise BenchmarkError(f"{manifest_path}: prompt_file does not exist: {prompt_file}")
        if prompt_version.startswith("sha256-"):
            if prompt_version != content_version(resolve_project_path(prompt_file)):
                raise BenchmarkError(
                    f"{manifest_path}: prompt file changed; prepare this version again."
                )
        manifests.append((manifest, manifest_path.parent))

    model_versions = {
        (manifest["model_id"], manifest["model_version"])
        for manifest, _ in manifests
    }
    if len(model_versions) > 1:
        raise BenchmarkError(
            "All refinement configurations in one comparison must use the same model_id "
            "and model_version. Run different models in separate result sets."
        )
    return manifests


def create_version(version_id: str, runs_dir: Path, starter_prompt: Path) -> Path:
    if not VERSION_ID_PATTERN.fullmatch(version_id) or version_id == BASELINE_CONFIG_ID:
        raise BenchmarkError(
            "Version ID must start with a letter/number, contain only letters, numbers, '.', '_' or '-', "
            "and must not use the reserved baseline ID."
        )
    run_dir = runs_dir / version_id
    if run_dir.exists():
        raise BenchmarkError(f"Version folder already exists: {run_dir}")
    if not starter_prompt.is_file():
        raise BenchmarkError(f"Starter prompt not found: {starter_prompt}")

    run_dir.mkdir(parents=True)
    prompt_copy = run_dir / "prompt.md"
    shutil.copyfile(starter_prompt, prompt_copy)
    try:
        prompt_value = prompt_copy.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        prompt_value = str(prompt_copy)

    manifest = {
        "config_id": version_id,
        "split_version": "initial_v1",
        "model_id": "",
        "model_version": "",
        "prompt_id": starter_prompt.stem,
        "prompt_version": "auto",
        "prompt_file": prompt_value,
        "terminology_included": False,
        "terminology_version": None,
        "terminology_file": None,
        "few_shot_example_ids": [],
        "few_shot_bank_version": None,
        "generation_parameters": {"temperature": 0},
        "other_addons": [],
        "transcripts_dir": "transcripts",
        "run_notes": "",
    }
    (run_dir / "transcripts").mkdir()
    (run_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Created refinement version: {run_dir}")
    print(f"Edit the prompt: {prompt_copy}")
    print(f"Edit model/settings and component toggles: {run_dir / 'manifest.json'}")
    return run_dir


def prepare_version(version_id: str, runs_dir: Path, split_path: Path) -> Path:
    if not VERSION_ID_PATTERN.fullmatch(version_id) or version_id == BASELINE_CONFIG_ID:
        raise BenchmarkError(f"Invalid refinement version ID: {version_id!r}.")
    run_dir = runs_dir / version_id
    manifest_path = run_dir / "manifest.json"
    manifest = load_json(manifest_path)
    if manifest.get("config_id") != version_id:
        raise BenchmarkError(
            f"{manifest_path}: config_id must match version folder {version_id!r}."
        )
    if not isinstance(manifest.get("few_shot_example_ids"), list):
        raise BenchmarkError(f"{manifest_path}: few_shot_example_ids must be an array.")

    prompt_value = manifest.get("prompt_file")
    if not prompt_value:
        raise BenchmarkError(f"{manifest_path}: set prompt_file before preparing this version.")
    prompt_path = resolve_project_path(prompt_value)
    if not prompt_path.is_file():
        raise BenchmarkError(f"Prompt file not found: {prompt_path}")
    prompt_text = prompt_path.read_text(encoding="utf-8-sig").strip()
    if not prompt_text:
        raise BenchmarkError(f"Prompt file is empty: {prompt_path}")
    manifest["prompt_version"] = content_version(prompt_path)

    if manifest["few_shot_example_ids"]:
        manifest["few_shot_bank_version"] = content_version(FEW_SHOT_FILE)
    else:
        manifest["few_shot_bank_version"] = None

    if manifest.get("terminology_included"):
        terminology_value = manifest.get("terminology_file") or (
            DEV_TERMINOLOGY_FILE.relative_to(PROJECT_ROOT).as_posix()
        )
        terminology_path = resolve_project_path(terminology_value)
        dictionary = load_json(terminology_path)
        manifest["terminology_file"] = terminology_value
        manifest["terminology_version"] = dictionary.get("dictionary_version")
    else:
        manifest["terminology_file"] = None
        manifest["terminology_version"] = None

    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    split, development, test = load_split(split_path)
    validated = load_run_manifests(
        runs_dir,
        development,
        test,
        split["split_version"],
        only_config_id=version_id,
    )
    if len(validated) != 1:
        raise BenchmarkError(f"Could not validate refinement version {version_id!r}.")

    selected_ids = manifest["few_shot_example_ids"]
    bank_examples = {
        example["example_id"]: example for example in load_few_shot_examples()
    }
    sections = [
        f"# Refinement context: {version_id}",
        "",
        f"Model: `{manifest['model_id']}` version `{manifest['model_version']}`",
        f"Prompt: `{manifest['prompt_id']}` version `{manifest['prompt_version']}`",
        f"Terminology: {'included' if manifest['terminology_included'] else 'not included'}",
        f"Few-shot examples: {len(selected_ids)}",
        "",
        "## Refinement instructions",
        "",
        prompt_text,
        "",
        "## Selected few-shot examples",
        "",
    ]
    if selected_ids:
        for example_id in selected_ids:
            example = bank_examples[example_id]
            sections.extend(
                [
                    f"### {example_id} (source: {example['source_recording_id']})",
                    "",
                    "**Input:**",
                    str(example["input"]),
                    "",
                    "**Preferred correction:**",
                    str(example["corrected"]),
                    "",
                ]
            )
    else:
        sections.extend(["No few-shot examples selected.", ""])

    if manifest["terminology_included"]:
        dictionary = load_json(resolve_project_path(manifest["terminology_file"]))
        sections.extend(
            [
                "## Development-only workout terminology",
                "",
                "Use as contextual guidance. Preserve the transcript's stated meaning, numbers, units and scope.",
                "",
            ]
        )
        for entry in dictionary.get("entries", []):
            canonical = entry.get("canonical_term") or "(no single canonical form)"
            aliases = ", ".join(entry.get("aliases", [])) or "(none)"
            sections.append(
                f"- **{canonical}** — aliases: {aliases}; category: {entry['category']}; "
                f"safety: {entry['normalization_safety']}."
            )
    else:
        sections.extend(["## Workout terminology", "", "No terminology dictionary selected."])

    context_path = run_dir / "prepared_context.md"
    context_path.write_text("\n".join(sections).rstrip() + "\n", encoding="utf-8")
    selected_summary = ", ".join(selected_ids) if selected_ids else "None"
    terminology_summary = (
        f"On (`{manifest['terminology_version']}`)"
        if manifest["terminology_included"]
        else "Off"
    )
    card_lines = [
        f"# Refinement version: {version_id}",
        "",
        f"- **Model:** `{manifest['model_id']}` version `{manifest['model_version']}`",
        f"- **Prompt:** `{manifest['prompt_id']}` (`{manifest['prompt_version']}`)",
        f"- **Prompt file:** `{manifest['prompt_file']}`",
        f"- **Terminology:** {terminology_summary}",
        f"- **Few-shot examples:** {selected_summary}",
        f"- **Few-shot bank:** `{manifest['few_shot_bank_version'] or 'off'}`",
        f"- **Generation settings:** `{json.dumps(manifest['generation_parameters'], ensure_ascii=False, sort_keys=True)}`",
        f"- **Other add-ons:** `{json.dumps(manifest.get('other_addons', []), ensure_ascii=False)}`",
        f"- **Output folder:** `transcripts/` (five held-out recordings)",
        "",
        "The benchmark does not call the model. Use `prepared_context.md` with each held-out Whisper transcript, save only the returned transcript in `transcripts/`, then run the benchmark.",
    ]
    (run_dir / "version_card.md").write_text("\n".join(card_lines) + "\n", encoding="utf-8")
    print(f"Prepared context: {context_path}")
    print(f"Readable version card: {run_dir / 'version_card.md'}")
    print(f"Version settings and content hashes saved: {manifest_path}")
    print("Use this context with each held-out Whisper transcript, then save outputs in transcripts\\.")
    return context_path


def read_previous_reviews(path: Path) -> dict[tuple[str, str], dict[str, str]]:
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or not set(REVIEW_FIELDS).issubset(reader.fieldnames):
            raise BenchmarkError(
                f"Existing results file {path} is missing review columns; refusing to discard annotations."
            )
        reviews: dict[tuple[str, str], dict[str, str]] = {}
        for row in reader:
            key = (row["configuration_id"], row["recording_id"])
            if key in reviews:
                raise BenchmarkError(
                    f"Existing results file {path} has duplicate review row {key}."
                )
            reviews[key] = {
                **{field: row.get(field, "") for field in REVIEW_FIELDS},
                "__configuration_fingerprint": row.get("configuration_fingerprint", ""),
                "__candidate_sha256": row.get("candidate_sha256", ""),
            }
        return reviews


def format_metric(value: float) -> str:
    return f"{value:.6f}"


def make_result_row(
    config: dict[str, Any],
    config_id: str,
    split_version: str,
    recording: dict[str, str],
    reference: str,
    candidate: str,
    terminology_entries: list[dict[str, Any]],
    previous_reviews: dict[tuple[str, str], dict[str, str]],
) -> dict[str, str]:
    metrics = score_text(reference, candidate, terminology_entries)
    fingerprint_fields = {
        "split_version": split_version,
        "model_id": str(config.get("model_id", "")),
        "model_version": str(config.get("model_version", "")),
        "prompt_id": str(config.get("prompt_id", "")),
        "prompt_version": str(config.get("prompt_version", "")),
        "prompt_file": str(config.get("prompt_file") or ""),
        "terminology_included": str(bool(config.get("terminology_included", False))).lower(),
        "terminology_version": str(config.get("terminology_version") or ""),
        "few_shot_example_ids": "; ".join(config.get("few_shot_example_ids", [])),
        "few_shot_bank_version": str(config.get("few_shot_bank_version") or ""),
        "generation_parameters": json.dumps(
            config.get("generation_parameters", {}), ensure_ascii=False, sort_keys=True
        ),
        "other_addons": json.dumps(config.get("other_addons", []), ensure_ascii=False),
        "normalization_version": NORMALIZATION_VERSION,
    }
    fingerprint = hashlib.sha256(
        json.dumps(fingerprint_fields, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()[:12]
    row: dict[str, str] = {
        "configuration_id": config_id,
        "recording_id": recording["recording_id"],
        "split_version": split_version,
        "model_id": str(config.get("model_id", "")),
        "model_version": str(config.get("model_version", "")),
        "prompt_id": str(config.get("prompt_id", "")),
        "prompt_version": str(config.get("prompt_version", "")),
        "prompt_file": str(config.get("prompt_file") or ""),
        "terminology_included": str(bool(config.get("terminology_included", False))).lower(),
        "terminology_version": str(config.get("terminology_version") or ""),
        "few_shot_example_ids": "; ".join(config.get("few_shot_example_ids", [])),
        "few_shot_bank_version": str(config.get("few_shot_bank_version") or ""),
        "generation_parameters": json.dumps(
            config.get("generation_parameters", {}), ensure_ascii=False, sort_keys=True
        ),
        "other_addons": json.dumps(config.get("other_addons", []), ensure_ascii=False),
        "run_notes": str(config.get("run_notes") or ""),
        "normalization_version": NORMALIZATION_VERSION,
        "configuration_fingerprint": f"sha256-{fingerprint}",
        "candidate_sha256": hashlib.sha256(candidate.encode("utf-8")).hexdigest(),
    }
    for field, value in metrics.items():
        if isinstance(value, bool):
            row[field] = str(value).lower()
        elif isinstance(value, float):
            row[field] = format_metric(value)
        else:
            row[field] = str(value)
    prior = previous_reviews.get((config_id, recording["recording_id"]), {})
    if prior and prior.get("__configuration_fingerprint"):
        if prior["__configuration_fingerprint"] != row["configuration_fingerprint"]:
            raise BenchmarkError(
                f"{config_id}/{recording['recording_id']}: this version's settings changed. "
                "Create a new refinement version ID rather than overwriting a benchmarked version."
            )
    if prior and prior.get("__candidate_sha256"):
        if prior["__candidate_sha256"] != row["candidate_sha256"]:
            raise BenchmarkError(
                f"{config_id}/{recording['recording_id']}: output text changed after benchmarking. "
                "Keep the original output or create a new refinement version ID."
            )
    if prior.get("__candidate_sha256") and prior["__candidate_sha256"] == row["candidate_sha256"]:
        prior_reviews = prior
    else:
        prior_reviews = {}
    for field in REVIEW_FIELDS:
        row[field] = prior_reviews.get(field, "") or (
            "pending" if field == "semantic_review_status" else ""
        )
    return row


def aggregate_rows(rows: list[dict[str, str]]) -> dict[str, float]:
    total_wer_errors = sum(int(row["wer_errors"]) for row in rows)
    total_reference_words = sum(int(row["reference_word_count"]) for row in rows)
    total_cer_errors = sum(int(row["cer_errors"]) for row in rows)
    total_reference_chars = sum(int(row["reference_character_count"]) for row in rows)
    return {
        "wer": total_wer_errors / max(total_reference_words, 1),
        "cer": total_cer_errors / max(total_reference_chars, 1),
        "numeric_accuracy": statistics.mean(float(row["numeric_accuracy"]) for row in rows),
        "numeric_exact_match_rate": sum(
            row["numeric_exact_match"] == "true" for row in rows
        )
        / max(len(rows), 1),
        "exercise_f1": statistics.mean(float(row["exercise_f1"]) for row in rows),
        "equipment_f1": statistics.mean(float(row["equipment_f1"]) for row in rows),
        "muscle_group_f1": statistics.mean(float(row["muscle_group_f1"]) for row in rows),
        "training_method_f1": statistics.mean(float(row["training_method_f1"]) for row in rows),
        "unit_f1": statistics.mean(float(row["unit_f1"]) for row in rows),
    }


def grade_configuration(rows: list[dict[str, str]]) -> dict[str, Any]:
    metrics = aggregate_rows(rows)
    text_fidelity = (
        max(0.0, 1.0 - metrics["wer"]) + max(0.0, 1.0 - metrics["cer"])
    ) / 2
    terminology_fidelity = statistics.mean(
        metrics[field]
        for field in (
            "exercise_f1",
            "equipment_f1",
            "muscle_group_f1",
            "training_method_f1",
        )
    )
    score = 100 * (
        GRADE_WEIGHTS["text_fidelity"] * text_fidelity
        + GRADE_WEIGHTS["numeric_fidelity"] * metrics["numeric_accuracy"]
        + GRADE_WEIGHTS["workout_terminology"] * terminology_fidelity
        + GRADE_WEIGHTS["unit_scope"] * metrics["unit_f1"]
    )

    reviewed_rows = []
    for row in rows:
        if row.get("semantic_review_status", "").strip().casefold() != REVIEWED_STATUS:
            continue
        recording_id = row["recording_id"]
        for field in SEMANTIC_BOOLEAN_FIELDS:
            if row.get(field, "").strip().casefold() not in {
                "true",
                "false",
                "yes",
                "no",
            }:
                raise BenchmarkError(
                    f"{row['configuration_id']}/{recording_id}: set {field} to true or false "
                    "before marking semantic review complete."
                )
        severity = row.get("severity", "").strip().casefold()
        if severity not in {"none", "low", "medium", "high", "critical"}:
            raise BenchmarkError(
                f"{row['configuration_id']}/{recording_id}: severity must be none, low, "
                "medium, high or critical before marking semantic review complete."
            )
        reviewed_rows.append(row)
    critical_recordings: set[str] = set()
    truthy = {"true", "yes", "1", "y"}
    for row in reviewed_rows:
        severity = row.get("severity", "").strip().casefold().replace("_", " ")
        critical_change = any(
            row.get(field, "").strip().casefold() in truthy
            for field in (
                "numeric_value_changed",
                "exercise_identity_changed",
                "meaning_changed",
            )
        )
        if critical_change or severity in {"high", "critical", "high severity", "critical severity"}:
            critical_recordings.add(row["recording_id"])

    if critical_recordings:
        status = "FAIL - critical semantic change"
    elif len(reviewed_rows) < len(rows):
        status = "PROVISIONAL - review pending"
    elif score >= PASSING_SCORE:
        status = "PASS"
    else:
        status = "NEEDS WORK"

    return {
        **metrics,
        "text_fidelity": text_fidelity,
        "terminology_fidelity": terminology_fidelity,
        "score_100": score,
        "status": status,
        "reviewed_count": len(reviewed_rows),
        "critical_count": len(critical_recordings),
    }


def build_summary_rows(
    grouped: dict[str, list[dict[str, str]]],
    config_metadata: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    summaries: list[dict[str, str]] = []
    for version_id, rows in grouped.items():
        metadata = config_metadata[version_id]
        if version_id == BASELINE_CONFIG_ID:
            metrics = aggregate_rows(rows)
            components = "Input baseline (not a refinement)"
            prompt = "—"
            score = "—"
            status = "BASELINE - input comparator"
            reviewed_count = sum(
                row.get("semantic_review_status", "").strip().casefold() == REVIEWED_STATUS
                for row in rows
            )
            critical_count = 0
        else:
            grade = grade_configuration(rows)
            metrics = grade
            selected = []
            if metadata.get("terminology_included"):
                selected.append("Terminology")
            few_shot_count = len(metadata.get("few_shot_example_ids", []))
            if few_shot_count:
                selected.append(f"Few-shot ({few_shot_count})")
            selected.extend(metadata.get("other_addons", []))
            components = " + ".join(str(item) for item in selected) or "No add-ons"
            prompt = f"{metadata.get('prompt_id', '')} / {metadata.get('prompt_version', '')}"
            score = f"{grade['score_100']:.1f}"
            status = grade["status"]
            reviewed_count = grade["reviewed_count"]
            critical_count = grade["critical_count"]
        model = f"{metadata.get('model_id', '')} / {metadata.get('model_version', '')}"
        workout_term_f1 = metrics.get(
            "terminology_fidelity",
            statistics.mean(
                metrics[key]
                for key in (
                    "exercise_f1",
                    "equipment_f1",
                    "muscle_group_f1",
                    "training_method_f1",
                )
            ),
        )

        summaries.append(
            {
                "refinement_version": version_id,
                "model": model,
                "prompt": prompt,
                "components": components,
                "score_100": score,
                "status": status,
                "wer_lower_is_better": f"{metrics['wer']:.1%}",
                "numeric_exact_match": f"{metrics['numeric_exact_match_rate']:.1%}",
                "workout_terms_f1": f"{workout_term_f1:.3f}",
                "unit_scope_f1": f"{metrics['unit_f1']:.3f}",
                "semantic_reviews": f"{reviewed_count}/{len(rows)}",
                "critical_rows": str(critical_count),
            }
        )
    return summaries


def write_summary(path: Path, summaries: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=SUMMARY_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(summaries)


def write_report(
    path: Path,
    results_path: Path,
    summary_path: Path,
    split: dict[str, Any],
    development: list[dict[str, str]],
    test: list[dict[str, str]],
    rows: list[dict[str, str]],
    summaries: list[dict[str, str]],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Layer B Refinement Benchmark",
        "",
        "## What this measures",
        "",
        "This benchmark evaluates transcript refinement only. The existing Whisper transcript is the input to Layer B, an LLM-refined transcript is the candidate output, and the same-name manual transcript is the reference. The Whisper baseline is a comparator for Layer B; this benchmark does not evaluate audio transcription or Whisper itself.",
        "",
        "The benchmark does not call an LLM. A refinement version is the combination of its model/version, editable prompt, selected few-shot examples, terminology toggle and generation settings. `prepared_context.md` shows the exact prompt context to use; save the model's five outputs in that version's `transcripts/` folder.",
        "",
        "## Fixed split",
        "",
        f"Split: `{split['split_version']}` — {len(development)} development recordings and {len(test)} held-out test recordings.",
        "",
        "Test IDs: " + ", ".join(f"`{record['recording_id']}`" for record in test) + ".",
        "",
        "All current few-shot source recordings are in development. When terminology is enabled, use the development-only dictionary snapshot; the benchmark rejects a dictionary whose source list includes held-out recordings.",
        "",
        "## Results at a glance",
        "",
        "The compact, one-row-per-version view is also saved to `benchmark_summary.csv`.",
        "",
        "| Refinement version | Model | Prompt | Components | Score / 100 | Status | WER (lower is better) | Numeric exact match | Workout terms F1 | Unit/scope F1 | Review | Critical rows |",
        "|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|",
    ]

    for summary in summaries:
        lines.append(
            f"| `{summary['refinement_version']}` | {summary['model']} | {summary['prompt']} | "
            f"{summary['components']} | "
            f"{summary['score_100']} | {summary['status']} | "
            f"{summary['wer_lower_is_better']} | {summary['numeric_exact_match']} | "
            f"{summary['workout_terms_f1']} | {summary['unit_scope_f1']} | "
            f"{summary['semantic_reviews']} | {summary['critical_rows']} |"
        )

    lines.extend(
        [
            "",
            f"The compact table is in `{summary_path.name}`. Per-recording diagnostics and all run metadata are in `{results_path.name}`; its field key is `results_key.md`.",
            "",
            "## How the grade works",
            "",
            "The 0–100 score is a comparison aid, not a claim of absolute transcript correctness:",
            "",
            "- 35% text fidelity: average of `1 - WER` and `1 - CER` (errors are capped at 100% for scoring).",
            "- 30% numeric fidelity: ordered numeric-sequence accuracy.",
            "- 20% workout terminology: mean F1 for exercise, equipment, muscle-group and training-method terms.",
            "- 15% unit/scope F1: weights, durations, repetitions/sets and per-side scope markers.",
            "",
            f"A score of {PASSING_SCORE:.0f} or higher passes only if semantic review is complete and no critical issue is confirmed. A confirmed numeric change, exercise-identity change, meaning change, or high/critical severity marks the version as FAIL. Any unreviewed recording makes the result PROVISIONAL; the numeric score remains visible but is not final.",
            "",
            "## Metric notes",
            "",
            f"- Text normalization `{NORMALIZATION_VERSION}` applies Unicode NFKC, case-folding, punctuation/whitespace normalization, common Hebrew number words and compounds (including half values), and preserves numeric values and decimal points. WER uses normalized word tokens; CER uses normalized characters with whitespace omitted.",
            "- Numerical accuracy compares the ordered numeric sequences after normalization. An exact-sequence flag and edit distance are also recorded; a mismatch is a high-priority review signal, not an automatic judgement about which transcript is correct.",
            "- Exercise, equipment, muscle-group and training-method scores compare dictionary-recognized term IDs using precision, recall and F1. They are terminology checks, not a complete semantic parser.",
            "- Unit F1 checks observed weight/duration units, set/repetition markers and per-hand/per-leg/per-side scope.",
            "- Semantic preservation is not fully automatable. Review each recording in the detailed CSV, fill its semantic fields, then change `semantic_review_status` from `pending` to `reviewed`. Review annotations are preserved on rerun.",
            "- The 17-recording corpus and five-recording test set are small. Manual transcripts are treated as the user's edited reference, not independently audio-verified truth.",
            "",
        ]
    )
    if len(summaries) == 1 and summaries[0]["refinement_version"] == BASELINE_CONFIG_ID:
        lines.extend(
            [
                "No refined model version has been benchmarked yet; this is the input baseline only.",
                "",
            ]
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_benchmark(
    split_path: Path,
    runs_dir: Path,
    results_path: Path,
    summary_path: Path,
    report_path: Path,
) -> int:
    split, development, test = load_split(split_path)
    terminology = load_json(FULL_TERMINOLOGY_FILE)
    manifests = load_run_manifests(runs_dir, development, test, split["split_version"])
    previous_reviews = read_previous_reviews(results_path)
    rows: list[dict[str, str]] = []
    config_metadata: dict[str, dict[str, Any]] = {}
    transcript_root = PROJECT_ROOT / "A_stt" / "transcripts"

    baseline_config = {
        "model_id": "existing Whisper transcript",
        "model_version": "whisper_stt1_baseline",
        "prompt_id": "none",
        "prompt_version": "none",
        "terminology_included": False,
        "few_shot_example_ids": [],
        "generation_parameters": {},
        "other_addons": [],
    }
    config_metadata[BASELINE_CONFIG_ID] = baseline_config
    for record in test:
        raw, reference = load_text_pair(record)
        rows.append(
            make_result_row(
                baseline_config,
                BASELINE_CONFIG_ID,
                split["split_version"],
                record,
                reference,
                raw,
                terminology.get("entries", []),
                previous_reviews,
            )
        )

    for manifest, run_dir in manifests:
        config_id = manifest["config_id"]
        config_metadata[config_id] = manifest
        transcripts_dir = run_dir / manifest.get("transcripts_dir", "transcripts")
        expected_output_names = {f"{record['recording_id']}.txt" for record in test}
        actual_output_names = {path.name for path in transcripts_dir.glob("*.txt")}
        if actual_output_names != expected_output_names:
            missing = sorted(expected_output_names - actual_output_names)
            unexpected = sorted(actual_output_names - expected_output_names)
            raise BenchmarkError(
                f"{config_id}: expected exactly one output per held-out recording. "
                f"Missing: {missing}; unexpected: {unexpected}."
            )
        for record in test:
            candidate = (
                transcripts_dir / f"{record['recording_id']}.txt"
            ).read_text(encoding="utf-8-sig")
            _, reference = load_text_pair(record)
            rows.append(
                make_result_row(
                    manifest,
                    config_id,
                    split["split_version"],
                    record,
                    reference,
                    candidate,
                    terminology.get("entries", []),
                    previous_reviews,
                )
            )

    grouped: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        grouped.setdefault(row["configuration_id"], []).append(row)
    summaries = build_summary_rows(grouped, config_metadata)

    try:
        results_path.parent.mkdir(parents=True, exist_ok=True)
        with results_path.open("w", encoding="utf-8-sig", newline="") as destination:
            writer = csv.DictWriter(destination, fieldnames=RESULT_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        write_summary(summary_path, summaries)
        write_report(
            report_path,
            results_path,
            summary_path,
            split,
            development,
            test,
            rows,
            summaries,
        )
    except PermissionError as error:
        raise BenchmarkError(
            f"Cannot write benchmark output {error.filename!r}. Close it in Excel or another "
            "application, then rerun the benchmark."
        ) from error
    print(
        f"Evaluated {len(test)} held-out Layer B inputs across "
        f"{len(config_metadata)} configuration(s). Summary: {summary_path}"
    )
    return len(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", type=Path, default=SPLIT_FILE)
    parser.add_argument("--runs-dir", type=Path, default=BENCHMARK_DIR / "runs")
    parser.add_argument("--results", type=Path, default=RESULTS_FILE)
    parser.add_argument("--summary", type=Path, default=SUMMARY_FILE)
    parser.add_argument("--report", type=Path, default=REPORT_FILE)
    version_action = parser.add_mutually_exclusive_group()
    version_action.add_argument(
        "--new-version",
        metavar="ID",
        help="Create a refinement-version folder with an editable copy of prompt3.",
    )
    version_action.add_argument(
        "--prepare-version",
        metavar="ID",
        help="Fingerprint settings and assemble the selected prompt context for a version.",
    )
    version_action.add_argument(
        "--refresh-dev-dictionary",
        action="store_true",
        help="Create the development-only terminology snapshot and exit.",
    )
    parser.add_argument(
        "--starter-prompt",
        type=Path,
        default=DEFAULT_PROMPT_FILE,
        help="Prompt file to copy when using --new-version (default: prompt3.md).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        runs_dir = resolve_project_path(args.runs_dir)
        if args.new_version:
            create_version(
                args.new_version,
                runs_dir,
                resolve_project_path(args.starter_prompt),
            )
            return 0
        if args.prepare_version:
            context_path = prepare_version(args.prepare_version, runs_dir, args.split)
            print(f"Use this prepared prompt/context with the test transcripts: {context_path}")
            return 0
        if args.refresh_dev_dictionary:
            count = prepare_dev_dictionary(args.split, DEV_TERMINOLOGY_FILE)
            print(
                f"Created development-only terminology snapshot with {count} entries: "
                f"{DEV_TERMINOLOGY_FILE}"
            )
            return 0
        run_benchmark(
            args.split,
            runs_dir,
            resolve_project_path(args.results),
            resolve_project_path(args.summary),
            resolve_project_path(args.report),
        )
        return 0
    except BenchmarkError as error:
        print(f"Benchmark error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
