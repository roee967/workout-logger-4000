# Workout Logger Database Design Progress

## Current direction

The database design has moved from an Excel-centered exercise catalog to a small, trustworthy operational database for workout logging.

The guiding principle is:

> The user's words are preserved as evidence; the structured workout is the current interpretation of those words.

The operational database stores accepted application data. Parser execution logs, prompts, candidates, scores, and model traces belong in external observability tooling.

## Version history

### Original implementation schema

The original PostgreSQL schema used one `exercises` table and loaded the Excel catalog directly into it. This proved the extraction and import pipeline, but mixed global knowledge, user exercises, source data, and workout history. It remains a historical implementation reference.

### Conceptual ERD v1

V1 separated source records, the global catalog, user exercises, enrichment, and workout history. It introduced useful provenance and alias ideas, but modeled too much source and parser detail inside the main database.

### Conceptual ERD v2

V2 removed source-ingestion tables from the application model and introduced a parser audit layer:

- `parser_run`
- `parser_candidate`
- `parser_score_component`

It still contained duplicate parse structures and generic user details, which made the design too complicated.

### Conceptual ERD v3

V3 established the authoritative workout hierarchy:

```text
workout_session -> workout_exercise -> workout_set
```

It removed duplicate parse representations, added strict user exercise details, timezone-aware timestamps, and basic database checks. Only sets are ordered, so supersets and interleaved exercises remain possible.

### Conceptual ERD v4

V4 is the current lean design. It removed parser tables from the operational database and kept only `workout_session.parser_run_id` as an external observability lookup ID.

It moved user exercise details directly into `user_exercise`, including measurement type, movement type, laterality, body region, equipment, description, and notes.

## Current schema concepts

The database contains:

- users,
- curated global exercises and global aliases,
- user exercises and user aliases,
- workout sessions,
- workout exercise occurrences,
- workout sets.

A user exercise can exist without a global match, supporting custom exercises and uncertain identification.

`workout_session.raw_input_text` preserves the original natural-language workout. The accepted structured interpretation lives in `workout_exercise` and `workout_set`.

Only `workout_set.order_in_session` determines chronological order. This supports sequences such as:

```text
Pull-up set 1 -> Squat set 1 -> Pull-up set 2
```

Set data includes reps, duration, load, rep scope, side, rest, authentic notes, and optional structured data in `details_json`. Unknown values remain `NULL`; zero is meaningful.

## Parsing approach implied by the schema

The intended pipeline is:

```text
raw natural-language input
    -> workout extraction
    -> user exercise identification
    -> optional global matching
    -> decision or user confirmation
    -> write accepted rows to the operational database
```

Exercise matching and workout extraction may be separate internal stages, but they belong to one user-facing process. The database receives the accepted result, not every intermediate thought of the parser.

The parser writes raw input, parse state, accepted exercise occurrences, sets, and learned aliases to the appropriate operational tables. The external trace is connected through `parser_run_id`.

## Confidence and truth

Confidence describes system belief; it is not truth. A suggestion becomes authoritative through acceptance or user confirmation.

The schema therefore favors accepted user-facing values and a simple `parse_status`. Detailed confidence reasoning belongs in external observability.

## Threads for future work

### 1. Finalize v4 semantics

Decide which fields are required, how accepted global matches are represented, and how user details may differ from global details.

### 2. Define the parser output contract

Design one parser response for exercises, interleaved sets, missing values, per-side execution, authentic notes, and ambiguous items.

### 3. Define confirmation behavior

Specify when to accept automatically, ask about an ambiguity, create a user exercise, add an alias, or leave a value unknown.

### 4. Select external observability

Evaluate Langfuse, Phoenix, Loki, or a separate logging database. The trace should retain prompts, models, evidence, failures, and final decisions; the app stores only the lookup ID.

### 5. Build the global catalog

Define the manual migration and validation process for names, duplicates, aliases, measurement type, movement type, body region, equipment, and laterality. Source databases can remain in their own SQL Server tables.

### 6. Write production DDL

After the semantics and parser output are settled, convert v4 into PostgreSQL DDL with foreign keys, `timestamptz`, numeric checks, uniqueness rules, and session-wide set ordering.

## Conclusion

The design is not an all-knowing database. It separates human evidence from accepted application interpretation and keeps parser complexity outside the operational schema. V4 is the foundation for the parser contract, catalog migration, and production DDL.
