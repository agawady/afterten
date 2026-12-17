"""Cherry-pick the best non-safety-regressing Pro pilot improvements onto post-Flash engine.sqlite."""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from question_engine.audit.exporter import export_all_deliverables  # noqa: E402
from question_engine.config import (  # noqa: E402
    BOUNDARY_TIER_RANK,
    BOUNDARY_TIERS,
    DEFAULT_DB_PATH,
    PRIMARY_CATEGORIES,
    SAFE_ONLY_TAGS,
)
from question_engine.db import Database  # noqa: E402

AUDIT_DIR = PROJECT_ROOT / "data" / "hybrid_audit"
PILOT_BATCHES_PATH = AUDIT_DIR / "pro_pilot_10pct_batches.json"
PRO_DECISIONS_PATH = AUDIT_DIR / "stage2_pro_pilot_10pct.json"
MERGE_REPORT_PATH = AUDIT_DIR / "pro_cherrypick_report.json"

POINTING_RE = re.compile(
    r"(who in this room|who here|who at this table|point at|point to the person|"
    r"من في هذه الجلسة|من في هذه الغرفة|يشير إليك بإصبعه)",
    re.I,
)
NONE_LITERALS = {"none", "n/a", "na", "null", "nil", "لا يوجد", "لا شيء", "لايوجد", "none.", "n/a."}
JSON_TOKENS = ("{", "}", "action:", '""', "],", "[{")
TEXT_FIELDS = (
    "text_en",
    "text_ar",
    "follow_up_en",
    "follow_up_ar",
    "twist_variant_en",
    "twist_variant_ar",
)


def _clean_opt(val: object) -> str:
    s = str(val or "").strip()
    if s.lower() in NONE_LITERALS:
        return ""
    return s


def _has_json_leak(s: str) -> bool:
    return any(tok in s for tok in JSON_TOKENS)


