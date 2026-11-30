# Workout Terminology Asset

This folder contains a starter dictionary for Layer B transcript refinement.
It is based only on the 17 exact-name STT/manual pairs in
`A_stt/transcripts/ground_truth_manual/after_manual`. It is not a complete
exercise or muscle catalogue, and no audio was reviewed.

## Files

- `terminology_dictionary.json` is the structured asset for future LLM use.
  It currently contains 61 evidence-backed entries.
- `terminology_dictionary.csv` is a spreadsheet-friendly view of the same
  entries, with one row per term and the same fields.
- `terminology_ambiguities.md` explains unresolved wording and gives examples
  where context or user preference matters.

The JSON is the machine-readable reference. The CSV is intended for browsing
and review. There is no automatic synchronization yet: after editing one,
update the other before using the dictionary.

## Reading the fields

- A blank `canonical_term` in the CSV (`null` in JSON) means the reviewed
  transcripts do not establish one preferred form.
- `aliases` are observed STT spellings or alternate forms, separated by
  semicolons in the CSV. They are evidence, not a promise that every form is
  interchangeable in every sentence.
- `source_recordings` lists the matched recordings supporting the entry.
- `confidence` describes support in the text pairs, not verified recognition
  accuracy; the recordings have not been checked.
- `normalization_safety` is guidance, not an instruction to rewrite globally:
  - `safe_deterministic`: the complete alias has a stable equivalent.
  - `contextual_only`: use sentence/workout context and preserve prefixes,
    qualifiers, numbers and units.
  - `review_required`: preferred forms conflict or the mapping is uncertain.

For example, the full `בנצ' פרס` phrase supports `bench press`; a shorter
`בנצ'` needs context. Preserve a Hebrew prefix such as ב in `בבנצ' פרס`.
Other open preferences are captured in the rows themselves, including
`face pull`/`facepull`, dumbbell wording, Roman-chair wording, and alternative
spellings of `wall sit`.

## Extending the dictionary

1. Add terms only when they appear in a reviewed transcript or approved user
   feedback. Do not fill gaps with an exercise encyclopedia.
2. Record the canonical form only when the user's preference is supported.
   Otherwise leave it unresolved and explain the competing forms.
3. Keep source recording IDs so examples can be traced and excluded from
   held-out evaluation when necessary.
4. Preserve workout meaning. Never use a term mapping to infer or change reps,
   weights, units, durations, per-hand/per-leg scope, or set relationships.
5. Classify any future deterministic use conservatively. No global
   deterministic replacement is implemented by this asset.
