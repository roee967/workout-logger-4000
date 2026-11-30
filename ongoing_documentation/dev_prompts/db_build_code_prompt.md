# Coding Agent Prompt — Task 1: PostgreSQL Relational Database Schema

## Role & Goal
You are an expert Database Engineer. Your task is to write production-ready SQL DDL migration scripts and corresponding Pydantic schemas for a fitness logging application using PostgreSQL.

---

## Architectural Context & Rules

1. **Database Platform:** PostgreSQL (using standard UUIDs, Foreign Keys, Indexes, and `JSONB`).
2. **Naming Conventions:** `snake_case` for tables and columns. Plural names for tables.

---

## Schema Requirements

### 1. Table: `exercise_families`
- `id` (UUID, Primary Key)
- `name` (VARCHAR, Unique, Non-null) — e.g., "Dumbbell Press", "Pull-up"
- `description` (TEXT, Nullable)
- `created_at` (TIMESTAMPTZ, Default NOW)

### 2. Table: `exercises`
- `id` (UUID, Primary Key)
- `family_id` (UUID, Foreign Key -> `exercise_families.id`, Nullable)
- `canonical_name` (VARCHAR, Unique, Non-null) — e.g., "Incline Dumbbell Press"
- `equipment` (VARCHAR, Nullable) — e.g., "dumbbell", "barbell", "cable", "bodyweight"
- `angle` (VARCHAR, Nullable) — e.g., "incline", "flat", "decline"
- `primary_muscle_group` (VARCHAR, Non-null)
- `secondary_muscle_groups` (TEXT[], Default '{}')
- `is_custom` (BOOLEAN, Default FALSE)
- `created_at` (TIMESTAMPTZ, Default NOW)

### 3. Table: `workout_sessions`
- `id` (UUID, Primary Key)
- `session_name` (VARCHAR, Nullable)
- `date` (TIMESTAMPTZ, Non-null, Default NOW)
- `weekday` (VARCHAR, Non-null)
- `raw_input_text` (TEXT, Nullable) — Raw text/transcript input for debugging and audit
- `raw_audio_uri` (VARCHAR, Nullable) — Optional storage path/URI if voice logged
- `notes` (TEXT, Nullable)
- `created_at` (TIMESTAMPTZ, Default NOW)

### 4. Table: `logged_sets`
- `id` (UUID, Primary Key)
- `session_id` (UUID, Foreign Key -> `workout_sessions.id` ON DELETE CASCADE, Non-null)
- `exercise_id` (UUID, Foreign Key -> `exercises.id`, Non-null)
- `order_in_session` (INT, Non-null) — Chronological position of the set in the workout
- `superset_group_id` (UUID, Nullable) — Groups sets executed in a circuit/superset
- `reps` (INT, Nullable) — Nullable for incomplete logs
- `weight_kg` (NUMERIC(6, 2), Nullable) — Nullable for bodyweight/incomplete logs
- `duration_seconds` (INT, Nullable) — For isometric holds or timed sets
- `rest_after_seconds` (INT, Nullable) — Rest time following this specific set
- `execution_metadata` (JSONB, Default '{}') — Flexible payload for edge-case metrics (RPE, tempo, etc.)
- `created_at` (TIMESTAMPTZ, Default NOW)

### 5. Table: `workout_templates`
- `id` (UUID, Primary Key)
- `name` (VARCHAR, Non-null) — e.g., "Light Short Leg Session"
- `description` (TEXT, Nullable)
- `created_at` (TIMESTAMPTZ, Default NOW)

### 6. Table: `template_items`
- `id` (UUID, Primary Key)
- `template_id` (UUID, Foreign Key -> `workout_templates.id` ON DELETE CASCADE, Non-null)
- `exercise_id` (UUID, Foreign Key -> `exercises.id`, Non-null)
- `target_order` (INT, Non-null)
- `target_sets` (INT, Nullable)
- `target_reps_range` (VARCHAR, Nullable) — e.g., "8-12"
- `target_rest_seconds` (INT, Nullable)

---

## Instructions for Output
1. Provide clean, execution-ready PostgreSQL DDL (`CREATE TABLE` statements with primary keys, foreign keys, default values, and appropriate index definitions).
2. Add B-Tree indexes on foreign keys (`session_id`, `exercise_id`, `family_id`) and `order_in_session` for optimized timeline reads.