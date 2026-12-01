# Orchestration

Orchestration coordinates the existing workout-processing layers:

1. **A — STT:** turns the audio into raw text.
2. **B — Refinement:** cleans up the transcript.
3. **C — Structuring:** creates a validated `WorkoutSession` draft.
4. **D — Persistence:** stores the run and draft in PostgreSQL.

The Telegram bot shows the draft for review. The user can correct it by
replying to the draft, or save it with **Record workout**.

## Telegram router and text logs

`R0_bot_router/` is the user-facing router. Typed messages are classified as
conversation, workout logs, future analysis requests, or unclear messages.
Voice messages go through A first, then R0 distinguishes conversational speech
from a workout recording. Workout audio continues through B→C. A recognized
typed workout skips A and B and goes straight to C; D records that its source
was text.

The router's short conversation history is in memory and resets when the bot
restarts. Layer C receives a reference date/time and resolves relative dates;
it also generates a 2–8-word workout name.

Persistent model and prompt defaults are editable in the component config
files: A, B, C, R0, Patch, and `common_functions_config.json`. B and C command
line options override their defaults for individual test runs.

## Corrections

`patch.py` sends the current draft JSON and the user's instruction to
OpenRouter using the existing `WorkoutSession` schema. It does not rerun A, B,
or C. A valid correction is saved atomically with a before/after history
record. If the stored draft changed while a correction was being generated,
the stale correction is rejected instead of overwriting newer work.

## Failure handling

Pipeline stages store their status and error details. Additional failures are
written to `pipeline_errors` in the same PostgreSQL database. The bot attempts
to send a readable failure reply; if PostgreSQL itself is unavailable, the
application logger is the fallback.

See [usage.md](usage.md) for running the pipeline and its tests, and
[bot_usage.md](../bot_usage.md) for the Telegram interaction.
