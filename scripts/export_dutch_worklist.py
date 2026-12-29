"""Export all 13,279 live production questions into a compact Dutch + Dutch A2 translation worklist."""

from __future__ import annotations

import json
import math
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH

OUT_DIR = PROJECT_ROOT / "data" / "dutch_translate"
OUT_PATH = OUT_DIR / "worklist.json"
CHUNK_SIZE = 50


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DEFAULT_DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT
            id, boundary_tier, primary_category, dynamic_mode,
            text_en, follow_up_en, twist_variant_en,
            dynamic_text_en, choice_prompt_en, choice_options_en
        FROM questions
        WHERE status = 'production'
        ORDER BY id ASC
        """
    ).fetchall()
    conn.close()

    items: list[dict] = []
    stats = {"total": len(rows), "with_fu": 0, "with_tw": 0, "with_dyn": 0, "with_choice": 0}
    for r in rows:
        fu = (r["follow_up_en"] or "").strip()
        tw = (r["twist_variant_en"] or "").strip()
        dyn = (r["dynamic_text_en"] or "").strip()
        dm = (r["dynamic_mode"] or "").strip()
        cp = (r["choice_prompt_en"] or "").strip()
        co_raw = r["choice_options_en"] or "[]"
        co = json.loads(co_raw) if isinstance(co_raw, str) else list(co_raw)
        co = [str(x).strip() for x in co if str(x).strip()]

        if fu:
            stats["with_fu"] += 1
        if tw:
            stats["with_tw"] += 1
        if dm and dyn:
            stats["with_dyn"] += 1
        if cp and co:
            stats["with_choice"] += 1

        entry: dict = {
            "id": r["id"],
            "t": r["boundary_tier"].replace("tier_", "T")[:2],
            "en": r["text_en"].strip(),
        }
        if fu:
            entry["fu"] = fu
        if tw:
            entry["tw"] = tw
        if dm and dyn:
            entry["dm"] = dm
            entry["dyn"] = dyn
        if cp and co:
            entry["cp"] = cp
            entry["co"] = co
        items.append(entry)

    total_chunks = math.ceil(len(items) / CHUNK_SIZE)
    payload = {"chunk_size": CHUNK_SIZE, "total_chunks": total_chunks, "stats": stats, "items": items}
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"out": str(OUT_PATH), "size_bytes": OUT_PATH.stat().st_size, "total_chunks": total_chunks, **stats}, indent=2))


if __name__ == "__main__":
    main()
