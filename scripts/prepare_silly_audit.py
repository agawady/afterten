"""Step 1: Export all live production questions (10,479) sorted cleanly by source_domain, boundary_tier, id."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "engine.sqlite"
OUT_PATH = PROJECT_ROOT / "data" / "silly_audit" / "all_production_10479.json"


def main() -> None:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT id, boundary_tier, primary_category, source_domain, wave_id,
                   quality_score, text_en, text_ar, follow_up_en, follow_up_ar
            FROM questions
            WHERE status = 'production'
            ORDER BY source_domain ASC, boundary_tier ASC, id ASC
            """
        ).fetchall()
    ]
    conn.close()

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps({"count": len(rows), "cards": rows}, ensure_ascii=False), encoding="utf-8")
    print(f"Exported {len(rows)} live production cards -> {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
