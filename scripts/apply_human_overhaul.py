"""Phase 4: Apply the full Human Voice, Clarity & Anti-Repetition Overhaul to SQLite, re-embed changed cards, run final post-rewrite hard dedupe (>= 0.80), rebuild FTS/clusters/deliverables/web/admin packs, bump ?v=, and save a rich before/after report."""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from question_engine.audit.exporter import export_all_deliverables
from question_engine.config import DEFAULT_DB_PATH
from question_engine.db import Database, utcnow_iso
from question_engine.embeddings import EmbeddingEngine
from question_engine.filters import check_arabic_antipatterns, extract_framing_template, normalize_whitespace
import build_web_data  # noqa: E402

BASE = PROJECT_ROOT / "data" / "human_overhaul"
SIDE_DB_PATH = PROJECT_ROOT / "data" / "quarantined_silly_questions.sqlite"
POST_DEDUPE_THRESHOLD = 0.80


def clean_str(v: object) -> str:
    return normalize_whitespace(str(v or "").replace('\\"', '"').replace("\\'", "'").replace("```", ""))


def norm_ph(txt: str) -> str:
    return txt.replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")


def check_ph(mode: str, txt: str) -> bool:
    if mode == "predict1":
        return "{p1}" in txt and "{p2}" not in txt and "{p3}" not in txt
    if mode in ("vs2", "spotlight2"):
        return "{p1}" in txt and "{p2}" in txt and "{p3}" not in txt
    if mode == "rank3":
        return "{p1}" in txt and "{p2}" in txt and "{p3}" in txt
    return False


def has_any_ph(txt: str) -> bool:
    return any(p in txt for p in ("{p1}", "{p2}", "{p3}"))


def mirror_quarantine_to_side_db(conn: sqlite3.Connection, row_ids: list[str], meta_map: dict[str, dict], now: str) -> int:
    if not row_ids or not SIDE_DB_PATH.exists():
        return 0
    side = sqlite3.connect(str(SIDE_DB_PATH))
    side_cols = [r[1] for r in side.execute("PRAGMA table_info(quarantined_questions)").fetchall()]
    col_sql = ", ".join(f'"{c}"' for c in side_cols)
    q_marks = ", ".join("?" for _ in side_cols)
    inserted = 0
    for i in range(0, len(row_ids), 400):
        chunk = row_ids[i : i + 400]
        ph = ",".join("?" * len(chunk))
        for er in conn.execute(f"SELECT * FROM questions WHERE id IN ({ph})", chunk).fetchall():
            d = dict(er)
            m = meta_map.get(d["id"], {})
            d["quarantine_reason_code"] = m.get("quarantine_reason_code", "ai_slop_verbose_essay")
            d["stage1_reason"] = m.get("stage1_reason", "")
            d["stage2_judge_note"] = m.get("stage2_judge_note", "")
            d["quarantined_at"] = now
            vals = [d.get(c) for c in side_cols]
            side.execute(f"INSERT OR REPLACE INTO quarantined_questions ({col_sql}) VALUES ({q_marks})", vals)
            inserted += 1
    side.commit()
    side.close()
    return inserted


def bump_cache_busters(new_total: int) -> tuple[str, str]:
    app_tag = f"{new_total}-clean1"
    adm_tag = f"{new_total}-adminclean1"
    for rel, pattern, repl in [
        ("docs/index.html", r"\?v=\d+-[a-zA-Z0-9_]+", f"?v={app_tag}"),
        ("docs/js/app.js", r"\?v=\d+-[a-zA-Z0-9_]+", f"?v={app_tag}"),
        ("docs/js/app.js", r'const DATA_VERSION = "[^"]+";', f'const DATA_VERSION = "{app_tag}";'),
        ("docs/admin-8k4p.html", r"\?v=\d+-admin[a-zA-Z0-9_]*", f"?v={adm_tag}"),
        ("docs/js/admin.js", r"\?v=\d+-admin[a-zA-Z0-9_]*", f"?v={adm_tag}"),
        ("docs/js/admin.js", r'const ADMIN_VERSION = "[^"]+";', f'const ADMIN_VERSION = "{adm_tag}";'),
    ]:
        p = PROJECT_ROOT / rel
        if p.exists():
            txt = p.read_text(encoding="utf-8")
            updated = re.sub(pattern, repl, txt)
            if updated != txt:
                p.write_text(updated, encoding="utf-8")
    return app_tag, adm_tag


