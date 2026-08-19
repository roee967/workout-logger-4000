from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import psycopg2
from psycopg2.extras import Json

HOST = "192.168.1.172"
PORT = 5432
DBNAME = "workout_db"
USER = "agent_user"
PASSWORD = "mysecretpassword"

WORKSPACE = Path(r"C:\Users\roeed\Desktop\RD\AI_JOURNEY\workout_logger")
JSON_PATH = WORKSPACE / "staging" / "exercise_records_clean.json"

EXPECTED_TABLES = [
    "users",
    "exercise_families",
    "exercises",
    "workout_sessions",
    "logged_sets",
    "workout_templates",
    "template_items",
]

EXPECTED_COLUMNS = {
    "users": [
        "id",
        "username",
        "created_at",
    ],
    "exercise_families": [
        "id",
        "user_id",
        "name",
        "description",
        "created_at",
    ],
    "exercises": [
        "id",
        "user_id",
        "family_id",
        "canonical_name",
        "body_region",
        "primary_muscle_group",
        "equipment",
        "laterality",
        "force_type",
        "difficulty_level",
        "prime_mover_muscle",
        "secondary_muscles",
        "biomechanics_profile",
        "demo_video_url",
        "explanation_video_url",
        "is_custom",
        "created_at",
    ],
    "workout_sessions": [
        "id",
        "user_id",
        "session_name",
        "date",
        "weekday",
        "raw_input_text",
        "raw_audio_uri",
        "notes",
        "created_at",
    ],
    "logged_sets": [
        "id",
        "session_id",
        "exercise_id",
        "order_in_session",
        "superset_group_id",
        "reps",
        "weight_kg",
        "duration_seconds",
        "rest_after_seconds",
        "execution_metadata",
        "created_at",
    ],
    "workout_templates": [
        "id",
        "user_id",
        "name",
        "description",
        "created_at",
    ],
    "template_items": [
        "id",
        "template_id",
        "exercise_id",
        "target_order",
        "target_sets",
        "target_reps_range",
        "target_rest_seconds",
    ],
}


def get_db_connection():
    return psycopg2.connect(
        host=HOST,
        port=PORT,
        dbname=DBNAME,
        user=USER,
        password=PASSWORD,
    )


def verify_schema(conn):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name;"
        )
        existing_tables = {row[0] for row in cur.fetchall()}

        missing_tables = [t for t in EXPECTED_TABLES if t not in existing_tables]
        if missing_tables:
            raise RuntimeError(f"Missing expected tables: {missing_tables}")

        for table_name, expected_cols in EXPECTED_COLUMNS.items():
            cur.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name=%s ORDER BY ordinal_position;",
                (table_name,),
            )
            actual_cols = {row[0] for row in cur.fetchall()}
            missing_cols = [c for c in expected_cols if c not in actual_cols]
            if missing_cols:
                raise RuntimeError(f"Table {table_name} missing expected columns: {missing_cols}")

        print("SCHEMA VERIFIED")
        print("TABLES_FOUND:", sorted(existing_tables))


def load_stage_records() -> list[dict[str, Any]]:
    with JSON_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise TypeError("Staged JSON must be a list of records")
    return data


def insert_exercises(conn, records: list[dict[str, Any]]) -> int:
    mock_user_id = "11111111-1111-1111-1111-111111111111"
    inserted = 0

    with conn.cursor() as cur:
        for rec in records:
            bp = rec.get("biomechanics_profile") or {}
            sql = """
                INSERT INTO exercises (
                    user_id,
                    family_id,
                    canonical_name,
                    body_region,
                    primary_muscle_group,
                    equipment,
                    laterality,
                    force_type,
                    difficulty_level,
                    prime_mover_muscle,
                    secondary_muscles,
                    biomechanics_profile,
                    demo_video_url,
                    explanation_video_url,
                    is_custom,
                    created_at
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW()
                )
                ON CONFLICT (canonical_name) DO NOTHING
            """
            params = (
                mock_user_id,
                None,
                rec.get("canonical_name"),
                rec.get("body_region"),
                rec.get("primary_muscle_group"),
                rec.get("equipment"),
                rec.get("laterality"),
                rec.get("force_type"),
                rec.get("difficulty_level"),
                rec.get("prime_mover_muscle"),
                rec.get("secondary_muscles") or [],
                Json(bp),
                rec.get("demo_video_url"),
                rec.get("explanation_video_url"),
                False,
            )
            cur.execute(sql, params)
            inserted += cur.rowcount

    conn.commit()
    return inserted


def show_table_counts(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM users;")
        print("users_count:", cur.fetchone()[0])
        cur.execute("SELECT COUNT(*) FROM exercises;")
        print("exercises_count:", cur.fetchone()[0])


if __name__ == "__main__":
    conn = get_db_connection()
    try:
        verify_schema(conn)
        records = load_stage_records()
        print(f"STAGED_RECORDS_READY={len(records)}")
        inserted = insert_exercises(conn, records)
        print(f"INSERTED_RECORDS={inserted}")
        show_table_counts(conn)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}")
        raise
    finally:
        conn.close()
