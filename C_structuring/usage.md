# Layer C usage manual

`run.py` turns a **refined transcript** into a Pydantic-validated
`WorkoutSession` JSON object through one OpenRouter request. It does not call
Layer B or write to a database. Each invocation makes a real model request and
may incur provider costs.

## Before running

1. Set `OPEN_ROUTER_API_KEY` in the repository-root `.env` file or environment.
   The runner reads it through `config.py`; do not place the key in commands or
   source files.
2. Open PowerShell at the repository root.
3. Review the defaults in [`run_config.json`](run_config.json).
4. See available command options:

   ```powershell
   python C_structuring\run.py --help
   ```

## Input

Use the Layer B `refined.txt` output. The transcript file may be provided
positionally or with `--input`.

```powershell
python C_structuring\run.py "B_transcript_refinement\runs\<refinement-run>\refined.txt"
```

Equivalent explicit form:

```powershell
python C_structuring\run.py --input "B_transcript_refinement\runs\<refinement-run>\refined.txt"
```

For a short transcript or a caller that already has the text in memory, use
`--text` instead:

```powershell
python C_structuring\run.py --text "A refined workout transcript."
```

Provide exactly one input source: positional file, `--input`, or `--text`.
Relative paths are resolved from the repository root; absolute paths also work.

## Default settings and overrides

The runner reads these defaults from `C_structuring\run_config.json`:

| JSON key | Meaning |
| --- | --- |
| `model` | OpenRouter model ID. Initial default: `openai/gpt-4o-mini`. |
| `prompt_file` | System prompt path, relative to the repository root unless absolute. |
| `temperature` | Sampling temperature. Initial default: `0.0`. |
| `top_p` | Optional nucleus-sampling parameter. `null` means omit it from the request. |
| `max_tokens` | Optional response token limit. `null` means omit it from the request. |

Edit this file to change your usual defaults. Command-line options override the
matching config values for that invocation. Precedence is:

**command line > `run_config.json` > built-in fallback**

The Telegram pipeline reads the same config. The model input includes a
separate local reference date/time; relative dates are resolved to an ISO
calendar date. The C prompt also requires a descriptive 2–8-word workout name.

For example, set your usual model and prompt in the JSON file, then override
only the model for one run:

```powershell
python C_structuring\run.py "B_transcript_refinement\runs\<refinement-run>\refined.txt" --model deepseek/deepseek-v4.1-flash-1017
```

Use `--config-file PATH` to use a different JSON defaults file. Paths in that
file, including `prompt_file`, are still resolved from the repository root.
The chosen config file path and content hash are recorded in the run manifest.

## CLI options

| Option | Meaning |
| --- | --- |
| `INPUT_FILE` | Optional positional path to the refined transcript. Use instead of `--input` or `--text`. |
| `--input PATH` | Refined transcript file path. |
| `--text TEXT` | Refined transcript text. |
| `--recording-id ID` | Optional label saved in run metadata, such as `audio_2`. |
| `--slug TEXT` | Optional short label for the run-folder name. |
| `--config-file PATH` | JSON defaults file; defaults to `C_structuring\run_config.json`. |
| `--model MODEL_ID` | OpenRouter model ID; overrides the config value. |
| `--prompt-file PATH` | Prompt file; overrides the config value. |
| `--temperature NUMBER` | Temperature from 0 to 2; overrides the config value. |
| `--top-p NUMBER` | Optional value greater than 0 and at most 1; overrides the config value. |
| `--max-tokens INTEGER` | Optional positive response limit; overrides the config value. |

The model ID is passed to OpenRouter's chat-completions API. The runner does
not check model availability before making the request. If the chosen model
does not support strict JSON Schema output, the provider will return an API
error, which is recorded in that run's manifest.

## Correcting the command from the first attempt

The earlier command omitted an input flag, had a space after `--`, used
`-slug`, and omitted the dashes before `temperature`. This runner now accepts
the input file positionally, but option names still need their two leading
dashes with no intervening space:

```powershell
python C_structuring\run.py "C:\Users\roeed\Desktop\RD\AI_JOURNEY\workout_logger\B_transcript_refinement\runs\20261129_165613_minimal-deepseek-4-1-flash-1017-fs\refined.txt" `
  --prompt-file "C:\Users\roeed\Desktop\RD\AI_JOURNEY\workout_logger\C_structuring\sys_prompts\sp_v1" `
  --slug try1_deepseek-4-1-flash-1017 `
  --model deepseek/deepseek-v4.1-flash-1017 `
  --temperature 0
```

If `run_config.json` already has the desired prompt and model defaults, the
command can be shorter:

```powershell
python C_structuring\run.py "C:\Users\roeed\Desktop\RD\AI_JOURNEY\workout_logger\B_transcript_refinement\runs\20261129_165613_minimal-deepseek-4-1-flash-1017-fs\refined.txt" --slug try1
```

PowerShell backticks continue a command on the next line. Do not put a space
between `--` and an option name; use `--slug`, not `-slug`, and
`--temperature 0`, not `temperature 0`.

## What goes into the model request

- The selected prompt file is sent as the **system message**.
- The transcript is sent as the **user message**.
- The schema generated from `WorkoutSession` is sent as a strict JSON Schema
  response format.
- The model response is validated again with Pydantic before it is saved as
  the structured output.

The initial prompt at `sys_prompts\sp_v1` says to assume three sets when a set
count is not specified and to treat a bare weight number as kilograms. These
are prompt instructions—not extra rules in the runner—so review the extracted
data carefully.

## Saved runs

Each call creates a folder under `C_structuring\runs\` named
`YYYYMMDD_HHMMSS_<slug>`. It contains:

- `input.txt`: transcript sent to the model.
- `system_prompt.txt`: exact prompt used.
- `raw_response.txt`: model output before validation.
- `structured_output.json`: validated output, on success.
- `manifest.json`: status, source, model and prompt/config/schema hashes,
  generation settings, response metadata, token usage, and output hashes.

API and schema-validation failures are recorded in the manifest. Invalid raw
model output is retained for diagnosis. Credentials are not saved.
