"""Back up DB, merge strict >=91 9k elite top-up cards, re-dedupe against live+quarantined, insert, rebuild FTS."""

from __future__ import annotations

import json
import re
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

BASE_DIR = PROJECT_ROOT / "data" / "topup_9k"
DEDUPED_PATH = BASE_DIR / "deduped_9k.json"
CRITIQUE_DIR = BASE_DIR / "critique"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_9k_topup.sqlite"
REPORT_PATH = BASE_DIR / "apply_report.json"

COSINE_THRESHOLD = 0.78
POINTING_RE = re.compile(
    r"\b(?:who in this room|who at this table|who in the room|who here|who among us|point at|point to someone)\b|"
    r"(?:من في هذه الجلسة|من في هذه الغرفة|من بيننا|من على هذه الطاولة|أشر إلى|أشيروا إلى)",
    re.I,
)


def clean_str(val: object) -> str:
    return normalize_whitespace(str(val or "").replace('\\"', '"').replace("\\'", "'").replace("```", ""))


def check_placeholders(mode: str, txt: str) -> bool:
    if mode in ("vs2", "spotlight2"):
        return "{p1}" in txt and "{p2}" in txt and "{p3}" not in txt
    if mode == "rank3":
        return "{p1}" in txt and "{p2}" in txt and "{p3}" in txt
    return False


