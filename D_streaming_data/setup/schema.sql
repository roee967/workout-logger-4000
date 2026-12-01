CREATE TABLE IF NOT EXISTS public.users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.pipeline_runs (
    run_id TEXT PRIMARY KEY,
    source_kind TEXT NOT NULL CHECK (source_kind IN ('single', 'jsonl', 'text')),
    status TEXT NOT NULL CHECK (status IN ('running', 'completed', 'failed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ
);

ALTER TABLE public.pipeline_runs
    DROP CONSTRAINT IF EXISTS pipeline_runs_source_kind_check;
ALTER TABLE public.pipeline_runs
    ADD CONSTRAINT pipeline_runs_source_kind_check
    CHECK (source_kind IN ('single', 'jsonl', 'text'));

CREATE TABLE IF NOT EXISTS public.pipeline_errors (
    error_id TEXT PRIMARY KEY,
    run_id TEXT,
    draft_id TEXT,
    operation TEXT NOT NULL,
    error_type TEXT NOT NULL,
    error_msg TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.pipeline_stages (
    run_id TEXT NOT NULL REFERENCES public.pipeline_runs(run_id) ON DELETE CASCADE,
    stage TEXT NOT NULL CHECK (stage IN ('stt', 'refinement', 'structuring')),
    status TEXT NOT NULL CHECK (
        status IN ('pending', 'running', 'succeeded', 'failed', 'skipped')
    ),
    error_type TEXT,
    error_msg TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    PRIMARY KEY (run_id, stage)
);

CREATE TABLE IF NOT EXISTS public.pending_workouts (
    draft_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL UNIQUE REFERENCES public.pipeline_runs(run_id),
    telegram_chat_id BIGINT,
    telegram_msg_id BIGINT,
    bot_summary_msg_id BIGINT,
    raw_stt TEXT,
    refined_text TEXT,
    draft_json JSONB,
    status TEXT NOT NULL CHECK (
        status IN ('processing', 'pending', 'failed', 'committed')
    ),
    error_msg TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.workouts (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES public.users(id),
    source_draft_id TEXT NOT NULL UNIQUE
        REFERENCES public.pending_workouts(draft_id),
    session_date TEXT,
    session_name TEXT NOT NULL,
    session_place TEXT,
    session_template TEXT,
    session_notes TEXT,
    raw_stt TEXT NOT NULL,
    refined_text TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.exercises (
    id TEXT PRIMARY KEY,
    workout_id TEXT NOT NULL REFERENCES public.workouts(id) ON DELETE CASCADE,
    position INTEGER NOT NULL CHECK (position > 0),
    verbatim_raw_text TEXT NOT NULL,
    exercise_name TEXT NOT NULL,
    notes TEXT,
    UNIQUE (workout_id, position)
);

CREATE TABLE IF NOT EXISTS public.sets (
    id TEXT PRIMARY KEY,
    exercise_id TEXT NOT NULL REFERENCES public.exercises(id) ON DELETE CASCADE,
    position INTEGER NOT NULL CHECK (position > 0),
    rep_count INTEGER CHECK (rep_count IS NULL OR rep_count >= 0),
    duration_seconds INTEGER CHECK (
        duration_seconds IS NULL OR duration_seconds >= 0
    ),
    weight_kg DOUBLE PRECISION CHECK (weight_kg IS NULL OR weight_kg >= 0),
    UNIQUE (exercise_id, position)
);

CREATE TABLE IF NOT EXISTS public.correction_history (
    id TEXT PRIMARY KEY,
    draft_id TEXT NOT NULL REFERENCES public.pending_workouts(draft_id),
    initial_json JSONB NOT NULL,
    user_instruction TEXT NOT NULL,
    final_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_created_at
    ON public.pipeline_runs (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_pipeline_errors_created_at
    ON public.pipeline_errors (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_pipeline_errors_draft_created
    ON public.pipeline_errors (draft_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_pipeline_stages_status
    ON public.pipeline_stages (status);
CREATE INDEX IF NOT EXISTS idx_pending_workouts_status_created
    ON public.pending_workouts (status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_workouts_user_date
    ON public.workouts (user_id, session_date);
CREATE INDEX IF NOT EXISTS idx_exercises_workout
    ON public.exercises (workout_id);
CREATE INDEX IF NOT EXISTS idx_sets_exercise
    ON public.sets (exercise_id);
CREATE INDEX IF NOT EXISTS idx_correction_history_draft_created
    ON public.correction_history (draft_id, created_at DESC);
