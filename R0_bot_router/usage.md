# Using R0

Send a message to the bot in its private chat:

- “Hi, what can you do?” gets a conversational answer.
- “Yesterday I did 3 sets of 8 bench presses at 40 kg” is treated as a workout
  log and sent directly to C.
- A voice message is transcribed first, then classified as conversational
  speech or a workout recording. Only workout recordings continue through B
  and C.
- “How has my push-up count changed?” receives a notice that analysis is not
  available yet; it does not query or invent workout history.
- If it is unclear whether a message is a log, the router asks a short
  follow-up question.

To adjust behavior, edit `run_config.json` for the model, system-prompt path,
temperature, top-p, response limit, and conversation-history size. Edit
`system_prompt.md` for routing rules. Changes to model and prompt settings are
read on each message; restart the bot after changing history size.

Conversation history is bounded and held in process memory. It is not stored
in PostgreSQL and is cleared when the bot stops.
