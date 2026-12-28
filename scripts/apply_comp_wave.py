"""Back up DB, apply double-checked >=92 Competition Wave triple-mode cards, second-pass dual-corpus dedupe, embed, rebuild FTS & verify invariants."""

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

BASE_DIR = PROJECT_ROOT / "data" / "comp_wave"
DEDUPED_PATH = BASE_DIR / "deduped_comp.json"
CRITIQUE_DIR = BASE_DIR / "critique"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_comp_wave.sqlite"
REPORT_PATH = BASE_DIR / "apply_report_comp.json"

COSINE_THRESHOLD = 0.78

POINTING_RE = re.compile(
    r"\b(?:who in this room|who at this table|who in the room|who here|who among us|point at|point to someone)\b|"
    r"(?:من في هذه الجلسة|من في هذه الغرفة|من بيننا|أشر إلى)",
    re.I,
)
SEX_RE = re.compile(
    r"\b(?:sex|sexual|bedroom|kink|fetish|orgasm|naked|nude|nudes|hookup|hook up|one-night|threesome|foreplay|masturbat|porn|erotic|blowjob|oral sex)\b|"
    r"(?:جنس|جنسي|جنسية|السرير|عاري|عارية|نشوة|إباحية|استمناء|ممارسة الجنس)",
    re.I,
)
LAZY_OPT_RE = re.compile(
    r"^\s*(?:other|it depends|depends|none of the above|none|both|neither|all of the above|skip|something else|n/a|غير ذلك|حسب الموقف|حسب الظروف|لا شيء مما سبق|كلاهما|لا هذا ولا ذاك|الجميع|أخرى|شيء آخر)\s*\.?\s*$",
    re.I,
)


def clean_str(v: object) -> str:
    return normalize_whitespace(str(v or "").replace('\\"', '"').replace("\\'", "'").replace("```", ""))


def has_any_ph(txt: str) -> bool:
    return any(p in txt for p in ("{p1}", "{p2}", "{p3}"))


def check_p1_only(txt: str) -> bool:
    return "{p1}" in txt and "{p2}" not in txt and "{p3}" not in txt


def validate_options(oe: list[str], oa: list[str]) -> bool:
    if not (2 <= len(oe) <= 4 and len(oe) == len(oa)):
        return False
    if any(not x or has_any_ph(x) or LAZY_OPT_RE.match(x) for x in oe + oa):
        return False
    if len({x.lower() for x in oe}) < len(oe) or len(set(oa)) < len(oa):
        return False
    return True


def is_valid_card(m: dict) -> bool:
    if POINTING_RE.search(m["text_en"] + " " + m["text_ar"]):
        return False
    blob = " | ".join([
        m["text_en"], m["text_ar"], m["dynamic_text_en"], m["dynamic_text_ar"],
        m["choice_prompt_en"], m["choice_prompt_ar"], m.get("follow_up_ar", ""), m.get("twist_variant_ar", ""),
        " ".join(m["choice_options_en"]), " ".join(m["choice_options_ar"]),
    ])
    if SEX_RE.search(blob):
        return False
    if any(has_any_ph(m.get(k, "")) for k in ("text_en", "text_ar", "follow_up_en", "follow_up_ar", "twist_variant_en", "twist_variant_ar")):
        return False
    if not (check_p1_only(m["dynamic_text_en"]) and check_p1_only(m["dynamic_text_ar"]) and check_p1_only(m["choice_prompt_en"]) and check_p1_only(m["choice_prompt_ar"])):
        return False
    if not validate_options(m["choice_options_en"], m["choice_options_ar"]):
        return False
    ar_blob = " | ".join([
        m["text_ar"],
        m["dynamic_text_ar"].replace("{p1}", "حسن"),
        m["choice_prompt_ar"].replace("{p1}", "حسن"),
        " ".join(m["choice_options_ar"]),
    ])
    if check_arabic_antipatterns(ar_blob):
        return False
    if validate_record_for_production(m):
        return False
    return True


