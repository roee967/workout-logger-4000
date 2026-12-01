# PostgreSQL data layer

`db.py` connects to the existing `logger1_db` database using `SQL_SERVER_URL`
from the project `.env`. Runtime code does not create, drop, or migrate the
database.

`loader.py` owns the persistence operations:

- creates pipeline runs and tracks A/B/C stage status;
- labels audio and text workout sources separately;
- stores raw audio transcription, refined text, and the structured draft;
- records correction history and replaces the draft in one transaction;
- commits an approved draft once into workouts, exercises, and sets;
- records processing errors in `pipeline_errors`.

The schema is managed separately in `setup/schema.sql`. Rerun the setup after
schema changes to enable text-source runs. The error table is in
the same PostgreSQL database, not a separate SQLite database. For setup,
schema updates, and read-only inspection examples, see [usage.md](usage.md)
and [setup/README.md](setup/README.md).
