"""Deterministic quality, anti-boredom, boundary purity, template, and Arabic anti-pattern guards."""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable

from .config import (
    ANSWER_MECHANICS,
    BOUNDARY_TIERS,
    GROUP_FORMATS,
    HIGH_SPICE_TAGS,
    MIN_ARABIC_NATURALNESS_SCORE,
    MIN_ORIGINALITY_SCORE,
    MIN_PLAYTEST_SCORE,
    MIN_QUALITY_SCORE,
    MIN_TRANSLATION_SCORE,
    PRIMARY_CATEGORIES,
    RELATIONSHIP_TIERS,
    SAFE_ONLY_RELATIONSHIPS,
    SAFE_ONLY_TAGS,
    SLIDER_AXES,
    THEME_FLAVORS,
    UPPER_TIER_ONLY_TAGS,
    VIBE_TAGS,
)

# 1. Hard Cliché & HR Trope Banlist (instant reject unless deeply reinvented; catches lazy canonical clichés)
CLICHE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("favorite_basic", re.compile(r"^\s*what(?:'s| is) your fav(?:ou?rite)? (?:color|colour|movie|film|food|song|book|season|animal|holiday|tv show|band)\??\s*$", re.I)),
    ("superpower_basic", re.compile(r"\b(?:what|which) superpower would you (?:choose|pick|want|have)\b", re.I)),
    ("lottery_basic", re.compile(r"\bif you won the lottery\b.*\bwhat would you (?:do|buy)\b", re.I)),
    ("desert_island", re.compile(r"\b(?:stranded|stuck) on a desert(?:ed)? island\b", re.I)),
    ("pineapple_pizza", re.compile(r"\bpineapple on pizza\b", re.I)),
    ("two_truths_lie", re.compile(r"\btwo truths and a lie\b", re.I)),
    ("fun_fact_basic", re.compile(r"\b(?:tell us|share) a fun fact about yourself\b", re.I)),
    ("duck_sized_horses", re.compile(r"\bduck[- ]sized horses?\b|\bhorse[- ]sized ducks?\b", re.I)),
    ("dinner_dead_alive", re.compile(r"\bdinner with (?:three|3|any) (?:people|guests|historical figures).*(?:dead or alive|living or dead)\b", re.I)),
    ("hotdog_sandwich", re.compile(r"\bis a hot ?dog a sandwich\b", re.I)),
    ("cereal_soup", re.compile(r"\bis cereal a soup\b", re.I)),
    ("early_bird_night_owl", re.compile(r"^\s*are you an? (?:early bird|morning person) or (?:a )?night owl\??\s*$", re.I)),
    ("coffee_or_tea", re.compile(r"^\s*(?:do you prefer )?coffee or tea\??\s*$", re.I)),
    ("dogs_or_cats", re.compile(r"^\s*(?:are you a )?(?:dog|cat)s? or (?:cat|dog)s?(?: person)?\??\s*$", re.I)),
    ("beach_or_mountains", re.compile(r"^\s*(?:do you prefer )?(?:the )?beach or (?:the )?mountains\??\s*$", re.I)),
    ("spirit_animal", re.compile(r"\bwhat(?:'s| is) your spirit animal\b", re.I)),
    ("if_you_were_an_animal", re.compile(r"^\s*if you (?:were|could be) an animal,? (?:what|which) (?:animal )?would you be\??\s*$", re.I)),
]

# 2. Quiz / Trivia Impostor Patterns
TRIVIA_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"^\s*who (?:directed|wrote|invented|discovered|painted|composed|won the \d{4})\b", re.I),
    re.compile(r"^\s*what (?:year|date|century) (?:was|did)\b", re.I),
    re.compile(r"^\s*what is the capital of\b", re.I),
    re.compile(r"^\s*how many (?:bones|planets|states|countries|oscar|grammy|goals|rings)\b", re.I),
    re.compile(r"\bwhich chemical element\b|\bwhat does [A-Z]{2,6} stand for\b", re.I),
]

