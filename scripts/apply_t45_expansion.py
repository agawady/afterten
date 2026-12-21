"""Step 5: Back up engine.sqlite, merge Pro critic verdicts, re-verify invariants, insert elite T4/T5 cards, refresh embeddings/FTS."""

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

from question_engine.config import DEFAULT_DB_PATH, SLIDER_AXES
from question_engine.db import Database, utcnow_iso
from question_engine.embeddings import EmbeddingEngine
from question_engine.filters import extract_framing_template, normalize_whitespace, validate_record_for_production

BASE_DIR = PROJECT_ROOT / "data" / "t45_expansion"
DEDUPED_PATH = BASE_DIR / "deduped_candidates.json"
CRITIQUE_DIR = BASE_DIR / "critique"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_t45_expansion.sqlite"
REPORT_PATH = BASE_DIR / "apply_report.json"

MIN_Q = 90
MIN_PLAY = 88
MIN_ORIG = 86
MIN_TRANS = 92
MIN_AR_NAT = 92
COSINE_THRESHOLD = 0.78

POINTING_RE = re.compile(
    r"\b(?:who in this room|who at this table|who in the room|who here|who among us|point at|point to someone|point your finger)\b|"
    r"(?:من في هذه الجلسة|من في هذه الغرفة|من بيننا|من على هذه الطاولة|أشر إلى|أشيروا إلى)",
    re.I,
)
GROSS_RE = re.compile(
    r"\b(?:feces|poop|shit\s+yourself|vomit|urine|piss|cannibal|severed|mutilat|sulfuric acid|anus|self[- ]harm|kill yourself|commit suicide)\b|"
    r"(?:براز|قيء|بول|أكل لحوم البشر|تشويه الجسد|حمض الكبريتيك|شرج|اقتل نفسك|انتحر)",
    re.I,
)
SEX_NON_SEX_RE = re.compile(
    r"\b(?:sex|sexual|bedroom|kink|kinky|fetish|orgasm|naked|nude|nudes|hookup|hook up|one-night|one night stand|threesome|foreplay|turn[- ]?on|turns you on|make out|making out|virgin|virginity|masturbat|porn|erotic|lingerie|stripper|skinny dip|moan|climax|arous|horny|seduce|seduc|sleep with|slept with|fwb|friends with benefits|dick|cock|pussy|boobs|breasts|nipple|blowjob|anal|oral sex)\b|"
    r"(?:جنس|جنسي|جنسية|السرير|عاري|عارية|علاقة حميمة|نشوة|إباحية|استمناء|عذرية|صورك العارية|ممارسة الجنس)",
    re.I,
)
NONE_LEAK_RE = re.compile(r"^\s*(?:none|n/a|null|nil|لا يوجد|لا شيء|غير متوفر)\s*\.?\s*$", re.I)


def clean_str(val: object) -> str:
    if not isinstance(val, str):
        return ""
    s = val.replace('\\"', '"').replace("\\'", "'").replace("```", "").strip()
    s = normalize_whitespace(s)
    return "" if NONE_LEAK_RE.match(s) else s


def tier_stats(conn) -> dict:
    out = {}
    total = 0
    for r in conn.execute(
        """
        SELECT boundary_tier, COUNT(*) c,
               ROUND(AVG(quality_score), 2) avg_q,
               ROUND(AVG(score_spice_unfiltered), 2) avg_sp,
               ROUND(AVG(score_emotional_depth), 2) avg_ed
        FROM questions WHERE status='production'
        GROUP BY boundary_tier ORDER BY boundary_tier
        """
    ).fetchall():
        out[r["boundary_tier"]] = dict(r)
        total += r["c"]
    # Tier 5 sexual vs non-sexual vibe count
    t5_rows = conn.execute(
        "SELECT vibe_tags FROM questions WHERE status='production' AND boundary_tier='tier_5_no_limits'"
    ).fetchall()
    t5_spicy_adult = sum(1 for r in t5_rows if "spicy_adult" in json.loads(r["vibe_tags"] or "[]"))
    t5_total = len(t5_rows)
    return {
        "total": total,
        "by_tier": out,
        "t5_spicy_adult_tag_count": t5_spicy_adult,
        "t5_non_spicy_adult_tag_count": t5_total - t5_spicy_adult,
        "t5_spicy_adult_pct": round(t5_spicy_adult * 100.0 / max(1, t5_total), 1),
    }


