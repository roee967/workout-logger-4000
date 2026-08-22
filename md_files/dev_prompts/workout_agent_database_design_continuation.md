# Workout Agent — Database Design Continuation Brief

## Project

Build an agentic workout-logging system where the user can dictate a messy, story-like summary of a workout in natural language. The system parses it into reliable structured workout data: exercises, sets, reps, load, and useful notes.

The primary goal is **data integrity**, not sophisticated analysis. The user should not have to speak in a structured format. The system carries the structuring burden.

Later, the system will support progress analysis, exercise/workout insights, templates, and richer frontend functionality. For now, preserve enough raw information and structure to make those layers possible without compromising the core record.

---

## Core principles already established

### 1. User truth comes first

The database should distinguish between:

- **User facts:** what the user explicitly said/did or what the system has learned as the user's own established terminology.
- **Global knowledge:** external/reference knowledge about exercises.
- **System enrichment/interpretation:** information the system adds when it can confidently fill a gap.

**Explicit user facts always outrank global knowledge.** Global data fills gaps; it does not redefine what the user said.

Example:

> User: "Bench press."

User fact:
- Exercise name = `Bench Press`

Global enrichment can supply:
- body part = Chest
- movement type = Push
- equipment = Barbell, if the global match is sufficiently confident

The user should never have to say all of those things just to log the exercise.

If global knowledge cannot confidently fill a field, leave it unknown rather than inventing it.

### 2. The user's exercise vocabulary is primary

A global database may contain dozens of variants of Squat. A particular user may only use 1–5 of them.

The user-facing exercise list should therefore contain the exercises **this user actually uses**, e.g.:

- Bench Press
- Seated Bicep Curl
- Cable Bicep Curl
- Squat

The global catalog is used to identify/enrich these exercises, not to force the user into a huge taxonomy.

"Bench Press" is a valid user exercise even if, scientifically, it could be considered an exercise family or underspecified variant.

### 3. Exercise identity is primarily name-based

The user's exercise name is the strongest identity signal. Attributes such as muscles, movement planes, mechanics, etc. are supporting information for matching/enrichment, not the user's primary mental model.

### 4. Variants are created from user language/behavior

If the user later says "incline bench press" and this is sufficiently distinct from their existing "bench press", create a separate `user_exercise`.

Do not force every global variation into the user's catalog.

Likewise, not every unilateral performance creates a new exercise. "10 reps each hand" may simply be execution information for an existing exercise. But "single leg deadlift" may be a distinct exercise identity. This distinction should be inferred from the user's language and established vocabulary.

### 5. Preserve raw input

Raw dictation/transcript and notes should be retained. Future analysis can improve later without destroying the original evidence.

### 6. Minimal inference

The parser should infer very little beyond what is needed to normalize/structure the record or safely enrich obvious gaps. Future analysis should primarily aggregate and remind the user of things they previously said, rather than inventing conclusions.

### 7. User confirmation should be dynamic

High-confidence parses should require no confirmation. Low-confidence or ambiguous exercise identifications can trigger targeted confirmation/retry, only for the problematic exercise/set rather than forcing the user to redo the whole workout.

---

# Current focus: database design

We have moved from conceptual brainstorming into designing the database schema. **Do not jump into SQL DDL yet.** First finalize the conceptual/table structure and the major data-ownership/provenance decisions.

The architecture currently points toward three layers:

```text
External source data
        ↓
   Global catalog
        ↓
User exercise vocabulary
        ↓
Workout history
```

with a separate system interpretation/enrichment layer connecting them.

---

# Major database decisions to finalize

## 1. Source-data / global-catalog architecture — HIGH PRIORITY

This is the next practical area to finalize.

We have multiple external exercise databases with overlapping but inconsistent terminology and attributes. The existing Excel file should no longer be treated as the canonical schema.

Recommended direction:

