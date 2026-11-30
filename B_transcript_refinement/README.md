
---

## 3. Current Development Focus: Layer B

### Using the refinement tool

`refine.py` makes one transcript-refinement request; it does not run the
benchmark. For setup, command examples, and explanations of every option, see
[refine_usage.md](refine_usage.md).

### Strategic direction

The initial approach combines:

1. Prompt engineering.
2. Few-shot examples.
3. A workout-specific terminology dictionary.

No fine-tuning is planned at this stage.

### Available data

There are currently 17 recordings, each with:
- Original audio.
- Whisper transcript.
- Manually corrected ground-truth transcript.

The ground-truth transcripts represent the user's preferred wording and corrections.

Future user feedback will gradually expand the dataset.

### Asset 1: Ground Truth Dataset

A collection of original STT/manual transcript pairs.

Original STT transcripts are in `A_stt/transcripts/whisper_stt1_baseline`.
The 17 manually corrected transcripts are in
`A_stt/transcripts/ground_truth_manual/after_manual`. Pair only files with
identical names in those two directories. Other STT files are outside this
review set. Original transcripts must remain immutable.

Purpose:
- Understand recurring transcription errors.
- Develop and refine prompts.
- Extract few-shot examples.
- Evaluate refinement quality.

Original data must remain immutable.

### Asset 2: Error Taxonomy

A categorized analysis of recurring transcription errors.

Purpose:
- Understand the actual weaknesses of Whisper.
- Identify which errors can be solved through prompt engineering.
- Identify which errors require explicit terminology mappings.
- Identify difficult or ambiguous cases.

### Asset 3: Few-Shot Example Bank

A curated collection of short STT/corrected-text pairs.

Purpose:
- Demonstrate desired correction behavior.
- Teach recurring error patterns.
- Demonstrate preferred wording and terminology.
- Provide contextual examples of Hebrew-English workout speech.

Examples should be short and independently reusable, rather than entire transcripts.

The initial target is approximately 15–30 quality examples, subject to what the existing dataset supports.

### Asset 4: Terminology Dictionary

A machine-readable dictionary of workout-related terms.

Purpose:
- Map alternative spellings and phonetic transcriptions to canonical terminology.
- Maintain consistent exercise naming.
- Record preferred abbreviations and terminology.
- Document ambiguous terms and contextual distinctions.

Initially, this dictionary will be provided to the LLM as context.

Only unambiguous mappings should eventually be considered for deterministic preprocessing.

### Asset 5: Benchmark

An empirical evaluation system comparing:
- Raw Whisper output.
- Refined LLM output.
- Manually corrected ground truth.

Metrics should include:
- WER and CER.
- Exercise-name accuracy.
- Numerical accuracy.
- Unit accuracy.
- Semantic preservation.

The benchmark must maintain a held-out test set that is not used for few-shot examples or prompt development.

### Asset 6: Prompt Library

Versioned refinement prompts.

Initial experiments should compare:
- Conservative correction.
- Balanced domain-aware correction.
- More proactive contextual correction.

All prompts should maintain strict semantic boundaries and numerical fidelity.

### 4. Initial Refinement Architecture

The initial Layer B implementation should use a single LLM request containing:

1. Basic refinement instructions.
2. Relevant terminology dictionary context.
3. A small selection of relevant few-shot examples.
4. The actual Whisper transcript.

The model returns only a refined natural-language transcript.

No multi-agent pipeline, fine-tuning or complex retrieval infrastructure is needed initially.

### 5. Continuous Improvement

As users review and correct their transcripts, approved corrections should be collected.

The feedback process should:
- Preserve the original STT output.
- Store the refined output.
- Store the user's final correction.
- Track which corrections are approved and reliable.
- Identify recurring new errors.
- Update the terminology dictionary and few-shot bank when justified.
- Periodically rerun the benchmark to detect improvements and regressions.

The system should evolve through observed errors and user feedback rather than speculative complexity.

### 6. Core Engineering Principles

1. Maintain strict separation between transcription refinement and semantic extraction (which happens in layer C).
2. Preserve original source data.
3. Never silently alter numerical information.
4. Avoid hallucinating missing workout details.
5. Prefer empirical evaluation over subjective prompt assessment.
6. Keep all knowledge assets independently maintainable.
7. Version prompts, dictionaries and benchmark configurations.
8. Introduce complexity only when the data demonstrates a need for it.

**Current priority:** Establish the data assets, initial prompts and benchmark for Layer B before integrating it into the production pipeline.

### Layer B folder map

- `prompts/refinement/`: standalone refinement prompt drafts and notes.
- `few_shot_pair_banks/`: curated short STT/correction examples and reusable
  named sets.
- `terminology/`: evidence-backed JSON and human-readable vocabulary, plus
  unresolved terminology decisions; this is a starter dictionary, not a
  complete exercise catalogue.
- `analysis/`: error taxonomy and transcript-level correction analysis.
- `benchmark/`: createable refinement versions, prepared prompt contexts, fixed `splits/`, development-only terminology in `assets/`, compact and detailed benchmark results, and their key.