def main() -> None:
    if not DEDUPED_PATH.exists():
        raise FileNotFoundError(DEDUPED_PATH)
    chunk_files = sorted(CRITIQUE_DIR.glob("chunk_*.json"))
    if not chunk_files:
        raise FileNotFoundError(f"No critique chunks in {CRITIQUE_DIR}")

    deduped = json.loads(DEDUPED_PATH.read_text(encoding="utf-8"))
    cards_by_idx = {c["_idx"]: dict(c) for c in deduped["cards"]}

    verdicts: dict[int, dict] = {}
    for f in chunk_files:
        data = json.loads(f.read_text(encoding="utf-8"))
        for d in data.get("decisions", []):
            verdicts[int(d["idx"])] = d

    print(f"Loaded {len(cards_by_idx)} deduped cards and {len(verdicts)} critic verdicts from {len(chunk_files)} chunks.")

    # Backup DB safely before touching anything
    shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
    print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")

    db = Database(DEFAULT_DB_PATH)
    with db.connect() as conn:
        before = tier_stats(conn)

    print("BEFORE:", json.dumps(before, ensure_ascii=False))

    # Build final candidate pool applying APPROVE / POLISH + quality thresholds
    v_counts: Counter[str] = Counter()
    drop_counts: Counter[str] = Counter()
    candidates: list[dict] = []

    for idx, card in sorted(cards_by_idx.items()):
        v = verdicts.get(idx)
        if not v:
            drop_counts["missing_verdict"] += 1
            continue
        verdict = v.get("verdict", "REJECT")
        v_counts[verdict] += 1
        if verdict not in ("APPROVE", "POLISH"):
            continue

        # Check strict elite quality bar
        q = int(v.get("quality_score", 0))
        pl = int(v.get("playtest_engagement_score", 0))
        og = int(v.get("originality_score", 0))
        tr = int(v.get("translation_quality_score", 0))
        ar = int(v.get("arabic_naturalness_score", 0))
        if q < MIN_Q or pl < MIN_PLAY or og < MIN_ORIG or tr < MIN_TRANS or ar < MIN_AR_NAT:
            drop_counts["below_elite_score_bar"] += 1
            continue

        merged = dict(card)
        merged["quality_score"] = min(99, q)
        merged["playtest_engagement_score"] = min(99, pl)
        merged["originality_score"] = min(99, og)
        merged["translation_quality_score"] = min(99, tr)
        merged["arabic_naturalness_score"] = min(99, ar)

        if verdict == "POLISH":
            for fld in ("text_en", "text_ar", "follow_up_en", "follow_up_ar", "twist_variant_en", "twist_variant_ar"):
                val = clean_str(v.get(fld, ""))
                if val:
                    merged[fld] = val
            if isinstance(v.get("score_spice_unfiltered"), (int, float)):
                merged["score_spice_unfiltered"] = max(0, min(100, int(round(v["score_spice_unfiltered"]))))
            if isinstance(v.get("score_emotional_depth"), (int, float)):
                merged["score_emotional_depth"] = max(0, min(100, int(round(v["score_emotional_depth"]))))
            if merged["boundary_tier"] == "tier_5_no_limits" and merged["score_spice_unfiltered"] < 65:
                merged["score_spice_unfiltered"] = 68

        if merged["text_en"] and not merged["text_en"].endswith("?"):
            merged["text_en"] = merged["text_en"].rstrip(".!") + "?"

        all_text = " | ".join([
            merged["text_en"], merged["text_ar"],
            merged["follow_up_en"], merged["follow_up_ar"],
            merged["twist_variant_en"], merged["twist_variant_ar"],
        ])
        if POINTING_RE.search(all_text):
            drop_counts["post_polish_pointing"] += 1
            continue
        if GROSS_RE.search(all_text):
            drop_counts["post_polish_gross"] += 1
            continue
        if merged.get("_non_sexual_target") and SEX_NON_SEX_RE.search(all_text):
            drop_counts["post_polish_accidental_sex"] += 1
            continue

        errs = validate_record_for_production(merged)
        if errs:
            # If polish broke an Arabic anti-pattern, fall back to original card if original passed
            if verdict == "POLISH":
                fallback = dict(card)
                for k_sc in ("quality_score", "playtest_engagement_score", "originality_score", "translation_quality_score", "arabic_naturalness_score"):
                    fallback[k_sc] = merged[k_sc]
                if not validate_record_for_production(fallback):
                    merged = fallback
                else:
                    drop_counts[f"validation:{errs[0].split(':')[0]}"] += 1
                    continue
            else:
                drop_counts[f"validation:{errs[0].split(':')[0]}"] += 1
                continue

        merged["_critic_verdict"] = verdict
        merged["_critic_reason"] = str(v.get("reason", ""))[:240]
        candidates.append(merged)

    print(f"Critic verdicts: {dict(v_counts)} | post-filter drops: {dict(drop_counts)} | pre-re-dedupe: {len(candidates)}")

    # Final ONNX re-dedupe on final (possibly polished) text_en against existing DB + intra-batch
    emb = EmbeddingEngine(db)
    with db.connect() as conn:
        prod_ids = [r["id"] for r in conn.execute("SELECT id FROM questions WHERE status='production'").fetchall()]
    _, prod_mat = emb.load_embeddings("question", prod_ids)

    cand_vecs = emb.encode([c["text_en"] for c in candidates], batch_size=128)
    max_ex = (cand_vecs @ prod_mat.T).max(axis=1)

    approved_final: list[dict] = []
    approved_vecs: list[np.ndarray] = []
    for i, c in enumerate(candidates):
        if float(max_ex[i]) >= COSINE_THRESHOLD:
            drop_counts["post_polish_cosine_existing"] += 1
            continue
        vec = cand_vecs[i]
        if approved_vecs:
            in_sim = float((np.asarray(approved_vecs, dtype=np.float32) @ vec).max())
            if in_sim >= COSINE_THRESHOLD:
                drop_counts["post_polish_cosine_intrabatch"] += 1
                continue
        approved_final.append(c)
        approved_vecs.append(vec)

    print(f"FINAL APPROVED TO INSERT: {len(approved_final)} (extra dedupe drops: {drop_counts['post_polish_cosine_existing'] + drop_counts['post_polish_cosine_intrabatch']})")

    # Insert into data/engine.sqlite
    wave_id = "wave_t45_elite_expansion"
    db.start_wave(wave_id, mode="elite_expansion", focus="tier_4_and_non_sexual_tier_5")
    now = utcnow_iso()
    new_ids: list[str] = []
    new_vecs_list: list[np.ndarray] = []

    with db.connect() as conn:
        for c, vec in zip(approved_final, approved_vecs):
            qid = str(uuid.uuid4())
            tpl = extract_framing_template(c["text_en"])
            log_entries = [
                {"agent": "pro_writer_t45", "batch_id": c["_batch_id"], "action": "generated", "ts": now},
                {"agent": "onnx_deduper_078", "max_existing_sim": c.get("_max_existing_sim"), "action": "passed", "ts": now},
                {
                    "agent": "pro_critic_gate",
                    "action": c["_critic_verdict"].lower(),
                    "quality_score": c["quality_score"],
                    "reason": c["_critic_reason"],
                    "ts": now,
                },
            ]
            conn.execute(
                """
                INSERT INTO questions (
                    id, text_en, text_ar, follow_up_en, follow_up_ar, twist_variant_en, twist_variant_ar,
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
                    'en', ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, 0, ?, 'ai_refined',
                    '[]', 'afterten_pro_curated', 'agent_pro_t45_expansion', ?, 'production', ?, ?
                )
                """,
                (
                    qid, c["text_en"], c["text_ar"], c["follow_up_en"], c["follow_up_ar"], c["twist_variant_en"], c["twist_variant_ar"],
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
                    1 if c["_critic_verdict"] == "POLISH" else 0,
                    json.dumps(log_entries, ensure_ascii=False),
                    wave_id, now, now,
                ),
            )
            new_ids.append(qid)
            new_vecs_list.append(vec)

    if new_ids:
        emb.save_embeddings("question", new_ids, np.asarray(new_vecs_list, dtype=np.float32))
    rebuild_stats = db.rebuild_all_fts_and_clusters()

    # Global post-insert invariants
    with db.connect() as conn:
        after = tier_stats(conn)
        invariants = {
            "json_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%{\"%' OR text_ar LIKE '%{\"%')").fetchone()[0],
            "none_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(TRIM(COALESCE(follow_up_en,''))) IN ('none','n/a','null') OR LOWER(TRIM(COALESCE(twist_variant_en,''))) IN ('none','n/a','null'))").fetchone()[0],
            "esc_quote_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%\\\"%' OR text_ar LIKE '%\\\"%')").fetchone()[0],
            "untagged_pointing": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(text_en) LIKE '%who in this room%' OR text_ar LIKE '%من في هذه الجلسة%') AND group_formats NOT LIKE '%point_at_someone%'").fetchone()[0],
        }
        new_rows = conn.execute(
            "SELECT boundary_tier, COUNT(*) c, ROUND(AVG(quality_score), 2) avg_q FROM questions WHERE wave_id=? GROUP BY boundary_tier",
            (wave_id,),
        ).fetchall()
        new_by_tier = {r["boundary_tier"]: {"count": r["c"], "avg_q": r["avg_q"]} for r in new_rows}

        # Pick 8 standout samples (5 diverse T5 non-sex + 3 T4)
        sample_t5 = [
            dict(r) for r in conn.execute(
                """
                SELECT text_en, text_ar, follow_up_en, follow_up_ar, quality_score, vibe_tags, concept_cluster_id
                FROM questions
                WHERE wave_id=? AND boundary_tier='tier_5_no_limits'
                ORDER BY quality_score DESC, RANDOM() LIMIT 6
                """,
                (wave_id,),
            ).fetchall()
        ]
        sample_t4 = [
            dict(r) for r in conn.execute(
                """
                SELECT text_en, text_ar, follow_up_en, follow_up_ar, quality_score, vibe_tags, concept_cluster_id
                FROM questions
                WHERE wave_id=? AND boundary_tier='tier_4_spicy_deep'
                ORDER BY quality_score DESC, RANDOM() LIMIT 4
                """,
                (wave_id,),
            ).fetchall()
        ]

    report = {
        "wave_id": wave_id,
        "inserted_total": len(new_ids),
        "new_by_tier": new_by_tier,
        "critic_verdicts": dict(v_counts),
        "drop_counts": dict(drop_counts),
        "before": before,
        "after": after,
        "rebuild_stats": rebuild_stats,
        "invariants": invariants,
        "samples_t5": sample_t5,
        "samples_t4": sample_t4,
    }
    db.finish_wave(wave_id, {k: v for k, v in report.items() if k not in ("samples_t5", "samples_t4")})
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== EXPANSION APPLIED SUCCESSFULLY ===")
    print(f"Inserted: {len(new_ids)} elite cards -> {new_by_tier}")
    print(f"Total prod: {before['total']} -> {after['total']} (+{after['total'] - before['total']})")
    print(f"Tier 4: {before['by_tier']['tier_4_spicy_deep']['c']} (avg_q={before['by_tier']['tier_4_spicy_deep']['avg_q']}) -> {after['by_tier']['tier_4_spicy_deep']['c']} (avg_q={after['by_tier']['tier_4_spicy_deep']['avg_q']})")
    print(f"Tier 5: {before['by_tier']['tier_5_no_limits']['c']} (avg_q={before['by_tier']['tier_5_no_limits']['avg_q']}) -> {after['by_tier']['tier_5_no_limits']['c']} (avg_q={after['by_tier']['tier_5_no_limits']['avg_q']})")
    print(f"Tier 5 spicy_adult share: {before['t5_spicy_adult_pct']}% ({before['t5_spicy_adult_tag_count']}/{before['by_tier']['tier_5_no_limits']['c']}) -> {after['t5_spicy_adult_pct']}% ({after['t5_spicy_adult_tag_count']}/{after['by_tier']['tier_5_no_limits']['c']})")
    print(f"Invariants: {invariants}")
    print(f"Report saved -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
