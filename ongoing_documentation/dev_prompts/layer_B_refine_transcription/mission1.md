# Mission 1: Analyze STT vs. Ground Truth

Inspect the existing collection of 17 paired transcripts:
- Original Whisper STT transcript.
- Manually corrected ground-truth transcript.

Your task is to analyze the differences and derive an empirical error taxonomy for workout-related Hebrew-English speech.

### Objectives

1. Identify recurring STT error categories, such as:
   - Exercise name misrecognition.
   - Hebrew-English code-switching errors.
   - Phonetic spelling mistakes.
   - Numbers, weights, repetitions and durations.
   - Units and abbreviations.
   - Missing or duplicated words.
   - Grammatical and punctuation errors.
   - Context-dependent terminology mistakes.
   - Other recurring patterns you discover.

2. For each category:
   - Explain the error type.
   - Provide representative examples from the dataset.
   - Estimate its frequency.
   - Assess its impact on workout data reliability.
   - Identify whether it is best addressed through terminology mapping, few-shot examples, prompt instructions, or remains difficult to solve.

3. Distinguish between:
   - Actual transcription errors.
   - Stylistic changes made by the human editor.
   - Terminology normalization.
   - Changes that could alter the meaning of the workout.

4. Identify cases where the manual correction itself may be ambiguous or potentially incorrect. Do not silently treat questionable corrections as unquestionably true.

### Deliverables

Create:
- `error_taxonomy.md`: Categories, explanations and examples.
- `error_analysis.csv`: One row per identified correction, including recording ID, original text, corrected text, error category and severity.

Do not modify the original transcripts.

Base all findings on the actual dataset. Do not invent examples or frequencies.

The purpose is to understand what layer B needs to solve, not to build the refinement system yet.