def main() -> None:
    dry_run = "--dry-run" in sys.argv
    now = utcnow_iso()
    db = Database(DEFAULT_DB_PATH)
    emb = EmbeddingEngine(db)

    up_ids = set(json.loads((BASE / "upvoted_anchors.json").read_text(encoding="utf-8")).get("ids", []))

    # Load all Phase 1 (downvoted), Phase 2 (dup_verdicts), Phase 3 (t5 + t14) decisions
    p1_decs: dict[str, dict] = {}
    for f in sorted((BASE / "downvoted_verdicts").glob("chunk_*.json")):
        for d in json.loads(f.read_text(encoding="utf-8")).get("decisions", []):
            p1_decs[d["id"]] = d

    p2_dups: dict[str, dict] = {}
    for f in sorted((BASE / "dup_verdicts").glob("chunk_*.json")):
        for a in json.loads(f.read_text(encoding="utf-8")).get("archives", []):
            qid = a.get("id")
            if qid and qid not in up_ids and qid != a.get("duplicate_of"):
                p2_dups[qid] = a

    p3_decs: dict[str, dict] = {}
    for sub in ("humanize_t5", "humanize_t14"):
        for f in sorted((BASE / sub).glob("chunk_*.json")):
            for d in json.loads(f.read_text(encoding="utf-8")).get("decisions", []):
                p3_decs[d["id"]] = d

    with db.connect() as conn:
        live_rows = {
            r["id"]: dict(r)
            for r in conn.execute("SELECT * FROM questions WHERE status='production'").fetchall()
        }

    before_total = len(live_rows)
    before_t5 = sum(1 for r in live_rows.values() if r["boundary_tier"] == "tier_5_no_limits")
    before_avg_ar = round(sum(len((r["text_ar"] or "").split()) for r in live_rows.values()) / max(1, before_total), 2)
    before_t5_ar = round(
        sum(len((r["text_ar"] or "").split()) for r in live_rows.values() if r["boundary_tier"] == "tier_5_no_limits")
        / max(1, before_t5),
        2,
    )

    # Resolve final action per card (never quarantine/archive an upvoted gold anchor!)
    to_quar: dict[str, dict] = {}
    to_dup: dict[str, dict] = {}
    to_rewrite: dict[str, dict] = {}
    to_recal_score: dict[str, int] = {}

    # Phase 1: downvoted
    for qid, d in p1_decs.items():
        if qid not in live_rows or qid in up_ids:
            continue
        if d.get("verdict") == "QUARANTINE":
            to_quar[qid] = {
                "quarantine_reason_code": d.get("quarantine_reason_code") or "ai_slop_verbose_essay",
                "stage1_reason": "user_downvoted",
                "stage2_judge_note": clean_str(d.get("judge_note") or "User downvoted; confirmed low-quality/AI-slop in overhaul."),
            }
        elif d.get("verdict") == "SHARPEN_REWRITE":
            to_rewrite[qid] = d

    # Phase 2: semantic duplicates (skip if already quarantined or if duplicate_of itself got archived!)
    for qid, a in p2_dups.items():
        if qid not in live_rows or qid in up_ids or qid in to_quar:
            continue
        winner = a.get("duplicate_of", "")
        # Prevent mutual/chained wipeout: only archive if winner stays alive
        if winner in live_rows and winner not in to_quar and winner not in p2_dups:
            to_dup[qid] = a
        elif winner in live_rows and winner not in to_quar and qid > winner:
            # Break rare mutual pair deterministically by keeping the shorter/higher-priority one
            w_row, q_row = live_rows[winner], live_rows[qid]
            if len((w_row["text_ar"] or "").split()) <= len((q_row["text_ar"] or "").split()):
                to_dup[qid] = a

    # Phase 3: T5 full + T1-4 bloated
    for qid, d in p3_decs.items():
        if qid not in live_rows or qid in up_ids or qid in to_quar or qid in to_dup or qid in to_rewrite:
            continue
        vd = d.get("verdict")
        if vd == "QUARANTINE":
            to_quar[qid] = {
                "quarantine_reason_code": d.get("quarantine_reason_code") or "ai_slop_verbose_essay",
                "stage1_reason": "human_overhaul_audit",
                "stage2_judge_note": clean_str(d.get("judge_note") or "Quarantined as un-human AI-slop/filler during overhaul."),
            }
        elif vd == "SHARPEN_REWRITE":
            to_rewrite[qid] = d
        elif vd == "KEEP":
            try:
                qs = max(84, min(98, int(round(float(d.get("quality_score", 90))))))
                to_recal_score[qid] = qs
            except Exception:
                pass

    # Guardrail check on remaining T5 count
    proj_t5 = sum(
        1
        for qid, r in live_rows.items()
        if r["boundary_tier"] == "tier_5_no_limits" and qid not in to_quar and qid not in to_dup
    )
    print(
        f"Planned mutations: QUARANTINE={len(to_quar)}, ARCHIVE_DUP={len(to_dup)}, "
        f"SHARPEN_REWRITE={len(to_rewrite)}, RECAL_KEEP={len(to_recal_score)}, "
        f"UPVOTED_BOOST={len(up_ids)} | Projected T5={proj_t5} (was {before_t5})"
    )

    if dry_run:
        print("DRY RUN complete — no DB mutated.")
        return

    rewrite_applied = 0
    rewrite_drops: Counter[str] = Counter()
    reembed_ids: list[str] = []
    reembed_texts: list[str] = []
    rewrite_samples: list[dict] = []
    quar_samples: list[dict] = []
    dup_samples: list[dict] = []

    with db.connect() as conn:
        # 1) Boost protected upvoted gold anchors (>= 94)
        for qid in up_ids:
            if qid in live_rows:
                cur_q = int(live_rows[qid].get("quality_score") or 85)
                if cur_q < 94:
                    conn.execute("UPDATE questions SET quality_score = 94, updated_at = ? WHERE id = ?", (now, qid))

        # 2) Apply calibrated KEEP quality scores
        for qid, qs in to_recal_score.items():
            conn.execute("UPDATE questions SET quality_score = ?, updated_at = ? WHERE id = ?", (qs, now, qid))

        # 3) Apply SHARPEN_REWRITE 4-language updates
        for qid, patch in to_rewrite.items():
            orig = live_rows[qid]
            updated: dict[str, object] = {}
            new_ar = norm_ph(clean_str(patch.get("text_ar", "")))
            new_en = norm_ph(clean_str(patch.get("text_en", "")))
            new_nl = norm_ph(clean_str(patch.get("text_nl", "")))
            new_a2 = norm_ph(clean_str(patch.get("text_nl_a2", "")))

            if not new_ar or not new_en or has_any_ph(new_ar) or has_any_ph(new_en):
                rewrite_drops["missing_or_ph_base"] += 1
                continue
            if check_arabic_antipatterns(new_ar):
                rewrite_drops["arabic_antipattern"] += 1
                continue
            if not new_en.endswith("?"):
                new_en = new_en.rstrip(".!") + "?"

            updated["text_en"] = new_en
            updated["text_ar"] = new_ar
            if new_nl and not has_any_ph(new_nl):
                updated["text_nl"] = new_nl
            if new_a2 and not has_any_ph(new_a2):
                updated["text_nl_a2"] = new_a2

            for fld in (
                "follow_up_en", "follow_up_ar", "follow_up_nl", "follow_up_nl_a2",
                "twist_variant_en", "twist_variant_ar", "twist_variant_nl", "twist_variant_nl_a2",
            ):
                val = norm_ph(clean_str(patch.get(fld, "")))
                if val and not has_any_ph(val):
                    if fld == "follow_up_ar" and check_arabic_antipatterns(val):
                        continue
                    updated[fld] = val

            dm = orig.get("dynamic_mode") or ""
            if dm:
                for fld in ("dynamic_text_en", "dynamic_text_ar", "dynamic_text_nl", "dynamic_text_nl_a2"):
                    val = norm_ph(clean_str(patch.get(fld, "")))
                    if val and check_ph(dm, val):
                        updated[fld] = val

            if orig.get("choice_prompt_en"):
                for fld in ("choice_prompt_en", "choice_prompt_ar", "choice_prompt_nl", "choice_prompt_nl_a2"):
                    val = norm_ph(clean_str(patch.get(fld, "")))
                    if val and check_ph("predict1", val):
                        updated[fld] = val

            try:
                qs = max(86, min(97, int(round(float(patch.get("quality_score", 92))))))
                updated["quality_score"] = qs
            except Exception:
                pass
            updated["framing_template"] = extract_framing_template(new_en)
            updated["arabic_naturalness_score"] = max(int(orig.get("arabic_naturalness_score") or 90), 94)

            set_sql = ", ".join(f'"{k}" = ?' for k in updated) + ", rewrite_cycles = COALESCE(rewrite_cycles,0) + 1, updated_at = ?"
            conn.execute(f"UPDATE questions SET {set_sql} WHERE id = ?", [*updated.values(), now, qid])
            rewrite_applied += 1
            reembed_ids.append(qid)
            reembed_texts.append(new_en)
            if len(rewrite_samples) < 20 and len(orig["text_ar"].split()) >= 17 and len(new_ar.split()) <= 13:
                rewrite_samples.append({
                    "id": qid,
                    "tier": orig["boundary_tier"],
                    "before_ar": orig["text_ar"],
                    "after_ar": new_ar,
                    "before_en": orig["text_en"],
                    "after_en": new_en,
                    "before_w": len(orig["text_ar"].split()),
                    "after_w": len(new_ar.split()),
                })

        # 4) Archive Phase 2 duplicates
        for qid, a in to_dup.items():
            reason = f"semantic_dup_of:{a.get('duplicate_of', '')}:{clean_str(a.get('reason', ''))[:160]}"
            conn.execute(
                "UPDATE questions SET status = 'archived_duplicate', rejection_reason = ?, updated_at = ? WHERE id = ?",
                (reason, now, qid),
            )
            if len(dup_samples) < 10 and a.get("duplicate_of") in live_rows:
                dup_samples.append({
                    "archived_ar": live_rows[qid]["text_ar"],
                    "kept_ar": live_rows[a["duplicate_of"]]["text_ar"],
                    "reason": a.get("reason", ""),
                })

        # 5) Quarantine Phase 1 + Phase 3 AI-slop / weak cards + mirror to side SQLite DB
        for qid, m in to_quar.items():
            conn.execute(
                "UPDATE questions SET status = 'quarantined_silly', rejection_reason = ?, updated_at = ? WHERE id = ?",
                (m["stage2_judge_note"], now, qid),
            )
            if len(quar_samples) < 10:
                quar_samples.append({
                    "id": qid,
                    "tier": live_rows[qid]["boundary_tier"],
                    "ar": live_rows[qid]["text_ar"],
                    "code": m["quarantine_reason_code"],
                    "note": m["stage2_judge_note"],
                })

        mirrored = mirror_quarantine_to_side_db(conn, list(to_quar.keys()), to_quar, now)

    # Re-embed all rewritten cards
    if reembed_ids:
        print(f"Re-embedding {len(reembed_ids)} rewritten text_en cards...")
        vecs = emb.encode(reembed_texts, batch_size=128)
        emb.save_embeddings("question", reembed_ids, np.asarray(vecs, dtype=np.float32))

    # 6) Final post-rewrite hard semantic dedupe sweep (>= 0.80) so shortened twins don't collide
    with db.connect() as conn:
        rem_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT id, boundary_tier, quality_score, text_ar, choice_prompt_en, dynamic_mode FROM questions WHERE status='production'"
            ).fetchall()
        ]
    rem_by_id = {r["id"]: r for r in rem_rows}
    rem_ids = [r["id"] for r in rem_rows]
    l_ids, mat = emb.load_embeddings("question", rem_ids)
    n = len(l_ids)
    post_dup_drop: dict[str, tuple[str, float]] = {}

    def priority_key(qid: str):
        r = rem_by_id[qid]
        return (
            1 if qid in up_ids else 0,
            1 if r.get("choice_prompt_en") else 0,
            1 if r.get("dynamic_mode") else 0,
            -len((r["text_ar"] or "").split()),
            int(r.get("quality_score") or 85),
        )

    bs = 1024
    for s in range(0, n, bs):
        e = min(n, s + bs)
        blk = mat[s:e] @ mat.T
        rs, cs = np.where(blk >= POST_DEDUPE_THRESHOLD)
        for ri, cj in zip(rs, cs):
            gi, gj = s + int(ri), int(cj)
            if gj <= gi:
                continue
            a_id, b_id = l_ids[gi], l_ids[gj]
            if a_id in post_dup_drop or b_id in post_dup_drop:
                continue
            if a_id in up_ids and b_id in up_ids:
                continue
            sim = float(blk[ri, cj])
            if priority_key(a_id) >= priority_key(b_id):
                if b_id not in up_ids:
                    post_dup_drop[b_id] = (a_id, sim)
            else:
                if a_id not in up_ids:
                    post_dup_drop[a_id] = (b_id, sim)

    if post_dup_drop:
        with db.connect() as conn:
            for qid, (winner, sim) in post_dup_drop.items():
                conn.execute(
                    "UPDATE questions SET status = 'archived_duplicate', rejection_reason = ?, updated_at = ? WHERE id = ?",
                    (f"post_overhaul_cos_dup_of:{winner}:{sim:.3f}", now, qid),
                )
        print(f"Post-rewrite hard dedupe (>= {POST_DEDUPE_THRESHOLD}) archived {len(post_dup_drop)} additional twins.")

    # 7) Rebuild FTS, clusters, deliverables, web + admin packs, bump ?v=
    rebuild_stats = db.rebuild_all_fts_and_clusters()
    export_all_deliverables(db)
    build_web_data.build()

    with db.connect() as conn:
        after_rows = [dict(r) for r in conn.execute("SELECT boundary_tier, text_ar, text_en, text_nl, text_nl_a2, quality_score, vibe_tags FROM questions WHERE status='production'").fetchall()]
        after_total = len(after_rows)
        after_t5 = sum(1 for r in after_rows if r["boundary_tier"] == "tier_5_no_limits")
        after_t5_adult = sum(1 for r in after_rows if r["boundary_tier"] == "tier_5_no_limits" and "spicy_adult" in (r["vibe_tags"] or ""))
        after_avg_q = round(sum(r["quality_score"] or 0 for r in after_rows) / max(1, after_total), 2)
        after_avg_ar = round(sum(len((r["text_ar"] or "").split()) for r in after_rows) / max(1, after_total), 2)
        after_t5_ar = round(
            sum(len((r["text_ar"] or "").split()) for r in after_rows if r["boundary_tier"] == "tier_5_no_limits")
            / max(1, after_t5),
            2,
        )
        tier_totals = dict(sorted(Counter(r["boundary_tier"] for r in after_rows).items()))
        invariants = {
            "missing_nl": sum(1 for r in after_rows if not (r["text_nl"] or "").strip()),
            "missing_nl_a2": sum(1 for r in after_rows if not (r["text_nl_a2"] or "").strip()),
            "long_19plus_global": sum(1 for r in after_rows if len((r["text_ar"] or "").split()) >= 19),
            "long_19plus_t5": sum(1 for r in after_rows if r["boundary_tier"] == "tier_5_no_limits" and len((r["text_ar"] or "").split()) >= 19),
            "json_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%{\"%' OR text_ar LIKE '%{\"%')").fetchone()[0],
            "broken_placeholders": conn.execute(
                """
                SELECT COUNT(*) FROM questions
                WHERE status='production' AND dynamic_mode != '' AND (
                    (dynamic_mode = 'predict1' AND (dynamic_text_en NOT LIKE '%{p1}%' OR dynamic_text_ar NOT LIKE '%{p1}%'))
                    OR (dynamic_mode IN ('vs2','spotlight2') AND (dynamic_text_en NOT LIKE '%{p1}%' OR dynamic_text_en NOT LIKE '%{p2}%' OR dynamic_text_ar NOT LIKE '%{p1}%' OR dynamic_text_ar NOT LIKE '%{p2}%'))
                    OR (dynamic_mode = 'rank3' AND (dynamic_text_en NOT LIKE '%{p1}%' OR dynamic_text_en NOT LIKE '%{p2}%' OR dynamic_text_en NOT LIKE '%{p3}%' OR dynamic_text_ar NOT LIKE '%{p1}%' OR dynamic_text_ar NOT LIKE '%{p2}%' OR dynamic_text_ar NOT LIKE '%{p3}%'))
                )
                """
            ).fetchone()[0],
        }

    app_tag, adm_tag = bump_cache_busters(after_total)

    report = {
        "before_total": before_total,
        "after_total": after_total,
        "before_t5": before_t5,
        "after_t5": after_t5,
        "after_t5_spicy_adult": after_t5_adult,
        "after_t5_adult_pct": round(after_t5_adult * 100.0 / max(1, after_t5), 1),
        "before_avg_ar_words": before_avg_ar,
        "after_avg_ar_words": after_avg_ar,
        "before_t5_ar_words": before_t5_ar,
        "after_t5_ar_words": after_t5_ar,
        "after_avg_q": after_avg_q,
        "quarantined_total": len(to_quar),
        "quarantined_mirrored_side_db": mirrored,
        "archived_duplicates_phase2": len(to_dup),
        "archived_duplicates_post_rewrite": len(post_dup_drop),
        "rewritten_shortened_applied": rewrite_applied,
        "rewrite_drops": dict(rewrite_drops),
        "recalibrated_keeps": len(to_recal_score),
        "upvoted_protected_boosted": len(up_ids),
        "tier_totals": tier_totals,
        "invariants": invariants,
        "app_tag": app_tag,
        "adm_tag": adm_tag,
        "rebuild_stats": rebuild_stats,
        "rewrite_samples": rewrite_samples,
        "dup_samples": dup_samples,
        "quar_samples": quar_samples,
    }
    (BASE / "apply_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if not k.endswith("_samples")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
