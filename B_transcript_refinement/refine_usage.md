# Using `refine.py`

`refine.py` sends one transcript to a language model through OpenRouter and
saves the result and the exact configuration used for that call. It is useful
for trying a prompt or component combination, and can also be called by another
pipeline. It does **not** score the result or run the benchmark.

Each invocation makes a real API request. Make sure the configured OpenRouter
account and selected model are appropriate before running it. Review the
refined transcript, especially all numbers, units, and workout details.

Persistent defaults live in `B_transcript_refinement\run_config.json`. The
Telegram pipeline reads this file too. Command-line options override the file
for one invocation.

## Before the first run

1. Set `OPEN_ROUTER_API_KEY` in the project-root `.env` file or in your
   environment. `refine.py` reads it through `config.py`. Do not put the key in
   the command, transcript, or source code.
2. Open a terminal at the repository root.
3. Check the available command-line options:

   ```powershell
   python B_transcript_refinement\refine.py --help
   ```

## Smallest useful command

Provide either an input file or inline text. These two forms are mutually
exclusive, and one is required.

```powershell
python B_transcript_refinement\refine.py --input "A_stt\transcripts\whisper_stt1_baseline\audio_2@02-06-2026_20-28-36.txt"
```

Or, for a short transcript:

```powershell
python B_transcript_refinement\refine.py --text "Transcript text goes here"
```

The script uses the repository root to resolve relative input and prompt-file
paths. Absolute paths are also accepted.

## Options

