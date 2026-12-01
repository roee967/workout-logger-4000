# Telegram bot usage

## Start

Run `python bot.py` from the repository root, then open a **private chat** with
the bot and send `/start`. You can chat normally, send a voice/audio recording,
or send a workout log as text.

Only the Telegram account whose numeric ID is in `TELEGRAM_ALLOWED_USER_ID`
can use it. That variable is currently missing from the project `.env`; add
your ID before starting the bot.

## Review a workout

1. Send a recording, or type a workout log such as “Yesterday: bench press,
   3 sets of 8 at 40 kg.” Audio is transcribed, then R0 decides whether it is
   ordinary speech or a workout recording. Workout recordings go through B→C;
   typed workout logs go directly to C.
2. Review the workout draft. To fix something, reply directly to the draft with a plain-language
   instruction, for example: “The last set was 10 reps, not 8.”
3. Review the updated draft. You can reply with another correction.
4. Tap **Record workout** when the draft is right. The bot saves it to
   PostgreSQL and removes the review action.

Corrections update the saved draft and are recorded in correction history.
They do not repeat transcription or transcript refinement. If a stage fails,
the bot reports which operation failed and keeps the error in PostgreSQL when
the server is available.

The router can answer ordinary questions, but workout-history analysis is not
implemented yet. Its short conversation history is held in memory and resets
when the bot restarts. Relative dates in a workout are interpreted using the
Telegram message's date and time. Layer C generates a descriptive workout name
of 2–8 words.
