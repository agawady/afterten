"""Step 4: Back up live DB, save confirmed silly/cringe cards to standalone side SQLite DB, quarantine in engine.sqlite, rebuild FTS/clusters."""

from __future__ import annotations

import json
import shutil
import sqlite3
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH
from question_engine.db import Database, utcnow_iso

AUDIT_DIR = PROJECT_ROOT / "data" / "silly_audit"
S1_DIR = AUDIT_DIR / "stage1"
S2_DIR = AUDIT_DIR / "stage2"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_silly_quarantine.sqlite"
SIDE_DB_PATH = PROJECT_ROOT / "data" / "quarantined_silly_questions.sqlite"
REPORT_PATH = AUDIT_DIR / "quarantine_report.json"
SAMPLES_MD_PATH = AUDIT_DIR / "quarantined_samples.md"

USER_ANCHOR_PATTERNS = [
    ("pettiest_punish", "pettiest way you've punished a friend"),
    ("tax_bracket", "same tax bracket"),
    ("holding_hands", "all holding hands right now"),
]


def main() -> None:
    dry_run = "--dry-run" in sys.argv

    # Load Stage 1 reasons
    s1_map: dict[str, dict] = {}
    for f in sorted(S1_DIR.glob("chunk_*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for fl in d.get("flagged", []):
            s1_map[fl["id"]] = fl

    # Load Stage 2 verdicts
    s2_map: dict[str, dict] = {}
    for f in sorted(S2_DIR.glob("judge_*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for dec in d.get("decisions", []):
            s2_map[dec["id"]] = dec

    confirmed_ids = [qid for qid, dec in s2_map.items() if dec.get("verdict") == "CONFIRM_QUARANTINE"]
    rescued_ids = [qid for qid, dec in s2_map.items() if dec.get("verdict") == "RESCUE_KEEP"]

    print(f"Stage 1 unique flagged: {len(s1_map)} | Stage 2 reviewed: {len(s2_map)}")
    print(f"Confirmed quarantine: {len(confirmed_ids)} | Rescued keep: {len(rescued_ids)}")

    # Safety guardrail check
    db = Database(DEFAULT_DB_PATH)
    with db.connect() as conn:
        before_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        anchor_hits = {}
        for label, needle in USER_ANCHOR_PATTERNS:
            row = conn.execute(
                "SELECT id, text_en, text_ar FROM questions WHERE status='production' AND LOWER(text_en) LIKE ?",
                (f"%{needle}%",),
            ).fetchone()
            if row:
                anchor_hits[label] = {
                    "id": row["id"],
                    "text_en": row["text_en"],
                    "in_s1": row["id"] in s1_map,
                    "s2_verdict": s2_map.get(row["id"], {}).get("verdict", "NOT_REVIEWED"),
                }

    pct = len(confirmed_ids) * 100.0 / max(1, before_total)
    print(f"Quarantine share of live DB: {pct:.2f}% ({len(confirmed_ids)}/{before_total})")
    print("User anchor cards check:", json.dumps(anchor_hits, ensure_ascii=False, indent=2))

    if dry_run:
        print("DRY RUN complete — no DB mutated.")
        return

    if pct > 35.0:
        print("ABORTING: quarantine share exceeds 35% safety cap. Hand back for review.")
        sys.exit(2)

    # Backup live DB before mutation
    shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
    print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")

    now = utcnow_iso()
    # Fetch full rows for confirmed quarantined IDs
    confirmed_set = set(confirmed_ids)
    with db.connect() as conn:
        before_by_tier = {
            r["boundary_tier"]: r["c"]
            for r in conn.execute("SELECT boundary_tier, COUNT(*) c FROM questions WHERE status='production' GROUP BY boundary_tier").fetchall()
        }
        all_prod = [dict(r) for r in conn.execute("SELECT * FROM questions WHERE status='production'").fetchall()]

    to_quarantine = [r for r in all_prod if r["id"] in confirmed_set]
    col_names = list(all_prod[0].keys()) if all_prod else []

    # Build standalone side SQLite database
    if SIDE_DB_PATH.exists():
        SIDE_DB_PATH.unlink()
    side = sqlite3.connect(str(SIDE_DB_PATH))
    col_defs = ", ".join(f'"{c}" {"INTEGER" if c.startswith("score_") or c in ("is_theme_sprinkle","est_discussion_mins","quality_score","playtest_engagement_score","originality_score","translation_quality_score","arabic_naturalness_score","rewrite_cycles","retranslation_cycles") else "TEXT"}' for c in col_names)
    side.execute(
        f"""
        CREATE TABLE quarantined_questions (
            {col_defs},
            quarantine_reason_code TEXT NOT NULL,
            stage1_reason TEXT NOT NULL,
            stage2_judge_note TEXT NOT NULL,
            quarantined_at TEXT NOT NULL,
            PRIMARY KEY (id)
        )
        """
    )
    insert_cols = col_names + ["quarantine_reason_code", "stage1_reason", "stage2_judge_note", "quarantined_at"]
    placeholders = ", ".join("?" for _ in insert_cols)
    quoted_cols = ", ".join(f'"{c}"' for c in insert_cols)

    reason_counts: Counter[str] = Counter()
    domain_counts: Counter[str] = Counter()
    tier_counts: Counter[str] = Counter()
    samples_by_reason: dict[str, list[dict]] = {}

    for row in to_quarantine:
        qid = row["id"]
        s1 = s1_map.get(qid, {})
        s2 = s2_map.get(qid, {})
        rcode = s2.get("final_reason_code") or s1.get("reason_code") or "cringe_weird_filler"
        s1_reason = str(s1.get("reason", ""))
        s2_note = str(s2.get("judge_note", ""))
        vals = [row[c] for c in col_names] + [rcode, s1_reason, s2_note, now]
        side.execute(f"INSERT INTO quarantined_questions ({quoted_cols}) VALUES ({placeholders})", vals)

        reason_counts[rcode] += 1
        domain_counts[row["source_domain"]] += 1
        tier_counts[row["boundary_tier"]] += 1
        bucket = samples_by_reason.setdefault(rcode, [])
        if len(bucket) < 8:
            bucket.append({
                "tier": row["boundary_tier"],
                "dom": row["source_domain"],
                "q": row["quality_score"],
                "en": row["text_en"],
                "ar": row["text_ar"],
                "note": s2_note or s1_reason,
            })

    side.executescript(
        """
        CREATE INDEX idx_qq_reason ON quarantined_questions(quarantine_reason_code);
        CREATE INDEX idx_qq_tier ON quarantined_questions(boundary_tier);
        CREATE INDEX idx_qq_domain ON quarantined_questions(source_domain);
        CREATE VIEW v_by_reason_code AS SELECT quarantine_reason_code, COUNT(*) AS cnt FROM quarantined_questions GROUP BY quarantine_reason_code ORDER BY cnt DESC;
        CREATE VIEW v_by_tier AS SELECT boundary_tier, COUNT(*) AS cnt FROM quarantined_questions GROUP BY boundary_tier ORDER BY boundary_tier;
        CREATE VIEW v_by_domain AS SELECT source_domain, COUNT(*) AS cnt FROM quarantined_questions GROUP BY source_domain ORDER BY cnt DESC;
        """
    )
    side.commit()
    side_count = side.execute("SELECT COUNT(*) FROM quarantined_questions").fetchone()[0]
    side.close()
    print(f"Created side DB -> {SIDE_DB_PATH} ({side_count} rows, {SIDE_DB_PATH.stat().st_size:,} bytes)")

    # Update live engine.sqlite safely
    with db.connect() as conn:
        for row in to_quarantine:
            qid = row["id"]
            s1 = s1_map.get(qid, {})
            s2 = s2_map.get(qid, {})
            rcode = s2.get("final_reason_code") or s1.get("reason_code") or "cringe_weird_filler"
            s2_note = str(s2.get("judge_note", ""))[:220]
            conn.execute(
                "UPDATE questions SET status='quarantined_silly', rejection_reason=?, updated_at=? WHERE id=?",
                (f"{rcode}: {s2_note}", now, qid),
            )
            db.append_critique(conn, qid, {"agent": "silly_audit_s2_judge", "action": "quarantined_silly", "reason_code": rcode, "note": s2_note})

    rebuild_stats = db.rebuild_all_fts_and_clusters()

    with db.connect() as conn:
        after_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        after_by_tier = {
            r["boundary_tier"]: r["c"]
            for r in conn.execute("SELECT boundary_tier, COUNT(*) c FROM questions WHERE status='production' GROUP BY boundary_tier").fetchall()
        }
        invariants = {
            "json_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%{\"%' OR text_ar LIKE '%{\"%')").fetchone()[0],
            "none_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(TRIM(COALESCE(follow_up_en,''))) IN ('none','n/a','null') OR LOWER(TRIM(COALESCE(twist_variant_en,''))) IN ('none','n/a','null'))").fetchone()[0],
            "esc_quote_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%\\\"%' OR text_ar LIKE '%\\\"%')").fetchone()[0],
            "untagged_pointing": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(text_en) LIKE '%who in this room%' OR text_ar LIKE '%من في هذه الجلسة%') AND group_formats NOT LIKE '%point_at_someone%'").fetchone()[0],
        }
        anchor_live_status = {
            label: conn.execute("SELECT status FROM questions WHERE id=?", (info["id"],)).fetchone()[0]
            for label, info in anchor_hits.items()
        }

    # Export browsable Markdown summary
    md_lines = [
        "# Quarantined Silly / Off-Vibe Questions Summary",
        "",
        f"- **Side DB:** `{SIDE_DB_PATH}` ({side_count:,} questions)",
        f"- **Live Production Before:** `{before_total:,}` → **After:** `{after_total:,}` (`-{side_count:,}`)",
        "",
        "## Breakdown by Reason Code",
        "",
    ]
    for rc, cnt in reason_counts.most_common():
        md_lines.append(f"- `{rc}`: **{cnt:,}**")
    md_lines.extend(["", "## Sample Quarantined Cards by Reason", ""])
    for rc, items in samples_by_reason.items():
        md_lines.append(f"### `{rc}` ({reason_counts[rc]:,})")
        for it in items[:5]:
            md_lines.append(f"- **[{it['tier']} | {it['dom']} | q={it['q']}]** {it['en']}")
            md_lines.append(f"  - AR: {it['ar']}")
            md_lines.append(f"  - Note: {it['note']}")
        md_lines.append("")
    SAMPLES_MD_PATH.write_text("\n".join(md_lines), encoding="utf-8")

    report = {
        "before_total": before_total,
        "after_total": after_total,
        "stage1_unique_flagged": len(s1_map),
        "stage2_reviewed": len(s2_map),
        "stage2_rescued": len(rescued_ids),
        "quarantined_total": side_count,
        "quarantine_pct": round(side_count * 100.0 / max(1, before_total), 2),
        "before_by_tier": before_by_tier,
        "after_by_tier": after_by_tier,
        "quarantined_by_tier": dict(tier_counts),
        "by_reason_code": dict(reason_counts.most_common()),
        "top_offending_domains": dict(domain_counts.most_common(15)),
        "anchor_live_status": anchor_live_status,
        "rebuild_stats": rebuild_stats,
        "invariants": invariants,
        "samples_by_reason": samples_by_reason,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== QUARANTINE COMPLETE ===")
    print(f"Live Production: {before_total} -> {after_total} (quarantined={side_count}, {report['quarantine_pct']}%)")
    print(f"By reason: {dict(reason_counts.most_common())}")
    print(f"By tier removed: {dict(tier_counts)}")
    print(f"Top domains removed: {dict(domain_counts.most_common(10))}")
    print(f"Anchor cards final status: {anchor_live_status}")
    print(f"Invariants: {invariants}")


if __name__ == "__main__":
    main()
