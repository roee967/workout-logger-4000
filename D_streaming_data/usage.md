# Database usage

## Apply the schema (only when needed)

The PostgreSQL server and URL are already configured by `SQL_SERVER_URL` in
the project `.env`. The bot does not run schema setup on startup. Run this
once for a new database, or again after a schema change:

```powershell
python -m D_streaming_data.setup.setup_database
```

This idempotently creates missing tables and indexes in the existing
`logger1_db`. The latest schema update expands the allowed `pipeline_runs`
source kinds to include `text`; it does not drop or rewrite workout data.

## What gets saved

- Sending audio or a text workout creates a run and a pending workout draft.
- A successful correction adds a before/after row to `correction_history`
  and updates that pending draft atomically.
- Tapping **Record workout** creates normalized `workouts`, `exercises`, and
  `sets` rows and marks the draft committed.
- Failed operations are written to `pipeline_errors`; A/B/C also retain their
  stage status and error details.

## Read-only checks

Run these in your PostgreSQL client connected to `logger1_db`:

```sql
SELECT run_id, status, created_at, completed_at
FROM public.pipeline_runs
ORDER BY created_at DESC
LIMIT 10;

SELECT operation, error_type, error_msg, created_at
FROM public.pipeline_errors
ORDER BY created_at DESC
LIMIT 20;

SELECT draft_id, status, updated_at
FROM public.pending_workouts
ORDER BY updated_at DESC
LIMIT 10;
```

For connection and provisioning details, see [setup/README.md](setup/README.md).
