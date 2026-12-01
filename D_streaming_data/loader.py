"""PostgreSQL persistence for pipeline runs, drafts, and workouts."""

from __future__ import annotations

import json
from contextlib import contextmanager
from typing import Any, Generator, Literal
from uuid import uuid4

from C_structuring.pydantic_schemas import WorkoutSession
from D_streaming_data.db import DEFAULT_USER_ID, connect
from psycopg import Connection
from psycopg.types.json import Jsonb

Stage = Literal["stt", "refinement", "structuring"]
StageStatus = Literal["pending", "running", "succeeded", "failed", "skipped"]
RunStatus = Literal["running", "completed", "failed"]


@contextmanager
def _transaction() -> Generator[Connection[dict[str, Any]], None, None]:
    connection = connect()
    try:
        with connection.transaction():
            yield connection
    finally:
        connection.close()


def start_run(
    *,
    run_id: str,
    draft_id: str,
    source_kind: Literal["single", "jsonl", "text"],
    telegram_chat_id: int | None = None,
    telegram_msg_id: int | None = None,
    bot_summary_msg_id: int | None = None,
) -> None:
    with _transaction() as connection:
        connection.execute(
            """
            INSERT INTO public.pipeline_runs (run_id, source_kind, status)
            VALUES (%s, %s, 'running')
            """,
            (run_id, source_kind),
        )
        stage_query = """
            INSERT INTO public.pipeline_stages (run_id, stage, status)
            VALUES (%s, %s, 'pending')
            """
        for stage in ("stt", "refinement", "structuring"):
            connection.execute(stage_query, (run_id, stage))
        connection.execute(
            """
            INSERT INTO public.pending_workouts (
                draft_id, run_id, telegram_chat_id, telegram_msg_id,
                bot_summary_msg_id, status
            )
            VALUES (%s, %s, %s, %s, %s, 'processing')
            """,
            (
                draft_id,
                run_id,
                telegram_chat_id,
                telegram_msg_id,
                bot_summary_msg_id,
            ),
        )


def set_stage_status(
    run_id: str,
    stage: Stage,
    status: StageStatus,
    *,
    error_type: str | None = None,
    error_msg: str | None = None,
) -> None:
    if status == "running":
        query = """
            UPDATE public.pipeline_stages
            SET status = %s, started_at = now(), error_type = NULL, error_msg = NULL
            WHERE run_id = %s AND stage = %s
        """
        parameters = (status, run_id, stage)
    else:
        query = """
            UPDATE public.pipeline_stages
            SET status = %s, completed_at = now(), error_type = %s, error_msg = %s
            WHERE run_id = %s AND stage = %s
        """
        parameters = (status, error_type, error_msg, run_id, stage)

    with _transaction() as connection:
        cursor = connection.execute(query, parameters)
        if cursor.rowcount != 1:
            raise LookupError(f"Pipeline stage {run_id}/{stage} does not exist.")


def update_pending_workout(
    draft_id: str,
    *,
    raw_stt: str | None = None,
    refined_text: str | None = None,
    draft_json: str | None = None,
    status: Literal["processing", "pending", "failed", "committed"],
    error_msg: str | None = None,
) -> None:
    draft_payload = Jsonb(json.loads(draft_json)) if draft_json is not None else None
    with _transaction() as connection:
        cursor = connection.execute(
            """
            UPDATE public.pending_workouts
            SET raw_stt = COALESCE(%s, raw_stt),
                refined_text = COALESCE(%s, refined_text),
                draft_json = COALESCE(%s, draft_json),
                status = %s,
                error_msg = %s,
                updated_at = now()
            WHERE draft_id = %s
            """,
            (raw_stt, refined_text, draft_payload, status, error_msg, draft_id),
        )
        if cursor.rowcount != 1:
            raise LookupError(f"Pending workout {draft_id} does not exist.")


def get_pending_workout(draft_id: str) -> dict[str, Any]:
    with _transaction() as connection:
        draft = connection.execute(
            "SELECT * FROM public.pending_workouts WHERE draft_id = %s",
            (draft_id,),
        ).fetchone()
    if draft is None:
        raise LookupError(f"Pending workout {draft_id} does not exist.")
    return draft


