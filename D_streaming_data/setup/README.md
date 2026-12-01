# PostgreSQL schema setup

`setup_database.py` connects to the PostgreSQL server configured by
`SQL_SERVER_URL` in the project-root `.env` and applies `schema.sql` to the
existing `logger1_db`. Runtime code does not call this setup script.

Run from the repository root with the project's Python environment:

```powershell
python -m D_streaming_data.setup.setup_database
```

The script creates `logger1_db` only if it is missing, uses idempotent table
and index creation, and never drops existing databases or data. Re-run it
after schema updates; it adds the `pipeline_errors` table to the existing
database without deleting existing data.