# 3. Internet / Reddit / Survey Speak Patterns
INTERNET_SPEAK_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b(?:people|men|women|users|folks|friends) of reddit\b", re.I),
    re.compile(r"\bredditors?\b|\baskreddit\b|\b\[serious\]\b|\bserious replies only\b", re.I),
    re.compile(r"\baita\b|\btldr\b|\btl;dr\b|\bupvote\b|\bdownvote\b|\bsubreddit\b", re.I),
    re.compile(r"^\s*what screams\b", re.I),
    re.compile(r"\b(?:on a scale of 1 to 10|rate your satisfaction|strongly agree)\b", re.I),
]

# 4. Hard Arabic Anti-Patterns (Automatic bounce-back / production reject)
ARABIC_CALQUE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("calque_ma_huwa_akthar", re.compile(r"ما\s+هو\s+أكثر\s+شيء\s+يثير\s+لديك\s+شعور")),
    ("calque_fi_hal_utihat", re.compile(r"في\s+حال\s+أتيحت\s+لك\s+الفرصة\s+ل")),
    ("calque_hal_sabaqa_qumta", re.compile(r"هل\s+سبق\s+لك\s+أن\s+قمت\s+ب")),
    ("calque_law_kana_biimkanik_taqum", re.compile(r"لو\s+كان\s+بإمكانك\s+أن\s+تقوم\s+ب")),
    ("calque_ma_huwa_alshai_alathi", re.compile(r"^ما\s+هو\s+الشيء\s+الذي\s+يجعلك\s+تشعر\s+ب")),
    ("calque_fi_nihayat_almataf", re.compile(r"في\s+نهاية\s+المطاف")),
    ("calque_bishakl_fawri_ila_hadd", re.compile(r"بشكل\s+فوري\s+إلى\s+حد\s+ما")),
    ("calque_mutawajid_fi_ghurfa", re.compile(r"الشخص\s+المتواجد\s+في\s+هذه\s+الغرفة")),
    ("calque_qamat_biirtikab", re.compile(r"قمت\s+بارتكاب")),
]

ARABIC_ARCHAIC_WORDS: tuple[str, ...] = (
    "يؤرقك",
    "ينتابك",
    "يعتريك",
    "محض",
    "بيد أن",
    "ناهيك عن",
    "إزاء",
    "جلّ",
    "حريّ",
    "لعمري",
    "غضون",
    "البتة",
    "برمته",
    "شأنه",
)

ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF]")
LATIN_WORD_RE = re.compile(r"\b[A-Za-z]{4,}\b")


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def word_count(text: str) -> int:
    return len(normalize_whitespace(text).split())


def check_cliche_banlist(text_en: str) -> str | None:
    clean = normalize_whitespace(text_en)
    for name, pat in CLICHE_PATTERNS:
        if pat.search(clean):
            return f"cliche:{name}"
    return None


def check_trivia_impostor(text_en: str) -> bool:
    clean = normalize_whitespace(text_en)
    return any(p.search(clean) for p in TRIVIA_PATTERNS)


def check_internet_speak(text_en: str) -> bool:
    clean = normalize_whitespace(text_en)
    return any(p.search(clean) for p in INTERNET_SPEAK_PATTERNS)


def check_arabic_antipatterns(text_ar: str) -> list[str]:
    clean = normalize_whitespace(text_ar)
    issues: list[str] = []
    if not clean or not ARABIC_CHAR_RE.search(clean):
        issues.append("missing_arabic_script")
        return issues
    for name, pat in ARABIC_CALQUE_PATTERNS:
        if pat.search(clean):
            issues.append(name)
    for word in ARABIC_ARCHAIC_WORDS:
        if word in clean:
            issues.append(f"archaic:{word}")
    # Check for untranslated Latin leakage (allow well-known brand/AI acronyms like AI/Netflix only sparingly, reject >=3 Latin words)
    latin_words = LATIN_WORD_RE.findall(clean)
    if len(latin_words) >= 3:
        issues.append(f"latin_leakage:{','.join(latin_words[:3])}")
    return issues


