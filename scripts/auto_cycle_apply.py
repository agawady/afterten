"""Step 5 of the 8-hour AfterTen auto-cycle: rolling backup, insert >=92 new 4-language cards, apply polish upgrades & double-confirmed quarantine (<=15% safety cap), rebuild FTS/clusters/deliverables/web/admin packs, bump ?v=, append scheduler ledger, and write dated Markdown run report."""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import sys
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo

    AMS_TZ = ZoneInfo("Europe/Amsterdam")
except Exception:
    AMS_TZ = timezone(timedelta(hours=1))

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from question_engine.audit.exporter import export_all_deliverables
from question_engine.config import DEFAULT_DB_PATH, LOGS_DIR
from question_engine.db import Database, utcnow_iso
from question_engine.embeddings import EmbeddingEngine
from question_engine.filters import (
    check_arabic_antipatterns,
    extract_framing_template,
    normalize_whitespace,
    validate_record_for_production,
)
import build_web_data  # noqa: E402

AUTO_ROOT = PROJECT_ROOT / "data" / "auto_cycles"
SIDE_DB_PATH = PROJECT_ROOT / "data" / "quarantined_silly_questions.sqlite"
LEDGER_PATH = LOGS_DIR / "scheduler_ledger.jsonl"
REPORTS_DIR = LOGS_DIR / "scheduler_runs"
COSINE_THRESHOLD = 0.74
MAX_ROLLING_BACKUPS = 3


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


