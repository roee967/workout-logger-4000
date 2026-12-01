# R0 — Telegram text router

R0 is the first routing step for Telegram messages. Typed text is classified
as ordinary conversation, a workout log, a future analysis request, or a
request that needs clarification. Voice messages are transcribed by A first,
then R0 distinguishes conversational speech from a workout recording.

- A text workout is passed **as written** directly to Layer C. It does not go
  through speech transcription or transcript refinement.
- Ordinary conversation gets a short reply.
- Progress/history analysis is explicitly not supported yet.
- Workout audio continues through B→C after classification, and replies to a
  workout draft continue through the surgical Patch helper.

Edit [`run_config.json`](run_config.json) and
[`system_prompt.md`](system_prompt.md) to tune R0. Its short conversation
history is in memory only and resets when the bot restarts.

See [usage.md](usage.md) for examples.
