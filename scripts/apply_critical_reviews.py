"""Apply ONLY Pro-Critic-verified changes from all 106 reviews to `data/engine.sqlite`."""

from __future__ import annotations

import json
import re
import shutil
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
    SLIDER_AXES,
)
from question_engine.db import Database  # noqa: E402

CRIT_DIR = PROJECT_ROOT / "data" / "critical_review"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_106_reviews.sqlite"
PROPOSALS_PATH = CRIT_DIR / "proposals_batches.json"
VERDICTS_PATH = CRIT_DIR / "critic_verdicts.json"
GOLD_PATH = CRIT_DIR / "gold_picks_all.json"
REPORT_PATH = CRIT_DIR / "final_apply_report.json"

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
OPTIONAL_FIELDS = ("follow_up_en", "follow_up_ar", "twist_variant_en", "twist_variant_ar")
SLIDER_SET = set(SLIDER_AXES)
APPLY_KEYS = (
    "text_en",
    "text_ar",
    "follow_up_en",
    "follow_up_ar",
    "twist_variant_en",
    "twist_variant_ar",
    "boundary_tier",
    "primary_category",
    "score_updates",
)


def _clean_text(val: object, optional: bool = False) -> str:
    s = str(val or "").strip().replace('\\"', '"')
    if optional and s.lower() in NONE_LITERALS:
        return ""
    return s


def _has_json_leak(s: str) -> bool:
    return any(tok in s for tok in JSON_TOKENS)


