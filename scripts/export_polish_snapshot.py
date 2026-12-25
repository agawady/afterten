"""Export a read-only snapshot of ALL 12,705 live production cards for the natural-Arabic & anti-overdetail polish sweep."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "engine.sqlite"
OUT_PATH = PROJECT_ROOT / "data" / "polish_sweep" / "snapshot.json"


def main() -> None:
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, wave_id, boundary_tier, primary_category,
               text_en, text_ar, follow_up_ar, twist_variant_ar,
               dynamic_mode, dynamic_text_en, dynamic_text_ar,
               choice_prompt_en, choice_prompt_ar, choice_options_en, choice_options_ar
        FROM questions
        WHERE status = 'production'
        ORDER BY wave_id, boundary_tier, id
        """
    ).fetchall()
    conn.close()

    items = []
    for r in rows:
        try:
            oe = json.loads(r["choice_options_en"] or "[]")
        except Exception:
            oe = []
        try:
            oa = json.loads(r["choice_options_ar"] or "[]")
        except Exception:
            oa = []
        items.append(
            {
                "id": r["id"],
                "tier": r["boundary_tier"].replace("tier_", "T")[:2],
                "cat": r["primary_category"],
                "text_en": r["text_en"],
                "text_ar": r["text_ar"],
                "follow_up_ar": r["follow_up_ar"] or "",
                "twist_variant_ar": r["twist_variant_ar"] or "",
                "dynamic_mode": r["dynamic_mode"] or "",
                "dynamic_text_en": r["dynamic_text_en"] or "",
                "dynamic_text_ar": r["dynamic_text_ar"] or "",
                "choice_prompt_en": r["choice_prompt_en"] or "",
                "choice_prompt_ar": r["choice_prompt_ar"] or "",
                "choice_options_en": oe if isinstance(oe, list) else [],
                "choice_options_ar": oa if isinstance(oa, list) else [],
            }
        )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps({"total": len(items), "cards": items}, ensure_ascii=False), encoding="utf-8")
    print(f"Exported {len(items):,} live cards -> {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