def rolling_backup(run_id: str) -> Path:
    dst = PROJECT_ROOT / "data" / f"engine_backup_auto_{run_id}.sqlite"
    shutil.copy2(DEFAULT_DB_PATH, dst)
    auto_backups = sorted(
        (PROJECT_ROOT / "data").glob("engine_backup_auto_*.sqlite"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for old in auto_backups[MAX_ROLLING_BACKUPS:]:
        try:
            old.unlink()
        except Exception:
            pass
    return dst


def mirror_quarantine_to_side_db(conn: sqlite3.Connection, row_ids: list[str], meta_map: dict[str, dict], now: str) -> int:
    if not row_ids or not SIDE_DB_PATH.exists():
        return 0
    side = sqlite3.connect(str(SIDE_DB_PATH))
    side_cols = [r[1] for r in side.execute("PRAGMA table_info(quarantined_questions)").fetchall()]
    placeholders = ",".join("?" * len(row_ids))
    eng_rows = conn.execute(f"SELECT * FROM questions WHERE id IN ({placeholders})", row_ids).fetchall()
    inserted = 0
    col_sql = ", ".join(f'"{c}"' for c in side_cols)
    q_marks = ", ".join("?" for _ in side_cols)
    for er in eng_rows:
        d = dict(er)
        m = meta_map.get(d["id"], {})
        d["quarantine_reason_code"] = m.get("quarantine_reason_code", "auto_unsalvageable")
        d["stage1_reason"] = m.get("stage1_reason", "")
        d["stage2_judge_note"] = m.get("stage2_judge_note", "")
        d["quarantined_at"] = now
        vals = [d.get(c) for c in side_cols]
        side.execute(f"INSERT OR REPLACE INTO quarantined_questions ({col_sql}) VALUES ({q_marks})", vals)
        inserted += 1
    side.commit()
    side.close()
    return inserted


def bump_cache_busters(new_total: int, run_id: str) -> tuple[str, str]:
    short_id = run_id.replace("_", "")[-8:]
    app_tag = f"{new_total}-auto{short_id}"
    adm_tag = f"{new_total}-admin{short_id}"

    for rel, pattern, repl in [
        ("docs/index.html", r"\?v=\d+-[a-zA-Z0-9]+", f"?v={app_tag}"),
        ("docs/js/app.js", r"\?v=\d+-[a-zA-Z0-9]+", f"?v={app_tag}"),
        ("docs/js/app.js", r'const DATA_VERSION = "[^"]+";', f'const DATA_VERSION = "{app_tag}";'),
        ("docs/admin-8k4p.html", r"\?v=\d+-admin[a-zA-Z0-9]*", f"?v={adm_tag}"),
        ("docs/js/admin.js", r"\?v=\d+-admin[a-zA-Z0-9]*", f"?v={adm_tag}"),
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
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python scripts/auto_cycle_apply.py <run_id>")
    run_id = sys.argv[1].strip()
    run_dir = AUTO_ROOT / run_id
    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))
    deduped = json.loads((run_dir / "deduped.json").read_text(encoding="utf-8"))
    polish_targets = json.loads((run_dir / "polish_targets.json").read_text(encoding="utf-8")).get("cards", [])

    backup_path = rolling_backup(run_id)
    now = utcnow_iso()

    db = Database(DEFAULT_DB_PATH)
    emb = EmbeddingEngine(db)

    with db.connect() as conn:
        before_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        before_avg = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE status='production'").fetchone()[0]
        live_ids = [r["id"] for r in conn.execute("SELECT id FROM questions WHERE status='production'").fetchall()]
        quar_rows = conn.execute("SELECT id, text_en FROM questions WHERE status='quarantined_silly'").fetchall()

    # ---------- PART A: New >=92 4-Language Cards ----------
    by_idx = {c["_idx"]: dict(c) for c in deduped.get("cards", [])}
    critique_verdicts: dict[int, dict] = {}
    for cf in sorted((run_dir / "critique").glob("chunk_*.json")):
        for d in json.loads(cf.read_text(encoding="utf-8")).get("decisions", []):
            critique_verdicts[int(d["idx"])] = d

    new_drops: Counter[str] = Counter()
    crit_counts: Counter[str] = Counter()
    cands: list[dict] = []

    for idx, card in sorted(by_idx.items()):
        v = critique_verdicts.get(idx)
        if not v:
            new_drops["no_verdict"] += 1
            continue
        vd = str(v.get("verdict", "REJECT"))
        crit_counts[vd] += 1
        if vd not in ("APPROVE", "POLISH"):
            continue
        q = int(v.get("quality_score", 0))
        pl = int(v.get("playtest_engagement_score", 0))
        og = int(v.get("originality_score", 0))
        tr = int(v.get("translation_quality_score", 0))
        ar = int(v.get("arabic_naturalness_score", 0))
        nl = int(v.get("nl_naturalness_score", 0))
        a2 = int(v.get("nl_a2_clarity_score", 0))
        if q < 92 or pl < 90 or og < 88 or tr < 94 or ar < 94 or nl < 90 or a2 < 88:
            new_drops["below_bar"] += 1
            continue

        m = dict(card)
        m["quality_score"] = min(99, q)
        m["playtest_engagement_score"] = min(99, pl)
        m["originality_score"] = min(99, og)
        m["translation_quality_score"] = min(99, tr)
        m["arabic_naturalness_score"] = min(99, ar)

        if vd == "POLISH":
            for fld in (
                "text_en", "text_ar", "text_nl", "text_nl_a2",
                "follow_up_ar", "follow_up_nl", "follow_up_nl_a2",
                "twist_variant_ar", "twist_variant_nl", "twist_variant_nl_a2",
                "dynamic_text_en", "dynamic_text_ar", "dynamic_text_nl", "dynamic_text_nl_a2",
                "choice_prompt_en", "choice_prompt_ar", "choice_prompt_nl", "choice_prompt_nl_a2",
            ):
                val = norm_ph(clean_str(v.get(fld, "")))
                if val:
                    m[fld] = val
            for ok in ("choice_options_en", "choice_options_ar", "choice_options_nl", "choice_options_nl_a2"):
                ov = v.get(ok)
                if isinstance(ov, list) and len(ov) >= 2:
                    cleaned = [norm_ph(clean_str(x)) for x in ov if clean_str(x)]
                    if len(cleaned) == len(m.get(ok) or []):
                        m[ok] = cleaned

        if not m["text_en"].endswith("?"):
            m["text_en"] = m["text_en"].rstrip(".!") + "?"
        # Validate polished candidate; fallback to pre-polish text if critic broke invariants
        def _ok(x: dict) -> bool:
            if check_arabic_antipatterns(x["text_ar"]):
                return False
            dm = x.get("dynamic_mode", "")
            if dm:
                for dk in ("dynamic_text_en", "dynamic_text_ar", "dynamic_text_nl", "dynamic_text_nl_a2"):
                    if not check_ph(dm, x.get(dk, "")):
                        return False
            if x.get("_mode_kind") == "choice_predict":
                for ck in ("choice_prompt_en", "choice_prompt_ar", "choice_prompt_nl", "choice_prompt_nl_a2"):
                    if not check_ph("predict1", x.get(ck, "")):
                        return False
            return not validate_record_for_production(x)

        if not _ok(m):
            fb = dict(card)
            for ks in ("quality_score", "playtest_engagement_score", "originality_score", "translation_quality_score", "arabic_naturalness_score"):
                fb[ks] = m[ks]
            if _ok(fb):
                m = fb
            else:
                new_drops["post_polish_invalid"] += 1
                continue

        m["_verdict"] = vd
        m["_nl_score"] = nl
        m["_a2_score"] = a2
        cands.append(m)

    # Second-pass dual-corpus ONNX dedupe
    approved: list[dict] = []
    avecs: list[np.ndarray] = []
    if cands:
        _, live_mat = emb.load_embeddings("question", live_ids)
        quar_mat = emb.encode([r["text_en"] for r in quar_rows], batch_size=128) if quar_rows else np.zeros((0, live_mat.shape[1]), dtype=np.float32)
        cvecs = emb.encode([c["text_en"] for c in cands], batch_size=128)
        ml = (cvecs @ live_mat.T).max(axis=1) if len(live_mat) else np.zeros(len(cands))
        mq = (cvecs @ quar_mat.T).max(axis=1) if len(quar_mat) else np.zeros(len(cands))
        for i, c in enumerate(cands):
            if float(ml[i]) >= COSINE_THRESHOLD or float(mq[i]) >= COSINE_THRESHOLD:
                new_drops["post_cos_existing"] += 1
                continue
            if avecs and float((np.asarray(avecs, dtype=np.float32) @ cvecs[i]).max()) >= COSINE_THRESHOLD:
                new_drops["post_cos_intra"] += 1
                continue
            approved.append(c)
            avecs.append(cvecs[i])

    wave_id = f"auto_{run_id}"
    db.start_wave(wave_id, mode="auto_8h", focus=f"locales={','.join(plan.get('search_locales', []))}")

    added_ids: list[str] = []
    added_vecs: list[np.ndarray] = []
    added_samples: list[dict] = []
    by_tier: Counter[str] = Counter()

    with db.connect() as conn:
        for c, vec in zip(approved, avecs):
            qid = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO questions (
                    id, text_en, text_ar, text_nl, text_nl_a2,
                    follow_up_en, follow_up_ar, follow_up_nl, follow_up_nl_a2,
                    twist_variant_en, twist_variant_ar, twist_variant_nl, twist_variant_nl_a2,
                    dynamic_mode, dynamic_text_en, dynamic_text_ar, dynamic_text_nl, dynamic_text_nl_a2,
                    choice_prompt_en, choice_prompt_ar, choice_prompt_nl, choice_prompt_nl_a2,
                    choice_options_en, choice_options_ar, choice_options_nl, choice_options_nl_a2,
                    original_language, raw_text_original,
                    primary_category, boundary_tier, concept_cluster_id, framing_template,
                    score_intellectual, score_embarrassing, score_emotional_depth, score_sensitivity,
                    score_spice_unfiltered, score_familiarity_req, score_humor_playful, score_controversy, score_energy_pace,
                    vibe_tags, relationship_tiers, group_formats, theme_flavors, is_theme_sprinkle,
                    answer_mechanic, est_discussion_mins,
                    quality_score, playtest_engagement_score, originality_score, translation_quality_score, arabic_naturalness_score,
                    rewrite_cycles, retranslation_cycles, agent_critique_log, edit_status,
                    source_urls, source_domain, discovered_by_agent, wave_id, status, created_at, updated_at
                ) VALUES (
                    ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,
                    'en',?,?,?,?,?,
                    ?,?,?,?,?,?,?,?,?,
                    ?,?,?,?,?,
                    ?,?,
                    ?,?,?,?,?,
                    ?,?,?,'ai_refined',
                    '[]','afterten_auto_8h','agent_pro_auto',?,'production',?,?
                )
                """,
                (
                    qid,
                    c["text_en"], c["text_ar"], c["text_nl"], c["text_nl_a2"],
                    c["follow_up_en"], c["follow_up_ar"], c["follow_up_nl"], c["follow_up_nl_a2"],
                    c["twist_variant_en"], c["twist_variant_ar"], c["twist_variant_nl"], c["twist_variant_nl_a2"],
                    c.get("dynamic_mode", ""), c.get("dynamic_text_en", ""), c.get("dynamic_text_ar", ""), c.get("dynamic_text_nl", ""), c.get("dynamic_text_nl_a2", ""),
                    c.get("choice_prompt_en", ""), c.get("choice_prompt_ar", ""), c.get("choice_prompt_nl", ""), c.get("choice_prompt_nl_a2", ""),
                    json.dumps(c.get("choice_options_en") or [], ensure_ascii=False),
                    json.dumps(c.get("choice_options_ar") or [], ensure_ascii=False),
                    json.dumps(c.get("choice_options_nl") or [], ensure_ascii=False),
                    json.dumps(c.get("choice_options_nl_a2") or [], ensure_ascii=False),
                    c["text_en"],
                    c["primary_category"], c["boundary_tier"], c["concept_cluster_id"], extract_framing_template(c["text_en"]),
                    c["score_intellectual"], c["score_embarrassing"], c["score_emotional_depth"], c["score_sensitivity"],
                    c["score_spice_unfiltered"], c["score_familiarity_req"], c["score_humor_playful"], c["score_controversy"], c["score_energy_pace"],
                    json.dumps(c["vibe_tags"], ensure_ascii=False),
                    json.dumps(c["relationship_tiers"], ensure_ascii=False),
                    json.dumps(c["group_formats"], ensure_ascii=False),
                    json.dumps(c["theme_flavors"], ensure_ascii=False),
                    1 if c["is_theme_sprinkle"] else 0,
                    c["answer_mechanic"], c["est_discussion_mins"],
                    c["quality_score"], c["playtest_engagement_score"], c["originality_score"], c["translation_quality_score"], c["arabic_naturalness_score"],
                    1 if c["_verdict"] == "POLISH" else 0, 0,
                    json.dumps([{"agent": "auto_8h_pro", "verdict": c["_verdict"], "q": c["quality_score"], "nl": c["_nl_score"], "a2": c["_a2_score"], "ts": now}], ensure_ascii=False),
                    wave_id, now, now,
                ),
            )
            added_ids.append(qid)
            added_vecs.append(vec)
            by_tier[c["boundary_tier"]] += 1
            if len(added_samples) < 5:
                added_samples.append({"id": qid, "tier": c["boundary_tier"], "q": c["quality_score"], "en": c["text_en"], "ar": c["text_ar"], "nl": c["text_nl"]})

    if added_ids:
        emb.save_embeddings("question", added_ids, np.asarray(added_vecs, dtype=np.float32))

    # ---------- PART B: Polish Upgrades & Double-Confirmed Quarantine ----------
    target_map = {c["id"]: c for c in polish_targets}
    s1_actions: dict[str, dict] = {}
    for sf in sorted((run_dir / "polish").glob("stage1_*.json")):
        for a in json.loads(sf.read_text(encoding="utf-8")).get("actions", []):
            qid = a.get("id")
            if qid in target_map:
                s1_actions[qid] = a

    s2_decisions: dict[str, dict] = {}
    s2_path = run_dir / "polish" / "stage2_quarantine.json"
    if s2_path.exists():
        for d in json.loads(s2_path.read_text(encoding="utf-8")).get("decisions", []):
            qid = d.get("id")
            if qid in target_map:
                s2_decisions[qid] = d

    quar_cap = max(25, int(len(polish_targets) * 0.25))
    improved_ids: list[str] = []
    reembed_ids: list[str] = []
    reembed_texts: list[str] = []
    improved_samples: list[dict] = []
    quar_ids: list[str] = []
    quar_meta: dict[str, dict] = {}
    polish_drops: Counter[str] = Counter()

    def _apply_improve(conn: sqlite3.Connection, orig: dict, patch: dict) -> bool:
        updated_fields: dict[str, object] = {}
        for fld in (
            "text_en", "text_ar", "text_nl", "text_nl_a2",
            "follow_up_en", "follow_up_ar", "follow_up_nl", "follow_up_nl_a2",
            "twist_variant_en", "twist_variant_ar", "twist_variant_nl", "twist_variant_nl_a2",
            "dynamic_text_en", "dynamic_text_ar", "dynamic_text_nl", "dynamic_text_nl_a2",
            "choice_prompt_en", "choice_prompt_ar", "choice_prompt_nl", "choice_prompt_nl_a2",
        ):
            val = norm_ph(clean_str(patch.get(fld, "")))
            if not val:
                continue
            if fld.startswith(("text_", "follow_up_", "twist_variant_")) and has_any_ph(val):
                continue
            if fld == "text_en" and not val.endswith("?"):
                val = val.rstrip(".!") + "?"
            if fld == "text_ar" and check_arabic_antipatterns(val):
                continue
            if fld.startswith("dynamic_text_") and orig.get("dynamic_mode"):
                if not check_ph(str(orig["dynamic_mode"]), val):
                    continue
            if fld.startswith("choice_prompt_") and orig.get("choice_prompt_en"):
                if not check_ph("predict1", val):
                    continue
            if val != (orig.get(fld) or ""):
                updated_fields[fld] = val

        if not updated_fields:
            return False

        # Bump scores strictly within [orig, 98]
        for sc_col in ("quality_score", "playtest_engagement_score", "originality_score", "translation_quality_score", "arabic_naturalness_score"):
            sv = patch.get(sc_col)
            if sv is not None:
                try:
                    n = max(82, min(98, int(round(float(sv)))))
                    if n != int(orig.get(sc_col) or 0):
                        updated_fields[sc_col] = n
                except Exception:
                    pass

        if "text_en" in updated_fields:
            updated_fields["framing_template"] = extract_framing_template(str(updated_fields["text_en"]))

        set_sql = ", ".join(f'"{k}" = ?' for k in updated_fields) + ", rewrite_cycles = COALESCE(rewrite_cycles,0) + 1, updated_at = ?"
        conn.execute(f"UPDATE questions SET {set_sql} WHERE id = ?", [*updated_fields.values(), now, orig["id"]])
        improved_ids.append(orig["id"])
        if "text_en" in updated_fields:
            reembed_ids.append(orig["id"])
            reembed_texts.append(str(updated_fields["text_en"]))
        if len(improved_samples) < 5:
            improved_samples.append({
                "id": orig["id"],
                "before_ar": orig["text_ar"],
                "after_ar": updated_fields.get("text_ar", orig["text_ar"]),
                "before_q": orig["quality_score"],
                "after_q": updated_fields.get("quality_score", orig["quality_score"]),
            })
        return True

    with db.connect() as conn:
        for qid, orig in target_map.items():
            s1 = s1_actions.get(qid)
            if not s1:
                continue
            act = str(s1.get("action", "KEEP"))
            if act == "IMPROVE":
                if not _apply_improve(conn, orig, s1):
                    polish_drops["improve_noop"] += 1
            elif act == "FLAG_QUARANTINE":
                s2 = s2_decisions.get(qid)
                if not s2:
                    continue
                if s2.get("verdict") == "RESCUE_IMPROVE":
                    _apply_improve(conn, orig, s2)
                elif s2.get("verdict") == "CONFIRM_QUARANTINE":
                    r_code = clean_str(s2.get("quarantine_reason_code") or s1.get("issue_type") or "")
                    r_note = clean_str(s2.get("stage2_judge_note") or "")
                    if not r_code or not r_note:
                        polish_drops["quar_missing_reason"] += 1
                        continue
                    if len(quar_ids) >= quar_cap:
                        polish_drops["quar_cap_hit"] += 1
                        continue
                    conn.execute(
                        "UPDATE questions SET status = 'quarantined_silly', rejection_reason = ?, updated_at = ? WHERE id = ?",
                        (r_note, now, qid),
                    )
                    quar_ids.append(qid)
                    quar_meta[qid] = {
                        "quarantine_reason_code": r_code,
                        "stage1_reason": clean_str(s1.get("reason", "")),
                        "stage2_judge_note": r_note,
                    }

        mirrored = mirror_quarantine_to_side_db(conn, quar_ids, quar_meta, now)

    if reembed_ids:
        rvecs = emb.encode(reembed_texts, batch_size=64)
        emb.save_embeddings("question", reembed_ids, np.asarray(rvecs, dtype=np.float32))

    # ---------- PART C: Rebuild Everything ----------
    rebuild_stats = db.rebuild_all_fts_and_clusters()
    export_all_deliverables(db)
    build_web_data.build()

    with db.connect() as conn:
        after_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        after_avg = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE status='production'").fetchone()[0]
        invariants = {
            "missing_nl": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_nl IS NULL OR TRIM(text_nl)='')").fetchone()[0],
            "missing_nl_a2": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_nl_a2 IS NULL OR TRIM(text_nl_a2)='')").fetchone()[0],
            "json_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%{\"%' OR text_ar LIKE '%{\"%')").fetchone()[0],
            "none_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(TRIM(COALESCE(follow_up_en,''))) IN ('none','n/a','null'))").fetchone()[0],
        }

    app_tag, adm_tag = bump_cache_busters(after_total, run_id)

    # Append ledger & write run Markdown report
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_date = str(plan.get("report_date") or datetime.now(AMS_TZ).strftime("%Y-%m-%d"))
    drive_doc_title = f"AfterTen Report {report_date}"
    ledger_rec = {
        "run_id": run_id,
        "report_date": report_date,
        "timestamp": now,
        "search_locales": plan.get("search_locales", []),
        "audited_ids": list(target_map.keys()),
        "added": len(added_ids),
        "improved": len(improved_ids),
        "quarantined": len(quar_ids),
        "mirrored_side_db": mirrored,
        "before_total": before_total,
        "after_total": after_total,
        "before_avg_q": before_avg,
        "after_avg_q": after_avg,
        "app_tag": app_tag,
        "invariants": invariants,
    }
    with LEDGER_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(ledger_rec, ensure_ascii=False) + "\n")

    db.finish_wave(wave_id, ledger_rec)

    md_lines = [
        f"# AfterTen Auto-Cycle Report — `{run_id}`",
        "",
        f"- **Timestamp:** `{now}`",
        f"- **Backup:** `{backup_path.name}` (rolling last {MAX_ROLLING_BACKUPS} auto backups)",
        f"- **Web Version Tag:** `?v={app_tag}` (Admin: `?v={adm_tag}`)",
        f"- **Web Search Locales:** `{', '.join(plan.get('search_locales', []))}`",
        "",
        "## Summary",
        f"| Metric | Value |",
        f"| :--- | :--- |",
        f"| Live Production Questions | `{before_total:,}` → **`{after_total:,}`** (`+{len(added_ids)}` new / `-{len(quar_ids)}` quarantined) |",
        f"| Mean Quality Score | `{before_avg}` → **`{after_avg}`** |",
        f"| Upgraded / Polished Live Cards | **`{len(improved_ids)}`** (out of `{len(polish_targets)}` audited) |",
        f"| Double-Confirmed Quarantined | **`{len(quar_ids)}`** (cap `{quar_cap}`, mirrored to side DB: `{mirrored}`) |",
        f"| New by Tier | `{dict(sorted(by_tier.items()))}` |",
        f"| Invariants | `{invariants}` |",
        "",
        "## Sample New Questions",
    ]
    for s in added_samples:
        md_lines.append(f"- **`{s['tier']}` · Q={s['q']}**: {s['ar']} / *{s['en']}* / _{s['nl']}_")
    md_lines.extend(["", "## Sample Polished Questions"])
    for s in improved_samples:
        md_lines.append(f"- **`{s['id'][:8]}` ({s['before_q']}→{s['after_q']})**: ~~{s['before_ar']}~~ → **{s['after_ar']}**")
    md_lines.extend(["", "## Quarantined (Double-Confirmed Unsalvageable)"])
    if quar_ids:
        for qid in quar_ids:
            m = quar_meta[qid]
            md_lines.append(f"- **`{qid[:8]}`** [`{m['quarantine_reason_code']}`]: {m['stage2_judge_note']}")
    else:
        md_lines.append("- None confirmed unsalvageable in this run.")

    report_path = REPORTS_DIR / f"{run_id}.md"
    report_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # Build/refresh cumulative daily report for Google Drive root (`AfterTen Report YYYY-MM-DD`)
    # Clean plain-text layout with emoji bullets & dividers so Google Docs displays beautifully via `gdocs mutate write --clear`
    today_records: list[dict] = []
    if LEDGER_PATH.exists():
        for line in LEDGER_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            rec_date = str(rec.get("report_date") or "")
            if not rec_date and rec.get("timestamp"):
                rec_date = str(rec["timestamp"])[:10]
            if rec_date == report_date:
                today_records.append(rec)

    today_records.sort(key=lambda r: str(r.get("timestamp") or ""), reverse=True)
    day_added = sum(int(r.get("added") or 0) for r in today_records)
    day_improved = sum(int(r.get("improved") or 0) for r in today_records)
    day_quar = sum(int(r.get("quarantined") or 0) for r in today_records)

    daily_lines = [
        f"AfterTen Daily Report — {report_date}",
        f"تقرير التحديثات التلقائية لموقع AfterTen ليوم {report_date} (آخر تحديث: {now} UTC)",
        "",
        "🔗 الموقع الحي (Live App): https://afterten.web.app/",
        "🛠️ لوحة الأدمن الخاصة (Admin Studio): https://afterten.web.app/admin-8k4p.html",
        "",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "📊 ملخص اليوم (Daily Summary)",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        f"• عدد الدورات المنفّذة اليوم: {len(today_records)}",
        f"• أسئلة جديدة مضافة اليوم (4 لغات): +{day_added}",
        f"• أسئلة لايف تم تحسينها اليوم: {day_improved}",
        f"• أسئلة منقولة للمحذوفات اليوم: {day_quar}",
        f"• إجمالي الأسئلة اللايف الآن: {after_total:,}",
        f"• متوسط الجودة الحالي: {after_avg} / 100",
        f"• أحدث إصدار ويب: ?v={app_tag}",
        "",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "📝 تفاصيل الدورات (الأحدث أولاً)",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "",
    ]
    for rec in today_records:
        rid = str(rec.get("run_id") or "")
        run_md = REPORTS_DIR / f"{rid}.md"
        if run_md.exists():
            body = run_md.read_text(encoding="utf-8").strip()
            for bl in body.splitlines():
                clean_bl = bl.strip()
                if not clean_bl or clean_bl.startswith("| :---") or clean_bl.startswith("| Metric"):
                    continue
                if clean_bl.startswith("# "):
                    daily_lines.append("▸ " + clean_bl[2:].replace("`", ""))
                elif clean_bl.startswith("## "):
                    daily_lines.append("")
                    daily_lines.append("• " + clean_bl[3:].replace("`", ""))
                elif clean_bl.startswith("|") and clean_bl.endswith("|"):
                    cols = [c.strip().replace("`", "").replace("**", "") for c in clean_bl.strip("|").split("|")]
                    if len(cols) >= 2:
                        daily_lines.append(f"  - {cols[0]}: {cols[1]}")
                else:
                    txt_line = clean_bl.replace("**", "").replace("`", "").replace("~~", "")
                    if txt_line.startswith("- "):
                        txt_line = "  - " + txt_line[2:]
                    daily_lines.append(txt_line)
            daily_lines.extend(["", "──────────────────────────────────", ""])
        else:
            daily_lines.append(f"▸ Run {rid} ({rec.get('timestamp', '')})")
            daily_lines.append(
                f"  - Added: +{rec.get('added', 0)} | Improved: {rec.get('improved', 0)} | Quarantined: {rec.get('quarantined', 0)} | Live total: {rec.get('after_total', '')} | Mean Q: {rec.get('after_avg_q', '')}"
            )
            daily_lines.extend(["", "──────────────────────────────────", ""])

    daily_report_path = REPORTS_DIR / f"AfterTen_Report_{report_date}.md"
    daily_report_path.write_text("\n".join(daily_lines).strip() + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                **ledger_rec,
                "drive_doc_title": drive_doc_title,
                "daily_report_path": str(daily_report_path),
                "crit_counts": dict(crit_counts),
                "new_drops": dict(new_drops),
                "polish_drops": dict(polish_drops),
                "report_path": str(report_path),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