def get_pending_workout_for_telegram(
    telegram_chat_id: int,
    bot_summary_msg_id: int,
) -> dict[str, Any]:
    with _transaction() as connection:
        draft = connection.execute(
            """
            SELECT * FROM public.pending_workouts
            WHERE telegram_chat_id = %s AND bot_summary_msg_id = %s
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (telegram_chat_id, bot_summary_msg_id),
        ).fetchone()
    if draft is None:
        raise LookupError("No workout draft is linked to this Telegram message.")
    return draft


def update_summary_message_id(draft_id: str, message_id: int) -> None:
    with _transaction() as connection:
        cursor = connection.execute(
            """
            UPDATE public.pending_workouts
            SET bot_summary_msg_id = %s, updated_at = now()
            WHERE draft_id = %s
            """,
            (message_id, draft_id),
        )
        if cursor.rowcount != 1:
            raise LookupError(f"Pending workout {draft_id} does not exist.")


def record_pending_error(
    draft_id: str,
    error_type: str,
    error_msg: str,
) -> None:
    with _transaction() as connection:
        cursor = connection.execute(
            """
            UPDATE public.pending_workouts
            SET error_msg = %s, updated_at = now()
            WHERE draft_id = %s
            """,
            (f"{error_type}: {error_msg}", draft_id),
        )
        if cursor.rowcount != 1:
            raise LookupError(f"Pending workout {draft_id} does not exist.")


def record_pipeline_error(
    *,
    run_id: str | None,
    draft_id: str | None,
    operation: str,
    error_type: str,
    error_msg: str,
) -> None:
    with _transaction() as connection:
        connection.execute(
            """
            INSERT INTO public.pipeline_errors (
                error_id, run_id, draft_id, operation, error_type, error_msg
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (uuid4().hex, run_id, draft_id, operation, error_type, error_msg),
        )


def finish_run(run_id: str, status: RunStatus) -> None:
    with _transaction() as connection:
        cursor = connection.execute(
            """
            UPDATE public.pipeline_runs
            SET status = %s, completed_at = now()
            WHERE run_id = %s
            """,
            (status, run_id),
        )
        if cursor.rowcount != 1:
            raise LookupError(f"Pipeline run {run_id} does not exist.")


def commit_draft(draft_id: str) -> str:
    """Normalize a staged Pydantic draft exactly once and return its workout ID."""
    with _transaction() as connection:
        draft = connection.execute(
            "SELECT * FROM public.pending_workouts WHERE draft_id = %s FOR UPDATE",
            (draft_id,),
        ).fetchone()
        if draft is None:
            raise LookupError(f"Pending workout {draft_id} does not exist.")

        if draft["status"] == "committed":
            workout = connection.execute(
                "SELECT id FROM public.workouts WHERE source_draft_id = %s",
                (draft_id,),
            ).fetchone()
            if workout is None:
                raise RuntimeError(
                    f"Draft {draft_id} is marked committed but has no workout."
                )
            return str(workout["id"])
        if draft["status"] != "pending":
            raise ValueError(
                f"Draft {draft_id} cannot be committed from status {draft['status']!r}."
            )
        if not draft["draft_json"]:
            raise ValueError(f"Draft {draft_id} has no structured workout JSON.")

        session = WorkoutSession.model_validate(draft["draft_json"])
        session_data = session.model_dump(mode="json")
        workout_id = uuid4().hex
        connection.execute(
            """
            INSERT INTO public.workouts (
                id, user_id, source_draft_id, session_date, session_name,
                session_place, session_template, session_notes, raw_stt,
                refined_text
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                workout_id,
                DEFAULT_USER_ID,
                draft_id,
                session_data["session_date"],
                session_data["session_name"],
                session_data["session_place"],
                session_data["session_template"],
                session_data["session_notes"],
                draft["raw_stt"],
                draft["refined_text"],
            ),
        )
        for exercise_position, exercise in enumerate(session_data["exercises"], start=1):
            exercise_id = uuid4().hex
            connection.execute(
                """
                INSERT INTO public.exercises (
                    id, workout_id, position, verbatim_raw_text,
                    exercise_name, notes
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    exercise_id,
                    workout_id,
                    exercise_position,
                    exercise["verbatim_raw_text"],
                    exercise["exercise_name"],
                    exercise["notes"],
                ),
            )
            for set_position, workout_set in enumerate(exercise["sets"], start=1):
                connection.execute(
                    """
                    INSERT INTO public.sets (
                        id, exercise_id, position, rep_count,
                        duration_seconds, weight_kg
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        uuid4().hex,
                        exercise_id,
                        set_position,
                        workout_set["rep_count"],
                        workout_set["duration_seconds"],
                        workout_set["weight_kg"],
                    ),
                )

        connection.execute(
            """
            UPDATE public.pending_workouts
            SET status = 'committed', error_msg = NULL, updated_at = now()
            WHERE draft_id = %s
            """,
            (draft_id,),
        )
        return workout_id


def record_correction(
    draft_id: str,
    user_instruction: str,
    corrected: WorkoutSession,
    *,
    expected_draft: dict[str, Any] | None = None,
) -> None:
    """Record the previous draft and atomically replace it with a correction."""
    if not user_instruction.strip():
        raise ValueError("Correction instruction must not be empty.")
    if not isinstance(corrected, WorkoutSession):
        raise TypeError("Corrected value must be a WorkoutSession.")

    final_data = corrected.model_dump(mode="json")
    with _transaction() as connection:
        draft = connection.execute(
            """
            SELECT draft_json, status
            FROM public.pending_workouts
            WHERE draft_id = %s
            FOR UPDATE
            """,
            (draft_id,),
        ).fetchone()
        if draft is None:
            raise LookupError(f"Pending workout {draft_id} does not exist.")
        if draft["status"] != "pending":
            raise ValueError(
                f"Draft {draft_id} cannot be corrected from status {draft['status']!r}."
            )
        if not draft["draft_json"]:
            raise ValueError(f"Draft {draft_id} has no initial structured JSON.")

        initial_data = draft["draft_json"]
        if isinstance(initial_data, str):
            initial_data = json.loads(initial_data)
        WorkoutSession.model_validate(initial_data)
        if expected_draft is not None and initial_data != expected_draft:
            raise ValueError(
                f"Pending workout {draft_id} changed while the correction was generated."
            )
        connection.execute(
            """
            INSERT INTO public.correction_history (
                id, draft_id, initial_json, user_instruction, final_json
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                uuid4().hex,
                draft_id,
                Jsonb(initial_data),
                user_instruction,
                Jsonb(final_data),
            ),
        )
        connection.execute(
            """
            UPDATE public.pending_workouts
            SET draft_json = %s, error_msg = NULL, updated_at = now()
            WHERE draft_id = %s
            """,
            (Jsonb(final_data), draft_id),
        )
