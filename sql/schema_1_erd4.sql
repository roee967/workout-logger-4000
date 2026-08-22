BEGIN;

-- 1) Drop all public tables except the preserved source table.
DO $$
DECLARE
    r RECORD;
    blocking_fks text;
BEGIN
    -- Safety guard: do not allow operations that would alter the preserved table.
    -- If the preserved table has outbound FKs to tables we plan to drop,
    -- dropping those tables would require dropping constraints on the preserved table.
    SELECT string_agg(c.conname, ', ' ORDER BY c.conname)
    INTO blocking_fks
    FROM pg_constraint c
    JOIN pg_class src ON src.oid = c.conrelid
    JOIN pg_namespace src_ns ON src_ns.oid = src.relnamespace
    JOIN pg_class tgt ON tgt.oid = c.confrelid
    JOIN pg_namespace tgt_ns ON tgt_ns.oid = tgt.relnamespace
    WHERE c.contype = 'f'
      AND src_ns.nspname = 'public'
      AND src.relname = 'source_db_strength_to_overcome'
      AND tgt_ns.nspname = 'public'
      AND tgt.relname <> 'source_db_strength_to_overcome';

    IF blocking_fks IS NOT NULL THEN
        RAISE EXCEPTION
            'Abort: preserving table source_db_strength_to_overcome has FK(s) to tables scheduled for drop: %. Remove/handle these FK(s) explicitly if you want to proceed.',
            blocking_fks;
    END IF;

    FOR r IN
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'public'
          AND tablename <> 'source_db_strength_to_overcome'
    LOOP
        EXECUTE format('DROP TABLE IF EXISTS %I.%I CASCADE', 'public', r.tablename);
    END LOOP;
END
$$;

-- 2) Recreate ERD enums from sql/erd_4.dbml.
DROP TYPE IF EXISTS measurement_type;
DROP TYPE IF EXISTS movement_type;
DROP TYPE IF EXISTS laterality_type;
DROP TYPE IF EXISTS user_exercise_status;
DROP TYPE IF EXISTS alias_kind;
DROP TYPE IF EXISTS parse_status;
DROP TYPE IF EXISTS rep_scope;
DROP TYPE IF EXISTS side;

CREATE TYPE measurement_type AS ENUM (
    'reps',
    'duration',
    'both',
    'unknown'
);

CREATE TYPE movement_type AS ENUM (
    'push',
    'pull',
    'other',
    'unknown'
);

CREATE TYPE laterality_type AS ENUM (
    'bilateral',
    'unilateral',
    'contralateral',
    'alternating',
    'left',
    'right',
    'unknown'
);

CREATE TYPE user_exercise_status AS ENUM (
    'active',
    'archived'
);

CREATE TYPE alias_kind AS ENUM (
    'alternate_name',
    'abbreviation',
    'translation',
    'slang',
    'user_term'
);

CREATE TYPE parse_status AS ENUM (
    'unparsed',
    'parsed',
    'needs_review',
    'confirmed',
    'failed'
);

CREATE TYPE rep_scope AS ENUM (
    'total',
    'per_side',
    'per_limb',
    'alternating',
    'unknown'
);

CREATE TYPE side AS ENUM (
    'left',
    'right',
    'bilateral',
    'alternating'
);

-- 3) Recreate ERD tables.
CREATE TABLE users (
    id uuid PRIMARY KEY,
    username varchar(100) NOT NULL UNIQUE,
    user_status varchar(30) NOT NULL DEFAULT 'active',
    created_at timestamptz NOT NULL
);

CREATE TABLE global_exercise (
    id uuid PRIMARY KEY,
    canonical_name varchar(255) NOT NULL UNIQUE,
    description text,
    measurement_type measurement_type NOT NULL,
    movement_type movement_type NOT NULL,
    body_region varchar(100),
    equipment varchar(100),
    laterality laterality_type NOT NULL,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL
);

CREATE TABLE global_exercise_alias (
    id uuid PRIMARY KEY,
    global_exercise_id uuid NOT NULL,
    alias varchar(255) NOT NULL,
    locale varchar(20),
    alias_kind alias_kind NOT NULL,
    created_at timestamptz NOT NULL,
    CONSTRAINT uq_global_exercise_alias UNIQUE (global_exercise_id, alias, locale)
);

CREATE TABLE user_exercise (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL,
    global_exercise_id uuid,
    name varchar(255) NOT NULL,
    measurement_type measurement_type NOT NULL DEFAULT 'unknown',
    movement_type movement_type NOT NULL DEFAULT 'unknown',
    laterality laterality_type NOT NULL DEFAULT 'unknown',
    body_region varchar(100),
    equipment varchar(100),
    description text,
    notes text,
    status user_exercise_status NOT NULL DEFAULT 'active',
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL,
    CONSTRAINT uq_user_exercise_user_name UNIQUE (user_id, name)
);

CREATE TABLE user_exercise_alias (
    id uuid PRIMARY KEY,
    user_exercise_id uuid NOT NULL,
    alias varchar(255) NOT NULL,
    locale varchar(20),
    alias_kind alias_kind NOT NULL,
    is_primary boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL,
    CONSTRAINT uq_user_exercise_alias UNIQUE (user_exercise_id, alias, locale)
);

