# Detailed results CSV key

`benchmark_results.csv` has one row per recording and refinement version. Except
for WER/CER, metric values are ratios from 0 to 1; multiply by 100 for a
percentage. Higher precision/recall/F1 and numeric accuracy are better.

## Run identity and settings

| Columns | Meaning |
|---|---|
| `configuration_id` | Refinement version folder name. The baseline uses the reserved ID `whisper_input_baseline`. |
| `recording_id`, `split_version` | Test recording and fixed split used for the row. |
| `model_id`, `model_version` | Model and exact provider version. |
| `prompt_id`, `prompt_version`, `prompt_file` | Prompt identity, content hash/version and source file. |
| `terminology_included`, `terminology_version` | Whether the development-only dictionary was included and its version. |
| `few_shot_example_ids`, `few_shot_bank_version` | Selected example IDs and bank content hash. |
| `generation_parameters`, `other_addons`, `run_notes` | JSON-encoded generation settings, additional components and free-text notes. |
| `normalization_version` | Fixed token/character normalization rules used for the metrics. |
| `configuration_fingerprint` | Hash of the settings that affect comparison. Changing settings requires a new version ID. |
| `candidate_sha256` | Hash of the exact candidate transcript; review notes cannot silently carry to changed output text. |

## General text metrics

| Columns | Meaning |
|---|---|
| `wer` | Word error rate against the manual reference; lower is better. |
| `wer_errors`, `reference_word_count` | Edit operations and reference-token count used for WER. |
| `cer` | Character error rate against the manual reference; lower is better. |
| `cer_errors`, `reference_character_count` | Edit operations and reference-character count used for CER. |

## Domain terminology

Each category has `precision`, `recall` and `f1` columns:

- `exercise_*`: exercise names and exercise techniques.
- `equipment_*`: equipment names.
- `muscle_group_*`: muscle groups and anatomical terms.
- `training_method_*`: training methods.

The evaluator detects dictionary term IDs in each transcript. These are
terminology checks, not a full semantic interpretation of the workout.

## Numbers and units

| Columns | Meaning |
|---|---|
| `numeric_accuracy` | Ordered number-sequence accuracy based on edit distance. |
| `numeric_exact_match` | `true` only if the entire normalized number sequence matches. |
| `numeric_edit_distance` | Insertions, deletions and substitutions between number sequences. |
| `reference_numeric_count`, `output_numeric_count` | Number of recognized numeric values in the manual reference and candidate. |
| `unit_precision`, `unit_recall`, `unit_f1` | Matches for recognized weight/duration units, set/repetition markers and per-side scope markers. |

Numbers contribute to WER/CER too, but these columns expose number errors
separately because they can change workout meaning.

## Manual semantic review

| Column | Entry |
|---|---|
| `semantic_review_status` | Leave as `pending` until that recording is reviewed; then set to `reviewed`. |
| `introduced_information`, `omitted_information` | Whether the candidate adds unsupported or removes reference information (`true`/`false`). |
| `numeric_value_changed` | Whether a stated number changed. |
| `exercise_identity_changed` | Whether the named exercise/variation changed. |
| `meaning_changed` | Whether the workout statement's meaning changed. |
| `severity` | Reviewer assessment: `none`, `low`, `medium`, `high` or `critical`. |
| `semantic_notes` | Brief explanation and evidence for the review. |

The grade treats a reviewed row as critical if `numeric_value_changed`,
`exercise_identity_changed` or `meaning_changed` is `true`, or severity is
`high`/`critical`. Review all five rows per version before treating its score
as final.

