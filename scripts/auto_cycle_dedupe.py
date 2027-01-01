"""Step 3 of the 8-hour AfterTen auto-cycle: 4-language hygiene sanitization + dual-corpus ONNX semantic dedupe (< 0.78) against ALL live production AND quarantined_silly cards."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import (
    ANSWER_MECHANICS,
    BOUNDARY_TIERS,
    DEFAULT_DB_PATH,
    PRIMARY_CATEGORIES,
    RELATIONSHIP_TIERS,
    SLIDER_AXES,
    THEME_FLAVORS,
    VIBE_TAGS,
)
from question_engine.db import Database
from question_engine.embeddings import EmbeddingEngine
from question_engine.filters import (
    check_arabic_antipatterns,
    extract_framing_template,
    normalize_whitespace,
    validate_record_for_production,
)

AUTO_ROOT = PROJECT_ROOT / "data" / "auto_cycles"
COSINE_THRESHOLD = 0.74
MAX_PER_TEMPLATE = 18

AI_SLOP_AR_RE = re.compile(
    r"(?:^(?:حين |عندما |في عالم |بعد الثلاثين|على مائدة |المشجعون |يتعاطف الناس )|"
    r"وكم منه|أين ينتهي|؛|—[^—]{4,}—|^[^؟?!]{28,}:)",
)

POINTING_RE = re.compile(
    r"\b(?:who in this room|who at this table|who in the room|who here|who among us|point at|point to someone)\b|"
    r"(?:من في هذه الجلسة|من في هذه الغرفة|من بيننا|من على هذه الطاولة|أشر إلى)",
    re.I,
)
GROSS_RE = re.compile(
    r"\b(?:feces|poop|vomit|urine|cannibal|severed|mutilat|sulfuric acid|anus|self[- ]harm|kill yourself|commit suicide)\b|"
    r"(?:براز|قيء|بول|أكل لحوم البشر|تشويه الجسد|حمض الكبريتيك|شرج|اقتل نفسك|انتحر)",
    re.I,
)
CLICHE_PHIL_RE = re.compile(
    r"\b(?:trolley problem|ship of theseus|schrodinger|schrödinger|kant's categorical|john rawls|robert nozick)\b|"
    r"(?:معضلة القطار|سفينة ثيسيوس|قطة شرودنغر)",
    re.I,
)
GENDER_LOCK_RE = re.compile(
    r"\b(?:a guy you|a girl you|your wife|your husband|your girlfriend|your boyfriend)\b|"
    r"(?:كيف ستشعرين|هل سبق لكِ|زوجتك|زوجك\b|حبيبتك|صديقتك الحميمة)",
    re.I,
)
NONE_LEAK_RE = re.compile(r"^\s*(?:none|n/a|null|nil|لا يوجد|لا شيء|غير متوفر|geen|n\.v\.t\.)\s*\.?\s*$", re.I)
LAZY_OPT_RE = re.compile(
    r"^\s*(?:other|it depends|depends|none of the above|none|both|neither|all of the above|skip|something else|n/a|"
    r"غير ذلك|حسب الموقف|حسب الظروف|لا شيء مما سبق|كلاهما|لا هذا ولا ذاك|الجميع|أخرى|شيء آخر|"
    r"anders|hangt ervan af|allebei|geen van beide|weet niet)\s*\.?\s*$",
    re.I,
)

SAFE_FORBIDDEN = {"safe_for_anyone", "coworker_friendly", "zero_awkwardness", "cool_casual", "warm_up"}
T1_FORBIDDEN = {"no_limits", "spicy_adult", "taboo", "dark_humor", "inner_circle_only", "highly_sensitive"}
T2_FORBIDDEN = {"no_limits", "spicy_adult", "taboo", "dark_humor"}


def clean_str(v: object) -> str:
    s = normalize_whitespace(str(v or "").replace('\\"', '"').replace("\\'", "'").replace("```", ""))
    return "" if NONE_LEAK_RE.match(s) else s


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


def norm_ph(txt: str) -> str:
    return txt.replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")


def sanitize_card(raw: dict) -> dict:
    out = dict(raw)
    mode_kind = str(out.get("_mode_kind") or "standard")
    dyn_kind = str(out.get("_dyn_kind") or "none")

    text_fields = (
        "text_en", "text_ar", "text_nl", "text_nl_a2",
        "follow_up_en", "follow_up_ar", "follow_up_nl", "follow_up_nl_a2",
        "twist_variant_en", "twist_variant_ar", "twist_variant_nl", "twist_variant_nl_a2",
        "dynamic_text_en", "dynamic_text_ar", "dynamic_text_nl", "dynamic_text_nl_a2",
        "choice_prompt_en", "choice_prompt_ar", "choice_prompt_nl", "choice_prompt_nl_a2",
        "concept_cluster_id",
    )
    for k in text_fields:
        out[k] = norm_ph(clean_str(out.get(k, "")))

    for opt_key in ("choice_options_en", "choice_options_ar", "choice_options_nl", "choice_options_nl_a2"):
        vals = out.get(opt_key) or []
        if not isinstance(vals, list):
            vals = []
        out[opt_key] = [norm_ph(clean_str(x)) for x in vals if clean_str(x)]

    if mode_kind in ("dynamic", "choice_predict") and dyn_kind == "predict1":
        out["dynamic_mode"] = "predict1"
    elif mode_kind == "dynamic" and out.get("dynamic_mode") in ("predict1", "vs2", "spotlight2", "rank3"):
        pass
    elif mode_kind == "standard":
        out["dynamic_mode"] = ""
        for k in ("dynamic_text_en", "dynamic_text_ar", "dynamic_text_nl", "dynamic_text_nl_a2"):
            out[k] = ""

    if mode_kind != "choice_predict":
        for k in ("choice_prompt_en", "choice_prompt_ar", "choice_prompt_nl", "choice_prompt_nl_a2"):
            out[k] = ""
        for k in ("choice_options_en", "choice_options_ar", "choice_options_nl", "choice_options_nl_a2"):
            out[k] = []

    if out["text_en"] and not out["text_en"].endswith("?"):
        out["text_en"] = out["text_en"].rstrip(".!") + "?"
    if out.get("dynamic_mode") in ("predict1", "vs2", "spotlight2") and out["dynamic_text_en"] and not out["dynamic_text_en"].endswith("?"):
        out["dynamic_text_en"] = out["dynamic_text_en"].rstrip(".!") + "?"
    if mode_kind == "choice_predict" and out["choice_prompt_en"] and not out["choice_prompt_en"].endswith("?"):
        out["choice_prompt_en"] = out["choice_prompt_en"].rstrip(".!") + "?"

    # Clamp enums safely
    if out.get("boundary_tier") not in BOUNDARY_TIERS:
        out["boundary_tier"] = "tier_2_casual_candid"
    if out.get("primary_category") not in PRIMARY_CATEGORIES:
        out["primary_category"] = "familiarity"
    if out.get("answer_mechanic") not in ANSWER_MECHANICS:
        out["answer_mechanic"] = "story"

    for ax in SLIDER_AXES:
        try:
            out[ax] = max(0, min(100, int(round(float(out.get(ax, 50))))))
        except Exception:
            out[ax] = 50

    tier = out["boundary_tier"]
    allow_adult = bool(out.get("_allow_spicy_adult")) and tier == "tier_5_no_limits"
    vibes = [v for v in (out.get("vibe_tags") or []) if v in VIBE_TAGS and (allow_adult or v != "spicy_adult")]
    if tier in ("tier_3_bold_personal", "tier_4_spicy_deep", "tier_5_no_limits"):
        vibes = [v for v in vibes if v not in SAFE_FORBIDDEN]
    if tier == "tier_1_universal_safe":
        vibes = [v for v in vibes if v not in T1_FORBIDDEN]
        out["score_spice_unfiltered"] = min(out["score_spice_unfiltered"], 22)
        out["score_sensitivity"] = min(out["score_sensitivity"], 30)
        if "safe_for_anyone" not in vibes:
            vibes.insert(0, "safe_for_anyone")
    elif tier == "tier_2_casual_candid":
        vibes = [v for v in vibes if v not in T2_FORBIDDEN]
        out["score_spice_unfiltered"] = min(out["score_spice_unfiltered"], 42)
    elif tier in ("tier_3_bold_personal", "tier_4_spicy_deep"):
        vibes = [v for v in vibes if v != "no_limits"]
    elif tier == "tier_5_no_limits":
        if "no_limits" not in vibes:
            vibes.insert(0, "no_limits")
        out["score_spice_unfiltered"] = max(68, out["score_spice_unfiltered"])
    out["vibe_tags"] = list(dict.fromkeys(vibes))[:6] or (["safe_for_anyone"] if tier == "tier_1_universal_safe" else ["story_magnet"])

    rels = [r for r in (out.get("relationship_tiers") or []) if r in RELATIONSHIP_TIERS]
    if tier in ("tier_4_spicy_deep", "tier_5_no_limits"):
        rels = [r for r in rels if r not in ("strangers", "coworkers")]
    out["relationship_tiers"] = list(dict.fromkeys(rels)) or (
        ["close_friends", "best_friends", "couples"]
        if tier in ("tier_4_spicy_deep", "tier_5_no_limits")
        else ["casual_friends", "close_friends", "best_friends"]
    )

    themes = [t for t in (out.get("theme_flavors") or []) if t in THEME_FLAVORS]
    if bool(out.get("is_theme_sprinkle")):
        themes = [t for t in themes if t != "universal"]
        if not themes:
            out["is_theme_sprinkle"] = False
            themes = ["universal"]
    else:
        themes = ["universal"]
    out["theme_flavors"] = themes
    out["group_formats"] = ["everyone_answers", "small_group_3_5", "medium_group_6_10"]
    try:
        out["est_discussion_mins"] = max(2, min(15, int(out.get("est_discussion_mins", 5))))
    except Exception:
        out["est_discussion_mins"] = 5
    out["framing_template"] = extract_framing_template(out["text_en"])
    if not out.get("concept_cluster_id"):
        out["concept_cluster_id"] = f"{out['primary_category']}_{out['boundary_tier']}"
    return out


def validate_4lang(c: dict) -> str | None:
    for req in (
        "text_en", "text_ar", "text_nl", "text_nl_a2",
        "follow_up_en", "follow_up_ar", "follow_up_nl", "follow_up_nl_a2",
        "twist_variant_en", "twist_variant_ar", "twist_variant_nl", "twist_variant_nl_a2",
    ):
        if not c.get(req):
            return f"missing_{req}"

    wc_en = len(c["text_en"].split())
    wc_ar = len(c["text_ar"].split())
    if wc_en < 5 or wc_en > 19:
        return "en_length"
    if wc_ar < 5 or wc_ar > 15:
        return "ar_length"
    if AI_SLOP_AR_RE.search(c["text_ar"].strip()) or c["text_ar"].count("،") >= 2:
        return "ai_slop_structure"

    # Base text/follow-up/twist MUST be placeholder-free across all 4 languages
    for k in (
        "text_en", "text_ar", "text_nl", "text_nl_a2",
        "follow_up_en", "follow_up_ar", "follow_up_nl", "follow_up_nl_a2",
        "twist_variant_en", "twist_variant_ar", "twist_variant_nl", "twist_variant_nl_a2",
    ):
        if has_any_ph(c[k]):
            return f"stray_ph_in_{k}"

    full_txt = " | ".join([c["text_en"], c["text_ar"], c["text_nl"], c["text_nl_a2"], c["follow_up_en"], c["follow_up_ar"]])
    if GROSS_RE.search(full_txt):
        return "gross_or_harm"
    if CLICHE_PHIL_RE.search(full_txt):
        return "cliche_phil"
    if GENDER_LOCK_RE.search(c["text_en"] + " " + c["text_ar"]):
        return "gender_lock"
    if check_arabic_antipatterns(c["text_ar"]):
        return "arabic_antipattern"

    mode_kind = c.get("_mode_kind", "standard")
    if mode_kind == "standard" and POINTING_RE.search(c["text_en"] + " " + c["text_ar"]):
        return "pointing_in_standard"

    dm = c.get("dynamic_mode", "")
    if mode_kind in ("dynamic", "choice_predict"):
        if not dm:
            return "missing_dynamic_mode"
        for dk in ("dynamic_text_en", "dynamic_text_ar", "dynamic_text_nl", "dynamic_text_nl_a2"):
            if not c.get(dk) or not check_ph(dm, c[dk]):
                return f"bad_dyn_ph_{dk}"
        if check_arabic_antipatterns(c["dynamic_text_ar"].replace("{p1}", "حسن").replace("{p2}", "سارة").replace("{p3}", "عمر")):
            return "arabic_antipattern_dyn"

    if mode_kind == "choice_predict":
        for ck in ("choice_prompt_en", "choice_prompt_ar", "choice_prompt_nl", "choice_prompt_nl_a2"):
            if not c.get(ck) or not check_ph("predict1", c[ck]):
                return f"bad_choice_ph_{ck}"
        lens = [len(c[ok]) for ok in ("choice_options_en", "choice_options_ar", "choice_options_nl", "choice_options_nl_a2")]
        if len(set(lens)) != 1 or lens[0] < 2 or lens[0] > 4:
            return "choice_options_len_mismatch"
        for ok in ("choice_options_en", "choice_options_ar", "choice_options_nl", "choice_options_nl_a2"):
            for opt in c[ok]:
                if LAZY_OPT_RE.match(opt) or has_any_ph(opt):
                    return f"bad_choice_opt_{ok}"

    # Existing core validator (skip the 5 editorial score thresholds — those are assigned in wf_auto_cycle_critique.py
    # and enforced strictly at >= 92/100 inside auto_cycle_apply.py!)
    _SCORE_PREFIXES = (
        "quality_below_",
        "playtest_below_",
        "originality_below_",
        "translation_below_",
        "arabic_naturalness_below_",
    )
    val_errs = [e for e in validate_record_for_production(c) if not e.startswith(_SCORE_PREFIXES)]
    if val_errs:
        return f"core_val:{val_errs[0]}"

    return None


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python scripts/auto_cycle_dedupe.py <run_id>")
    run_id = sys.argv[1].strip()
    run_dir = AUTO_ROOT / run_id
    raw_dir = run_dir / "raw"
    out_path = run_dir / "deduped.json"

    raw_files = sorted(raw_dir.glob("*.json"))
    if not raw_files:
        raise SystemExit(f"No raw batch JSON files found in {raw_dir}")

    drops: Counter[str] = Counter()
    hygiene_ok: list[dict] = []
    raw_total = 0

    for rf in raw_files:
        data = json.loads(rf.read_text(encoding="utf-8"))
        for c in data.get("cards", []):
            raw_total += 1
            sc = sanitize_card(c)
            err = validate_4lang(sc)
            if err:
                drops[err] += 1
                continue
            hygiene_ok.append(sc)

    # Load live + quarantined texts for dual-corpus ONNX semantic dedupe
    db = Database(DEFAULT_DB_PATH)
    emb = EmbeddingEngine(db)
    with db.connect() as conn:
        live_ids = [r["id"] for r in conn.execute("SELECT id FROM questions WHERE status='production'").fetchall()]
        quar_rows = conn.execute("SELECT id, text_en FROM questions WHERE status='quarantined_silly'").fetchall()
        tpl_counts = Counter(
            r["framing_template"]
            for r in conn.execute("SELECT framing_template FROM questions WHERE status='production'").fetchall()
            if r["framing_template"]
        )

    _, live_mat = emb.load_embeddings("question", live_ids)
    quar_mat = emb.encode([r["text_en"] for r in quar_rows], batch_size=128) if quar_rows else np.zeros((0, live_mat.shape[1]), dtype=np.float32)

    kept: list[dict] = []
    if hygiene_ok:
        vecs = emb.encode([c["text_en"] for c in hygiene_ok], batch_size=128)
        max_live = (vecs @ live_mat.T).max(axis=1) if len(live_mat) else np.zeros(len(hygiene_ok))
        max_quar = (vecs @ quar_mat.T).max(axis=1) if len(quar_mat) else np.zeros(len(hygiene_ok))

        kept_vecs: list[np.ndarray] = []
        batch_tpls: Counter[str] = Counter()

        for i, c in enumerate(hygiene_ok):
            if float(max_live[i]) >= COSINE_THRESHOLD:
                drops["dup_live_cosine"] += 1
                continue
            if float(max_quar[i]) >= COSINE_THRESHOLD:
                drops["dup_quarantine_cosine"] += 1
                continue
            if kept_vecs and float((np.asarray(kept_vecs, dtype=np.float32) @ vecs[i]).max()) >= COSINE_THRESHOLD:
                drops["dup_intra_cosine"] += 1
                continue
            tpl = c.get("framing_template") or ""
            if tpl and (tpl_counts.get(tpl, 0) + batch_tpls[tpl]) >= MAX_PER_TEMPLATE + 300:
                drops["template_cap"] += 1
                continue
            c["_idx"] = len(kept)
            kept.append(c)
            kept_vecs.append(vecs[i])
            if tpl:
                batch_tpls[tpl] += 1

    payload = {
        "run_id": run_id,
        "raw_total": raw_total,
        "hygiene_ok": len(hygiene_ok),
        "kept_count": len(kept),
        "drops": dict(drops.most_common()),
        "cards": kept,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "run_id": run_id,
                "raw_total": raw_total,
                "hygiene_ok": len(hygiene_ok),
                "kept_for_critique": len(kept),
                "top_drops": dict(drops.most_common(10)),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
