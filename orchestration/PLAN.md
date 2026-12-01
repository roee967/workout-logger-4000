# Workout Telegram workflow

## Scope

The orchestration layer runs A -> B -> C sequentially for Telegram audio and
JSONL inputs. Telegram presents the validated draft with a Record action.
Replying to the draft with correction text invokes the Patch helper, which
passes the stored draft and instruction to structured output using the existing
`WorkoutSession` schema. Patch does not invoke A, B, or C. The current draft is
updated only after successful validation and an atomic correction-history write.

The Telegram bot is restricted to the configured owner ID and private chats.
Approval calls the idempotent D-layer commit operation. Corrections and approval
are routed using the persisted Telegram message and draft IDs.

## PostgreSQL architecture

Runtime orchestration delegates all persistence to `D_streaming_data/`.
`db.py` connects to `logger1_db` using the server settings from `SQL_SERVER_URL`;
`loader.py` persists runs, stages, drafts, correction history, normalized
workouts, and append-only `pipeline_errors` records for A/B/C/Patch/D failures.
Runtime code does not create or alter schema.

One-time provisioning is isolated in `D_streaming_data/setup/`. Its SQL schema
matches the existing PostgreSQL database and uses `JSONB` for structured draft
and correction snapshots. The setup command is safe to rerun and never drops a
database or table.

## Tables

- `users`: the default single user.
- `pipeline_runs`: overall status and source kind for each request.
- `pipeline_stages`: per-stage status, timing, and error details.
- `pending_workouts`: raw STT, refined transcript, structured JSONB draft,
  optional Telegram IDs, and review status.
- `pipeline_errors`: error operation, type, message, and optional run/draft IDs.
  Run and draft IDs are not foreign keys so startup failures can also be recorded.
- `workouts`: committed session metadata aligned with `WorkoutSession`.
- `exercises`: ordered exercise names, exact source wording, and notes.
- `sets`: ordered repetitions, duration, and weight values.
- `correction_history`: before/after JSONB snapshots and correction instruction.

Foreign keys define the parent-child relationships. Nonnegative measurement
checks, ordered-item uniqueness, and a unique `workouts.source_draft_id`
support data integrity and idempotent commits. `session_date` remains text
because the Pydantic schema permits relative date phrases.

## Validation

Pipeline and Patch tests mock external services and the D layer. PostgreSQL
connectivity and schema inspection are checked read-only.

## Running the bot

Install `D_streaming_data/requirements.txt` and
`orchestration/requirements.txt` in the project environment. Set
`TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USER_ID`, `SQL_SERVER_URL`, and
`OPEN_ROUTER_API_KEY` in the environment or project `.env`, then run
`python bot.py` from the repository root. Re-run the safe setup command after
deploying schema changes so `pipeline_errors` exists in the existing database.