def main() -> None:
    pilot_raw = json.loads(PILOT_BATCHES_PATH.read_text(encoding="utf-8"))
    reasons_by_id = {
        c["id"]: c.get("reasons", [])
        for b in pilot_raw["batches"]
        for c in b
    }
    pro_raw = json.loads(PRO_DECISIONS_PATH.read_text(encoding="utf-8"))
    decisions = pro_raw.get("decisions", [])

    conn = sqlite3.connect(str(DEFAULT_DB_PATH))
    conn.row_factory = sqlite3.Row
    now = datetime.now(timezone.utc).isoformat()

    prod = {
        r["id"]: dict(r)
        for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()
    }

    stats: Counter[str] = Counter()
    examples: list[dict] = []

    for dec in decisions:
        qid = dec.get("id")
        if not qid or qid not in prod or dec.get("action") != "update":
            continue
        row = prod[qid]
        updates: dict[str, object] = {}
        reasons = reasons_by_id.get(qid, [])

        # 1. Safety-first tier check: only accept strictly stricter tier, or mild T5 downgrade
        curr_tier = row["boundary_tier"]
        pro_tier = dec.get("boundary_tier")
        if pro_tier in BOUNDARY_TIERS and pro_tier != curr_tier:
            curr_rank = BOUNDARY_TIER_RANK[curr_tier]
            pro_rank = BOUNDARY_TIER_RANK[pro_tier]
            allow_tier = (pro_rank > curr_rank) or (
                curr_tier == "tier_5_no_limits" and "tier5_gross_or_mild" in reasons and pro_rank < curr_rank
            )
            if allow_tier:
                updates["boundary_tier"] = pro_tier
                row["boundary_tier"] = pro_tier
                stats["stricter_or_mild_tier_upgrades"] += 1
                if pro_tier in ("tier_4_spicy_deep", "tier_5_no_limits"):
                    vibes = json.loads(row.get("vibe_tags") or "[]")
                    clean_vibes = [v for v in vibes if v not in SAFE_ONLY_TAGS and v != "cool_casual"]
                    if pro_tier == "tier_5_no_limits" and "no_limits" not in clean_vibes:
                        clean_vibes.append("no_limits")
                    if clean_vibes != vibes:
                        updates["vibe_tags"] = json.dumps(clean_vibes, ensure_ascii=False)
                    rels = json.loads(row.get("relationship_tiers") or "[]")
                    clean_rels = [r for r in rels if r not in ("strangers", "coworkers", "new_acquaintances")]
                    if not clean_rels:
                        clean_rels = ["close_friends", "best_friends"]
                    if clean_rels != rels:
                        updates["relationship_tiers"] = json.dumps(clean_rels, ensure_ascii=False)
                    spi = int(row.get("score_spice_unfiltered") or 0)
                    if pro_tier == "tier_4_spicy_deep" and spi < 68:
                        updates["score_spice_unfiltered"] = 70
                    elif pro_tier == "tier_5_no_limits" and spi < 85:
                        updates["score_spice_unfiltered"] = 86

        # 2. Category upgrade
        pro_cat = dec.get("primary_category")
        if pro_cat in PRIMARY_CATEGORIES and pro_cat != row["primary_category"]:
            if not (row["boundary_tier"] in ("tier_4_spicy_deep", "tier_5_no_limits") and pro_cat == "icebreaker"):
                updates["primary_category"] = pro_cat
                row["primary_category"] = pro_cat
                stats["category_upgrades"] += 1

        # 3. Superior bilingual EN/AR text rewrites (non-pointing, leak-free)
        text_changed = False
        for f in ("text_en", "text_ar"):
            val = dec.get(f)
            if val is not None:
                val = str(val).strip()
                if val and not _has_json_leak(val) and val != (row.get(f) or ""):
                    updates[f] = val
                    row[f] = val
                    text_changed = True

        for en_f, ar_f in (("follow_up_en", "follow_up_ar"), ("twist_variant_en", "twist_variant_ar")):
            en_val = _clean_opt(dec.get(en_f)) if dec.get(en_f) is not None else None
            ar_val = _clean_opt(dec.get(ar_f)) if dec.get(ar_f) is not None else None
            if en_val and _has_json_leak(en_val):
                en_val = None
            if ar_val and _has_json_leak(ar_val):
                ar_val = None
            # Reject rewrites that re-introduce pointing phrases when clearing pointing tags
            if dec.get("clear_pointing_tag"):
                if en_val and POINTING_RE.search(en_val):
                    en_val = None
                if ar_val and POINTING_RE.search(ar_val):
                    ar_val = None
            # Apply paired updates when Pro gave non-empty clean rewrites
            if en_val and ar_val and (en_val != (row.get(en_f) or "") or ar_val != (row.get(ar_f) or "")):
                updates[en_f] = en_val
                updates[ar_f] = ar_val
                row[en_f] = en_val
                row[ar_f] = ar_val
                text_changed = True

        if text_changed:
            stats["text_upgrades"] += 1

        # 4. Pointing tag invariant check
        full_txt = " ".join(str(row.get(f) or "") for f in TEXT_FIELDS)
        has_pointing = bool(POINTING_RE.search(full_txt))
        gf = json.loads(row.get("group_formats") or "[]")
        if dec.get("clear_pointing_tag") and not has_pointing and "point_at_someone" in gf:
            new_gf = [g for g in gf if g != "point_at_someone"]
            if "everyone_answers" not in new_gf:
                new_gf.append("everyone_answers")
            updates["group_formats"] = json.dumps(new_gf, ensure_ascii=False)
            stats["pointing_cleared"] += 1
        elif has_pointing and "point_at_someone" not in gf:
            new_gf = [g for g in gf if g != "1_on_1"] + ["point_at_someone"]
            updates["group_formats"] = json.dumps(new_gf, ensure_ascii=False)

        if updates:
            updates["updated_at"] = now
            cols_sql = ", ".join(f"{k} = ?" for k in updates.keys())
            conn.execute(f"UPDATE questions SET {cols_sql} WHERE id = ?", [*updates.values(), qid])
            stats["cards_merged"] += 1
            if len(examples) < 10:
                examples.append({"id": qid, "fields": sorted(k for k in updates if k != "updated_at")})

    conn.commit()

    # Assert post-merge invariants across all production rows
    final_rows = [dict(r) for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()]
    conn.close()

    json_leaks = 0
    none_leaks = 0
    untagged_pointing = 0
    for r in final_rows:
        for f in TEXT_FIELDS:
            v = str(r.get(f) or "").strip()
            if _has_json_leak(v):
                json_leaks += 1
            if v.lower() in NONE_LITERALS:
                none_leaks += 1
        full_txt = " ".join(str(r.get(f) or "") for f in TEXT_FIELDS)
        if POINTING_RE.search(full_txt) and "point_at_someone" not in json.loads(r.get("group_formats") or "[]"):
            untagged_pointing += 1

    assert json_leaks == 0, f"json_leaks={json_leaks}"
    assert none_leaks == 0, f"none_leaks={none_leaks}"
    assert untagged_pointing == 0, f"untagged_pointing={untagged_pointing}"

    print("=== PRO CHERRY-PICK MERGE SUMMARY ===")
    print("Stats:", dict(stats))
    print(f"Final production count: {len(final_rows):,}")
    print(f"Post-merge invariants -> json_leaks={json_leaks}, none_leaks={none_leaks}, untagged_pointing={untagged_pointing}")

    MERGE_REPORT_PATH.write_text(
        json.dumps({"stats": dict(stats), "final_production_count": len(final_rows), "examples": examples}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Re-exporting deliverables...")
    export_all_deliverables(Database(DEFAULT_DB_PATH))
    print("Deliverables export complete.")


if __name__ == "__main__":
    main()
