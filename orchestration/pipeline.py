"""Typed orchestration for the existing workout transcription layers."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Literal, Protocol, TypeVar
from uuid import uuid4

from C_structuring.pydantic_schemas import WorkoutSession
from D_streaming_data.loader import (
    finish_run,
    record_pipeline_error,
    set_stage_status,
    start_run,
    update_pending_workout,
)

PipelineStatus = Literal["pending", "failed"]
PipelineStage = Literal["stt", "refinement", "structuring"]
Refiner = Callable[[str], str]
Structurer = Callable[[str], WorkoutSession]
T = TypeVar("T")
logger = logging.getLogger(__name__)


class Transcriber(Protocol):
    def __call__(self, audio_path: Path) -> str: ...


@dataclass
class PipelineResult:
    run_id: str
    draft_id: str
    status: PipelineStatus
    raw_stt: str | None = None
    refined_text: str | None = None
    draft_json: str | None = None
    failed_stage: PipelineStage | None = None
    failed_operation: str | None = None
    error_type: str | None = None
    error_msg: str | None = None


class PipelineStageError(Exception):
    """Pipeline work failed; details are available on the attached result."""

    def __init__(self, result: PipelineResult) -> None:
        self.result = result
        super().__init__(
            f"Pipeline run {result.run_id} failed at "
            f"{result.failed_stage or 'persistence'}: "
            f"{result.error_msg}"
        )


class JSONLInputError(ValueError):
    """The JSONL file contains a malformed or invalid input row."""


def _default_refiner(transcript: str) -> str:
    from B_transcript_refinement.refine import run_refinement

    return run_refinement(transcript).refined_text


def _default_structurer(
    transcript: str,
    reference_datetime: datetime | None = None,
) -> WorkoutSession:
    from C_structuring.run import run_structuring

    return run_structuring(
        transcript,
        reference_datetime=reference_datetime,
    ).session


def _fail_pipeline(
    result: PipelineResult,
    error: Exception,
    *,
    operation: str,
    failed_stage: PipelineStage | None = None,
    following_stages: tuple[PipelineStage, ...] = (),
) -> None:
    error_msg = str(error) or type(error).__name__
    result.status = "failed"
    result.failed_stage = failed_stage
    result.failed_operation = operation
    result.error_type = type(error).__name__
    result.error_msg = error_msg
    if failed_stage is not None:
        try:
            set_stage_status(
                result.run_id,
                failed_stage,
                "failed",
                error_type=type(error).__name__,
                error_msg=error_msg,
            )
        except Exception:
            logger.exception("Could not persist failed status for %s", failed_stage)
    for following_stage in following_stages:
        try:
            set_stage_status(result.run_id, following_stage, "skipped")
        except Exception:
            logger.exception(
                "Could not mark following stage %s as skipped",
                following_stage,
            )
    try:
        update_pending_workout(
            result.draft_id,
            status="failed",
            error_msg=error_msg,
        )
    except Exception:
        logger.exception("Could not mark failed pending workout")
    try:
        finish_run(result.run_id, "failed")
    except Exception:
        logger.exception("Could not mark failed pipeline run")
    try:
        record_pipeline_error(
            run_id=result.run_id,
            draft_id=result.draft_id,
            operation=operation,
            error_type=type(error).__name__,
            error_msg=error_msg,
        )
    except Exception:
        logger.exception("Could not persist pipeline error event")
    raise PipelineStageError(result) from error


def _run_stage(
    *,
    result: PipelineResult,
    stage: PipelineStage,
    action: Callable[[], T],
    persist_success: Callable[[T], None],
    following_stages: tuple[PipelineStage, ...],
) -> T:
    try:
        set_stage_status(result.run_id, stage, "running")
        value = action()
        persist_success(value)
        set_stage_status(result.run_id, stage, "succeeded")
        return value
    except Exception as error:
        error_msg = str(error) or type(error).__name__
        try:
            set_stage_status(
                result.run_id,
                stage,
                "failed",
                error_type=type(error).__name__,
                error_msg=error_msg,
            )
        except Exception:
            logger.exception("Could not persist failed status for %s", stage)
        for following_stage in following_stages:
            try:
                set_stage_status(result.run_id, following_stage, "skipped")
            except Exception:
                logger.exception(
                    "Could not mark following stage %s as skipped",
                    following_stage,
                )
        try:
            update_pending_workout(
                result.draft_id,
                status="failed",
                error_msg=error_msg,
            )
        except Exception:
            logger.exception("Could not mark failed pending workout")
        try:
            finish_run(result.run_id, "failed")
        except Exception:
            logger.exception("Could not mark failed pipeline run")
        try:
            record_pipeline_error(
                run_id=result.run_id,
                draft_id=result.draft_id,
                operation=stage,
                error_type=type(error).__name__,
                error_msg=error_msg,
            )
        except Exception:
            logger.exception("Could not persist pipeline error event")
        result.status = "failed"
        result.failed_stage = stage
        result.failed_operation = stage
        result.error_type = type(error).__name__
        result.error_msg = error_msg
        raise PipelineStageError(result) from error


def _process_audio(
    audio_path: Path,
    *,
    transcribe: Transcriber,
    source_kind: Literal["single", "jsonl"],
    telegram_chat_id: int | None,
    telegram_msg_id: int | None,
    bot_summary_msg_id: int | None,
    refiner: Refiner | None,
    structurer: Structurer | None,
    reference_datetime: datetime | None,
) -> PipelineResult:
    run_id = uuid4().hex
    draft_id = uuid4().hex
    result = PipelineResult(run_id=run_id, draft_id=draft_id, status="pending")
    try:
        start_run(
            run_id=run_id,
            draft_id=draft_id,
            source_kind=source_kind,
            telegram_chat_id=telegram_chat_id,
            telegram_msg_id=telegram_msg_id,
            bot_summary_msg_id=bot_summary_msg_id,
        )
    except Exception as error:
        error_msg = str(error) or type(error).__name__
        result.status = "failed"
        result.failed_operation = "start_run"
        result.error_type = type(error).__name__
        result.error_msg = error_msg
        try:
            record_pipeline_error(
                run_id=run_id,
                draft_id=draft_id,
                operation="start_run",
                error_type=type(error).__name__,
                error_msg=error_msg,
            )
        except Exception:
            logger.exception("Could not persist pipeline startup error")
        raise PipelineStageError(result) from error

    active_refiner = refiner if refiner is not None else _default_refiner
    active_structurer = (
        structurer
        if structurer is not None
        else lambda text: _default_structurer(text, reference_datetime)
    )

    def save_raw_stt(raw_stt: str) -> None:
        if not isinstance(raw_stt, str) or not raw_stt.strip():
            raise ValueError("Layer A returned an empty transcript.")
        update_pending_workout(
            draft_id, raw_stt=raw_stt, status="processing"
        )
        result.raw_stt = raw_stt

    raw_stt = _run_stage(
        result=result,
        stage="stt",
        action=lambda: transcribe(audio_path),
        persist_success=save_raw_stt,
        following_stages=("refinement", "structuring"),
    )

    def save_refined_text(refined_text: str) -> None:
        if not isinstance(refined_text, str) or not refined_text.strip():
            raise ValueError("Layer B returned empty refined text.")
        update_pending_workout(
            draft_id,
            refined_text=refined_text,
            status="processing",
        )
        result.refined_text = refined_text

    refined_text = _run_stage(
        result=result,
        stage="refinement",
        action=lambda: active_refiner(raw_stt),
        persist_success=save_refined_text,
        following_stages=("structuring",),
    )

    def save_draft(session: WorkoutSession) -> None:
        if not isinstance(session, WorkoutSession):
            raise TypeError("Layer C must return a validated WorkoutSession.")
        draft_json = session.model_dump_json(ensure_ascii=False, indent=2)
        update_pending_workout(
            draft_id,
            draft_json=draft_json,
            status="pending",
        )
        result.draft_json = draft_json

    _run_stage(
        result=result,
        stage="structuring",
        action=lambda: active_structurer(refined_text),
        persist_success=save_draft,
        following_stages=(),
    )
    try:
        finish_run(run_id, "completed")
    except Exception as error:
        _fail_pipeline(result, error, operation="finish_run")
    return result


def process_audio(
    audio_path: Path,
    *,
    transcribe: Transcriber,
    telegram_chat_id: int | None = None,
    telegram_msg_id: int | None = None,
    bot_summary_msg_id: int | None = None,
    refiner: Refiner | None = None,
    structurer: Structurer | None = None,
    reference_datetime: datetime | None = None,
) -> PipelineResult:
    """Run A -> B -> C for one audio file and stage its validated draft."""
    return _process_audio(
        audio_path,
        transcribe=transcribe,
        source_kind="single",
        telegram_chat_id=telegram_chat_id,
        telegram_msg_id=telegram_msg_id,
        bot_summary_msg_id=bot_summary_msg_id,
        refiner=refiner,
        structurer=structurer,
        reference_datetime=reference_datetime,
    )


def process_text(
    text: str,
    *,
    telegram_chat_id: int | None = None,
    telegram_msg_id: int | None = None,
    bot_summary_msg_id: int | None = None,
    structurer: Structurer | None = None,
    reference_datetime: datetime | None = None,
) -> PipelineResult:
    """Skip A/B and structure a text workout directly through layer C."""
    run_id = uuid4().hex
    draft_id = uuid4().hex
    result = PipelineResult(run_id=run_id, draft_id=draft_id, status="pending")
    try:
        start_run(
            run_id=run_id,
            draft_id=draft_id,
            source_kind="text",
            telegram_chat_id=telegram_chat_id,
            telegram_msg_id=telegram_msg_id,
            bot_summary_msg_id=bot_summary_msg_id,
        )
    except Exception as error:
        error_msg = str(error) or type(error).__name__
        result.status = "failed"
        result.failed_operation = "start_run"
        result.error_type = type(error).__name__
        result.error_msg = error_msg
        try:
            record_pipeline_error(
                run_id=run_id,
                draft_id=draft_id,
                operation="start_run",
                error_type=type(error).__name__,
                error_msg=error_msg,
            )
        except Exception:
            logger.exception("Could not persist pipeline startup error")
        raise PipelineStageError(result) from error

    active_structurer = (
        structurer
        if structurer is not None
        else lambda workout_text: _default_structurer(
            workout_text,
            reference_datetime,
        )
    )
    skipped_stages: tuple[PipelineStage, ...] = ("stt", "refinement")
    for index, stage in enumerate(skipped_stages):
        try:
            set_stage_status(result.run_id, stage, "skipped")
        except Exception as error:
            remaining_stages: tuple[PipelineStage, ...] = (
                ("refinement", "structuring")
                if index == 0
                else ("structuring",)
            )
            _fail_pipeline(
                result,
                error,
                operation="mark_stage_skipped",
                failed_stage=stage,
                following_stages=remaining_stages,
            )

    def structure_text() -> WorkoutSession:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Text workout input is empty.")
        update_pending_workout(
            draft_id,
            raw_stt=text,
            refined_text=text,
            status="processing",
        )
        result.raw_stt = text
        result.refined_text = text
        return active_structurer(text)

    def save_draft(session: WorkoutSession) -> None:
        if not isinstance(session, WorkoutSession):
            raise TypeError("Layer C must return a validated WorkoutSession.")
        draft_json = session.model_dump_json(ensure_ascii=False, indent=2)
        update_pending_workout(
            draft_id,
            draft_json=draft_json,
            status="pending",
        )
        result.draft_json = draft_json

    _run_stage(
        result=result,
        stage="structuring",
        action=structure_text,
        persist_success=save_draft,
        following_stages=(),
    )
    try:
        finish_run(run_id, "completed")
    except Exception as error:
        _fail_pipeline(result, error, operation="finish_run")
    return result


def _parse_jsonl_record(
    line: str,
    line_number: int,
) -> tuple[str, int | None, int | None, int | None]:
    try:
        record = json.loads(line)
    except json.JSONDecodeError as error:
        raise JSONLInputError(f"JSONL line {line_number} is invalid: {error}") from error
    if not isinstance(record, dict):
        raise JSONLInputError(f"JSONL line {line_number} must be a JSON object.")

    audio_path = record.get("audio_path")
    if not isinstance(audio_path, str) or not audio_path.strip():
        raise JSONLInputError(
            f"JSONL line {line_number} needs a non-empty 'audio_path'."
        )
    identifiers: list[int | None] = []
    for key in ("telegram_chat_id", "telegram_msg_id", "bot_summary_msg_id"):
        value = record.get(key)
        if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
            raise JSONLInputError(
                f"JSONL line {line_number} field {key!r} must be an integer or null."
            )
        identifiers.append(value)
    return audio_path, identifiers[0], identifiers[1], identifiers[2]


def process_jsonl(
    jsonl_path: Path,
    *,
    transcribe: Transcriber,
    refiner: Refiner | None = None,
    structurer: Structurer | None = None,
) -> list[PipelineResult]:
    """Process each JSONL audio item in order, preserving failures in results."""
    results: list[PipelineResult] = []
    with jsonl_path.open("r", encoding="utf-8-sig") as input_file:
        for line_number, line in enumerate(input_file, start=1):
            if not line.strip():
                continue
            (
                audio_path_value,
                telegram_chat_id,
                telegram_msg_id,
                bot_summary_msg_id,
            ) = _parse_jsonl_record(line, line_number)
            audio_path = Path(audio_path_value)
            if not audio_path.is_absolute():
                audio_path = jsonl_path.parent / audio_path
            try:
                result = _process_audio(
                    audio_path,
                    transcribe=transcribe,
                    source_kind="jsonl",
                    telegram_chat_id=telegram_chat_id,
                    telegram_msg_id=telegram_msg_id,
                    bot_summary_msg_id=bot_summary_msg_id,
                    refiner=refiner,
                    structurer=structurer,
                    reference_datetime=None,
                )
            except PipelineStageError as error:
                result = error.result
            results.append(result)
    return results
