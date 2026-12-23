"""Back up DB, apply strict >=91 10k milestone cards, second-pass dual-corpus dedupe, rebuild FTS & verify invariants."""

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

BASE_DIR = PROJECT_ROOT / "data" / "topup_10k"
DEDUPED_PATH = BASE_DIR / "deduped_10k.json"
CRITIQUE_DIR = BASE_DIR / "critique"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_10k_topup.sqlite"
REPORT_PATH = BASE_DIR / "apply_report_10k.json"

COSINE_THRESHOLD = 0.78
POINTING_RE = re.compile(r"\b(?:who in this room|who at this table|who here|who among us|point at|point to someone)\b|(?:من في هذه الجلسة|من في هذه الغرفة|من بيننا|أشر إلى)", re.I)


def clean_str(v: object) -> str:
    return normalize_whitespace(str(v or "").replace('\\"', '"').replace("\\'", "'").replace("```", ""))


def check_ph(mode: str, txt: str) -> bool:
    return ("{p1}" in txt and "{p2}" in txt and "{p3}" not in txt) if mode in ("vs2", "spotlight2") else ("{p1}" in txt and "{p2}" in txt and "{p3}" in txt) if mode == "rank3" else False


def main() -> None:
    shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
    print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")

    deduped = json.loads(DEDUPED_PATH.read_text(encoding="utf-8"))
    by_idx = {c["_idx"]: dict(c) for c in deduped["cards"]}
    verdicts = {int(d["idx"]): d for f in sorted(CRITIQUE_DIR.glob("chunk_*.json")) for d in json.loads(f.read_text(encoding="utf-8")).get("decisions", [])}

    v_counts: Counter[str] = Counter()
    drops: Counter[str] = Counter()
    cands = []

    for idx, card in sorted(by_idx.items()):
        v = verdicts.get(idx)
        if not v:
            continue
        vd = v.get("verdict", "REJECT")
        v_counts[vd] += 1
        if vd not in ("APPROVE", "POLISH"):
            continue
        q, pl, og, tr, ar = int(v.get("quality_score", 0)), int(v.get("playtest_engagement_score", 0)), int(v.get("originality_score", 0)), int(v.get("translation_quality_score", 0)), int(v.get("arabic_naturalness_score", 0))
        if q < 91 or pl < 89 or og < 87 or tr < 93 or ar < 93:
            drops["below_91"] += 1
            continue
        m = dict(card)
        m["quality_score"], m["playtest_engagement_score"], m["originality_score"], m["translation_quality_score"], m["arabic_naturalness_score"] = min(99, q), min(99, pl), min(99, og), min(99, tr), min(99, ar)
        if vd == "POLISH":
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
        if is_dyn and (not check_ph(m["dynamic_mode"], m["dynamic_text_en"]) or not check_ph(m["dynamic_mode"], m["dynamic_text_ar"]) or check_arabic_antipatterns(m["dynamic_text_ar"].replace("{p1}", "أحمد").replace("{p2}", "سارة").replace("{p3}", "عمر"))):
            drops["bad_dyn"] += 1
            continue
        if validate_record_for_production(m):
            if vd == "POLISH":
                fb = dict(card)
                for ks in ("quality_score", "playtest_engagement_score", "originality_score", "translation_quality_score", "arabic_naturalness_score"):
                    fb[ks] = m[ks]
                if not validate_record_for_production(fb):
                    m = fb
                else:
                    drops["validation"] += 1
                    continue
            else:
                drops["validation"] += 1
                continue
        m["_verdict"] = vd
        cands.append(m)

    db = Database(DEFAULT_DB_PATH)
    emb = EmbeddingEngine(db)
    with db.connect() as conn:
        before_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        before_avg = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE status='production'").fetchone()[0]
        live_ids = [r["id"] for r in conn.execute("SELECT id FROM questions WHERE status='production'").fetchall()]
        quar_rows = conn.execute("SELECT id, text_en FROM questions WHERE status='quarantined_silly'").fetchall()
    _, live_mat = emb.load_embeddings("question", live_ids)
    quar_mat = emb.encode([r["text_en"] for r in quar_rows], batch_size=128)
    vecs = emb.encode([c["text_en"] for c in cands], batch_size=128)
    ml, mq = (vecs @ live_mat.T).max(axis=1), (vecs @ quar_mat.T).max(axis=1)

    approved, avecs = [], []
    for i, c in enumerate(cands):
        if float(ml[i]) >= COSINE_THRESHOLD or float(mq[i]) >= COSINE_THRESHOLD:
            drops["post_cos_existing"] += 1
            continue
        if avecs and float((np.asarray(avecs, dtype=np.float32) @ vecs[i]).max()) >= COSINE_THRESHOLD:
            drops["post_cos_intra"] += 1
            continue
        approved.append(c)
        avecs.append(vecs[i])

    wave_id = "wave_10k_elite_milestone"
    db.start_wave(wave_id, mode="elite_10k", focus="reach_10000_zero_compromise")
    now = utcnow_iso()
    new_ids, new_vecs = [], []
    by_tier: Counter[str] = Counter()
    by_cat: Counter[str] = Counter()
    new_dyn = 0

    with db.connect() as conn:
        for c, vec in zip(approved, avecs):
            qid = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO questions (
                    id, text_en, text_ar, follow_up_en, follow_up_ar, twist_variant_en, twist_variant_ar,
                    dynamic_mode, dynamic_text_en, dynamic_text_ar, original_language, raw_text_original,
                    primary_category, boundary_tier, concept_cluster_id, framing_template,
                    score_intellectual, score_embarrassing, score_emotional_depth, score_sensitivity,
                    score_spice_unfiltered, score_familiarity_req, score_humor_playful, score_controversy, score_energy_pace,
                    vibe_tags, relationship_tiers, group_formats, theme_flavors, is_theme_sprinkle,
                    answer_mechanic, est_discussion_mins,
                    quality_score, playtest_engagement_score, originality_score, translation_quality_score, arabic_naturalness_score,
                    rewrite_cycles, retranslation_cycles, agent_critique_log, edit_status,
                    source_urls, source_domain, discovered_by_agent, wave_id, status, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,'en',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'ai_refined','[]','afterten_pro_10k','agent_pro_10k',?,'production',?,?)
                """,
                (
                    qid, c["text_en"], c["text_ar"], c["follow_up_en"], c["follow_up_ar"], c["twist_variant_en"], c["twist_variant_ar"],
                    c.get("dynamic_mode", ""), c.get("dynamic_text_en", ""), c.get("dynamic_text_ar", ""), c["text_en"],
                    c["primary_category"], c["boundary_tier"], c["concept_cluster_id"], extract_framing_template(c["text_en"]),
                    c["score_intellectual"], c["score_embarrassing"], c["score_emotional_depth"], c["score_sensitivity"],
                    c["score_spice_unfiltered"], c["score_familiarity_req"], c["score_humor_playful"], c["score_controversy"], c["score_energy_pace"],
                    json.dumps(c["vibe_tags"], ensure_ascii=False), json.dumps(c["relationship_tiers"], ensure_ascii=False), json.dumps(c["group_formats"], ensure_ascii=False), json.dumps(c["theme_flavors"], ensure_ascii=False), 1 if c["is_theme_sprinkle"] else 0,
                    c["answer_mechanic"], c["est_discussion_mins"],
                    c["quality_score"], c["playtest_engagement_score"], c["originality_score"], c["translation_quality_score"], c["arabic_naturalness_score"],
                    1 if c["_verdict"] == "POLISH" else 0, 0, json.dumps([{"agent": "pro_10k", "action": c["_verdict"].lower(), "q": c["quality_score"], "ts": now}], ensure_ascii=False),
                    wave_id, now, now,
                ),
            )
            new_ids.append(qid)
            new_vecs.append(vec)
            by_tier[c["boundary_tier"]] += 1
            by_cat[c["primary_category"]] += 1
            if c.get("dynamic_mode"):
                new_dyn += 1

    if new_ids:
        emb.save_embeddings("question", new_ids, np.asarray(new_vecs, dtype=np.float32))
    rebuild_stats = db.rebuild_all_fts_and_clusters()

    with db.connect() as conn:
        after_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        after_avg = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE status='production'").fetchone()[0]
        new_avg = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE wave_id=?", (wave_id,)).fetchone()[0]
        total_dyn = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND dynamic_mode != ''").fetchone()[0]
        tier_totals = {r["boundary_tier"]: r["c"] for r in conn.execute("SELECT boundary_tier, COUNT(*) c FROM questions WHERE status='production' GROUP BY boundary_tier ORDER BY boundary_tier").fetchall()}
        cat_totals = {r["primary_category"]: r["c"] for r in conn.execute("SELECT primary_category, COUNT(*) c FROM questions WHERE status='production' GROUP BY primary_category ORDER BY c ASC").fetchall()}
        tf_totals = {}
        for r in conn.execute("SELECT theme_flavors FROM questions WHERE status='production'").fetchall():
            for t in json.loads(r["theme_flavors"] or '["universal"]'):
                tf_totals[t] = tf_totals.get(t, 0) + 1
        samples = [dict(r) for r in conn.execute("SELECT boundary_tier, primary_category, dynamic_mode, quality_score, COALESCE(NULLIF(dynamic_text_en,''), text_en) en, COALESCE(NULLIF(dynamic_text_ar,''), text_ar) ar FROM questions WHERE wave_id=? ORDER BY quality_score DESC, RANDOM() LIMIT 10", (wave_id,)).fetchall()]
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
        "before_total": before_total, "after_total": after_total, "inserted": len(new_ids),
        "new_avg_q": new_avg, "before_avg_q": before_avg, "after_avg_q": after_avg,
        "new_dynamic": new_dyn, "total_dynamic_live": total_dyn,
        "verdicts": dict(v_counts), "drops": dict(drops),
        "new_by_tier": dict(sorted(by_tier.items())), "new_by_category": dict(sorted(by_cat.items())),
        "tier_totals": tier_totals, "cat_totals": cat_totals,
        "theme_totals": dict(sorted(tf_totals.items(), key=lambda x: x[1])),
        "invariants": invariants, "rebuild_stats": rebuild_stats, "samples": samples,
    }
    db.finish_wave(wave_id, {k: v for k, v in report.items() if k != "samples"})
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n=== 10K MILESTONE APPLIED ===")
    print(f"Total prod: {before_total} -> {after_total} (+{len(new_ids)}, new_avg_q={new_avg}, global_avg_q: {before_avg} -> {after_avg})")
    print(f"Dynamic: +{new_dyn} (total live={total_dyn})")
    print(f"Tiers: {tier_totals}")
    print(f"Categories: {cat_totals}")
    print(f"Verdicts: {dict(v_counts)} | drops: {dict(drops)}")
    print(f"Invariants: {invariants}")


if __name__ == "__main__":
    main()