CREATE TABLE workout_session (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL,
    occurred_at timestamptz NOT NULL,
    session_name varchar(150),
    raw_input_text text,
    raw_audio_uri varchar(500),
    notes text,
    parse_status parse_status NOT NULL DEFAULT 'unparsed',
    parser_run_id uuid,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL
);

CREATE TABLE workout_exercise (
    id uuid PRIMARY KEY,
    workout_session_id uuid NOT NULL,
    user_exercise_id uuid NOT NULL,
    notes text,
    created_at timestamptz NOT NULL
);

CREATE TABLE workout_set (
    id uuid PRIMARY KEY,
    workout_exercise_id uuid NOT NULL,
    order_in_session integer NOT NULL,
    reps integer,
    duration_seconds integer,
    load_value decimal(10, 3),
    load_unit varchar(30),
    rep_scope rep_scope NOT NULL DEFAULT 'unknown',
    side side,
    rest_after_seconds integer,
    notes text,
    details_json jsonb,
    created_at timestamptz NOT NULL,
    CONSTRAINT chk_workout_set_order_positive CHECK (order_in_session > 0),
    CONSTRAINT chk_workout_set_reps_nonnegative CHECK (reps IS NULL OR reps >= 0),
    CONSTRAINT chk_workout_set_duration_nonnegative CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
    CONSTRAINT chk_workout_set_load_nonnegative CHECK (load_value IS NULL OR load_value >= 0),
    CONSTRAINT chk_workout_set_rest_nonnegative CHECK (rest_after_seconds IS NULL OR rest_after_seconds >= 0)
);

-- 4) Recreate ERD references.
ALTER TABLE global_exercise_alias
    ADD CONSTRAINT fk_global_exercise_alias_global_exercise
    FOREIGN KEY (global_exercise_id)
    REFERENCES global_exercise (id)
    ON DELETE CASCADE;

ALTER TABLE user_exercise
    ADD CONSTRAINT fk_user_exercise_user
    FOREIGN KEY (user_id)
    REFERENCES users (id)
    ON DELETE CASCADE;

ALTER TABLE user_exercise
    ADD CONSTRAINT fk_user_exercise_global_exercise
    FOREIGN KEY (global_exercise_id)
    REFERENCES global_exercise (id)
    ON DELETE SET NULL;

ALTER TABLE user_exercise_alias
    ADD CONSTRAINT fk_user_exercise_alias_user_exercise
    FOREIGN KEY (user_exercise_id)
    REFERENCES user_exercise (id)
    ON DELETE CASCADE;

ALTER TABLE workout_session
    ADD CONSTRAINT fk_workout_session_user
    FOREIGN KEY (user_id)
    REFERENCES users (id)
    ON DELETE CASCADE;

ALTER TABLE workout_exercise
    ADD CONSTRAINT fk_workout_exercise_workout_session
    FOREIGN KEY (workout_session_id)
    REFERENCES workout_session (id)
    ON DELETE CASCADE;

ALTER TABLE workout_exercise
    ADD CONSTRAINT fk_workout_exercise_user_exercise
    FOREIGN KEY (user_exercise_id)
    REFERENCES user_exercise (id)
    ON DELETE RESTRICT;

ALTER TABLE workout_set
    ADD CONSTRAINT fk_workout_set_workout_exercise
    FOREIGN KEY (workout_exercise_id)
    REFERENCES workout_exercise (id)
    ON DELETE CASCADE;

-- 5) Recreate ERD indexes.
CREATE INDEX idx_global_exercise_body_region ON global_exercise (body_region);
CREATE INDEX idx_global_exercise_movement_type ON global_exercise (movement_type);
CREATE INDEX idx_global_exercise_equipment ON global_exercise (equipment);

CREATE INDEX idx_global_exercise_alias_alias ON global_exercise_alias (alias);

CREATE INDEX idx_user_exercise_global_exercise_id ON user_exercise (global_exercise_id);
CREATE INDEX idx_user_exercise_user_id ON user_exercise (user_id);
CREATE INDEX idx_user_exercise_movement_type ON user_exercise (movement_type);
CREATE INDEX idx_user_exercise_body_region ON user_exercise (body_region);
CREATE INDEX idx_user_exercise_equipment ON user_exercise (equipment);
CREATE INDEX idx_user_exercise_status ON user_exercise (status);

CREATE INDEX idx_user_exercise_alias_alias ON user_exercise_alias (alias);

CREATE INDEX idx_workout_session_user_id ON workout_session (user_id);
CREATE INDEX idx_workout_session_occurred_at ON workout_session (occurred_at);
CREATE INDEX idx_workout_session_parse_status ON workout_session (parse_status);
CREATE INDEX idx_workout_session_parser_run_id ON workout_session (parser_run_id);

CREATE INDEX idx_workout_exercise_workout_session_id ON workout_exercise (workout_session_id);
CREATE INDEX idx_workout_exercise_user_exercise_id ON workout_exercise (user_exercise_id);

CREATE INDEX idx_workout_set_workout_exercise_id ON workout_set (workout_exercise_id);
CREATE INDEX idx_workout_set_order_in_session ON workout_set (order_in_session);

COMMIT;