def main() -> None:
    shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
    print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")

    deduped = json.loads(DEDUPED_PATH.read_text(encoding="utf-8"))
    by_idx = {c["_idx"]: dict(c) for c in deduped["cards"]}
    verdicts: dict[int, dict] = {}
    for f in sorted(CRITIQUE_DIR.glob("chunk_*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for dec in d.get("decisions", []):
            verdicts[int(dec["idx"])] = dec

    v_counts: Counter[str] = Counter()
    drops: Counter[str] = Counter()
    candidates = []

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
        if q < 91 or pl < 89 or og < 87 or tr < 93 or ar_sc < 93:
            drops["below_91_bar"] += 1
            continue

        m = dict(card)
        m["quality_score"] = min(99, q)
        m["playtest_engagement_score"] = min(99, pl)
        m["originality_score"] = min(99, og)
        m["translation_quality_score"] = min(99, tr)
        m["arabic_naturalness_score"] = min(99, ar_sc)
        if verdict == "POLISH":
            for fld in ("text_en", "text_ar", "dynamic_text_en", "dynamic_text_ar", "follow_up_ar", "twist_variant_ar"):
                val = clean_str(v.get(fld, "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
                if val:
                    m[fld] = val
        if not m["text_en"].endswith("?"):
            m["text_en"] = m["text_en"].rstrip(".!") + "?"

        is_dyn = bool(m.get("_is_dynamic"))
        if not is_dyn and POINTING_RE.search(m["text_en"] + " " + m["text_ar"]):
            drops["pointing_leak"] += 1
            continue
        if is_dyn:
            if not check_placeholders(m["dynamic_mode"], m["dynamic_text_en"]) or not check_placeholders(m["dynamic_mode"], m["dynamic_text_ar"]):
                drops["bad_placeholders"] += 1
                continue
            if check_arabic_antipatterns(m["dynamic_text_ar"].replace("{p1}", "أحمد").replace("{p2}", "سارة").replace("{p3}", "عمر")):
                drops["dyn_ar_antipattern"] += 1
                continue

        if validate_record_for_production(m):
            if verdict == "POLISH":
                fb = dict(card)
                for ks in ("quality_score", "playtest_engagement_score", "originality_score", "translation_quality_score", "arabic_naturalness_score"):
                    fb[ks] = m[ks]
                if not validate_record_for_production(fb):
                    m = fb
                else:
                    drops["validation_fail"] += 1
                    continue
            else:
                drops["validation_fail"] += 1
                continue
        m["_verdict"] = verdict
        candidates.append(m)

    db = Database(DEFAULT_DB_PATH)
    emb = EmbeddingEngine(db)
    with db.connect() as conn:
        before_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        before_avg_q = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE status='production'").fetchone()[0]
        live_ids = [r["id"] for r in conn.execute("SELECT id FROM questions WHERE status='production'").fetchall()]
        quar_rows = conn.execute("SELECT id, text_en FROM questions WHERE status='quarantined_silly'").fetchall()

    _, live_mat = emb.load_embeddings("question", live_ids)
    quar_ids = [r["id"] for r in quar_rows]
    loaded_qids, quar_mat = emb.load_embeddings("question", quar_ids)
    if len(loaded_qids) < len(quar_ids):
        quar_mat = emb.encode([r["text_en"] for r in quar_rows], batch_size=128)

    cand_vecs = emb.encode([c["text_en"] for c in candidates], batch_size=128)
    max_live = (cand_vecs @ live_mat.T).max(axis=1)
    max_quar = (cand_vecs @ quar_mat.T).max(axis=1) if quar_mat.shape[0] > 0 else np.zeros(len(candidates), dtype=np.float32)

    approved = []
    approved_vecs = []
    for i, c in enumerate(candidates):
        if float(max_live[i]) >= COSINE_THRESHOLD:
            drops["post_polish_cosine_live"] += 1
            continue
        if float(max_quar[i]) >= COSINE_THRESHOLD:
            drops["post_polish_cosine_quar"] += 1
            continue
        vec = cand_vecs[i]
        if approved_vecs and float((np.asarray(approved_vecs, dtype=np.float32) @ vec).max()) >= COSINE_THRESHOLD:
            drops["post_polish_cosine_intrabatch"] += 1
            continue
        approved.append(c)
        approved_vecs.append(vec)

    wave_id = "wave_9k_elite_topup"
    db.start_wave(wave_id, mode="elite_topup", focus="reach_9000_zero_compromise")
    now = utcnow_iso()
    new_ids = []
    new_vecs_list = []
    by_tier: Counter[str] = Counter()
    by_cat: Counter[str] = Counter()
    new_dyn = 0
    samples = []

    with db.connect() as conn:
        for c, vec in zip(approved, approved_vecs):
            qid = str(uuid.uuid4())
            tpl = extract_framing_template(c["text_en"])
            log_entries = [
                {"agent": "pro_9k_writer", "batch": c["_batch_id"], "action": "generated", "ts": now},
                {"agent": "pro_9k_critic", "action": c["_verdict"].lower(), "q": c["quality_score"], "ts": now},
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
                    '[]', 'afterten_pro_9k', 'agent_pro_9k_writer', ?, 'production', ?, ?
                )
                """,
                (
                    qid, c["text_en"], c["text_ar"], c["follow_up_en"], c["follow_up_ar"], c["twist_variant_en"], c["twist_variant_ar"],
                    c.get("dynamic_mode", ""), c.get("dynamic_text_en", ""), c.get("dynamic_text_ar", ""),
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
            by_tier[c["boundary_tier"]] += 1
            by_cat[c["primary_category"]] += 1
            if c.get("dynamic_mode"):
                new_dyn += 1
            if len(samples) < 10 and c["quality_score"] >= 95:
                samples.append({
                    "tier": c["boundary_tier"], "cat": c["primary_category"], "q": c["quality_score"],
                    "dyn_mode": c.get("dynamic_mode", ""),
                    "en": c.get("dynamic_text_en") or c["text_en"],
                    "ar": c.get("dynamic_text_ar") or c["text_ar"],
                })

    if new_ids:
        emb.save_embeddings("question", new_ids, np.asarray(new_vecs_list, dtype=np.float32))
    rebuild_stats = db.rebuild_all_fts_and_clusters()

    with db.connect() as conn:
        after_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        after_avg_q = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE status='production'").fetchone()[0]
        new_avg_q = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE wave_id=?", (wave_id,)).fetchone()[0]
        tier_totals = {r["boundary_tier"]: r["c"] for r in conn.execute("SELECT boundary_tier, COUNT(*) c FROM questions WHERE status='production' GROUP BY boundary_tier ORDER BY boundary_tier").fetchall()}
        total_dyn = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND dynamic_mode != ''").fetchone()[0]
        invariants = {
            "json_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%{\"%' OR text_ar LIKE '%{\"%')").fetchone()[0],
            "none_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(TRIM(COALESCE(follow_up_en,''))) IN ('none','n/a','null') OR LOWER(TRIM(COALESCE(twist_variant_en,''))) IN ('none','n/a','null'))").fetchone()[0],
            "esc_quote_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%\\\"%' OR text_ar LIKE '%\\\"%')").fetchone()[0],
            "broken_placeholders": conn.execute(
                """
                SELECT COUNT(*) FROM questions
                WHERE status='production' AND dynamic_mode != '' AND (
                    (dynamic_mode IN ('vs2','spotlight2') AND (dynamic_text_en NOT LIKE '%{p1}%' OR dynamic_text_en NOT LIKE '%{p2}%' OR dynamic_text_ar NOT LIKE '%{p1}%' OR dynamic_text_ar NOT LIKE '%{p2}%'))
                    OR (dynamic_mode = 'rank3' AND (dynamic_text_en NOT LIKE '%{p1}%' OR dynamic_text_en NOT LIKE '%{p2}%' OR dynamic_text_en NOT LIKE '%{p3}%' OR dynamic_text_ar NOT LIKE '%{p1}%' OR dynamic_text_ar NOT LIKE '%{p2}%' OR dynamic_text_ar NOT LIKE '%{p3}%'))
                )
                """
            ).fetchone()[0],
        }

    report = {
        "before_total": before_total,
        "after_total": after_total,
        "inserted": len(new_ids),
        "new_dynamic_cards": new_dyn,
        "total_dynamic_live": total_dyn,
        "before_avg_q": before_avg_q,
        "after_avg_q": after_avg_q,
        "new_avg_q": new_avg_q,
        "critic_verdicts": dict(v_counts),
        "drops": dict(drops),
        "new_by_tier": dict(sorted(by_tier.items())),
        "new_by_category": dict(sorted(by_cat.items())),
        "tier_totals": tier_totals,
        "invariants": invariants,
        "rebuild_stats": rebuild_stats,
        "samples": samples,
    }
    db.finish_wave(wave_id, {k: v for k, v in report.items() if k != "samples"})
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== 9K ELITE TOP-UP APPLIED ===")
    print(f"Total prod: {before_total} -> {after_total} (+{len(new_ids)}, new_avg_q={new_avg_q}, global_avg_q: {before_avg_q} -> {after_avg_q})")
    print(f"New by tier: {dict(sorted(by_tier.items()))}")
    print(f"New dynamic: +{new_dyn} (total dynamic live: {total_dyn})")
    print(f"Tier totals: {tier_totals}")
    print(f"Critic verdicts: {dict(v_counts)} | drops: {dict(drops)}")
    print(f"Invariants: {invariants}")


if __name__ == "__main__":
    main()