def extract_framing_template(text_en: str) -> str:
    """Extract normalized structural opening frame (first 4-5 meaningful words) to enforce <=2% cap."""
    clean = unicodedata.normalize("NFKC", normalize_whitespace(text_en)).lower()
    clean = re.sub(r"[^a-z0-9'\s]", " ", clean)
    tokens = clean.split()
    if not tokens:
        return "empty"
    # Bucket common opening stems up to 4 words
    stem = " ".join(tokens[:4])
    # Normalize minor variants
    stem = re.sub(r"^what s\b", "what is", stem)
    stem = re.sub(r"^who s\b", "who is", stem)
    stem = re.sub(r"^what's\b", "what is", stem)
    stem = re.sub(r"^who's\b", "who is", stem)
    return stem


def validate_boundary_purity(
    boundary_tier: str,
    vibe_tags: Iterable[str],
    relationship_tiers: Iterable[str],
    score_spice_unfiltered: int,
    score_sensitivity: int,
) -> list[str]:
    """Enforce zero boundary-tag leakage across Tiers 1-5."""
    errors: list[str] = []
    vibes = set(vibe_tags)
    rels = set(relationship_tiers)

    if boundary_tier not in BOUNDARY_TIERS:
        errors.append(f"invalid_boundary_tier:{boundary_tier}")
        return errors

    if boundary_tier in ("tier_4_spicy_deep", "tier_5_no_limits"):
        leaked_tags = vibes & SAFE_ONLY_TAGS
        if leaked_tags:
            errors.append(f"boundary_leak_safe_tags:{sorted(leaked_tags)}")
        leaked_rels = rels & SAFE_ONLY_RELATIONSHIPS
        if leaked_rels:
            errors.append(f"boundary_leak_safe_rels:{sorted(leaked_rels)}")
        if "cool_casual" in vibes:
            errors.append("boundary_leak_cool_casual_in_upper_tier")

    if boundary_tier == "tier_5_no_limits":
        if score_spice_unfiltered < 65:
            errors.append(f"tier5_spice_too_low:{score_spice_unfiltered}")
        if "no_limits" not in vibes:
            errors.append("tier5_missing_no_limits_tag")

    if boundary_tier == "tier_1_universal_safe":
        leaked_upper = vibes & UPPER_TIER_ONLY_TAGS
        if leaked_upper:
            errors.append(f"tier1_leak_upper_tags:{sorted(leaked_upper)}")
        if "dark_humor" in vibes:
            errors.append("tier1_leak_dark_humor")
        if score_spice_unfiltered > 25:
            errors.append(f"tier1_spice_too_high:{score_spice_unfiltered}")
        if score_sensitivity > 35:
            errors.append(f"tier1_sensitivity_too_high:{score_sensitivity}")

    if boundary_tier == "tier_2_casual_candid":
        leaked_spicy = vibes & HIGH_SPICE_TAGS
        if leaked_spicy:
            errors.append(f"tier2_leak_spicy_tags:{sorted(leaked_spicy)}")
        if score_spice_unfiltered > 45:
            errors.append(f"tier2_spice_too_high:{score_spice_unfiltered}")

    if boundary_tier == "tier_3_bold_personal":
        if "no_limits" in vibes:
            errors.append("tier3_leak_no_limits_tag")
        if "coworker_friendly" in vibes or "safe_for_anyone" in vibes:
            errors.append("tier3_leak_safe_tag")

    return errors