- Keep external datasets as **source records/raw imported data**.
- Preserve source provenance and source IDs.
- Build our own **global exercise catalog** from those sources.
- Map source records to global exercises rather than blindly merging rows.
- Do not lose source disagreements; our canonical model is an application-level interpretation.

Likely conceptual tables:

- `data_source`
- `source_exercise` / `exercise_source_record`
- `global_exercise`
- `global_exercise_alias`
- controlled vocabularies such as body part, equipment, movement type, laterality, etc.
- relationship tables for global exercise ↔ those vocabularies

**Important:** It should be safe to ingest the online databases into source tables now. The source layer should be lossless enough that later changes to the canonical model do not require re-downloading the sources.

### Decision to make next
Define the minimum global catalog fields that are actually valuable for:
1. exercise matching,
2. user-facing filtering/enrichment,
3. future analysis.

Do not import fields merely because an external database provides them.

---

## 2. User exercise schema — HIGH PRIORITY

Current direction:

### `user_exercise`

Conceptually:

- `id`
- `user_id`
- `name` — the user's canonical/display name
- `measurement` - measured by reps or by time/seconds? 
- optional link to `global_exercise`
- timestamps/status as needed

The user's exercise does **not** need to contain every global attribute.

A user exercise can exist without a global match.

Example:

```text
User Exercise
name = "My weird bench setup press"
global_exercise = NULL
measurement = reps
```

Later, the system can attach a global match.

### Decision to make
Determine which properties belong directly to the user's facts versus being derived through global enrichment.

Likely user-relevant properties identified so far:

- name
- body part
- movement type: Push / Pull / Other
- laterality
- equipment (probably useful as system metadata, but less important for UI)
- possibly no generic free-text description unless a concrete use case appears

---

## 3. Provenance / precedence model — VERY HIGH PRIORITY

This is the most important cross-cutting unresolved issue.

For any fact, the system needs to know whether it came from:

- explicit user input,
- global/reference data,
- system inference.

Example:

```text
User: "Bench press"

User fact:
    name = Bench Press

Global match:
    Barbell Bench Press
    → Chest
    → Push
    → Barbell
```

The UI can show the effective result, but the database should not confuse those sources.

Need to decide whether enriched values are:
- computed dynamically from the global match,
- materialized in a separate enrichment table,
- or stored some other way.

Also define precedence:

**Explicit user fact > system inference/global data > unknown.**

This decision affects both exercise tables and workout-history tables, so resolve it before finalizing either schema.

---

## 4. Workout history schema — HIGH PRIORITY

The workout side should follow the same user-truth-first philosophy.

Likely hierarchies:

```
workout_session
    ↓
workout_exercise
    ↓
workout_set
```
or:
```
workout_session
    ↓
workout_sets
```

### `workout_session`
Represents the workout event.

Potential concepts:
- user
- date/time
- raw input/transcript
- workout-level notes
- parser/version metadata if useful

### `workout_exercise`
Represents an exercise performed during that session.

Potential concepts:
- session
- `user_exercise`
- order/sequence
- exercise-specific notes

### `workout_set`
Represents an actual performed set.

Potential concepts:
- set number/order
- reps ((null if it is a time-measured exercise))
- duration (null if it is a rep-measured exercise)
- load (0/bodywight if unscpecified)
- rest_time_after (null if unspecified)
- execution details where explicitly stated
- set-specific notes

Do not copy global exercise metadata into every historical workout record unless there is a strong reason. Historical user facts should remain distinguishable from current system interpretation.

### Decision to make next
Define the minimum information required to represent a workout with high integrity, especially:
- reps
- load
- per-side/per-limb reps
- set ordering
- missing/uncertain values
- notes and their scope
- corrections/revisions

---

## 5. Laterality and execution semantics — MEDIUM/HIGH PRIORITY

Do not collapse these concepts:

**Exercise identity**
> Single Leg Deadlift

versus

**Execution**
> 10 reps each leg

