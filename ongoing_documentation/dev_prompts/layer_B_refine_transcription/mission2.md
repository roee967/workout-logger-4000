
# Mission 2: Build a Few-Shot Example Bank

Using the 17 original STT/manual transcript pairs and the error taxonomy, create a curated collection of short examples demonstrating how workout transcripts should be refined.

### Core objective

Extract short, self-contained input/output pairs rather than using entire recordings as few-shot examples.

Each example should demonstrate a specific correction pattern.

### Instructions

1. Identify useful correction examples from the existing dataset.
2. Prefer examples that:
   - Demonstrate recurring errors.
   - Represent important workout terminology.
   - Demonstrate Hebrew-English code-switching.
   - Resolve realistic ambiguities using context.
   - Preserve numerical information correctly.
   - Illustrate the user's preferred wording and terminology.
3. Keep each example as short as possible while retaining enough context to understand the correction.
4. Preserve the original STT wording in the input. Do not artificially introduce mistakes.
5. Use the corresponding manual correction as the output.
6. Avoid redundant examples that demonstrate essentially the same correction.
7. Do not turn examples into structured workout data. The output must remain natural-language transcript text.

### Example format

Input:
"עשיתי קופנהגן אדקטור שלוש סטים"

Output:
"עשיתי Copenhagen Adduction, שלושה סטים."

### Metadata

For each example, maintain:
- Example ID.
- Source recording ID.
- Input snippet.
- Corrected snippet.
- Error category.
- Short explanation of what the example demonstrates.
- Priority/relevance.

### Curation

Create two assets:

1. `few_shot_examples.json`: Machine-readable collection of examples.
2. `few_shot_examples.md`: Human-readable collection with explanations.

Initially target approximately 15–30 high-quality examples, if the data supports that many. Do not manufacture examples just to reach a target.

Keep examples independent and reusable. We will later decide how many examples to include in each refinement request and whether to select them dynamically.

Do not use the same recording as both a few-shot source and a held-out evaluation example when evaluating generalization.

