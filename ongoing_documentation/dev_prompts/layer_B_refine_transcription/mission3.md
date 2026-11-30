# Mission 3: Establish a Workout Terminology Dictionary

Analyze the 17 STT/manual transcript pairs and extract the user's workout-specific vocabulary and preferred terminology.

### Objectives

Build a terminology dictionary that captures:
- Exercise names.
- Equipment names.
- Muscle groups and anatomical terminology.
- Training methods and techniques.
- Set, repetition, weight and duration terminology.
- Common Hebrew phonetic spellings of English terms.
- Abbreviations and alternative names.

### Mapping structure

Each entry should contain:

- `canonical_term`: Preferred output terminology.
- `aliases`: Alternative spellings, phonetic transcriptions and common STT misrecognitions.
- `category`: Exercise, equipment, muscle group, training method, etc.
- `notes`: Relevant context or disambiguation instructions.
- `confidence`: How confidently the mapping is supported by the dataset.
- `source_recordings`: Recording IDs supporting the entry.

### Important rules

1. Use the manual transcripts as evidence of preferred terminology.
2. Do not invent terminology that does not appear in the data.
3. Where multiple preferred spellings are observed, flag the inconsistency instead of arbitrarily choosing one.


### Implementation consideration

For now, create a dictionary intended primarily for LLM context.

Do not implement global deterministic string replacement yet. Instead, classify entries according to whether they are safe for future deterministic normalization or require contextual interpretation. for example, "בנצ' פרס" is deterministically "bench press", while only "בנצ'" should require more context, but sometimes can mean "bench press" as well.

### Deliverables

- `terminology_dictionary.json`: Machine-readable dictionary.
- `terminology_dictionary.md`: Human-readable dictionary.
- `terminology_ambiguities.md`: Terms requiring clarification or more examples.

The dictionary should be easy to extend as new user feedback arrives.