A unilateral exercise can be a distinct user exercise, while an existing exercise can also be performed unilaterally/alternating.

Likely need separate concepts for:
- exercise-level laterality/capability
- set-level rep scope/execution (e.g. per limb)

Finalize this while designing `workout_set`.

---

## 6. Global vocabularies — MEDIUM PRIORITY

Current user-facing candidates:

### Body part
Important for workout planning/filtering.

### movement type
Simple:
- Push
- Pull
- Other

Useful for push/pull/legs-style training organization.

### Equipment
Probably retain as structured metadata because it helps matching and distinguishing variants, even if it is not prominent in the UI.

### Laterality
Important, but needs the exercise-vs-execution distinction above.

Avoid overbuilding anatomical taxonomies until there is a concrete use case.

---

# Recommended order of work

To prevent another broad/scattered discussion, resolve decisions in this order:

1. **Provenance + precedence model** — affects almost everything.
2. **Source/raw-data → global-catalog architecture** — can then safely ingest external datasets.
3. **Global catalog minimum schema** — only fields with a clear purpose.
4. **User exercise schema** — define exactly what constitutes a user fact.
5. **Workout session → exercise → set schema**.
6. **Laterality / per-side execution / uncertainty representation**.
7. Minor metadata, UI conveniences, descriptions, timestamps, etc.
8. Only then implement SQL DDL and ETL mappings.

The chatbot should actively flag an issue if it affects many of these layers, but otherwise avoid reopening settled conceptual questions.

## Practical immediate direction

It is reasonable to proceed with **streaming/importing the external databases into source/raw tables now**, provided the source layer preserves the original records, IDs, names, and relevant attributes/provenance. Do not yet make those imported records the canonical global schema.

The next focused discussion should be about **the provenance/precedence model and the source → global catalog boundary**, then move into the actual table structures.

---

# Proposed decisions: provenance and source-to-catalog boundary

The current PostgreSQL design has one `exercises` table containing source-like metadata, user ownership, and global exercise identity. That is the wrong ownership boundary for the agent described above. The following model is the working contract for the next schema iteration.

## 1. Keep three kinds of records separate

### Source records are evidence

Each imported external record is retained as a source record. It keeps:

