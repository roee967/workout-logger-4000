"""PostgreSQL connection management for the runtime data layer."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit, urlunsplit

import psycopg
from dotenv import load_dotenv
from psycopg import Connection
from psycopg.rows import dict_row

DATABASE_NAME = "logger1_db"
DEFAULT_USER_ID = "default"
DEFAULT_USERNAME = "owner"
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def database_url(database_name: str | None = DATABASE_NAME) -> str:
    """Build a connection URL without exposing or changing the configured URL."""
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    configured_url = os.getenv("SQL_SERVER_URL")
    if not configured_url:
        raise RuntimeError("SQL_SERVER_URL is not set in the environment or project .env.")

    parts = urlsplit(configured_url)
    scheme = parts.scheme.split("+", maxsplit=1)[0].lower()
    if scheme not in {"postgres", "postgresql"} or not parts.netloc:
        raise ValueError("SQL_SERVER_URL must be a PostgreSQL connection URL.")

    path = parts.path
    if database_name is not None:
        path = "/" + quote(database_name, safe="")
    return urlunsplit((scheme, parts.netloc, path, parts.query, parts.fragment))


def connect(
    database_name: str = DATABASE_NAME,
) -> Connection[dict[str, Any]]:
    """Open a PostgreSQL connection with dict-shaped rows."""
    return psycopg.connect(
        database_url(database_name),
        row_factory=dict_row,
    )
