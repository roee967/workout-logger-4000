# Changelog

Notable changes to the workout logger, newest first.

## 2026-12-01

### Added

- Added the R0 Telegram router for ordinary conversation, workout logs,
  clarification, and future workout-history analysis requests. Short
  conversation history is kept in memory and resets when the bot restarts.
- Added text workout logging: R0 sends typed workout logs directly to Layer C,
  skipping speech transcription and transcript refinement.
- Added voice-message classification: Layer A transcribes a voice message,
  then R0 distinguishes conversational speech from a workout recording.
  Workout recordings continue through B and C; the existing transcript is
  reused rather than transcribed a second time.
- Added editable model settings for A, B, C, R0, Patch, and the shared legacy
  LLM helpers. B and C also accept per-run command-line overrides.
- Added reference date/time context for Layer C so relative workout dates can
  be resolved, and instructed C to generate a fitting 2–8-word workout name.
- Added short component and usage guides for the router and transcription
  settings.

### Changed

- Expanded the PostgreSQL `pipeline_runs.source_kind` constraint to include
  `text`. Rerun the schema setup once to apply this update; it does not delete
  or rewrite existing workout data.
- The Telegram start message now advertises conversation, audio, and text
  workout logging.

### Earlier pipeline work

- Added the private Telegram workflow for audio processing, draft review,
  reply-to-draft corrections, and approval into PostgreSQL.
- Added structured Patch corrections using the current draft plus the user's
  instruction and the existing `WorkoutSession` schema; corrections do not
  rerun A, B, or C.
- Added PostgreSQL persistence for pipeline runs, stage status, pending
  workouts, correction history, and pipeline errors, with user-facing error
  replies.
- Fixed run registration to use psycopg `Connection.execute` for stage inserts
  instead of the unavailable `Connection.executemany`.
- Added component documentation and usage guides for the bot, orchestration,
  and PostgreSQL data layer.

### To do
- requesting a workout fix is not intuitive. maybe introduce some buttons instead of making an llm call every time.
- there needs to be an accumilating bank of exercises and some kind of validation with pydantic - let the llm decide from the bank of exercises what best fits the description, or whether it is a new exercise all together.
- the router does not operate cleanly. maybe buttons are the fix. i need to decide what the router can do - if it has more capabilities, it affects the straightforwardness of the pipeline. maybe buttons for - analysis/log workout then we know at least in what realm we're in.