def main() -> None:
    shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
    print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")

    deduped = json.loads(DEDUPED_PATH.read_text(encoding="utf-8"))
    by_idx = {c["_idx"]: dict(c) for c in deduped["cards"]}
    verdicts = {
        int(d["idx"]): d
        for f in sorted(CRITIQUE_DIR.glob("chunk_*.json"))
        for d in json.loads(f.read_text(encoding="utf-8")).get("decisions", [])
    }

    v_counts: Counter[str] = Counter()
    drops: Counter[str] = Counter()
    cands: list[dict] = []

    for idx, card in sorted(by_idx.items()):
        v = verdicts.get(idx)
        if not v:
            continue
        vd = v.get("verdict", "REJECT")
        v_counts[vd] += 1
        if vd not in ("APPROVE", "POLISH"):
            continue
        q = int(v.get("quality_score", 0))
        cb = int(v.get("choice_balance_score", 0))
        ar = int(v.get("arabic_naturalness_score", 0))
        tr = int(v.get("translation_quality_score", 0))
        if q < 92 or cb < 90 or ar < 94 or tr < 94:
            drops["below_threshold"] += 1
            continue

        m = dict(card)
        m["quality_score"] = min(99, q)
        m["playtest_engagement_score"] = min(99, max(cb, q - 1))
        m["originality_score"] = min(99, max(88, q - 2))
        m["translation_quality_score"] = min(99, tr)
        m["arabic_naturalness_score"] = min(99, ar)
        m["_choice_balance_score"] = cb

        if vd == "POLISH":
            for fld in ("text_en", "text_ar", "dynamic_text_en", "dynamic_text_ar", "choice_prompt_en", "choice_prompt_ar", "follow_up_ar", "twist_variant_ar"):
                val = clean_str(v.get(fld, "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
                if val:
                    m[fld] = val
            if isinstance(v.get("choice_options_en"), list) and len(v["choice_options_en"]) >= 2:
                oe = [clean_str(x) for x in v["choice_options_en"] if clean_str(x)]
                oa = [clean_str(x) for x in (v.get("choice_options_ar") or []) if clean_str(x)]
                if len(oe) == len(oa) and 2 <= len(oe) <= 4:
                    m["choice_options_en"] = oe
                    m["choice_options_ar"] = oa

        for k in ("text_en", "dynamic_text_en", "choice_prompt_en"):
            if m[k] and not m[k].endswith("?"):
                m[k] = m[k].rstrip(".!") + "?"
        for k in ("text_ar", "dynamic_text_ar", "choice_prompt_ar"):
            if m[k] and not m[k].endswith("؟"):
                m[k] = m[k].rstrip(".!?") + "؟"

        if not is_valid_card(m):
            if vd == "POLISH":
                fb = dict(card)
                for ks in ("quality_score", "playtest_engagement_score", "originality_score", "translation_quality_score", "arabic_naturalness_score"):
                    fb[ks] = m[ks]
                fb["_choice_balance_score"] = cb
                if is_valid_card(fb):
                    m = fb
                else:
                    drops["invalid_card"] += 1
                    continue
            else:
                drops["invalid_card"] += 1
                continue
        cands.append(m)

    db = Database(DEFAULT_DB_PATH)
    emb = EmbeddingEngine(db)
    with db.connect() as conn:
        before_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        before_choice = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND choice_prompt_en != ''").fetchone()[0]
        live_ids = [r["id"] for r in conn.execute("SELECT id FROM questions WHERE status='production'").fetchall()]
        quar_rows = conn.execute("SELECT id, text_en FROM questions WHERE status='quarantined_silly'").fetchall()

    _, live_mat = emb.load_embeddings("question", live_ids)
    quar_mat = emb.encode([r["text_en"] for r in quar_rows], batch_size=128)
    vecs = emb.encode([c["text_en"] for c in cands], batch_size=128)
    ml = (vecs @ live_mat.T).max(axis=1)
    mq = (vecs @ quar_mat.T).max(axis=1)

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

    wave_id = "wave_comp_choice_predict"
    db.start_wave(wave_id, mode="comp_wave", focus="have_ever_taste_social_priorities_triple_mode_choice_predict")
    now = utcnow_iso()
    new_ids, new_vecs = [], []
    by_tier: Counter[str] = Counter()
    by_pillar: Counter[str] = Counter()
    by_cat: Counter[str] = Counter()
    samples: list[dict] = []

    with db.connect() as conn:
        for c, vec in zip(approved, avecs):
            qid = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO questions (
                    id, text_en, text_ar, follow_up_en, follow_up_ar, twist_variant_en, twist_variant_ar,
                    dynamic_mode, dynamic_text_en, dynamic_text_ar,
                    choice_prompt_en, choice_prompt_ar, choice_options_en, choice_options_ar,
                    original_language, raw_text_original,
                    primary_category, boundary_tier, concept_cluster_id, framing_template,
                    score_intellectual, score_embarrassing, score_emotional_depth, score_sensitivity,
                    score_spice_unfiltered, score_familiarity_req, score_humor_playful, score_controversy, score_energy_pace,
                    vibe_tags, relationship_tiers, group_formats, theme_flavors, is_theme_sprinkle,
                    answer_mechanic, est_discussion_mins,
                    quality_score, playtest_engagement_score, originality_score, translation_quality_score, arabic_naturalness_score,
                    rewrite_cycles, retranslation_cycles, agent_critique_log, edit_status,
                    source_urls, source_domain, discovered_by_agent, wave_id, status, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,'en',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'ai_refined','[]','afterten_pro_comp','agent_pro_comp',?,'production',?,?)
                """,
                (
                    qid, c["text_en"], c["text_ar"], c["follow_up_en"], c["follow_up_ar"], c["twist_variant_en"], c["twist_variant_ar"],
                    "predict1", c["dynamic_text_en"], c["dynamic_text_ar"],
                    c["choice_prompt_en"], c["choice_prompt_ar"],
                    json.dumps(c["choice_options_en"], ensure_ascii=False),
                    json.dumps(c["choice_options_ar"], ensure_ascii=False),
                    c["text_en"], c["primary_category"], c["boundary_tier"],
                    c.get("concept_cluster_id") or "unclustered",
                    extract_framing_template(c["text_en"]),
                    c["score_intellectual"], c["score_embarrassing"], c["score_emotional_depth"], c["score_sensitivity"],
                    c["score_spice_unfiltered"], c["score_familiarity_req"], c["score_humor_playful"], c["score_controversy"], c["score_energy_pace"],
                    json.dumps(c["vibe_tags"], ensure_ascii=False),
                    json.dumps(c["relationship_tiers"], ensure_ascii=False),
                    json.dumps(c["group_formats"], ensure_ascii=False),
                    json.dumps(c["theme_flavors"], ensure_ascii=False),
                    1 if c["is_theme_sprinkle"] else 0,
                    c["answer_mechanic"], c["est_discussion_mins"],
                    c["quality_score"], c["playtest_engagement_score"], c["originality_score"], c["translation_quality_score"], c["arabic_naturalness_score"],
                    1, 0, json.dumps([{"wave": wave_id, "balance": c["_choice_balance_score"]}]),
                    wave_id, now, now,
                ),
            )
            new_ids.append(qid)
            new_vecs.append(vec)
            by_tier[c["boundary_tier"]] += 1
            by_pillar[c.get("_pillar", "other")] += 1
            by_cat[c["primary_category"]] += 1
            if len(samples) < 12 and len(samples) % 3 == 0 or (len(samples) < 12 and c.get("_pillar") not in {s["pillar"] for s in samples}):
                samples.append({
                    "id": qid,
                    "tier": c["boundary_tier"],
                    "pillar": c.get("_pillar", ""),
                    "choice_prompt_ar": c["choice_prompt_ar"],
                    "choice_options_ar": c["choice_options_ar"],
                    "choice_prompt_en": c["choice_prompt_en"],
                    "choice_options_en": c["choice_options_en"],
                })

    if new_ids:
        emb.save_embeddings("question", new_ids, np.asarray(new_vecs, dtype=np.float32))
    db.rebuild_all_fts_and_clusters()

    with db.connect() as conn:
        after_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        after_choice = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND choice_prompt_en != ''").fetchone()[0]
        after_avg = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE status='production'").fetchone()[0]
        broken_choice = conn.execute("""
            SELECT COUNT(*) FROM questions
            WHERE status='production' AND (
                (choice_prompt_en != '' AND (choice_prompt_ar = '' OR choice_prompt_en NOT LIKE '%{p1}%' OR choice_prompt_ar NOT LIKE '%{p1}%' OR choice_prompt_en LIKE '%{p2}%' OR choice_prompt_ar LIKE '%{p2}%'))
                OR (choice_prompt_en = '' AND choice_prompt_ar != '')
            )
        """).fetchone()[0]
        ph_leaks = conn.execute("""
            SELECT COUNT(*) FROM questions
            WHERE status='production' AND (
                text_en LIKE '%{p1}%' OR text_ar LIKE '%{p1}%' OR follow_up_ar LIKE '%{p1}%' OR twist_variant_ar LIKE '%{p1}%'
                OR choice_options_en LIKE '%{p1}%' OR choice_options_ar LIKE '%{p1}%'
            )
        """).fetchone()[0]

    new_avg_q = round(sum(c["quality_score"] for c in approved) / max(1, len(approved)), 2)
    new_avg_bal = round(sum(c["_choice_balance_score"] for c in approved) / max(1, len(approved)), 2)
    new_avg_ar = round(sum(c["arabic_naturalness_score"] for c in approved) / max(1, len(approved)), 2)

    report = {
        "before_total": before_total,
        "after_total": after_total,
        "inserted": len(approved),
        "before_choice_predict": before_choice,
        "after_choice_predict": after_choice,
        "after_avg_quality": after_avg,
        "new_avg_quality": new_avg_q,
        "new_avg_balance": new_avg_bal,
        "new_avg_arabic": new_avg_ar,
        "verdicts": dict(v_counts),
        "drops": dict(drops),
        "by_tier": dict(by_tier),
        "by_pillar": dict(by_pillar),
        "by_category": dict(by_cat),
        "broken_choice": broken_choice,
        "ph_leaks": ph_leaks,
        "samples": samples,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    assert broken_choice == 0, f"broken_choice={broken_choice}"
    assert ph_leaks == 0, f"ph_leaks={ph_leaks}"


if __name__ == "__main__":
    main()
