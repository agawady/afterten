"""Step 4: Add dynamic columns to SQLite, apply Prong A conversions + Prong B elite new cards, verify invariants."""

from __future__ import annotations

import json
import shutil
import sys
import uuid
from collections import Counter
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH
from question_engine.db import Database, utcnow_iso
from question_engine.embeddings import EmbeddingEngine
from question_engine.filters import check_arabic_antipatterns, extract_framing_template, normalize_whitespace, validate_record_for_production

BASE_DIR = PROJECT_ROOT / "data" / "dynamic_expansion"
CONVERT_DIR = BASE_DIR / "convert"
DEDUPED_PATH = BASE_DIR / "deduped_dynamic.json"
CRITIQUE_DIR = BASE_DIR / "critique"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_dynamic_cards.sqlite"
REPORT_PATH = BASE_DIR / "report.json"

COSINE_THRESHOLD = 0.78


def check_placeholders(mode: str, txt: str) -> bool:
    if mode in ("vs2", "spotlight2"):
        return "{p1}" in txt and "{p2}" in txt and "{p3}" not in txt
    if mode == "rank3":
        return "{p1}" in txt and "{p2}" in txt and "{p3}" in txt
    return False


def ensure_columns(conn) -> None:
    existing = {r["name"] for r in conn.execute("PRAGMA table_info(questions)").fetchall()}
    for col in ("dynamic_mode", "dynamic_text_en", "dynamic_text_ar"):
        if col not in existing:
            conn.execute(f"ALTER TABLE questions ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
            print(f"Added column questions.{col}")


def clean_str(val: object) -> str:
    if not isinstance(val, str):
        return ""
    return normalize_whitespace(val.replace('\\"', '"').replace("\\'", "'").replace("```", ""))


def main() -> None:
    shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
    print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")

    db = Database(DEFAULT_DB_PATH)
    emb = EmbeddingEngine(db)
    now = utcnow_iso()

    with db.connect() as conn:
        ensure_columns(conn)
        before_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]

    # --- Prong A: Apply conversions on existing pointing cards ---
    conv_applied = 0
    conv_skipped = 0
    conv_invalid = 0
    conv_by_tier: Counter[str] = Counter()
    conv_by_mode: Counter[str] = Counter()
    sample_converted: list[dict] = []

    with db.connect() as conn:
        for f in sorted(CONVERT_DIR.glob("chunk_*.json")):
            data = json.loads(f.read_text(encoding="utf-8"))
            for d in data.get("decisions", []):
                if d.get("action") != "CONVERT":
                    conv_skipped += 1
                    continue
                mode = d.get("dynamic_mode", "")
                en = clean_str(d.get("dynamic_text_en", "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
                ar = clean_str(d.get("dynamic_text_ar", "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
                if mode not in ("vs2", "spotlight2", "rank3") or not check_placeholders(mode, en) or not check_placeholders(mode, ar):
                    conv_invalid += 1
                    continue
                if check_arabic_antipatterns(ar.replace("{p1}", "أحمد").replace("{p2}", "سارة").replace("{p3}", "عمر")):
                    conv_invalid += 1
                    continue
                row = conn.execute("SELECT id, boundary_tier FROM questions WHERE id=? AND status='production'", (d["id"],)).fetchone()
                if not row:
                    continue
                conn.execute(
                    "UPDATE questions SET dynamic_mode=?, dynamic_text_en=?, dynamic_text_ar=?, updated_at=? WHERE id=?",
                    (mode, en, ar, now, d["id"]),
                )
                db.append_critique(conn, d["id"], {"agent": "pro_dynamic_convert", "action": "converted", "mode": mode})
                conv_applied += 1
                conv_by_tier[row["boundary_tier"]] += 1
                conv_by_mode[mode] += 1
                if len(sample_converted) < 5:
                    sample_converted.append({"tier": row["boundary_tier"], "mode": mode, "en": en, "ar": ar})

    print(f"Prong A converted: {conv_applied} (skipped={conv_skipped}, invalid={conv_invalid}) | modes={dict(conv_by_mode)}")

    # --- Prong B: Insert elite new dynamic cards ---
    deduped = json.loads(DEDUPED_PATH.read_text(encoding="utf-8"))
    by_idx = {c["_idx"]: dict(c) for c in deduped["cards"]}
    verdicts: dict[int, dict] = {}
    for f in sorted(CRITIQUE_DIR.glob("chunk_*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for dec in d.get("decisions", []):
            verdicts[int(dec["idx"])] = dec

    v_counts: Counter[str] = Counter()
    drops: Counter[str] = Counter()
    candidates: list[dict] = []

    for idx, card in sorted(by_idx.items()):
        v = verdicts.get(idx)
        if not v:
            continue
        verdict = v.get("verdict", "REJECT")
        v_counts[verdict] += 1
        if verdict not in ("APPROVE", "POLISH"):
            continue
        q = int(v.get("quality_score", 0))
        pl = int(v.get("playtest_engagement_score", 0))
        og = int(v.get("originality_score", 0))
        tr = int(v.get("translation_quality_score", 0))
        ar_sc = int(v.get("arabic_naturalness_score", 0))
        if q < 90 or pl < 88 or og < 86 or tr < 92 or ar_sc < 92:
            drops["below_elite_bar"] += 1
            continue

        m = dict(card)
        m["quality_score"] = min(99, q)
        m["playtest_engagement_score"] = min(99, pl)
        m["originality_score"] = min(99, og)
        m["translation_quality_score"] = min(99, tr)
        m["arabic_naturalness_score"] = min(99, ar_sc)
        if verdict == "POLISH":
            for fld in ("dynamic_text_en", "dynamic_text_ar", "text_en", "text_ar", "follow_up_ar", "twist_variant_ar"):
                val = clean_str(v.get(fld, "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
                if val:
                    m[fld] = val
        if not m["text_en"].endswith("?"):
            m["text_en"] = m["text_en"].rstrip(".!") + "?"
        if not check_placeholders(m["dynamic_mode"], m["dynamic_text_en"]) or not check_placeholders(m["dynamic_mode"], m["dynamic_text_ar"]):
            drops["bad_placeholders_post_polish"] += 1
            continue
        if check_arabic_antipatterns(m["dynamic_text_ar"].replace("{p1}", "أحمد").replace("{p2}", "سارة").replace("{p3}", "عمر")):
            drops["dyn_ar_antipattern"] += 1
            continue
        if validate_record_for_production(m):
            drops["schema_fail"] += 1
            continue
        m["_verdict"] = verdict
        candidates.append(m)

    # Re-dedupe final candidate texts against live DB
    with db.connect() as conn:
        prod_ids = [r["id"] for r in conn.execute("SELECT id FROM questions WHERE status='production'").fetchall()]
    _, prod_mat = emb.load_embeddings("question", prod_ids)
    cand_vecs = emb.encode([c["text_en"] for c in candidates], batch_size=128)
    max_ex = (cand_vecs @ prod_mat.T).max(axis=1)

    approved: list[dict] = []
    approved_vecs: list[np.ndarray] = []
    for i, c in enumerate(candidates):
        if float(max_ex[i]) >= COSINE_THRESHOLD:
            drops["post_polish_cosine_existing"] += 1
            continue
        vec = cand_vecs[i]
        if approved_vecs and float((np.asarray(approved_vecs, dtype=np.float32) @ vec).max()) >= COSINE_THRESHOLD:
            drops["post_polish_cosine_intrabatch"] += 1
            continue
        approved.append(c)
        approved_vecs.append(vec)

    wave_id = "wave_dynamic_player_names"
    db.start_wave(wave_id, mode="dynamic_expansion", focus="player_name_cards_t1_t5")
    new_ids: list[str] = []
    new_vecs_list: list[np.ndarray] = []
    new_by_tier: Counter[str] = Counter()
    new_by_mode: Counter[str] = Counter()
    sample_new: list[dict] = []

    with db.connect() as conn:
        for c, vec in zip(approved, approved_vecs):
            qid = str(uuid.uuid4())
            tpl = extract_framing_template(c["text_en"])
            log_entries = [
                {"agent": "pro_dynamic_writer", "batch": c["_batch_id"], "action": "generated", "ts": now},
                {"agent": "pro_dynamic_critic", "action": c["_verdict"].lower(), "q": c["quality_score"], "ts": now},
            ]
            conn.execute(
                """
                INSERT INTO questions (
                    id, text_en, text_ar, follow_up_en, follow_up_ar, twist_variant_en, twist_variant_ar,
                    dynamic_mode, dynamic_text_en, dynamic_text_ar,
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
                    ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?,
                    'en', ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, 0, ?, 'ai_refined',
                    '[]', 'afterten_pro_dynamic', 'agent_pro_dynamic_writer', ?, 'production', ?, ?
                )
                """,
                (
                    qid, c["text_en"], c["text_ar"], c["follow_up_en"], c["follow_up_ar"], c["twist_variant_en"], c["twist_variant_ar"],
                    c["dynamic_mode"], c["dynamic_text_en"], c["dynamic_text_ar"],
                    c["text_en"],
                    c["primary_category"], c["boundary_tier"], c["concept_cluster_id"], tpl,
                    c["score_intellectual"], c["score_embarrassing"], c["score_emotional_depth"], c["score_sensitivity"],
                    c["score_spice_unfiltered"], c["score_familiarity_req"], c["score_humor_playful"], c["score_controversy"], c["score_energy_pace"],
                    json.dumps(c["vibe_tags"], ensure_ascii=False),
                    json.dumps(c["relationship_tiers"], ensure_ascii=False),
                    json.dumps(c["group_formats"], ensure_ascii=False),
                    json.dumps(c["theme_flavors"], ensure_ascii=False),
                    1 if c["is_theme_sprinkle"] else 0,
                    c["answer_mechanic"], c["est_discussion_mins"],
                    c["quality_score"], c["playtest_engagement_score"], c["originality_score"], c["translation_quality_score"], c["arabic_naturalness_score"],
                    1 if c["_verdict"] == "POLISH" else 0,
                    json.dumps(log_entries, ensure_ascii=False),
                    wave_id, now, now,
                ),
            )
            new_ids.append(qid)
            new_vecs_list.append(vec)
            new_by_tier[c["boundary_tier"]] += 1
            new_by_mode[c["dynamic_mode"]] += 1
            if len(sample_new) < 10:
                sample_new.append({"tier": c["boundary_tier"], "mode": c["dynamic_mode"], "q": c["quality_score"], "en": c["dynamic_text_en"], "ar": c["dynamic_text_ar"]})

    if new_ids:
        emb.save_embeddings("question", new_ids, np.asarray(new_vecs_list, dtype=np.float32))
    rebuild_stats = db.rebuild_all_fts_and_clusters()

    with db.connect() as conn:
        after_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        total_dyn = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND dynamic_mode != ''").fetchone()[0]
        dyn_by_tier = {r["boundary_tier"]: r["c"] for r in conn.execute("SELECT boundary_tier, COUNT(*) c FROM questions WHERE status='production' AND dynamic_mode != '' GROUP BY boundary_tier ORDER BY boundary_tier").fetchall()}
        dyn_by_mode = {r["dynamic_mode"]: r["c"] for r in conn.execute("SELECT dynamic_mode, COUNT(*) c FROM questions WHERE status='production' AND dynamic_mode != '' GROUP BY dynamic_mode").fetchall()}
        broken_placeholders = conn.execute(
            """
            SELECT COUNT(*) FROM questions
            WHERE status='production' AND dynamic_mode != '' AND (
                (dynamic_mode IN ('vs2','spotlight2') AND (dynamic_text_en NOT LIKE '%{p1}%' OR dynamic_text_en NOT LIKE '%{p2}%' OR dynamic_text_ar NOT LIKE '%{p1}%' OR dynamic_text_ar NOT LIKE '%{p2}%'))
                OR (dynamic_mode = 'rank3' AND (dynamic_text_en NOT LIKE '%{p1}%' OR dynamic_text_en NOT LIKE '%{p2}%' OR dynamic_text_en NOT LIKE '%{p3}%' OR dynamic_text_ar NOT LIKE '%{p1}%' OR dynamic_text_ar NOT LIKE '%{p2}%' OR dynamic_text_ar NOT LIKE '%{p3}%'))
            )
            """
        ).fetchone()[0]
        invariants = {
            "json_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%{\"%' OR text_ar LIKE '%{\"%')").fetchone()[0],
            "none_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(TRIM(COALESCE(follow_up_en,''))) IN ('none','n/a','null') OR LOWER(TRIM(COALESCE(twist_variant_en,''))) IN ('none','n/a','null'))").fetchone()[0],
            "esc_quote_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%\\\"%' OR text_ar LIKE '%\\\"%')").fetchone()[0],
            "broken_placeholders": broken_placeholders,
        }
        avg_new_q = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE wave_id=?", (wave_id,)).fetchone()[0]

    report = {
        "before_total": before_total,
        "after_total": after_total,
        "prong_a_converted": conv_applied,
        "prong_a_by_tier": dict(sorted(conv_by_tier.items())),
        "prong_a_by_mode": dict(conv_by_mode),
        "prong_b_critic_verdicts": dict(v_counts),
        "prong_b_drops": dict(drops),
        "prong_b_inserted": len(new_ids),
        "prong_b_avg_q": avg_new_q,
        "prong_b_by_tier": dict(sorted(new_by_tier.items())),
        "prong_b_by_mode": dict(new_by_mode),
        "total_dynamic_live": total_dyn,
        "total_dynamic_by_tier": dyn_by_tier,
        "total_dynamic_by_mode": dyn_by_mode,
        "invariants": invariants,
        "rebuild_stats": rebuild_stats,
        "sample_converted": sample_converted,
        "sample_new": sample_new,
    }
    db.finish_wave(wave_id, {k: v for k, v in report.items() if not k.startswith("sample_")})
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== DYNAMIC EXPANSION COMPLETE ===")
    print(f"Total prod: {before_total} -> {after_total} (+{len(new_ids)} new, avg_q={avg_new_q})")
    print(f"Total dynamic player-name cards live: {total_dyn} (converted={conv_applied} + new={len(new_ids)})")
    print(f"Dynamic by tier: {dyn_by_tier}")
    print(f"Dynamic by mode: {dyn_by_mode}")
    print(f"Invariants: {invariants}")


if __name__ == "__main__":
    main()
