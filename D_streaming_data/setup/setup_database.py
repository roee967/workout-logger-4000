"""Provision logger1_db and apply its idempotent schema; never drops data."""

from __future__ import annotations

from pathlib import Path

import psycopg
from psycopg import sql

from D_streaming_data.db import (
    DATABASE_NAME,
    DEFAULT_USER_ID,
    DEFAULT_USERNAME,
    database_url,
)

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


def setup_database() -> None:
    with psycopg.connect(database_url(None), autocommit=True) as admin:
        exists = admin.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (DATABASE_NAME,),
        ).fetchone()
        if exists is None:
            admin.execute(
                sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DATABASE_NAME))
            )

    schema_statements = [
        statement.strip()
        for statement in SCHEMA_FILE.read_text(encoding="utf-8").split(";")
        if statement.strip()
    ]
    with psycopg.connect(database_url(DATABASE_NAME)) as connection:
        with connection.cursor() as cursor:
            for statement in schema_statements:
                cursor.execute(statement)
            cursor.execute(
                """
                INSERT INTO public.users (id, username)
                VALUES (%s, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                (DEFAULT_USER_ID, DEFAULT_USERNAME),
            )


if __name__ == "__main__":
    setup_database()
