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
