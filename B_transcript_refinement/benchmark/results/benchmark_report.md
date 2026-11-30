# Layer B Refinement Benchmark

## What this measures

This benchmark evaluates transcript refinement only. The existing Whisper transcript is the input to Layer B, an LLM-refined transcript is the candidate output, and the same-name manual transcript is the reference. The Whisper baseline is a comparator for Layer B; this benchmark does not evaluate audio transcription or Whisper itself.

The benchmark does not call an LLM. A refinement version is the combination of its model/version, editable prompt, selected few-shot examples, terminology toggle and generation settings. `prepared_context.md` shows the exact prompt context to use; save the model's five outputs in that version's `transcripts/` folder.

## Fixed split

Split: `initial_v1` — 12 development recordings and 5 held-out test recordings.

Test IDs: `audio_2`, `audio_13`, `audio_18`, `audio_24`, `audio_28`.

All current few-shot source recordings are in development. When terminology is enabled, use the development-only dictionary snapshot; the benchmark rejects a dictionary whose source list includes held-out recordings.

## Results at a glance

The compact, one-row-per-version view is also saved to `benchmark_summary.csv`.

| Refinement version | Model | Prompt | Components | Score / 100 | Status | WER (lower is better) | Numeric exact match | Workout terms F1 | Unit/scope F1 | Review | Critical rows |
|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| `whisper_input_baseline` | existing Whisper transcript / whisper_stt1_baseline | — | Input baseline (not a refinement) | — | BASELINE - input comparator | 18.5% | 0.0% | 0.934 | 0.996 | 0/5 | 0 |

The compact table is in `benchmark_summary.csv`. Per-recording diagnostics and all run metadata are in `benchmark_results.csv`; its field key is `results_key.md`.

## How the grade works

The 0–100 score is a comparison aid, not a claim of absolute transcript correctness:

- 35% text fidelity: average of `1 - WER` and `1 - CER` (errors are capped at 100% for scoring).
- 30% numeric fidelity: ordered numeric-sequence accuracy.
- 20% workout terminology: mean F1 for exercise, equipment, muscle-group and training-method terms.
- 15% unit/scope F1: weights, durations, repetitions/sets and per-side scope markers.

A score of 70 or higher passes only if semantic review is complete and no critical issue is confirmed. A confirmed numeric change, exercise-identity change, meaning change, or high/critical severity marks the version as FAIL. Any unreviewed recording makes the result PROVISIONAL; the numeric score remains visible but is not final.

## Metric notes

- Text normalization `text_norm_v2` applies Unicode NFKC, case-folding, punctuation/whitespace normalization, common Hebrew number words and compounds (including half values), and preserves numeric values and decimal points. WER uses normalized word tokens; CER uses normalized characters with whitespace omitted.
- Numerical accuracy compares the ordered numeric sequences after normalization. An exact-sequence flag and edit distance are also recorded; a mismatch is a high-priority review signal, not an automatic judgement about which transcript is correct.
- Exercise, equipment, muscle-group and training-method scores compare dictionary-recognized term IDs using precision, recall and F1. They are terminology checks, not a complete semantic parser.
- Unit F1 checks observed weight/duration units, set/repetition markers and per-hand/per-leg/per-side scope.
- Semantic preservation is not fully automatable. Review each recording in the detailed CSV, fill its semantic fields, then change `semantic_review_status` from `pending` to `reviewed`. Review annotations are preserved on rerun.
- The 17-recording corpus and five-recording test set are small. Manual transcripts are treated as the user's edited reference, not independently audio-verified truth.

No refined model version has been benchmarked yet; this is the input baseline only.

