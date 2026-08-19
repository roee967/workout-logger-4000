from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from openpyxl import load_workbook

WORKBOOK_PATH = Path(r"C:\Users\roeed\Desktop\RD\AI_JOURNEY\workout_logger\exercise_db.xlsx")
STAGING_DIR = Path(r"C:\Users\roeed\Desktop\RD\AI_JOURNEY\workout_logger\staging")
OUTPUT_PATH = STAGING_DIR / "exercise_records_clean.json"


def clean_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        return text if text else None
    return str(value).strip() or None


def clean_list(values: Iterable[str | None]) -> list[str]:
    cleaned: list[str] = []
    for v in values:
        text = clean_text(v)
        if text and text not in cleaned:
            cleaned.append(text)
    return cleaned


def get_cell(ws: Any, cell_ref: str) -> Any:
    return ws[cell_ref]


def get_hyperlink_url(cell: Any) -> str | None:
    try:
        href = getattr(cell, "hyperlink", None)
        if href:
            target = getattr(href, "target", None) or getattr(href, "url", None)
            if target:
                return str(target).strip() or None
    except Exception:
        pass

    value = cell.value if cell is not None else None
    text = clean_text(value)
    if text and (text.startswith("http://") or text.startswith("https://")):
        return text
    return None


def main() -> None:
    STAGING_DIR.mkdir(exist_ok=True)
    wb = load_workbook(WORKBOOK_PATH, data_only=True)
    ws = wb["Exercises"]

    records: list[dict[str, Any]] = []
    row_num = 17
    exercise_id = 1

    while row_num <= ws.max_row:
        canonical_cell = get_cell(ws, f"B{row_num}")
        canonical_name = clean_text(canonical_cell.value)
        if not canonical_name:
            row_num += 1
            continue

        demo_cell = get_cell(ws, f"C{row_num}")
        explanation_cell = get_cell(ws, f"D{row_num}")

        rec = {
            "exercise_id": exercise_id,
            "canonical_name": canonical_name,
            "demo_video_url": get_hyperlink_url(demo_cell),
            "explanation_video_url": get_hyperlink_url(explanation_cell),
            "difficulty_level": clean_text(get_cell(ws, f"E{row_num}").value),
            "primary_muscle_group": clean_text(get_cell(ws, f"F{row_num}").value),
            "prime_mover_muscle": clean_text(get_cell(ws, f"G{row_num}").value),
            "secondary_muscles": clean_list([
                get_cell(ws, f"H{row_num}").value,
                get_cell(ws, f"I{row_num}").value,
            ]),
            "equipment": clean_text(get_cell(ws, f"J{row_num}").value),
            "body_region": clean_text(get_cell(ws, f"AB{row_num}").value),
            "force_type": clean_text(get_cell(ws, f"AC{row_num}").value),
            "laterality": clean_text(get_cell(ws, f"AE{row_num}").value),
            "biomechanics_profile": {
                "grip": clean_text(get_cell(ws, f"Q{row_num}").value),
                "posture": clean_text(get_cell(ws, f"N{row_num}").value),
                "single_or_double_arm": clean_text(get_cell(ws, f"O{row_num}").value),
                "foot_elevation": clean_text(get_cell(ws, f"T{row_num}").value),
                "movement_patterns": clean_list([
                    get_cell(ws, f"V{row_num}").value,
                    get_cell(ws, f"W{row_num}").value,
                    get_cell(ws, f"X{row_num}").value,
                ]),
                "planes_of_motion": clean_list([
                    get_cell(ws, f"Y{row_num}").value,
                    get_cell(ws, f"Z{row_num}").value,
                    get_cell(ws, f"AA{row_num}").value,
                ]),
                "mechanics": clean_text(get_cell(ws, f"AD{row_num}").value),
            },
        }

        records.append(rec)
        exercise_id += 1
        row_num += 1

    OUTPUT_PATH.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"records_extracted={len(records)}")
    print(f"output_file={OUTPUT_PATH}")
    print(json.dumps(records[:2], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