- the source identity (`data_source` plus the source's original record ID),
- the original name and source attributes,
- the original payload as `JSONB` (or equivalent lossless storage),
- import/batch metadata and timestamps.

Source records are never edited to make them agree with another source. If a source says `Bilateral` and another says `Unilateral`, both claims remain available for review.

Conceptual tables:

- `data_source`
- `source_import_batch`
- `source_exercise_record`

The source record may have a few extracted columns for operational querying, but its raw payload remains authoritative evidence for that source.

### Global exercises are curated application knowledge

`global_exercise` is our own stable identity, not a copied source row. It contains only fields with a clear application purpose:

- canonical display name,
- optional short description,
- measurement type (`reps`, `duration`, or `either`),
- curated movement type (`push`, `pull`, `other`, or unknown),
- curated body-region/category values,
- curated equipment values,
- curated exercise-level laterality/capability,
- lifecycle/status and timestamps.

Detailed source disagreements, media links, and anatomy claims remain attached through source records or explicit catalog relationship tables. A source record can map to zero, one, or several global exercises while it is being reviewed; a global exercise can have many source records.

Conceptual tables:

- `global_exercise`
- `global_exercise_alias`
- `global_exercise_source_map`
- controlled vocabulary tables and relationship tables only where filtering or matching requires them.

The source map records mapping status, confidence, and review metadata. It does not imply that every source attribute was accepted into the global catalog.

### User exercises are the user's vocabulary

`user_exercise` stores the exercise identity the user actually uses:

- `user_id`,
- user-facing name,
- measurement type when explicitly established by the user,
- user-owned laterality/execution capability when explicitly established,
- optional notes/status.

It may have no global match. It must not copy global metadata into user-owned columns merely to make reads convenient.

Matching belongs in a separate relationship, such as `user_exercise_global_match`, with confidence, method, status, timestamps, and review history. This permits a match to be replaced without rewriting the user's name or workout history.

## 2. Provenance and precedence

For the first implementation, use explicit ownership boundaries rather than a generic polymorphic fact table:

1. Values in `user_exercise` or a workout record that the user explicitly provided are **user facts**.
2. Values curated on `global_exercise` are **global knowledge**.
3. Values produced by parsing or matching are **system interpretation** and must carry confidence/status and parser or model version where practical.
4. Raw source values are **source evidence**, not effective user or global facts.

Effective display values follow this order:

```text
explicit user fact > confirmed system interpretation > curated global knowledge > unknown
```

The system must not write a global value into a user-fact column just because the global match is confident. If a derived value is materialized for performance, store it in a separate enrichment/result record with its origin and version so it can be recomputed.

## 3. Historical records keep the user-facing identity stable

The workout hierarchy should be:

```text
workout_session -> workout_exercise -> workout_set
```

`workout_exercise` points to `user_exercise`, not directly to `global_exercise`. A global match can change later without changing what the user logged. A set stores nullable reps/duration/load values, set order, per-side/per-limb scope, execution details, and scoped notes. Unknown is represented by `NULL`; zero is only stored when the user actually reported zero.

Parser output and corrections should be tracked as interpretation/revision metadata rather than overwriting the raw transcript. A later correction may supersede a parsed value while preserving the original parse and its provenance.

## 4. Immediate implementation boundary

Before adding workout parsing, replace the current direct load path:

```text
exercise_records_clean.json -> exercises
```

with:

```text
source record JSON -> source_exercise_record -> reviewed global_exercise mapping
```

The existing staged JSON is suitable as an imported source payload, but its numeric `exercise_id` must be treated as a source-local ID, not as a global or user exercise ID. The loader should therefore record the source name and import batch, preserve the full record, and avoid inserting source rows into the user-facing exercise vocabulary.

The next DDL should implement these boundaries while retaining the old tables only through an intentional migration or explicitly documented compatibility layer. Do not add more global attributes to the current `exercises` table.

---

# Human-readable schema draft

This is the conceptual schema to review before writing PostgreSQL DDL. It names the proposed tables and fields, but intentionally leaves out SQL types, indexes, and database-specific syntax.

## Relationship overview

```text
data_source
        ↓
source_import_batch
        ↓
source_exercise_record ──< global_exercise_source_map >── global_exercise
                                                                                                                             ↓
                                                                                                         global_exercise_alias

users ──< user_exercise ──< user_exercise_global_match >── global_exercise
    │              │
    │              └──< workout_exercise ──< workout_set
    │
    └──< workout_session ──< workout_exercise
```

The arrows represent one-to-many relationships. A workout exercise belongs to one session and refers to the user's exercise vocabulary. The global catalog is connected through matching/enrichment relationships, not by replacing the user's exercise identity.

## 1. `users`

Represents an application user.

Fields:

- `id`
- `username` or other login identifier
- `created_at`
- `status` (optional; for active/deactivated users)

## 2. `data_source`

Represents an external provider or dataset, such as a named exercise database or a manually maintained import source.

Fields:

- `id`
- `name`
- `source_kind` (external dataset, manual, internal, etc.)
- `version` or source release identifier (optional)
- `homepage_url` (optional)
- `created_at`

The source is identified separately from an import run because the same source can be imported more than once.

## 3. `source_import_batch`

Represents one ingestion of a source into the system.

Fields:

- `id`
- `data_source_id`
- `started_at`
- `completed_at` (nullable while running)
- `status` (running, completed, failed, partial)
- `source_version` or supplied file/version identifier (optional)
- `source_uri` or file reference (optional)
- `record_count` (optional)
- `error_summary` (optional)

This allows the system to know when and how a source record entered the database without overwriting an earlier import.

## 4. `source_exercise_record`

Stores one exercise record exactly as supplied by one external source and import batch.

Fields:

- `id`
- `data_source_id`
- `source_import_batch_id`
- `source_record_id` — the original ID from that source, stored as text so different sources can use different ID formats
- `source_name` — the original exercise name
- `raw_payload` — the complete original record
- `normalized_name` (optional; for matching/search only, never a replacement for `source_name`)
- `created_at`

Important uniqueness rule: the same `source_record_id` is unique within a source and import identity, not globally. The raw payload is retained even if extracted fields or catalog mappings change later.

## 5. `global_exercise`

Represents a curated exercise identity in the application's global catalog. It is created and maintained by the application, not copied blindly from a source.

Fields:

- `id`
- `canonical_name`
- `description` (optional)
- `measurement_type` — `reps`, `duration`, or `either`
- `movement_type` — `push`, `pull`, `other`, or unknown
- `body_region` (optional)
- `equipment` (optional)
- `laterality` — exercise identity/capability, not the laterality of one performed set
- `status` — active, provisional, deprecated, or merged
- `created_at`
- `updated_at`

Only fields needed for matching, filtering, enrichment, and future analysis belong here. Detailed source-specific anatomy, biomechanics, and media remain in source records unless deliberately accepted into a separate curated relationship or attribute table.

## 6. `global_exercise_alias`

Stores names that may refer to a global exercise.

Fields:

- `id`
- `global_exercise_id`
- `alias`
- `locale` (optional)
- `alias_kind` — alternate name, abbreviation, translation, slang, or source term
- `confidence` (optional)
- `created_at`

Aliases support matching without changing the canonical display name.

## 7. `global_exercise_source_map`

Connects a source record to the global exercise that the application believes it represents.

Fields:

- `id`
- `source_exercise_record_id`
- `global_exercise_id`
- `mapping_status` — proposed, confirmed, rejected, or needs review
- `confidence` (nullable until scored)
- `mapping_method` — manual, rule, similarity, model, or other
- `reviewed_by` (optional)
- `reviewed_at` (optional)
- `notes` (optional)
- `created_at`
- `updated_at`

The relationship carries the uncertainty and review history. It prevents a questionable source-to-catalog match from masquerading as canonical data.

## 8. `user_exercise`

Represents one exercise in one user's vocabulary. This is the identity used when recording workouts.

Fields:

- `id`
- `user_id`
- `name`
- `measurement_type` — nullable when not established; otherwise `reps`, `duration`, or `either`
- `laterality` — nullable user fact about the exercise's identity/capability
- `notes` (optional)
- `status` — active, archived, or merged
- `created_at`
- `updated_at`

The user name remains intact even when a global match is added, removed, or changed. User-specific body part, movement type, and equipment should only be added here when the user explicitly establishes them; otherwise they are effective enrichment, not user facts.

## 9. `user_exercise_global_match`

Connects a user's exercise vocabulary entry to a possible global exercise.

Fields:

- `id`
- `user_exercise_id`
- `global_exercise_id`
- `match_status` — proposed, confirmed, rejected, or needs review
- `confidence` (nullable)
- `match_method` — manual, alias, rule, similarity, model, or other
- `is_current`
- `created_at`
- `ended_at` (nullable)
- `notes` (optional)

This is history, not merely a nullable foreign key. A previous match can be retained when a better match replaces it.

## 10. `user_exercise_enrichment`

Stores system-produced effective attributes for a user's exercise when they are useful to materialize or audit.

Fields:

- `id`
- `user_exercise_id`
- `attribute_name`
- `attribute_value`
- `value_kind` — text, number, boolean, or structured value
- `origin_kind` — global catalog, system inference, or confirmed user interpretation
- `origin_reference` (optional; such as a global exercise or parse result ID)
- `confidence` (optional)
- `status` — proposed, confirmed, superseded, or rejected
- `parser_or_model_version` (optional)
- `created_at`
- `superseded_at` (nullable)

This table is optional for the first read path if effective values can be computed from the current match. It becomes valuable when enrichment needs review, caching, or reproducibility. It must never silently overwrite the user exercise's explicit fields.

## 11. `workout_session`

Represents one workout event and preserves the original user input.

Fields:

- `id`
- `user_id`
- `occurred_at`
- `session_name` (optional)
- `raw_input_text` (nullable)
- `raw_audio_uri` (nullable)
- `notes` (optional)
- `parse_status` — unparsed, parsed, needs review, confirmed, or failed
- `parser_version` (optional)
- `created_at`
- `updated_at`

`raw_input_text` is evidence and is not replaced when parsing or correction occurs.

## 12. `workout_exercise`

Represents one exercise occurrence within a workout session.

Fields:

- `id`
- `workout_session_id`
- `user_exercise_id`
- `order_in_session`
- `notes` (optional)
- `created_at`

The separate occurrence row allows exercise-level notes and ordering without repeating the user exercise definition. It also gives parsing and correction workflows a natural scope.

## 13. `workout_set`

Represents one performed set, including incomplete or partially known information.

Fields:

- `id`
- `workout_exercise_id`
- `set_order`
- `reps` (nullable)
- `duration_seconds` (nullable)
- `load_value` (nullable)
- `load_unit` (nullable; for example kilograms, pounds, or bodyweight)
- `rep_scope` — total, per-side, per-limb, alternating, or unknown
- `side` (nullable; left, right, bilateral, or alternating when explicitly known)
- `rest_after_seconds` (nullable)
- `execution_details` (optional structured data)
- `notes` (optional)
- `raw_fragment` (optional; the source phrase for this set)
- `created_at`

Null means the value was not known or not stated. It must not be converted to zero. `rep_scope` describes how the reps were performed; it does not redefine the identity of the exercise. `load_value` and `load_unit` remain separate so bodyweight, external load, and future units are not conflated.

## 14. `workout_parse_revision` and `workout_parse_value`

These tables preserve parser output and later corrections without destroying the original interpretation.

### `workout_parse_revision`

Fields:

- `id`
- `workout_session_id`
- `revision_number`
- `parser_version`
- `status` — generated, superseded, confirmed, or rejected
- `created_at`
- `created_by` (optional)
- `notes` (optional)

### `workout_parse_value`

Stores an interpreted value from a revision at a defined scope.

Fields:

- `id`
- `workout_parse_revision_id`
- `target_type` — session, workout exercise, or set
- `target_id`
- `field_name`
- `value`
- `confidence` (optional)
- `origin` — parser, user correction, or manual entry
- `created_at`

These records make it possible to answer both “what did the parser first conclude?” and “what is the currently confirmed value?” A future DDL may use scoped foreign keys or separate tables if strict referential integrity is required; the conceptual requirement is that revisions remain auditable.

## Integrity rules to carry into the DDL

- A source record cannot be identified by its source-local ID alone.
- A workout session belongs to one user.
- A workout exercise belongs to one session and one user exercise.
- Set order is positive and stable within its workout exercise; session order is represented at the workout-exercise level.
- Reps and duration are nullable and non-negative.
- A set should not silently contain both meaningful reps and meaningful duration when the exercise's measurement type disallows that combination.
- Load is nullable; zero is a real reported value, not the default for unknown.
- Effective enriched values must be traceable to their origin and version when materialized.
- Historical workout rows must continue to resolve to the same user exercise even if global mappings change.
- Source payloads and raw workout input are append-preserving evidence.

## Deliberately deferred from the first DDL

- Full anatomical taxonomy and muscle relationship tables.
- A universal polymorphic fact/provenance table.
- Automatic merging of global exercises.
- Copying all source attributes into curated global columns.
- Detailed correction workflows for every individual field.

These can be added after the basic ownership boundaries and ingestion path are tested.
