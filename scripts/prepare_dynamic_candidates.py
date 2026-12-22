"""Step 2a: Extract all live qualifying pointing/group_dynamic cards for dynamic player-name conversion."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "engine.sqlite"
OUT_PATH = PROJECT_ROOT / "data" / "dynamic_expansion" / "existing_pointing_candidates.json"


def main() -> None:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT id, boundary_tier, primary_category, quality_score,
                   text_en, text_ar, follow_up_en, follow_up_ar
            FROM questions
            WHERE status = 'production'
              AND (
                group_formats LIKE '%point_at_someone%'
                OR LOWER(text_en) LIKE '%who in this room%'
                OR LOWER(text_en) LIKE '%who here%'
                OR LOWER(text_en) LIKE '%who at this table%'
                OR text_ar LIKE '%من في هذه الجلسة%'
                OR text_ar LIKE '%من بيننا%'
              )
            ORDER BY boundary_tier, quality_score DESC, id
            """
        ).fetchall()
    ]
    conn.close()

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps({"count": len(rows), "cards": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    by_tier = {}
    for r in rows:
        by_tier[r["boundary_tier"]] = by_tier.get(r["boundary_tier"], 0) + 1
    print(f"Extracted {len(rows)} existing pointing/dynamic candidates -> {OUT_PATH}")
    print("By tier:", by_tier)


if __name__ == "__main__":
    main()