def main() -> None:
    if not BACKUP_PATH.exists():
        shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
        print(f"Created backup: {BACKUP_PATH}")
    else:
        print(f"Using existing backup: {BACKUP_PATH}")

    prop_raw = json.loads(PROPOSALS_PATH.read_text(encoding="utf-8"))
    proposals = {p["id"]: p for b in prop_raw["batches"] for p in b}
    verdicts_raw = json.loads(VERDICTS_PATH.read_text(encoding="utf-8"))
    verdicts = {v["id"]: v for v in verdicts_raw["verdicts"]}
    gold_picks = set(json.loads(GOLD_PATH.read_text(encoding="utf-8")))

    conn = sqlite3.connect(str(DEFAULT_DB_PATH))
    conn.row_factory = sqlite3.Row
    now = datetime.now(timezone.utc).isoformat()

    rows = {
        r["id"]: dict(r)
        for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()
    }

    stats: Counter[str] = Counter()
    rescued_deletes: list[dict] = []
    approved_deletes: list[dict] = []
    fixed_examples: list[dict] = []
    rejected_examples: list[dict] = []
    approved_examples: list[dict] = []

    for qid, prop in proposals.items():
        if qid not in rows:
            continue
        v = verdicts.get(qid)
        if not v:
            continue

        row = rows[qid]
        vd = v["verdict"]
        orig_action = prop["action"]
        eff_action = v.get("override_action") or orig_action

        if vd == "REJECT_PROPOSAL":
            stats["verdict_rejected_proposal"] += 1
            if orig_action == "DELETE":
                stats["deletes_rescued_untouched"] += 1
                if len(rescued_deletes) < 12:
                    rescued_deletes.append({
                        "batch": prop["batch_number"],
                        "id": qid,
                        "text_en": row["text_en"],
                        "chatbot_reason": prop["reason"][:160],
                        "critic_reason": v["critic_reason"][:200],
                        "saved_as": "kept_untouched",
                    })
            elif len(rejected_examples) < 10:
                rejected_examples.append({
                    "batch": prop["batch_number"],
                    "action": orig_action,
                    "id": qid,
                    "text_en": row["text_en"],
                    "chatbot_reason": prop["reason"][:140],
                    "critic_reason": v["critic_reason"][:180],
                })
            continue

        if vd == "APPROVE_WITH_FIX":
            stats["verdict_approved_with_fix"] += 1
            critic_overrides = {k: v[k] for k in APPLY_KEYS if k in v and v[k] is not None}
            if orig_action == "DELETE" and eff_action != "DELETE":
                fields = critic_overrides
                stats["deletes_rescued_by_fix"] += 1
                if len(rescued_deletes) < 12:
                    rescued_deletes.append({
                        "batch": prop["batch_number"],
                        "id": qid,
                        "text_en": row["text_en"],
                        "chatbot_reason": prop["reason"][:160],
                        "critic_reason": v["critic_reason"][:200],
                        "saved_as": eff_action,
                    })
            else:
                fields = {**prop.get("proposed_fields", {}), **critic_overrides}
                if len(fixed_examples) < 10:
                    fixed_examples.append({
                        "batch": prop["batch_number"],
                        "action": eff_action,
                        "id": qid,
                        "text_en": row["text_en"][:100],
                        "critic_reason": v["critic_reason"][:200],
                    })
        else:
            stats["verdict_approved"] += 1
            fields = dict(prop.get("proposed_fields", {}))

        # Execute effective action
        if eff_action == "DELETE":
            conn.execute(
                "UPDATE questions SET status = 'rejected', updated_at = ? WHERE id = ?",
                (now, qid),
            )
            stats["applied_deleted"] += 1
            row["_deleted"] = True
            if len(approved_deletes) < 12:
                approved_deletes.append({
                    "batch": prop["batch_number"],
                    "id": qid,
                    "text_en": row["text_en"],
                    "critic_reason": v["critic_reason"][:180],
                })
            continue

        updates: dict[str, object] = {}

        if eff_action == "TAG_POINTING":
            gf = json.loads(row.get("group_formats") or "[]")
            new_gf = [g for g in gf if g != "1_on_1"]
            if "point_at_someone" not in new_gf:
                new_gf.append("point_at_someone")
            if new_gf != gf:
                updates["group_formats"] = json.dumps(new_gf, ensure_ascii=False)
                row["group_formats"] = updates["group_formats"]
                stats["applied_tag_pointing"] += 1

        # Text fields
        for f in TEXT_FIELDS:
            if f in fields and fields[f] is not None:
                is_opt = f in OPTIONAL_FIELDS
                val = _clean_text(fields[f], optional=is_opt)
                if not is_opt and (not val or _has_json_leak(val)):
                    continue
                if is_opt and _has_json_leak(val):
                    val = ""
                if val != (row.get(f) or ""):
                    updates[f] = val
                    row[f] = val

        # Boundary tier + strict purity invariants
        new_tier = fields.get("boundary_tier")
        if isinstance(new_tier, str) and new_tier in BOUNDARY_TIERS and new_tier != row["boundary_tier"]:
            old_tier = row["boundary_tier"]
            updates["boundary_tier"] = new_tier
            row["boundary_tier"] = new_tier
            stats["applied_retier"] += 1

            vibes = json.loads(row.get("vibe_tags") or "[]")
            rels = json.loads(row.get("relationship_tiers") or "[]")
            spi = int(row.get("score_spice_unfiltered") or 0)

            if new_tier in ("tier_4_spicy_deep", "tier_5_no_limits"):
                clean_vibes = [x for x in vibes if x not in SAFE_ONLY_TAGS and x != "cool_casual"]
                if new_tier == "tier_5_no_limits" and "no_limits" not in clean_vibes:
                    clean_vibes.append("no_limits")
                if clean_vibes != vibes:
                    updates["vibe_tags"] = json.dumps(clean_vibes, ensure_ascii=False)
                    row["vibe_tags"] = updates["vibe_tags"]
                clean_rels = [x for x in rels if x not in ("strangers", "coworkers", "new_acquaintances")]
                if not clean_rels:
                    clean_rels = ["close_friends", "best_friends"]
                if clean_rels != rels:
                    updates["relationship_tiers"] = json.dumps(clean_rels, ensure_ascii=False)
                    row["relationship_tiers"] = updates["relationship_tiers"]
                if row["primary_category"] == "icebreaker" and "primary_category" not in fields:
                    updates["primary_category"] = "spicy_unfiltered"
                    row["primary_category"] = "spicy_unfiltered"
                if new_tier == "tier_5_no_limits" and spi < 80:
                    updates["score_spice_unfiltered"] = 85
                    row["score_spice_unfiltered"] = 85
            elif new_tier in ("tier_1_universal_safe", "tier_2_casual_candid"):
                clean_vibes = [x for x in vibes if x not in HIGH_SPICE_TAGS and x != "inner_circle_only"]
                if clean_vibes != vibes:
                    updates["vibe_tags"] = json.dumps(clean_vibes, ensure_ascii=False)
                    row["vibe_tags"] = updates["vibe_tags"]
                if new_tier == "tier_1_universal_safe" and spi > 25:
                    updates["score_spice_unfiltered"] = 12
                elif new_tier == "tier_2_casual_candid" and spi > 45:
                    updates["score_spice_unfiltered"] = 30

        # Primary category
        new_cat = fields.get("primary_category")
        if isinstance(new_cat, str) and new_cat in PRIMARY_CATEGORIES and new_cat != row["primary_category"]:
            if not (row["boundary_tier"] in ("tier_4_spicy_deep", "tier_5_no_limits") and new_cat == "icebreaker"):
                updates["primary_category"] = new_cat
                row["primary_category"] = new_cat
                stats["applied_recategorize"] += 1

        # Score updates (strictly clamped 0..100)
        sc = fields.get("score_updates")
        if isinstance(sc, dict):
            for k, val in sc.items():
                if k in SLIDER_SET:
                    try:
                        clamped = max(0, min(100, int(round(float(val)))))
                    except Exception:
                        continue
                    if clamped != int(row.get(k) or 0):
                        updates[k] = clamped
                        row[k] = clamped

        if updates:
            updates["updated_at"] = now
            cols_sql = ", ".join(f"{k} = ?" for k in updates.keys())
            conn.execute(f"UPDATE questions SET {cols_sql} WHERE id = ?", [*updates.values(), qid])
            stats["applied_cards_updated"] += 1
            if vd == "APPROVE" and len(approved_examples) < 8:
                approved_examples.append({
                    "batch": prop["batch_number"],
                    "action": eff_action,
                    "id": qid,
                    "text_en": row["text_en"][:100],
                    "reason": prop["reason"][:160],
                })

    # Global micro-cleanups + gold_picks quality boost across ALL remaining production rows
    prod_after = [
        dict(r)
        for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()
    ]
    for r in prod_after:
        qid = r["id"]
        fix: dict[str, object] = {}

        # Replace escaped \" globally & sanitize optional literals / json leaks
        for f in TEXT_FIELDS:
            val = str(r.get(f) or "")
            new_val = val.replace('\\"', '"')
            if f in OPTIONAL_FIELDS:
                s = new_val.strip()
                if s.lower() in NONE_LITERALS or _has_json_leak(s):
                    new_val = ""
                else:
                    new_val = s
            if new_val != val:
                fix[f] = new_val
                r[f] = new_val

        # Sync point_at_someone tag bidirectionally (add if pointing text present; strip stray if absent)
        full_txt = " ".join(str(r.get(f) or "") for f in TEXT_FIELDS)
        has_pt = bool(POINTING_RE.search(full_txt))
        gf = json.loads(r.get("group_formats") or "[]")
        if has_pt and ("point_at_someone" not in gf or "1_on_1" in gf):
            new_gf = [g for g in gf if g != "1_on_1"]
            if "point_at_someone" not in new_gf:
                new_gf.append("point_at_someone")
            fix["group_formats"] = json.dumps(new_gf, ensure_ascii=False)
            stats["global_pointing_added"] += 1
        elif not has_pt and "point_at_someone" in gf:
            new_gf = [g for g in gf if g != "point_at_someone"]
            if "everyone_answers" not in new_gf:
                new_gf.append("everyone_answers")
            fix["group_formats"] = json.dumps(new_gf, ensure_ascii=False)
            stats["global_stray_pointing_stripped"] += 1

        # Gentle gold_picks boost so verified standout cards rank earlier in decks
        if qid in gold_picks:
            qs = int(r.get("quality_score") or 85)
            new_qs = min(99, max(qs, 96))
            if new_qs > qs:
                fix["quality_score"] = new_qs
            stats["gold_picks_boosted"] += 1

        if fix:
            fix["updated_at"] = now
            cols_sql = ", ".join(f"{k} = ?" for k in fix.keys())
            conn.execute(f"UPDATE questions SET {cols_sql} WHERE id = ?", [*fix.values(), qid])
            if any(k in TEXT_FIELDS for k in fix):
                stats["global_escaped_quote_or_clean_cards"] += 1

    conn.commit()

    # Strict post-apply invariants
    final_rows = [
        dict(r)
        for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()
    ]
    conn.close()

    json_leaks = 0
    none_leaks = 0
    esc_quote_leaks = 0
    untagged_pointing = 0
    tier_counts: Counter[str] = Counter()

    for r in final_rows:
        tier_counts[r["boundary_tier"]] += 1
        for f in TEXT_FIELDS:
            v = str(r.get(f) or "")
            if _has_json_leak(v):
                json_leaks += 1
            if v.strip().lower() in NONE_LITERALS:
                none_leaks += 1
            if '\\"' in v:
                esc_quote_leaks += 1
        full_txt = " ".join(str(r.get(f) or "") for f in TEXT_FIELDS)
        if POINTING_RE.search(full_txt) and "point_at_someone" not in json.loads(r.get("group_formats") or "[]"):
            untagged_pointing += 1

    print("=== CRITICAL 106-BATCH APPLY SUMMARY ===")
    print("Stats:", dict(sorted(stats.items())))
    print(f"Final production count: {len(final_rows):,}")
    print("Tier breakdown:", dict(sorted(tier_counts.items())))
    print(
        f"Invariants -> json_leaks={json_leaks}, none_leaks={none_leaks}, "
        f"esc_quote_leaks={esc_quote_leaks}, untagged_pointing={untagged_pointing}"
    )

    assert json_leaks == 0, f"json_leaks={json_leaks}"
    assert none_leaks == 0, f"none_leaks={none_leaks}"
    assert esc_quote_leaks == 0, f"esc_quote_leaks={esc_quote_leaks}"
    assert untagged_pointing == 0, f"untagged_pointing={untagged_pointing}"

    REPORT_PATH.write_text(
        json.dumps(
            {
                "stats": dict(sorted(stats.items())),
                "final_production_count": len(final_rows),
                "tier_breakdown": dict(sorted(tier_counts.items())),
                "invariants": {
                    "json_leaks": json_leaks,
                    "none_leaks": none_leaks,
                    "esc_quote_leaks": esc_quote_leaks,
                    "untagged_pointing": untagged_pointing,
                },
                "rescued_deletes": rescued_deletes,
                "approved_deletes": approved_deletes,
                "fixed_examples": fixed_examples,
                "rejected_examples": rejected_examples,
                "approved_examples": approved_examples,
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