def validate_record_for_production(record: dict) -> list[str]:
    """Comprehensive deterministic promotion gate returning list of failure reasons (empty = PASS)."""
    errors: list[str] = []

    text_en = normalize_whitespace(record.get("text_en") or "")
    text_ar = normalize_whitespace(record.get("text_ar") or "")
    if len(text_en) < 12:
        errors.append("text_en_too_short")
    if len(text_ar) < 10:
        errors.append("text_ar_too_short")
    if not text_en.endswith("?"):
        errors.append("text_en_missing_question_mark")

    # Cliché / trivia / Reddit-speak
    cliche = check_cliche_banlist(text_en)
    if cliche:
        errors.append(cliche)
    if check_trivia_impostor(text_en):
        errors.append("trivia_impostor")
    if check_internet_speak(text_en):
        errors.append("internet_speak")

    # Follow-up & twist bilingual parity
    if (record.get("follow_up_en") or "").strip() and not (record.get("follow_up_ar") or "").strip():
        errors.append("missing_follow_up_ar")
    if (record.get("follow_up_ar") or "").strip() and not (record.get("follow_up_en") or "").strip():
        errors.append("missing_follow_up_en")
    if (record.get("twist_variant_en") or "").strip() and not (record.get("twist_variant_ar") or "").strip():
        errors.append("missing_twist_variant_ar")
    if (record.get("twist_variant_ar") or "").strip() and not (record.get("twist_variant_en") or "").strip():
        errors.append("missing_twist_variant_en")

    # Arabic anti-patterns
    ar_issues = check_arabic_antipatterns(text_ar)
    for issue in ar_issues:
        errors.append(f"ar:{issue}")
    if (record.get("follow_up_ar") or "").strip():
        for issue in check_arabic_antipatterns(record["follow_up_ar"]):
            errors.append(f"follow_up_ar:{issue}")

    # Controlled vocabulary validation
    if record.get("primary_category") not in PRIMARY_CATEGORIES:
        errors.append(f"invalid_primary_category:{record.get('primary_category')}")
    if record.get("answer_mechanic") not in ANSWER_MECHANICS:
        errors.append(f"invalid_answer_mechanic:{record.get('answer_mechanic')}")

    vibe_tags = record.get("vibe_tags") or []
    rel_tiers = record.get("relationship_tiers") or []
    group_formats = record.get("group_formats") or []
    theme_flavors = record.get("theme_flavors") or []

    if not vibe_tags or any(t not in VIBE_TAGS for t in vibe_tags):
        errors.append(f"invalid_vibe_tags:{[t for t in vibe_tags if t not in VIBE_TAGS]}")
    if not rel_tiers or any(t not in RELATIONSHIP_TIERS for t in rel_tiers):
        errors.append(f"invalid_relationship_tiers:{[t for t in rel_tiers if t not in RELATIONSHIP_TIERS]}")
    if not group_formats or any(t not in GROUP_FORMATS for t in group_formats):
        errors.append(f"invalid_group_formats:{[t for t in group_formats if t not in GROUP_FORMATS]}")
    if not theme_flavors or any(t not in THEME_FLAVORS for t in theme_flavors):
        errors.append(f"invalid_theme_flavors:{[t for t in theme_flavors if t not in THEME_FLAVORS]}")

    # Theme sprinkle consistency
    is_sprinkle = bool(record.get("is_theme_sprinkle"))
    if is_sprinkle and theme_flavors == ["universal"]:
        errors.append("sprinkle_flag_mismatch_universal")
    if not is_sprinkle and "universal" not in theme_flavors:
        errors.append("universal_flag_mismatch_themed")

    # Sliders 0..100
    for axis in SLIDER_AXES:
        val = record.get(axis)
        if not isinstance(val, int) or val < 0 or val > 100:
            errors.append(f"invalid_slider:{axis}={val}")

    # Boundary purity
    if not errors or all(not e.startswith("invalid_slider") for e in errors):
        errors.extend(
            validate_boundary_purity(
                record.get("boundary_tier", ""),
                vibe_tags,
                rel_tiers,
                int(record.get("score_spice_unfiltered", 0)),
                int(record.get("score_sensitivity", 0)),
            )
        )

    # Quality & Bilingual gates
    if int(record.get("quality_score", 0)) < MIN_QUALITY_SCORE:
        errors.append(f"quality_below_{MIN_QUALITY_SCORE}")
    if int(record.get("playtest_engagement_score", 0)) < MIN_PLAYTEST_SCORE:
        errors.append(f"playtest_below_{MIN_PLAYTEST_SCORE}")
    if int(record.get("originality_score", 0)) < MIN_ORIGINALITY_SCORE:
        errors.append(f"originality_below_{MIN_ORIGINALITY_SCORE}")
    if int(record.get("translation_quality_score", 0)) < MIN_TRANSLATION_SCORE:
        errors.append(f"translation_below_{MIN_TRANSLATION_SCORE}")
    if int(record.get("arabic_naturalness_score", 0)) < MIN_ARABIC_NATURALNESS_SCORE:
        errors.append(f"arabic_naturalness_below_{MIN_ARABIC_NATURALNESS_SCORE}")

    return errors
