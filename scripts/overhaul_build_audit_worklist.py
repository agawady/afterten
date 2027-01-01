"""Phase 3 preparation: build two clean audit pools for Neon XHigh human-voice overhaul:
  - Pool A (t5):  100% of ALL remaining live Tier 5 cards (excluding Phase 1 QUARANTINE, Phase 2 ARCHIVE_DUPLICATE, and the 64 UPVOTED gold anchors)
  - Pool B (t14): ALL remaining live Tier 1-4 cards that are bloated, multi-clause, AI-slop, or from auto_* waves (>= 16 AR words, >= 19 EN words, slop regex, or auto_* wave)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH
from question_engine.db import Database

BASE = PROJECT_ROOT / "data" / "human_overhaul"

SLOP_RE = re.compile(
    r"(?:^(?:حين |عندما |في |بعد |على |بين |تحت |أثناء |لو افترضنا|افترض أن|المشجعون |يتعاطف الناس )|"
    r"وكم منه|أين ينتهي|؛|—)"
)


def _safe_list(val) -> list[str]:
    if not val:
        return []
    if isinstance(val, list):
        return [str(x) for x in val]
    try:
        parsed = json.loads(str(val))
        return [str(x) for x in parsed] if isinstance(parsed, list) else []
    except Exception:
        return []


def is_bloated_or_slop(r: dict) -> bool:
    ar = (r.get("text_ar") or "").strip()
    en = (r.get("text_en") or "").strip()
    wave = str(r.get("wave_id") or "")
    return (
        len(ar.split()) >= 16
        or len(en.split()) >= 19
        or bool(SLOP_RE.search(ar))
        or (ar.count("،") >= 2)
        or wave.startswith("auto_")
    )


def main() -> None:
    up_ids = set(json.loads((BASE / "upvoted_anchors.json").read_text(encoding="utf-8")).get("ids", []))

    p1_handled: set[str] = set()
    for f in sorted((BASE / "downvoted_verdicts").glob("chunk_*.json")):
        for d in json.loads(f.read_text(encoding="utf-8")).get("decisions", []):
            # Exclude both quarantined AND already rewritten downvoted cards from Phase 3 re-audit
            p1_handled.add(d["id"])

    p2_archived: set[str] = set()
    for f in sorted((BASE / "dup_verdicts").glob("chunk_*.json")):
        for a in json.loads(f.read_text(encoding="utf-8")).get("archives", []):
            if a.get("id") and a["id"] not in up_ids:
                p2_archived.add(a["id"])

    skip_ids = up_ids | p1_handled | p2_archived

    cols = """
        id, boundary_tier, primary_category, answer_mechanic, wave_id,
        quality_score, playtest_engagement_score, originality_score,
        translation_quality_score, arabic_naturalness_score,
        text_en, text_ar, text_nl, text_nl_a2,
        follow_up_en, follow_up_ar, follow_up_nl, follow_up_nl_a2,
        twist_variant_en, twist_variant_ar, twist_variant_nl, twist_variant_nl_a2,
        dynamic_mode, dynamic_text_en, dynamic_text_ar, dynamic_text_nl, dynamic_text_nl_a2,
        choice_prompt_en, choice_prompt_ar, choice_prompt_nl, choice_prompt_nl_a2,
        choice_options_en, choice_options_ar, choice_options_nl, choice_options_nl_a2,
        vibe_tags
    """
    db = Database(DEFAULT_DB_PATH)
    with db.connect() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                f"SELECT {cols} FROM questions WHERE status='production' ORDER BY boundary_tier DESC, LENGTH(text_ar) DESC, id ASC"
            ).fetchall()
            if r["id"] not in skip_ids
        ]

    for r in rows:
        for lc in ("vibe_tags", "choice_options_en", "choice_options_ar", "choice_options_nl", "choice_options_nl_a2"):
            r[lc] = _safe_list(r.get(lc))

    pool_t5 = [r for r in rows if r["boundary_tier"] == "tier_5_no_limits"]
    pool_t14 = [r for r in rows if r["boundary_tier"] != "tier_5_no_limits" and is_bloated_or_slop(r)]

    (BASE / "audit_pool_t5.json").write_text(
        json.dumps({"pool": "t5", "count": len(pool_t5), "cards": pool_t5}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (BASE / "audit_pool_t14.json").write_text(
        json.dumps({"pool": "t14", "count": len(pool_t14), "cards": pool_t14}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(
        json.dumps(
            {
                "protected_upvoted": len(up_ids),
                "phase1_handled": len(p1_handled),
                "phase2_archived_dups": len(p2_archived),
                "pool_t5_count": len(pool_t5),
                "pool_t14_bloated_count": len(pool_t14),
                "t14_by_tier": {
                    t: sum(1 for r in pool_t14 if r["boundary_tier"] == t)
                    for t in ("tier_1_universal_safe", "tier_2_casual_candid", "tier_3_bold_personal", "tier_4_spicy_deep")
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
