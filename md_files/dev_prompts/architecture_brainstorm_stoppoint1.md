# Architectural Summary & Project Roadmap: Fitness Logging App

## 1. Resolved Decisions — Task 1: Database Schema (PostgreSQL)

### A. Exercise Hierarchy & Metadata Strategy
* **Canonical Distinction:** Movement variations differing by angle or equipment (e.g., "Incline Dumbbell Press" vs. "Flat Dumbbell Press") exist as separate canonical rows in the `exercises` table.
* **Family Grouping:** Variations belong to a broader parent row via `ExerciseFamily` (e.g., family: "Dumbbell Press").
* **Parsing Metadata:** Metadata fields (`angle`, `equipment`, `primary_muscle_group`) are explicitly stored on canonical rows to help the LLM parsing engine resolve ambiguous natural language inputs (e.g., filtering `family="Dumbbell Press"` + `angle!="flat"` to resolve "45 degree dumbbell press").

### B. Set Granularity & Flexible Payload
* **Core Numeric Columns:** `reps`, `weight_kg`, `duration_seconds`, and `rest_after_seconds` exist as top-level nullable fields on `logged_sets`.
* **JSONB Catch-All (`execution_metadata`):** Unstructured/edge-case set metrics (isometric holds, tempo, execution flags) are placed in a `JSONB` column. Unused JSONB payload imposes zero cost.
* **Variant Separation:** Unilateral movements or assisted variations are treated as distinct canonical exercises (e.g., "Single Leg Deadlift" or "Assisted Dips") under their respective parent families, keeping the set-level schema clean.

### C. Sequential Order & Supersets/Circuits
* **Global Order:** Every set in a session gets an `order_in_session` integer ensuring absolute chronological tracking across exercises.
* **Superset Grouping:** Sets belonging to a superset or circuit are linked via an optional `superset_group_id` (integer or UUID). Straight sets leave this field `NULL`.
* **Resting Time:** Rest between sets is modeled directly on `logged_sets` via `rest_after_seconds` (`NULL` if unspecified or not applicable).

### D. Unstructured Logs & Partial Inputs
* **Non-blocking Persistence:** All set execution metrics (`reps`, `weight_kg`, etc.) are nullable to allow incomplete user inputs (e.g., "I did pullups today") without triggering UI errors or validation blocks.
* **Raw Log Archiving:** Every `workout_sessions` entry retains `raw_input_text` (and audio file metadata/reference if voice-dictated) for debugging, regression testing, and future LLM parsing optimizations.

### E. Workout Templates vs. Executed Sessions
* **Dedicated Blueprint Tables:** `workout_templates` and `template_items` store reusable workout routines independently from historical logs.
* **Duplication & Pre-filling:** Saving an executed workout creates a blueprint entry. Loading a template generates a pre-filled `workout_session` with prescribed exercise structures and historical ghost-text targets.

---

## 2. Master Architectural Roadmap (Future Tasks)

### Task 2: Multilingual & Alias Management System
* Design of `ExerciseAliases` table for locale-specific names, slang, and transliterations (e.g., Hebrew "בנץ' פרס" mapping to "Barbell Bench Press").
* Management of system-wide vs. user-defined custom aliases.

### Task 3: Excel Data Ingestion Pipeline
* Migration strategy to parse, validate, and populate the master exercise database from external `.xlsx` source files.

### Task 4: Hybrid Exercise Matching & Parsing Engine
* Structured prompt design for Pydantic JSON extraction (`qwen2.5:3b`).
* Scoring pipeline combining Levenshtein distance (`RapidFuzz`) and vector embeddings (`bge-small-en-v1.5` / `text-embedding-3-small`).
* Boundary threshold execution: Score $\ge 0.85$ (Auto-map), $0.65 \le \text{Score} < 0.85$ (User confirmation), Score $< 0.65$ (Custom candidate).

### Task 5: Analytics & Progressive Overload Engine
* Queries for historical set performance, volume calculation across exercise families, and automated fatigue/drop-off notes.