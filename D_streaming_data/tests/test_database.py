from __future__ import annotations

import os
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from D_streaming_data.db import DATABASE_NAME, database_url


class DatabaseConnectionTests(unittest.TestCase):
    def test_database_url_retargets_database_and_preserves_connection_options(self) -> None:
        configured_url = (
            "postgresql://user:example-password@db.example:5432/workout_db"
            "?sslmode=require"
        )
        with (
            patch.dict(os.environ, {"SQL_SERVER_URL": configured_url}, clear=True),
            patch("D_streaming_data.db.load_dotenv"),
        ):
            target_url = database_url()

        parts = urlsplit(target_url)
        self.assertEqual(parts.path, f"/{DATABASE_NAME}")
        self.assertEqual(parts.query, "sslmode=require")
        self.assertEqual(parts.hostname, "db.example")

    def test_database_url_rejects_non_postgresql_urls(self) -> None:
        with (
            patch.dict(os.environ, {"SQL_SERVER_URL": "https://example.test/db"}, clear=True),
            patch("D_streaming_data.db.load_dotenv"),
        ):
            with self.assertRaisesRegex(ValueError, "PostgreSQL connection URL"):
                database_url()


if __name__ == "__main__":
    unittest.main()
