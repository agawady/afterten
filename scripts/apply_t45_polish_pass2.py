"""Apply Pass 2 naturalness & relatability polish safely to wave_t45_elite_expansion cards in SQLite."""

from __future__ import annotations

import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH
from question_engine.db import Database, utcnow_iso
from question_engine.embeddings import EmbeddingEngine
from question_engine.filters import extract_framing_template, normalize_whitespace, validate_record_for_production

BASE_DIR = PROJECT_ROOT / "data" / "t45_expansion"
PASS2_DIR = BASE_DIR / "pass2"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_t45_pass2.sqlite"
REPORT_PATH = BASE_DIR / "pass2_report.json"

POINTING_RE = re.compile(
    r"\b(?:who in this room|who at this table|who in the room|who here|who among us|point at|point to someone|point your finger)\b|"
    r"(?:من في هذه الجلسة|من في هذه الغرفة|من بيننا|من على هذه الطاولة|أشر إلى|أشيروا إلى)",
    re.I,
)
GROSS_RE = re.compile(
    r"\b(?:feces|poop|vomit|urine|cannibal|severed|mutilat|sulfuric acid|anus|self[- ]harm|kill yourself|commit suicide)\b|"
    r"(?:براز|قيء|بول|أكل لحوم البشر|تشويه الجسد|حمض الكبريتيك|شرج|اقتل نفسك|انتحر)",
    re.I,
)
NONE_LEAK_RE = re.compile(r"^\s*(?:none|n/a|null|nil|لا يوجد|لا شيء|غير متوفر)\s*\.?\s*$", re.I)

USER_ANCHOR_CLUSTERS = {
    "t5_money_power_power_abuse_admission",
    "t5_friendship_truths_last_straw_sentence",
    "t4_2am_vulnerability_unconditional_love_terms",
    "t5_family_baggage_dark_comedy_drop",
    "t5_mortality_dread_parent_mortality_detail",
}


def clean_str(val: object) -> str:
    if not isinstance(val, str):
        return ""
    s = val.replace('\\"', '"').replace("\\'", "'").replace("```", "").strip()
    s = normalize_whitespace(s)
    return "" if NONE_LEAK_RE.match(s) else s


