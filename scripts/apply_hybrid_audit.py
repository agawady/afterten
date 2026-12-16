"""Apply validated Stage 1 + Stage 2 hybrid audit patches to `data/engine.sqlite` and rebuild deliverables."""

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
    BOUNDARY_TIERS,
    DEFAULT_DB_PATH,
    HIGH_SPICE_TAGS,
    PRIMARY_CATEGORIES,
    SAFE_ONLY_TAGS,
)
from question_engine.db import Database  # noqa: E402

AUDIT_DIR = PROJECT_ROOT / "data" / "hybrid_audit"
STAGE1_PATH = AUDIT_DIR / "stage1_deterministic_patches.json"
STAGE2_PATH = AUDIT_DIR / "stage2_ai_patches.json"
REPORT_PATH = AUDIT_DIR / "hybrid_apply_report.json"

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
    stage1 = json.loads(STAGE1_PATH.read_text(encoding="utf-8"))
    stage2_raw = json.loads(STAGE2_PATH.read_text(encoding="utf-8"))
    decisions = stage2_raw.get("decisions", [])

    conn = sqlite3.connect(str(DEFAULT_DB_PATH))
    conn.row_factory = sqlite3.Row
    now = datetime.now(timezone.utc).isoformat()

    existing = {
        r["id"]: dict(r)
        for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()
    }

    stats: Counter[str] = Counter()
    rejected_examples: list[dict] = []
    retiered_examples: list[dict] = []

    # 1. Apply Stage 1 deterministic patches
    for qid, patch in stage1.items():
        if qid not in existing:
            continue
        row = existing[qid]
        sets: list[str] = []
        params: list[object] = []
        for field in ("follow_up_en", "follow_up_ar", "twist_variant_en", "twist_variant_ar"):
            if field in patch:
                val = _clean_opt(patch[field])
                row[field] = val
                sets.append(f"{field} = ?")
                params.append(val)
        if "group_formats" in patch:
            gf_json = json.dumps(patch["group_formats"], ensure_ascii=False)
            row["group_formats"] = gf_json
            sets.append("group_formats = ?")
            params.append(gf_json)
        if sets:
            sets.append("updated_at = ?")
            params.extend([now, qid])
            conn.execute(f"UPDATE questions SET {', '.join(sets)} WHERE id = ?", params)
            stats["stage1_updated"] += 1

    # 2. Apply Stage 2 validated AI decisions
    seen_ids: set[str] = set()
    for dec in decisions:
        qid = dec.get("id")
        if not qid or qid not in existing or qid in seen_ids:
            continue
        seen_ids.add(qid)
        row = existing[qid]
        action = dec.get("action")

        if action == "reject":
            conn.execute(
                "UPDATE questions SET status = 'rejected', updated_at = ? WHERE id = ?",
                (now, qid),
            )
            stats["stage2_rejected"] += 1
            if len(rejected_examples) < 15:
                rejected_examples.append({"id": qid, "text_en": row["text_en"], "reason": dec.get("reason", "")})
            continue

        if action != "update":
            continue

        updates: dict[str, object] = {}

        # Text fields
        for field in TEXT_FIELDS:
            if field in dec and dec[field] is not None:
                val = str(dec[field]).strip()
                if field in ("text_en", "text_ar"):
                    if not val or _has_json_leak(val):
                        continue
                else:
                    val = _clean_opt(val)
                    if _has_json_leak(val):
                        val = ""
                if val != (row.get(field) or ""):
                    updates[field] = val
                    row[field] = val

        # Boundary tier + strict purity invariants
        orig_tier = row["boundary_tier"]
        new_tier = dec.get("boundary_tier")
        if new_tier in BOUNDARY_TIERS and new_tier != orig_tier:
            updates["boundary_tier"] = new_tier
            row["boundary_tier"] = new_tier
            stats["retiered"] += 1
            if len(retiered_examples) < 15:
                retiered_examples.append(
                    {"id": qid, "from": orig_tier, "to": new_tier, "text_en": row["text_en"][:90]}
                )

            vibes = json.loads(row.get("vibe_tags") or "[]")
            rels = json.loads(row.get("relationship_tiers") or "[]")
            spi = int(row.get("score_spice_unfiltered") or 0)

            if new_tier in ("tier_4_spicy_deep", "tier_5_no_limits"):
                clean_vibes = [v for v in vibes if v not in SAFE_ONLY_TAGS and v != "cool_casual"]
                if new_tier == "tier_5_no_limits" and "no_limits" not in clean_vibes:
                    clean_vibes.append("no_limits")
                if clean_vibes != vibes:
                    updates["vibe_tags"] = json.dumps(clean_vibes, ensure_ascii=False)
                clean_rels = [r for r in rels if r not in ("strangers", "coworkers", "new_acquaintances")]
                if not clean_rels:
                    clean_rels = ["close_friends", "best_friends"]
                if clean_rels != rels:
                    updates["relationship_tiers"] = json.dumps(clean_rels, ensure_ascii=False)
                if new_tier == "tier_4_spicy_deep" and spi < 68:
                    updates["score_spice_unfiltered"] = 70
                elif new_tier == "tier_5_no_limits" and spi < 85:
                    updates["score_spice_unfiltered"] = 86
                if row["primary_category"] == "icebreaker" and "primary_category" not in dec:
                    updates["primary_category"] = "spicy_unfiltered"
                    row["primary_category"] = "spicy_unfiltered"
            elif new_tier in ("tier_1_universal_safe", "tier_2_casual_candid"):
                clean_vibes = [v for v in vibes if v not in HIGH_SPICE_TAGS and v != "inner_circle_only"]
                if clean_vibes != vibes:
                    updates["vibe_tags"] = json.dumps(clean_vibes, ensure_ascii=False)
                if new_tier == "tier_1_universal_safe" and spi > 25:
                    updates["score_spice_unfiltered"] = 15
                elif new_tier == "tier_2_casual_candid" and spi > 42:
                    updates["score_spice_unfiltered"] = 30

        # Primary category
        new_cat = dec.get("primary_category")
        if new_cat in PRIMARY_CATEGORIES and new_cat != row["primary_category"]:
            if row["boundary_tier"] in ("tier_4_spicy_deep", "tier_5_no_limits") and new_cat == "icebreaker":
                pass
            else:
                updates["primary_category"] = new_cat
                row["primary_category"] = new_cat
                stats["recategorized"] += 1

        # Verify pointing tag consistency against resulting full text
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
            stats["stage2_updated"] += 1

    # 3. Final global defensive pass directly on DB rows (0 JSON leaks, 0 none literals, 0 untagged pointing)
    prod_rows = [
        dict(r)
        for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()
    ]
    for r in prod_rows:
        qid = r["id"]
        fix: dict[str, object] = {}
        for f in ("follow_up_en", "follow_up_ar", "twist_variant_en", "twist_variant_ar"):
            val = str(r.get(f) or "").strip()
            if val.lower() in NONE_LITERALS or _has_json_leak(val):
                fix[f] = ""
        full_txt = " ".join(str(fix.get(f, r.get(f)) or "") for f in TEXT_FIELDS)
        if POINTING_RE.search(full_txt):
            gf = json.loads(r.get("group_formats") or "[]")
            if "point_at_someone" not in gf or "1_on_1" in gf:
                new_gf = [g for g in gf if g != "1_on_1"]
                if "point_at_someone" not in new_gf:
                    new_gf.append("point_at_someone")
                fix["group_formats"] = json.dumps(new_gf, ensure_ascii=False)
        if fix:
            fix["updated_at"] = now
            cols_sql = ", ".join(f"{k} = ?" for k in fix.keys())
            conn.execute(f"UPDATE questions SET {cols_sql} WHERE id = ?", [*fix.values(), qid])
            stats["final_guard_fixed"] += 1

    conn.commit()

    # Post-cleanup invariant verification
    final_rows = [
        dict(r)
        for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()
    ]
    conn.close()

    json_leaks = 0
    none_leaks = 0
    untagged_pointing = 0
    tier_counts = Counter()
    for r in final_rows:
        tier_counts[r["boundary_tier"]] += 1
        for f in TEXT_FIELDS:
            v = str(r.get(f) or "").strip()
            if _has_json_leak(v):
                json_leaks += 1
            if v.lower() in NONE_LITERALS:
                none_leaks += 1
        full_txt = " ".join(str(r.get(f) or "") for f in TEXT_FIELDS)
        if POINTING_RE.search(full_txt) and "point_at_someone" not in json.loads(r.get("group_formats") or "[]"):
            untagged_pointing += 1

    print("=== APPLY SUMMARY ===")
    print("Stats:", dict(stats))
    print(f"Final production count: {len(final_rows):,}")
    print("Tier breakdown:", dict(sorted(tier_counts.items())))
    print(f"Post-check invariants -> json_leaks={json_leaks}, none_leaks={none_leaks}, untagged_pointing={untagged_pointing}")

    REPORT_PATH.write_text(
        json.dumps(
            {
                "stats": dict(stats),
                "final_production_count": len(final_rows),
                "tier_breakdown": dict(sorted(tier_counts.items())),
                "invariants": {
                    "json_leaks": json_leaks,
                    "none_leaks": none_leaks,
                    "untagged_pointing": untagged_pointing,
                },
                "rejected_examples": rejected_examples,
                "retiered_examples": retiered_examples,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("Re-exporting all deliverables...")
    export_all_deliverables(Database(DEFAULT_DB_PATH))
    print("Deliverables export complete.")


if __name__ == "__main__":
    main()
