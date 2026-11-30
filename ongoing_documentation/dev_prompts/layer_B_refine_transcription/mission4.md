# Mission 4: Build an Empirical Refinement Benchmark

Create an evaluation framework to measure how well the transcript refinement layer performs.

The benchmark must compare:
- Original Whisper STT transcript.
- LLM-refined transcript.
- Manually corrected ground-truth transcript.

### 1. Dataset preparation

Create a stable evaluation dataset with a clear separation between:
- Development examples, which can be used for prompt engineering and few-shot examples.
- Held-out test examples, which must not be included in the refinement prompt.

With only 17 recordings, use a small initial split (for example, 12 development and 5 test recordings). Document the limitation and keep the split fixed during initial experiments.

### 2. Metrics

Calculate the following:

**General transcription metrics**
- Word Error Rate (WER).
- Character Error Rate (CER).

Apply consistent normalization before calculating metrics. Account for punctuation, whitespace and formatting differences without hiding actual word or numerical errors. Handle Hebrew and English consistently.

**Domain-specific metrics**
- Exercise name accuracy.
- Numerical accuracy: weights, repetitions, sets and durations.
- Unit accuracy.
- Equipment and muscle-group terminology accuracy.

**Semantic preservation**
Identify changes that:
- Introduce information absent from the original.
- Delete information that was spoken.
- Change numerical values.
- Change exercise identity.
- Change the meaning of a workout statement.

Numerical and semantic errors should be reported separately, even when they also contribute to WER.

### 3. Baseline and experiments

Establish the original Whisper transcript as the baseline.

Allow comparison of different refinement configurations:
- Basic prompt only.
- Basic prompt + terminology dictionary.
- Basic prompt + few-shot examples.
- Basic prompt + dictionary + few-shot examples.

All configurations must use the same underlying model and test examples for fair comparison.

### 4. Reporting

Create:
- `benchmark.py`: Reproducible evaluation script.
- `benchmark_results.csv`: Per-recording and per-configuration results.
- `benchmark_report.md`: Aggregate metrics, comparisons, errors and observations.

Report both aggregate and per-recording results.

Do not rely on an LLM-as-judge score as the primary metric. Automated text comparisons and explicit domain-specific checks should be the foundation. Include manual review for semantic changes that cannot be reliably evaluated automatically.

### 5. Important principles

- Never modify ground truth to make a model look better.
- Keep evaluation normalization rules fixed between experiments.
- Record model version, prompt version and dictionary version.
- Treat a change in numbers or exercise identity as a high-severity error.

The objective is to determine whether refinement actually improves the transcript, not merely whether it produces more polished language.