def main() -> None:
    chunk_files = sorted(PASS2_DIR.glob("chunk_*.json"))
    if not chunk_files:
        raise FileNotFoundError(f"No pass2 chunk files in {PASS2_DIR}")

    decisions: dict[str, dict] = {}
    for f in chunk_files:
        data = json.loads(f.read_text(encoding="utf-8"))
        for d in data.get("decisions", []):
            decisions[str(d["id"])] = d

    print(f"Loaded {len(decisions)} Pass 2 decisions from {len(chunk_files)} chunks.")

    shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
    print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")

    db = Database(DEFAULT_DB_PATH)
    emb = EmbeddingEngine(db)
    now = utcnow_iso()

    counts: Counter[str] = Counter()
    reverted: Counter[str] = Counter()
    anchor_examples: list[dict] = []
    other_examples: list[dict] = []
    edited_en_ids: list[str] = []

    with db.connect() as conn:
        rows = [
            dict(r) for r in conn.execute(
                "SELECT * FROM questions WHERE status='production' AND wave_id='wave_t45_elite_expansion'"
            ).fetchall()
        ]
        before_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        before_t5 = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND boundary_tier='tier_5_no_limits'").fetchone()[0]
        before_t4 = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND boundary_tier='tier_4_spicy_deep'").fetchone()[0]

        for row in rows:
            qid = row["id"]
            d = decisions.get(qid)
            if not d:
                counts["missing_keep"] += 1
                continue

            action = d.get("action", "KEEP")
            if action == "KEEP":
                counts["KEEP"] += 1
                continue

            if action == "DROP":
                conn.execute(
                    "UPDATE questions SET status='rejected', rejection_reason=?, updated_at=? WHERE id=?",
                    (f"pass2_drop:{str(d.get('note', 'overdramatic_unrelatable'))[:180]}", now, qid),
                )
                db.append_critique(conn, qid, {"agent": "pro_pass2_polish", "action": "dropped", "note": str(d.get("note", ""))[:200]})
                counts["DROP"] += 1
                continue

            # EDIT
            candidate = dict(row)
            for col in ("vibe_tags", "relationship_tiers", "group_formats", "theme_flavors"):
                candidate[col] = json.loads(row[col] or "[]")

            changed_fields: list[str] = []
            for fld in ("text_en", "text_ar", "follow_up_en", "follow_up_ar", "twist_variant_en", "twist_variant_ar"):
                new_val = clean_str(d.get(fld, ""))
                if new_val and new_val != row.get(fld):
                    if fld == "text_en" and not new_val.endswith("?"):
                        new_val = new_val.rstrip(".!") + "?"
                    candidate[fld] = new_val
                    changed_fields.append(fld)

            if not changed_fields:
                counts["KEEP_noop_edit"] += 1
                continue

            all_text = " | ".join([
                candidate["text_en"], candidate["text_ar"],
                candidate.get("follow_up_en") or "", candidate.get("follow_up_ar") or "",
                candidate.get("twist_variant_en") or "", candidate.get("twist_variant_ar") or "",
            ])
            if POINTING_RE.search(all_text) or GROSS_RE.search(all_text):
                reverted["safety_regex"] += 1
                counts["KEEP_reverted"] += 1
                continue

            errs = validate_record_for_production(candidate)
            if errs:
                reverted[errs[0].split(":")[0]] += 1
                counts["KEEP_reverted"] += 1
                continue

            tpl = extract_framing_template(candidate["text_en"])
            conn.execute(
                """
                UPDATE questions
                SET text_en=?, text_ar=?, follow_up_en=?, follow_up_ar=?,
                    twist_variant_en=?, twist_variant_ar=?, framing_template=?,
                    rewrite_cycles = rewrite_cycles + 1, updated_at=?
                WHERE id=?
                """,
                (
                    candidate["text_en"], candidate["text_ar"],
                    candidate["follow_up_en"], candidate["follow_up_ar"],
                    candidate["twist_variant_en"], candidate["twist_variant_ar"],
                    tpl, now, qid,
                ),
            )
            db.append_critique(
                conn,
                qid,
                {"agent": "pro_pass2_polish", "action": "edited", "fields": changed_fields, "note": str(d.get("note", ""))[:200]},
            )
            if "text_en" in changed_fields:
                edited_en_ids.append(qid)
            counts["EDIT"] += 1

            diff_rec = {
                "cluster": row["concept_cluster_id"],
                "tier": row["boundary_tier"],
                "changed": changed_fields,
                "note": str(d.get("note", ""))[:200],
                "before_en": row["text_en"],
                "after_en": candidate["text_en"],
                "before_ar": row["text_ar"],
                "after_ar": candidate["text_ar"],
            }
            if row["concept_cluster_id"] in USER_ANCHOR_CLUSTERS:
                anchor_examples.append(diff_rec)
            elif len(other_examples) < 6 and ("text_ar" in changed_fields or "text_en" in changed_fields):
                other_examples.append(diff_rec)

    if edited_en_ids:
        emb.refresh_question_embeddings(edited_en_ids)
    rebuild_stats = db.rebuild_all_fts_and_clusters()

    with db.connect() as conn:
        after_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        after_t5 = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND boundary_tier='tier_5_no_limits'").fetchone()[0]
        after_t4 = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND boundary_tier='tier_4_spicy_deep'").fetchone()[0]
        invariants = {
            "json_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%{\"%' OR text_ar LIKE '%{\"%')").fetchone()[0],
            "none_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(TRIM(COALESCE(follow_up_en,''))) IN ('none','n/a','null') OR LOWER(TRIM(COALESCE(twist_variant_en,''))) IN ('none','n/a','null'))").fetchone()[0],
            "esc_quote_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%\\\"%' OR text_ar LIKE '%\\\"%')").fetchone()[0],
            "untagged_pointing": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(text_en) LIKE '%who in this room%' OR text_ar LIKE '%من في هذه الجلسة%') AND group_formats NOT LIKE '%point_at_someone%'").fetchone()[0],
        }

    report = {
        "counts": dict(counts),
        "reverted": dict(reverted),
        "edited_en_embeddings_refreshed": len(edited_en_ids),
        "before_total": before_total,
        "after_total": after_total,
        "before_t4": before_t4,
        "after_t4": after_t4,
        "before_t5": before_t5,
        "after_t5": after_t5,
        "rebuild_stats": rebuild_stats,
        "invariants": invariants,
        "anchor_examples": anchor_examples,
        "other_examples": other_examples,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== PASS 2 POLISH APPLIED ===")
    print(f"Counts: {dict(counts)} | Reverted: {dict(reverted)}")
    print(f"Total: {before_total} -> {after_total} | T4: {before_t4} -> {after_t4} | T5: {before_t5} -> {after_t5}")
    print(f"Embeddings refreshed: {len(edited_en_ids)}")
    print(f"Invariants: {invariants}")
    print(f"Anchor examples updated: {len(anchor_examples)}")
    print(f"Saved -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
