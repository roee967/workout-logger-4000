-- PostgreSQL schema for workout_logger
-- Requires pgcrypto extension for gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(100) UNIQUE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO users (id, username, created_at)
VALUES (
    '11111111-1111-1111-1111-111111111111',
    'mock_user',
    NOW()
)
ON CONFLICT (username) DO NOTHING;

CREATE TABLE exercise_families (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    name VARCHAR(150) NOT NULL UNIQUE,
    description TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_exercise_families_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE exercises (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    family_id UUID NULL,
    canonical_name VARCHAR(255) NOT NULL UNIQUE,
    body_region VARCHAR(50) NULL,
    primary_muscle_group VARCHAR(100) NOT NULL,
    equipment VARCHAR(100) NULL,
    laterality VARCHAR(50) NULL,
    force_type VARCHAR(50) NULL,
    difficulty_level VARCHAR(50) NULL,
    prime_mover_muscle VARCHAR(100) NULL,
    secondary_muscles TEXT[] NOT NULL DEFAULT '{}',
    biomechanics_profile JSONB NOT NULL DEFAULT '{}',
    demo_video_url VARCHAR(500) NULL,
    explanation_video_url VARCHAR(500) NULL,
    is_custom BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_exercises_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_exercises_family
        FOREIGN KEY (family_id) REFERENCES exercise_families(id)
);

CREATE TABLE workout_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    session_name VARCHAR(150) NULL,
    date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    weekday VARCHAR NOT NULL,
    raw_input_text TEXT NULL,
    raw_audio_uri VARCHAR(500) NULL,
    notes TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_workout_sessions_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE logged_sets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL,
    exercise_id UUID NOT NULL,
    order_in_session INT NOT NULL,
    superset_group_id UUID NULL,
    reps INT NULL,
    weight_kg NUMERIC(6, 2) NULL,
    duration_seconds INT NULL,
    rest_after_seconds INT NULL,
    execution_metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_logged_sets_session
        FOREIGN KEY (session_id) REFERENCES workout_sessions(id) ON DELETE CASCADE,
    CONSTRAINT fk_logged_sets_exercise
        FOREIGN KEY (exercise_id) REFERENCES exercises(id),
    CONSTRAINT chk_logged_sets_order_positive
        CHECK (order_in_session > 0),
    CONSTRAINT chk_logged_sets_reps_positive
        CHECK (reps IS NULL OR reps >= 0),
    CONSTRAINT chk_logged_sets_weight_positive
        CHECK (weight_kg IS NULL OR weight_kg >= 0),
    CONSTRAINT chk_logged_sets_duration_positive
        CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
    CONSTRAINT chk_logged_sets_rest_positive
        CHECK (rest_after_seconds IS NULL OR rest_after_seconds >= 0)
);

CREATE TABLE workout_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    name VARCHAR(150) NOT NULL,
    description TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_workout_templates_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE template_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id UUID NOT NULL,
    exercise_id UUID NOT NULL,
    target_order INT NOT NULL,
    target_sets INT NULL,
    target_reps_range VARCHAR(50) NULL,
    target_rest_seconds INT NULL,
    CONSTRAINT fk_template_items_template
        FOREIGN KEY (template_id) REFERENCES workout_templates(id) ON DELETE CASCADE,
    CONSTRAINT fk_template_items_exercise
        FOREIGN KEY (exercise_id) REFERENCES exercises(id),
    CONSTRAINT chk_template_items_order_positive
        CHECK (target_order > 0),
    CONSTRAINT chk_template_items_target_sets_positive
        CHECK (target_sets IS NULL OR target_sets >= 1),
    CONSTRAINT chk_template_items_rest_positive
        CHECK (target_rest_seconds IS NULL OR target_rest_seconds >= 0)
);

CREATE INDEX idx_users_username
    ON users (username);

CREATE INDEX idx_exercise_families_user_id
    ON exercise_families (user_id);

CREATE INDEX idx_exercises_user_id
    ON exercises (user_id);

CREATE INDEX idx_exercises_family_id
    ON exercises (family_id);

CREATE INDEX idx_exercises_body_region
    ON exercises (body_region);

CREATE INDEX idx_exercises_primary_muscle_group
    ON exercises (primary_muscle_group);

CREATE INDEX idx_exercises_equipment
    ON exercises (equipment);

CREATE INDEX idx_workout_sessions_user_id
    ON workout_sessions (user_id);

CREATE INDEX idx_workout_templates_user_id
    ON workout_templates (user_id);

CREATE INDEX idx_logged_sets_session_id
    ON logged_sets (session_id);

CREATE INDEX idx_logged_sets_exercise_id
    ON logged_sets (exercise_id);

CREATE INDEX idx_logged_sets_order_in_session
    ON logged_sets (order_in_session);

CREATE INDEX idx_exercises_biomechanics_profile_gin
    ON exercises USING GIN (biomechanics_profile);
