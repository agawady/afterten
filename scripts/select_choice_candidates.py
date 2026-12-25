"""Select smart in-place enrichment candidates for unified Guess-My-Choice (choice_predict) cards."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "engine.sqlite"
OUT_PATH = PROJECT_ROOT / "data" / "choice_enrich" / "candidates.json"

TIERS = (
    "tier_1_universal_safe",
    "tier_2_casual_candid",
    "tier_3_bold_personal",
    "tier_4_spicy_deep",
    "tier_5_no_limits",
)


def main() -> None:
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row

    selected: list[dict] = []
    seen_ids: set[str] = set()

    def add_row(r: sqlite3.Row, pool: str) -> None:
        qid = r["id"]
        if qid in seen_ids:
            return
        seen_ids.add(qid)
        selected.append(
            {
                "id": qid,
                "pool": pool,
                "boundary_tier": r["boundary_tier"],
                "primary_category": r["primary_category"],
                "answer_mechanic": r["answer_mechanic"],
                "existing_dynamic_mode": r["dynamic_mode"] or "",
                "existing_dynamic_text_en": r["dynamic_text_en"] or "",
                "existing_dynamic_text_ar": r["dynamic_text_ar"] or "",
                "text_en": r["text_en"],
                "text_ar": r["text_ar"],
                "quality_score": r["quality_score"],
            }
        )

    # Pool A: ALL existing predict1 cards (778) -> triple-mode (standard + predict1 + choice_predict)
    rows_a = conn.execute(
        """
        SELECT id, boundary_tier, primary_category, answer_mechanic, dynamic_mode,
               dynamic_text_en, dynamic_text_ar, text_en, text_ar, quality_score
        FROM questions
        WHERE status='production' AND dynamic_mode='predict1'
        ORDER BY boundary_tier, quality_score DESC, id
        """
    ).fetchall()
    for r in rows_a:
        add_row(r, "predict1_upgrade")

    # Pool B: Top 900 standard cards (180/tier) strongly suited to decision/choice framing
    # -> upgrade to triple-mode (standard + predict1 + choice_predict)
    for tier in TIERS:
        rows_b = conn.execute(
            """
            SELECT id, boundary_tier, primary_category, answer_mechanic, dynamic_mode,
                   dynamic_text_en, dynamic_text_ar, text_en, text_ar, quality_score,
                   CASE
                     WHEN LOWER(text_en) LIKE '% or %' THEN 3
                     WHEN answer_mechanic IN ('hypothetical','prediction','hot_take','philosophy') THEN 2
                     WHEN text_en LIKE '%—%' OR LOWER(text_en) LIKE 'if %' OR LOWER(text_en) LIKE 'would you%' THEN 1
                     ELSE 0
                   END AS choice_fit
            FROM questions
            WHERE status='production'
              AND dynamic_mode=''
              AND boundary_tier=?
            ORDER BY (quality_score >= 90) DESC, choice_fit DESC, quality_score DESC, id
            LIMIT 180
            """,
            (tier,),
        ).fetchall()
        for r in rows_b:
            add_row(r, "std_triple_upgrade")

    # Pool C: Top 300 multi-player dynamic cards (60/tier) -> keep existing vs2/spotlight2/rank3 & add choice_predict!
    for tier in TIERS:
        rows_c = conn.execute(
            """
            SELECT id, boundary_tier, primary_category, answer_mechanic, dynamic_mode,
                   dynamic_text_en, dynamic_text_ar, text_en, text_ar, quality_score
            FROM questions
            WHERE status='production'
              AND dynamic_mode IN ('vs2','spotlight2','rank3')
              AND boundary_tier=?
            ORDER BY quality_score DESC, id
            LIMIT 60
            """,
            (tier,),
        ).fetchall()
        for r in rows_c:
            add_row(r, "multi_triple_upgrade")

    conn.close()

    by_pool = Counter(x["pool"] for x in selected)
    by_tier = Counter(x["boundary_tier"] for x in selected)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps(
            {
                "total": len(selected),
                "by_pool": dict(sorted(by_pool.items())),
                "by_tier": dict(sorted(by_tier.items())),
                "candidates": selected,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Selected {len(selected)} unique candidates -> {OUT_PATH}")
    print(f"By pool: {dict(sorted(by_pool.items()))}")
    print(f"By tier: {dict(sorted(by_tier.items()))}")


if __name__ == "__main__":
    main()
