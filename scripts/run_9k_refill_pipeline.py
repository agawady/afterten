"""Dual-corpus dedupe (--stage dedupe) and strict >=91 insert (--stage apply) for Round 2 9k refill."""

from __future__ import annotations

import json
import re
import sys
import uuid
from collections import Counter
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH, RELATIONSHIP_TIERS, SLIDER_AXES, VIBE_TAGS
from question_engine.db import Database, utcnow_iso
from question_engine.embeddings import EmbeddingEngine
from question_engine.filters import check_arabic_antipatterns, extract_framing_template, normalize_whitespace, validate_record_for_production

BASE_DIR = PROJECT_ROOT / "data" / "topup_9k_r2"
RAW_DIR = BASE_DIR / "raw"
DEDUPED_PATH = BASE_DIR / "deduped_r2.json"
CRITIQUE_DIR = BASE_DIR / "critique"
REPORT_PATH = BASE_DIR / "apply_report_r2.json"

COSINE_THRESHOLD = 0.78
POINTING_RE = re.compile(r"\b(?:who in this room|who at this table|who here|who among us|point at|point to someone)\b|(?:من في هذه الجلسة|من في هذه الغرفة|من بيننا|أشر إلى)", re.I)
GROSS_RE = re.compile(r"\b(?:feces|poop|vomit|urine|cannibal|severed|mutilat|sulfuric acid|anus|self[- ]harm|kill yourself|commit suicide)\b|(?:براز|قيء|بول|أكل لحوم البشر|تشويه الجسد|حمض الكبريتيك|شرج|اقتل نفسك|انتحر)", re.I)
SEX_RE = re.compile(r"\b(?:sex|sexual|bedroom|kink|fetish|orgasm|naked|nude|nudes|hookup|hook up|one-night|threesome|foreplay|masturbat|porn|erotic|blowjob|oral sex)\b|(?:جنس|جنسي|جنسية|السرير|عاري|عارية|نشوة|إباحية|استمناء|ممارسة الجنس)", re.I)
NONE_LEAK_RE = re.compile(r"^\s*(?:none|n/a|null|nil|لا يوجد|لا شيء|غير متوفر)\s*\.?\s*$", re.I)
SAFE_FORBIDDEN = {"safe_for_anyone", "coworker_friendly", "zero_awkwardness", "cool_casual", "warm_up"}


def clean_str(v: object) -> str:
    s = normalize_whitespace(str(v or "").replace('\\"', '"').replace("\\'", "'").replace("```", ""))
    return "" if NONE_LEAK_RE.match(s) else s


def check_ph(mode: str, txt: str) -> bool:
    return ("{p1}" in txt and "{p2}" in txt and "{p3}" not in txt) if mode in ("vs2", "spotlight2") else ("{p1}" in txt and "{p2}" in txt and "{p3}" in txt) if mode == "rank3" else False


def sanitize(c: dict) -> dict:
    out = dict(c)
    is_dyn = bool(out.get("_is_dynamic"))
    for k in ("text_en", "text_ar", "follow_up_en", "follow_up_ar", "twist_variant_en", "twist_variant_ar", "concept_cluster_id", "dynamic_text_en", "dynamic_text_ar"):
        out[k] = clean_str(out.get(k, ""))
    if is_dyn:
        for k in ("dynamic_text_en", "dynamic_text_ar"):
            out[k] = out[k].replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
    else:
        out["dynamic_mode"] = out["dynamic_text_en"] = out["dynamic_text_ar"] = ""
    if out["text_en"] and not out["text_en"].endswith("?"):
        out["text_en"] = out["text_en"].rstrip(".!") + "?"
    if is_dyn and out.get("dynamic_mode") in ("vs2", "spotlight2") and out["dynamic_text_en"] and not out["dynamic_text_en"].endswith("?"):
        out["dynamic_text_en"] = out["dynamic_text_en"].rstrip(".!") + "?"
    for ax in SLIDER_AXES:
        try:
            out[ax] = max(0, min(100, int(round(float(out.get(ax, 50))))))
        except Exception:
            out[ax] = 50
    tier = out.get("boundary_tier", "tier_3_bold_personal")
    vibes = [v for v in (out.get("vibe_tags") or []) if v in VIBE_TAGS]
    if tier in ("tier_3_bold_personal", "tier_4_spicy_deep", "tier_5_no_limits"):
        vibes = [v for v in vibes if v not in SAFE_FORBIDDEN]
    if tier == "tier_2_casual_candid":
        vibes = [v for v in vibes if v not in {"no_limits", "spicy_adult", "taboo", "dark_humor"}]
        out["score_spice_unfiltered"] = min(out["score_spice_unfiltered"], 42)
    elif tier in ("tier_3_bold_personal", "tier_4_spicy_deep"):
        vibes = [v for v in vibes if v not in {"no_limits", "spicy_adult"}]
    elif tier == "tier_5_no_limits":
        vibes = [v for v in vibes if v != "spicy_adult"]
        if "no_limits" not in vibes:
            vibes.insert(0, "no_limits")
        out["score_spice_unfiltered"] = max(68, out["score_spice_unfiltered"])
    out["vibe_tags"] = list(dict.fromkeys(vibes or (["no_limits", "bold_honesty"] if tier == "tier_5_no_limits" else ["bold_honesty", "midnight_talk"])))[:6]
    rels = [r for r in (out.get("relationship_tiers") or []) if r in RELATIONSHIP_TIERS and (tier not in ("tier_4_spicy_deep", "tier_5_no_limits") or r not in ("strangers", "coworkers", "new_acquaintances"))]
    out["relationship_tiers"] = list(dict.fromkeys(rels or ["close_friends", "best_friends", "couples"]))
    out["group_formats"] = ["small_group_3_5", "medium_group_6_10", "party_large", "point_at_someone"] if is_dyn else ["everyone_answers", "small_group_3_5", "medium_group_6_10"]
    out["theme_flavors"] = ["universal"]
    out["is_theme_sprinkle"] = False
    out["est_discussion_mins"] = max(3, min(10, int(out.get("est_discussion_mins", 5))))
    out["quality_score"], out["playtest_engagement_score"], out["originality_score"], out["translation_quality_score"], out["arabic_naturalness_score"] = 92, 90, 88, 93, 93
    return out


