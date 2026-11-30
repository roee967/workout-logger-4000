# Coding Agent Prompt — Task 1: PostgreSQL Relational Database Schema

## Role & Goal
You are an expert Database Engineer. Your task is to write production-ready SQL DDL migration scripts and corresponding Pydantic schemas for a fitness logging application using PostgreSQL.

---

## Architectural Context & Rules

1. **Database Platform:** PostgreSQL (using standard UUIDs, Foreign Keys, Indexes, `TEXT[]` arrays, and `JSONB`).
2. **Naming Conventions:** `snake_case` for tables and columns. Plural names for tables.

---

## Schema Requirements

### 1. Table: `exercise_families`
- `id` (UUID, Primary Key, Default `gen_random_uuid()`)
- `name` (VARCHAR(150), Unique, Non-null) — e.g., "Dumbbell Press", "Pull-up"
- `description` (TEXT, Nullable)
- `created_at` (TIMESTAMPTZ, Default `NOW()`)

### 2. Table: `exercises`
- `id` (UUID, Primary Key, Default `gen_random_uuid()`)
- `family_id` (UUID, Foreign Key -> `exercise_families.id`, Nullable)
- `canonical_name` (VARCHAR(255), Unique, Non-null) — e.g., "Suspension Face Pull to Overhead Press"
-- Top-level UI filter columns
- `body_region` (VARCHAR(50), Nullable) — e.g., "Upper Body", "Full Body"
- `primary_muscle_group` (VARCHAR(100), Non-null) — e.g., "Shoulders", "Quadriceps"
- `equipment` (VARCHAR(100), Nullable) — e.g., "Barbell", "Suspension Trainer", "Landmine"
- `laterality` (VARCHAR(50), Nullable) — e.g., "Unilateral", "Bilateral", "Contralateral"
- `force_type` (VARCHAR(50), Nullable) — e.g., "Push", "Pull", "Push & Pull"
- `difficulty_level` (VARCHAR(50), Nullable) — e.g., "Novice", "Intermediate", "Expert"
-- Anatomical mapping
- `prime_mover_muscle` (VARCHAR(100), Nullable) — e.g., "Posterior Deltoids"
- `secondary_muscles` (TEXT[], Default '{}') — Array of anatomical muscles e.g., `['Infraspinatus', 'Teres Minor']`
-- Semantic parsing metadata
- `biomechanics_profile` (JSONB, Default '{}') — Contains structured context for LLM matching: `{"grip": "Pronated", "posture": "Standing", "load_position": "Overhead", "planes_of_motion": [...], "movement_patterns": [...]}`
-- Media links
- `demo_video_url` (VARCHAR(500), Nullable)
- `explanation_video_url` (VARCHAR(500), Nullable)
-- System flags
- `is_custom` (BOOLEAN, Default FALSE)
- `created_at` (TIMESTAMPTZ, Default `NOW()`)

### 3. Table: `workout_sessions`
- `id` (UUID, Primary Key, Default `gen_random_uuid()`)
- `session_name` (VARCHAR(150), Nullable)
- `date` (TIMESTAMPTZ, Non-null, Default NOW)
- `weekday` (VARCHAR, Non-null) -- should be automatically calculated from "date"
- `raw_input_text` (TEXT, Nullable) — Raw text/transcript input for debugging and audit
- `raw_audio_uri` (VARCHAR(500), Nullable) — Optional storage path/URI if voice logged
- `notes` (TEXT, Nullable)
- `created_at` (TIMESTAMPTZ, Default `NOW()`)

### 4. Table: `logged_sets`
- `id` (UUID, Primary Key, Default `gen_random_uuid()`)
- `session_id` (UUID, Foreign Key -> `workout_sessions.id` ON DELETE CASCADE, Non-null)
- `exercise_id` (UUID, Foreign Key -> `exercises.id`, Non-null)
- `order_in_session` (INT, Non-null) — Chronological position of the set in the workout
- `superset_group_id` (UUID, Nullable) — Groups sets executed in a circuit/superset
- `reps` (INT, Nullable) — Nullable for incomplete logs
- `weight_kg` (NUMERIC(6, 2), Nullable) — Nullable for bodyweight/incomplete logs
- `duration_seconds` (INT, Nullable) — For isometric holds or timed sets
- `rest_after_seconds` (INT, Nullable) — Rest time following this specific set
- `execution_metadata` (JSONB, Default '{}') — Flexible payload for edge-case metrics (RPE, tempo, etc.)
- `created_at` (TIMESTAMPTZ, Default `NOW()`)

### 5. Table: `workout_templates`
- `id` (UUID, Primary Key, Default `gen_random_uuid()`)
- `name` (VARCHAR(150), Non-null) — e.g., "Light Short Leg Session"
- `description` (TEXT, Nullable)
- `created_at` (TIMESTAMPTZ, Default `NOW()`)

### 6. Table: `template_items`
- `id` (UUID, Primary Key, Default `gen_random_uuid()`)
- `template_id` (UUID, Foreign Key -> `workout_templates.id` ON DELETE CASCADE, Non-null)
- `exercise_id` (UUID, Foreign Key -> `exercises.id`, Non-null)
- `target_order` (INT, Non-null)
- `target_sets` (INT, Nullable)
- `target_reps_range` (VARCHAR(50), Nullable) — e.g., "8-12"
- `target_rest_seconds` (INT, Nullable)

---

## Instructions for Output
1. Provide clean, execution-ready PostgreSQL DDL (`CREATE TABLE` statements with primary keys, foreign keys, default values, and constraint checks where appropriate).
2. Create B-Tree indexes on foreign keys (`session_id`, `exercise_id`, `family_id`), high-cardinality UI filter columns (`equipment`, `body_region`, `primary_muscle_group`), and `order_in_session` for optimized query performance.
3. Include a JSONB GIN index on `exercises.biomechanics_profile` to enable fast JSON attribute lookups.