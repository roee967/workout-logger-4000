# Workout logger

## Start the Telegram bot

From the repository root, install the bot and database dependencies:

```powershell
python -m pip install -r D_streaming_data\requirements.txt -r orchestration\requirements.txt
```

The project `.env` already contains `OPEN_ROUTER_API_KEY`, `SQL_SERVER_URL`,
and `TELEGRAM_BOT_TOKEN`. Add `TELEGRAM_ALLOWED_USER_ID` with your numeric
Telegram user ID. Keep the token and API key private.

Database setup is **not part of normal bot startup**. Run it once for a fresh
database, and rerun it only after a schema change. The latest change adds the
`text` source to the `pipeline_runs` constraint so direct text logs can be
registered; it does not delete or rewrite workout data. Then start the bot:

```powershell
python -m D_streaming_data.setup.setup_database
python bot.py
```

The setup command is safe to rerun: it adds missing tables and indexes and
updates the source-kind constraint without dropping the database or existing
data. The bot uses the PostgreSQL server configured by `SQL_SERVER_URL`; it
does not create a second database.

## Model settings

Edit each component's `run_config.json` for its persistent defaults:

- [A — Whisper transcription](A_stt/run_config.json)
- [B — transcript refinement](B_transcript_refinement/run_config.json)
- [C — workout structuring](C_structuring/run_config.json)
- [R0 — Telegram conversation and routing](R0_bot_router/run_config.json)
- [Patch — draft corrections](orchestration/patch_config.json)
- [Shared legacy LLM helpers](common_functions_config.json)

Each config points to its prompt file where relevant. B/C command-line options
override their config for that run. Telegram uses the same B/C defaults.

## Guides

- [Changelog](CHANGELOG.md)
- [Telegram: recording, correcting, and saving](bot_usage.md)
- [R0 router overview](R0_bot_router/README.md)
- [R0 router usage](R0_bot_router/usage.md)
- [Whisper transcription settings](A_stt/README.md)
- [Orchestration overview](orchestration/README.md)
- [Orchestration usage and tests](orchestration/usage.md)
- [PostgreSQL data layer](D_streaming_data/README.md)
- [Database setup and inspection](D_streaming_data/usage.md)
- [One-time schema setup details](D_streaming_data/setup/README.md)