def stage_dedupe() -> None:
    raw = [c for f in sorted(RAW_DIR.glob("*.json")) for c in json.loads(f.read_text(encoding="utf-8")).get("cards", [])]
    rejects: Counter[str] = Counter()
    hyg = []
    for c in raw:
        sc = sanitize(c)
        is_dyn = bool(sc.get("_is_dynamic"))
        if not all([sc["follow_up_en"], sc["follow_up_ar"], sc["twist_variant_en"], sc["twist_variant_ar"]]):
            rejects["missing_fu_tw"] += 1
            continue
        txt = " | ".join([sc["text_en"], sc["text_ar"], sc["follow_up_en"], sc["follow_up_ar"], sc["twist_variant_en"], sc["twist_variant_ar"]])
        if not is_dyn and POINTING_RE.search(txt):
            rejects["pointing"] += 1
            continue
        if is_dyn:
            if sc.get("dynamic_mode") not in ("vs2", "spotlight2", "rank3") or not check_ph(sc["dynamic_mode"], sc["dynamic_text_en"]) or not check_ph(sc["dynamic_mode"], sc["dynamic_text_ar"]) or any(p in txt for p in ("{p1}", "{p2}", "{p3}")):
                rejects["bad_ph"] += 1
                continue
            if check_arabic_antipatterns(sc["dynamic_text_ar"].replace("{p1}", "أحمد").replace("{p2}", "سارة").replace("{p3}", "عمر")):
                rejects["dyn_ar"] += 1
                continue
            txt += " | " + sc["dynamic_text_en"] + " | " + sc["dynamic_text_ar"]
        if GROSS_RE.search(txt) or SEX_RE.search(txt):
            rejects["gross_or_sex"] += 1
            continue
        if validate_record_for_production(sc):
            rejects["schema"] += 1
            continue
        hyg.append(sc)

    db = Database(DEFAULT_DB_PATH)
    emb = EmbeddingEngine(db)
    emb.ensure_question_embeddings(("production",))
    with db.connect() as conn:
        live_ids = [r["id"] for r in conn.execute("SELECT id FROM questions WHERE status='production'").fetchall()]
        quar_rows = conn.execute("SELECT id, text_en FROM questions WHERE status='quarantined_silly'").fetchall()
    _, live_mat = emb.load_embeddings("question", live_ids)
    qids = [r["id"] for r in quar_rows]
    lq, quar_mat = emb.load_embeddings("question", qids)
    if len(lq) < len(qids):
        quar_mat = emb.encode([r["text_en"] for r in quar_rows], batch_size=128)
    vecs = emb.encode([c["text_en"] for c in hyg], batch_size=128)
    ml = (vecs @ live_mat.T).max(axis=1)
    mq = (vecs @ quar_mat.T).max(axis=1)

    kept, kvecs = [], []
    for i, sc in enumerate(hyg):
        if float(ml[i]) >= COSINE_THRESHOLD:
            rejects["cos_live"] += 1
            continue
        if float(mq[i]) >= COSINE_THRESHOLD:
            rejects["cos_quar"] += 1
            continue
        if kvecs and float((np.asarray(kvecs, dtype=np.float32) @ vecs[i]).max()) >= COSINE_THRESHOLD:
            rejects["cos_intra"] += 1
            continue
        sc["framing_template"] = extract_framing_template(sc["text_en"])
        sc["_idx"] = len(kept)
        kept.append(sc)
        kvecs.append(vecs[i])

    DEDUPED_PATH.write_text(json.dumps({"total_raw": len(raw), "total_deduped": len(kept), "rejects": dict(rejects), "cards": kept}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"R2 DEDUPE: raw={len(raw)} -> hyg={len(hyg)} -> kept={len(kept)} | rejects={dict(rejects)}")


def stage_apply() -> None:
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
        if m.get("_is_dynamic") and (not check_ph(m["dynamic_mode"], m["dynamic_text_en"]) or not check_ph(m["dynamic_mode"], m["dynamic_text_ar"]) or check_arabic_antipatterns(m["dynamic_text_ar"].replace("{p1}", "أحمد").replace("{p2}", "سارة").replace("{p3}", "عمر"))):
            drops["bad_dyn"] += 1
            continue
        if validate_record_for_production(m):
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

    wave_id = "wave_9k_elite_topup_r2"
    db.start_wave(wave_id, mode="elite_topup_r2", focus="cross_9000_zero_compromise")
    now = utcnow_iso()
    new_ids, new_vecs = [], []
    by_tier: Counter[str] = Counter()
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
                ) VALUES (?,?,?,?,?,?,?,?,?,?,'en',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'ai_refined','[]','afterten_pro_9k','agent_pro_9k_r2',?,'production',?,?)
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
                    1 if c["_verdict"] == "POLISH" else 0, 0, json.dumps([{"agent": "pro_9k_r2", "action": c["_verdict"].lower(), "q": c["quality_score"], "ts": now}], ensure_ascii=False),
                    wave_id, now, now,
                ),
            )
            new_ids.append(qid)
            new_vecs.append(vec)
            by_tier[c["boundary_tier"]] += 1

    if new_ids:
        emb.save_embeddings("question", new_ids, np.asarray(new_vecs, dtype=np.float32))
    db.rebuild_all_fts_and_clusters()

    with db.connect() as conn:
        after_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        after_avg = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE status='production'").fetchone()[0]
        new_avg = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE wave_id=?", (wave_id,)).fetchone()[0]
        total_dyn = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND dynamic_mode != ''").fetchone()[0]
        tier_totals = {r["boundary_tier"]: r["c"] for r in conn.execute("SELECT boundary_tier, COUNT(*) c FROM questions WHERE status='production' GROUP BY boundary_tier ORDER BY boundary_tier").fetchall()}
        samples = [dict(r) for r in conn.execute("SELECT boundary_tier, primary_category, dynamic_mode, quality_score, COALESCE(NULLIF(dynamic_text_en,''), text_en) en, COALESCE(NULLIF(dynamic_text_ar,''), text_ar) ar FROM questions WHERE wave_id IN ('wave_9k_elite_topup','wave_9k_elite_topup_r2') ORDER BY quality_score DESC, RANDOM() LIMIT 8").fetchall()]
        invariants = {
            "json_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%{\"%' OR text_ar LIKE '%{\"%')").fetchone()[0],
            "none_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(TRIM(COALESCE(follow_up_en,''))) IN ('none','n/a','null') OR LOWER(TRIM(COALESCE(twist_variant_en,''))) IN ('none','n/a','null'))").fetchone()[0],
            "esc_quote_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%\\\"%' OR text_ar LIKE '%\\\"%')").fetchone()[0],
        }
    report = {"before_total": before_total, "after_total": after_total, "inserted_r2": len(new_ids), "new_avg_r2": new_avg, "before_avg": before_avg, "after_avg": after_avg, "total_dynamic_live": total_dyn, "verdicts": dict(v_counts), "drops": dict(drops), "new_by_tier": dict(sorted(by_tier.items())), "tier_totals": tier_totals, "invariants": invariants, "samples": samples}
    db.finish_wave(wave_id, {k: v for k, v in report.items() if k != "samples"})
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"R2 APPLIED: {before_total} -> {after_total} (+{len(new_ids)}, r2_avg_q={new_avg}, global_avg: {before_avg} -> {after_avg})")
    print(f"Verdicts: {dict(v_counts)} | drops: {dict(drops)} | tiers: {tier_totals} | dyn={total_dyn}")
    print(f"Invariants: {invariants}")


if __name__ == "__main__":
    stage_dedupe() if "--stage" in sys.argv and sys.argv[sys.argv.index("--stage") + 1] == "dedupe" else stage_apply()
