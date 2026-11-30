# Layer B refinement benchmark

This compares a refinement model's output with the text entering Layer B and
the same-name manual reference. It does **not** call the model or measure STT.
The normal workflow uses one folder per immutable refinement version.

## Create and run a refinement version

Run these commands from the repository root.

### 1. Create a version folder

```powershell
python B_transcript_refinement\benchmark\benchmark.py --new-version balanced-v1 --starter-prompt B_transcript_refinement\prompts\refinement\prompt3.md
```

This creates `benchmark\runs\balanced-v1\`, copies the chosen prompt to
`prompt.md`, and creates a manifest plus an empty `transcripts\` folder. Choose
`prompt1.md`, `prompt2.md` or `prompt3.md` as the starter, or edit the copied
`prompt.md` directly. Give every experiment a new version ID; do not overwrite
a version that has already been benchmarked.

### 2. Choose the components

Edit `runs\balanced-v1\manifest.json`:

| Setting | How to choose |
|---|---|
| `model_id`, `model_version` | Enter the exact provider/model name and version. All refinement versions in one comparison must use the same pair. |
| `prompt.md` | Edit the prompt text in this version's folder. |
| `few_shot_example_ids` | `[]` turns examples off. Add IDs such as `["FS-001", "FS-003"]` to turn selected examples on. Browse their inputs and corrections in `few_shot_pair_banks\few_shot_examples.md`. |
| `terminology_included` | `false` turns the dictionary off; `true` turns on the automatically selected development-only snapshot. |
| `generation_parameters` | Record the model settings that affect generation, such as temperature. |
| `other_addons` | Record any additional context or processing used. Leave `[]` if none. |

Keep the five test recordings out of prompts and examples. The script checks
few-shot sources and the terminology snapshot for test-set leakage.

### 3. Prepare the exact prompt context

After editing the manifest and prompt, run:

```powershell
python B_transcript_refinement\benchmark\benchmark.py --prepare-version balanced-v1
```

This validates the configuration, fingerprints the prompt and selected
few-shot bank, fills in the terminology version when enabled, and writes:

- `version_card.md`: a readable configuration summary.
- `prepared_context.md`: prompt text plus only the selected few-shot pairs and
  optional development-only terminology.

Use `prepared_context.md` with each of the five held-out Whisper transcripts
in your model/runtime. Save only each returned transcript as
`runs\balanced-v1\transcripts\<recording_id>.txt`. The benchmark itself does
not generate those outputs. Re-run `--prepare-version` after any change. Once
a version has benchmark results, changed settings or output text require a new
version ID; this protects comparisons and semantic-review annotations.

### 4. Run the benchmark

```powershell
python B_transcript_refinement\benchmark\benchmark.py
```

The script writes:

- `results\benchmark_summary.csv`: one compact row per version.
- `results\benchmark_report.md`: readable comparison table and grade.
- `results\benchmark_results.csv`: detailed per-recording metrics and
  configuration data.

## The grade and its status

The 0–100 score is a comparison aid, not a claim of absolute correctness:

| Component | Weight | How it is calculated |
|---|---:|---|
| Text fidelity | 35% | Average of `1 - WER` and `1 - CER`; error rates above 100% are capped for this component. |
| Numeric fidelity | 30% | Ordered numeric-sequence accuracy. |
| Workout terminology | 20% | Mean F1 for exercise, equipment, muscle-group and training-method terms. |
| Unit and scope | 15% | F1 for weights, durations, repetitions/sets and per-side scope markers. |

`PASS` means a score of at least 70 **and** completed semantic review with no
critical issue. `NEEDS WORK` is below 70. `FAIL - critical semantic change`
means review confirmed a number change, exercise-identity change, meaning
change, or high/critical severity. `PROVISIONAL - review pending` means at
least one test recording still needs review; its numeric score is visible but
not final.

In the detailed CSV, inspect all five rows for a version. After filling the
semantic fields, set `semantic_review_status` to `reviewed` for each row and
rerun the benchmark to update the grade. Reviews are preserved only while the
version settings and output text remain unchanged.

## Quick key for `benchmark_summary.csv`

| Column | Meaning |
|---|---|
| `refinement_version` | Unique run/version folder name. |
| `model`, `prompt` | Model and prompt identifiers recorded for this version. |
| `components` | Whether terminology and how many few-shot examples were used. |
| `score_100`, `status` | Weighted score and its review/safety-gated outcome. The raw-input baseline is a comparator and has no grade. |
| `wer_lower_is_better` | Overall word error rate; lower is better. |
| `numeric_exact_match` | Share of recordings whose complete numeric sequences match exactly. |
| `workout_terms_f1`, `unit_scope_f1` | Domain-term and unit/scope F1; 0–1, higher is better. |
| `semantic_reviews` | Reviewed test recordings / total test recordings. |
| `critical_rows` | Reviewed recordings with a critical semantic issue. |

The detailed CSV is for diagnosing individual cases, not the first-look
leaderboard. See [results_key.md](./results_key.md) for its column-by-column
legend. The split in `splits\initial_v1.json` is fixed at 12 development and 5
test recordings. Manual references are user-edited text, not independently
audio-verified truth.

