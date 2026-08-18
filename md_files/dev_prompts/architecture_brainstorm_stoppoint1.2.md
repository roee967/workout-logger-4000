# Architectural Summary & Project Roadmap: Fitness Logging App

## 1. Resolved Decisions — Task 1: Database Schema (PostgreSQL)

### A. Exercise Hierarchy, Metadata Strategy & Dataset Integration
* **Canonical Distinction:** Movement variations differing by angle, equipment, or execution (e.g., "Incline Dumbbell Press" vs. "Flat Dumbbell Press") exist as separate canonical rows in the `exercises` table.
* **Family Grouping:** Variations belong to a broader parent row via `exercise_families` (e.g., family: "Dumbbell Press").
* **Top-Level UI Filter Columns:** High-utility attributes frequently queried, filtered, or sorted in the UI exist as top-level indexed columns: `equipment`, `body_region`, `primary_muscle_group`, `laterality`, `force_type`, and `difficulty_level`.
* **Anatomical Mapping:** Uses both high-level categories (`primary_muscle_group`) and exact anatomical targets (`prime_mover_muscle`, `secondary_muscles TEXT[]`) to support precise muscle analytics and slang resolution.
* **Semantic Parsing Metadata (`biomechanics_profile JSONB`):** Fine-grained execution parameters (`grip`, `posture`, `load_position`, `planes_of_motion`, `movement_patterns`, `foot_elevation`) are stored in a `JSONB` object. This provides full semantic context to the LLM matching engine without cluttering the schema with 20+ sparse columns.
* **Media Links:** Includes direct URL storage (`demo_video_url`, `explanation_video_url`) for short/in-depth YouTube guides.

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
* Migration strategy and Python script to clean, transform, and stream the `.xlsx` exercise dataset into the master `exercises` table (mapping headers to canonical columns, arrays, and `biomechanics_profile`).

### Task 4: Hybrid Exercise Matching & Parsing Engine
* Structured prompt design for Pydantic JSON extraction (`qwen2.5:3b`).
* Scoring pipeline combining Levenshtein distance (`RapidFuzz`) and vector embeddings (`bge-small-en-v1.5` / `text-embedding-3-small`).
* Boundary threshold execution: Score $\ge 0.85$ (Auto-map), $0.65 \le \text{Score} < 0.85$ (User confirmation), Score $< 0.65$ (Custom candidate).

### Task 5: Analytics & Progressive Overload Engine
* Queries for historical set performance, volume calculation across exercise families, and automated fatigue/drop-off notes.