| Option | Required? | Meaning |
| --- | --- | --- |
| `--config-file PATH` | No | JSON defaults file; defaults to `B_transcript_refinement\run_config.json`. |
| `--input PATH` | One of `--input` or `--text` | Read a transcript from a text file. |
| `--text TEXT` | One of `--input` or `--text` | Supply transcript text directly. Useful for pipeline callers or quick tests. |
| `--recording-id ID` | No | Optional recording label, such as `audio_2`. It is saved in the run manifest; it does not select or read the input file. |
| `--slug TEXT` | No | Optional short label for the run folder, such as `--slug try_1`. It is a label, not a model or prompt setting. |
| `--model MODEL_ID` | No | OpenRouter chat model ID. See [Model](#model) below. |
| `--prompt-file PATH` | No | Prompt file to use. Defaults to `B_transcript_refinement\prompts\refinement\prompt3.md`. |
| `--few-shot ID [ID ...]` | No | Override configured examples with one or more IDs. |
| `--all-few-shots` | No | Include every example in the bank. |
| `--few-shot-set NAME` | No | Use a named, reusable example set from `few_shot_pair_banks\few_shot_sets.json`. |
| `--terminology` / `--no-terminology` | No | Override whether the development-only terminology snapshot is included. |
| `--temperature NUMBER` | No | Override configured temperature (0 to 2). |
| `--top-p NUMBER` | No | Override configured top-p; `null` in config omits it. |
| `--max-tokens NUMBER` | No | Override configured token limit; `null` in config omits it. |

### Recording ID

You do **not** have to provide `--recording-id` when using `--input`. The
input path already tells the script which file to read. Supplying an ID is
helpful for keeping runs associated with a recording in manifests and later
reviews. For example:

```powershell
--recording-id audio_2
```

This value is just metadata; it is not checked against the filename or used to
find the transcript.

### Slug

A slug is a short, human-chosen label for the run folder. For example:

```powershell
--slug try_1
```

The script converts it to lowercase and replaces runs of punctuation,
underscores, or spaces with hyphens, so `try_1` becomes `try-1`. Keep it short
and use English letters and numbers for the clearest folder names. If omitted,
the script uses the recording ID, input filename, or the generic label
`transcript`, in that order.

Run folders start with the local timestamp, for example
`20261129_032455_try-1`. If a folder with the same name already exists, a
numeric suffix is added to avoid overwriting the earlier run.

### Model

The `--model` value is an OpenRouter model ID, usually written as
`provider/model-name`. For example:

```powershell
--model openai/gpt-4o-mini
```

If `--model` is omitted, the default is read from `run_config.json`
(initially `openai/gpt-4o-mini`). You can supply another
model ID supported by OpenRouter's chat-completions API. The model ID is
recorded in the run manifest.

### Prompt file

The default is `prompt3.md`. To try another prompt, pass its path:

```powershell
--prompt-file B_transcript_refinement\prompts\refinement\prompt1.md
```

The current prompt drafts test different levels of intervention:

- `prompt1.md`: conservative correction.
- `prompt2.md`: explicit workout-domain instructions.
- `prompt3.md`: more contextual reconstruction, which may help resolve errors
  but can also increase the risk of unsupported changes.

The prompt file is the base system prompt. Selected examples and terminology,
if enabled, are added to it. The assembled prompt is saved with each run.

### Few-shot examples

Few-shot examples give the model short examples of a raw transcript and its
preferred correction. Example IDs are listed in
`B_transcript_refinement\few_shot_pair_banks\few_shot_examples.json`; for
example:

```powershell
--few-shot FS-001 FS-003 FS-004
```

The option accepts multiple IDs after one flag. It can also be repeated. When
no few-shot override is provided, the configured `few_shot_ids` are used:

```powershell
--few-shot FS-001 FS-003 --few-shot FS-004
```

To include the entire current bank, use:

```powershell
--all-few-shots
```

This adds every current pair to the prompt, so it uses more context than a
small hand-picked set. Start with a few relevant examples unless you
specifically want to compare against the full bank.

To select a reusable named set, use `--few-shot-set`:

```powershell
--few-shot-set my_combo
```

The supplied `my_combo` set contains `FS-001`, `FS-003`, `FS-004`, `FS-016`,
and `FS-019`. Add or edit sets in
`B_transcript_refinement\few_shot_pair_banks\few_shot_sets.json`. Each set has
a name, optional description, and an `example_ids` array, for example:

```json
{
  "sets": {
    "strength_terms": {
      "description": "Examples about exercise and muscle terminology.",
      "example_ids": ["FS-001", "FS-009", "FS-019"]
    }
  }
}
```

Use the set name—not its ID list—in the command. The direct IDs, all-examples
switch, and named set are alternative selection modes; use only one mode per
run. If all three are omitted, `run_config.json`'s `few_shot_ids` are used
(empty by default). In each mode the script checks IDs and
blocks examples sourced from the held-out test split. Selected IDs, selection
mode, set name when applicable, and the bank hash are recorded in the run
manifest.

### Terminology

Add `--terminology` to include the generated development-only terminology
snapshot:

```powershell
--terminology
```

Omit the flag to leave terminology context out. This is a switch: it takes no
value. The script checks that the snapshot belongs to the current data split
and does not include held-out test sources.

### Temperature and top-p

Both settings influence how the model chooses its next words; they do not
change the source transcript or select a prompt.

- **Temperature** controls how strongly the model favors more likely next
  tokens. Lower values are generally more predictable; higher values can be
  more varied. The script defaults to `0`.
- **Top-p** (nucleus sampling) limits token selection to a set whose combined
  probability reaches the chosen value. A lower value generally narrows the
  choices; a value closer to `1` allows a wider set. Valid values are greater
  than `0` and no greater than `1`.

If `--top-p` is omitted, the script does not send a `top_p` parameter and the
model/provider uses its default. For an initial baseline, leave it omitted and
keep the default temperature. When experimenting, change one setting at a
time so you can tell which change affected the result.

For example:

```powershell
--temperature 0.2 --top-p 0.9
```

`--max-tokens` is also omitted by default. If supplied, it limits the response
length; it does not control how much input text is read.

## Complete example

This reads one transcript, associates it with `audio_2`, labels the run
`try_1`, selects a model and prompt, adds one development example and the
terminology snapshot, and uses the default temperature:

```powershell
python B_transcript_refinement\refine.py `
  --input "A_stt\transcripts\whisper_stt1_baseline\audio_2@02-06-2026_20-28-36.txt" `
  --recording-id audio_2 `
  --slug try_1 `
  --model openai/gpt-4o-mini `
  --prompt-file B_transcript_refinement\prompts\refinement\prompt3.md `
  --few-shot FS-001 FS-003 `
  --terminology
```

PowerShell's backtick continues a command onto the next line. The same command
can be entered on one line by removing the backticks and line breaks.

## Where results go

Each invocation creates a separate folder under
`B_transcript_refinement\runs\`, named
`YYYYMMDD_HHMMSS_<slug>`. It contains:

- `input.txt`: the transcript provided to the call.
- `system_prompt.md`: the exact assembled system prompt, including any
  selected examples and terminology.
- `refined.txt`: the model's refined transcript.
- `manifest.json`: status, timestamps, model, input and prompt hashes,
  selected options, and response/token metadata when available.

Keep the run folder as the record of that attempt. To compare quality across
recordings or calculate benchmark results, use the separate benchmark workflow;
one `refine.py` run is a single inference, not a benchmark.
