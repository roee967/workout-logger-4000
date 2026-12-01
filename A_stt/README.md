# Layer A — speech transcription

Layer A uses local Faster-Whisper to turn Hebrew audio into raw transcript
text. It does not call OpenRouter and does not write to PostgreSQL by itself.
The Telegram pipeline stores its output as the raw transcript before passing it
to Layer B.

Edit [`run_config.json`](run_config.json) to change the Whisper model, device,
compute type, language, initial prompt, beam size, VAD, or previous-text
conditioning. The bot reads these settings when it starts.

See [whisper_stt_common.py](whisper_stt_common.py) for the shared transcription
entry point.
