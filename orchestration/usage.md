# Orchestration usage

## Process one recording from Python

This calls the default B and C implementations and writes run/draft records
to the configured PostgreSQL database:

```python
from pathlib import Path

from A_stt.whisper_stt_common import BASE_PROMPT, create_transcriber
from orchestration.pipeline import process_audio

result = process_audio(
    Path("recording.ogg"),
    transcribe=create_transcriber(initial_prompt=BASE_PROMPT),
)
print(result.status, result.run_id, result.draft_id)
```

The Whisper model loads on the first transcription and uses the existing
settings in `A_stt\run_config.json`. B and C use their own `run_config.json`
files, including when invoked by Telegram.

## Process a text workout directly through C

```python
from datetime import datetime

from orchestration.pipeline import process_text

result = process_text(
    "Yesterday: bench press, 3 sets of 8 at 40 kg.",
    reference_datetime=datetime.now().astimezone(),
)
print(result.status, result.run_id, result.draft_id)
```

This skips A and B and sends the original text to C. In Telegram the reference
date/time comes from the message timestamp; direct Python callers can supply
their own reference or leave it unset to use local current time.

## Batch input

`process_jsonl(path, transcribe=...)` reads one JSON object per line. Each
object needs an `audio_path`; optional Telegram IDs can be provided when
linking results to messages. Relative audio paths are resolved from the JSONL
file's directory. See `process_jsonl` in `pipeline.py` for the exact fields.

## Test

From the repository root:

```powershell
python -m unittest discover -s orchestration\tests -v
```

The tests mock external processing and database calls; they do not write test
workouts to the live database. For the user-facing recording and correction
flow, see [bot_usage.md](../bot_usage.md).
