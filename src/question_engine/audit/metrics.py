"""Comprehensive quantitative coverage, quintile, boundary, trope, and bounce-back audits."""

from __future__ import annotations

import json
from collections import Counter
from typing import Any

from ..config import (
    BOUNDARY_TIERS,
    MAX_TEMPLATE_SHARE,
    NON_UNIVERSAL_THEMES,
    PRIMARY_CATEGORIES,
    RELATIONSHIP_TIERS,
    SLIDER_AXES,
    VIBE_TAGS,
)
from ..db import Database
from ..filters import (
    check_arabic_antipatterns,
    check_cliche_banlist,
    validate_boundary_purity,
    word_count,
)


def compute_full_audit(db: Database) -> dict[str, Any]:
    with db.connect() as conn:
        prod_rows = [dict(r) for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()]
        all_status = {
            r["status"]: r["cnt"]
            for r in conn.execute("SELECT status, COUNT(*) AS cnt FROM questions GROUP BY status").fetchall()
        }
        raw_total = conn.execute("SELECT COUNT(*) AS c FROM raw_candidates").fetchone()["c"]
        raw_domains = conn.execute("SELECT COUNT(DISTINCT domain) AS c FROM raw_candidates").fetchone()["c"]
        waves = [dict(r) for r in conn.execute("SELECT * FROM wave_runs ORDER BY started_at ASC").fetchall()]
        rej_reasons = [
            {"reason": r["rejection_reason"] or "unspecified", "count": r["cnt"]}
            for r in conn.execute(
                "SELECT rejection_reason, COUNT(*) AS cnt FROM questions WHERE status IN ('rejected', 'archived_duplicate') GROUP BY rejection_reason ORDER BY cnt DESC LIMIT 20"
            ).fetchall()
        ]

    n = len(prod_rows)
    if n == 0:
        return {"production_count": 0, "status_counts": all_status, "raw_candidates_total": raw_total}

    cat_counts = Counter()
    tier_counts = Counter()
    rel_counts = Counter()
    vibe_counts = Counter()
    theme_counts = Counter()
    mech_counts = Counter()
    domain_counts = Counter()
    template_counts = Counter()
    orig_lang_counts = Counter()

    sprinkle_count = 0
    concise_en_count = 0
    boundary_leaks = 0
    cliche_leaks = 0
    ar_antipattern_leaks = 0
    rewrote_count = 0
    retranslated_count = 0
    follow_up_parity = 0

    quintiles: dict[str, list[int]] = {axis: [0, 0, 0, 0, 0] for axis in SLIDER_AXES}
    quality_sum = playtest_sum = orig_sum = trans_sum = ar_nat_sum = 0

    for r in prod_rows:
        cat_counts[r["primary_category"]] += 1
        tier_counts[r["boundary_tier"]] += 1
        mech_counts[r["answer_mechanic"]] += 1
        orig_lang_counts[r["original_language"]] += 1
        if r["source_domain"]:
            domain_counts[r["source_domain"]] += 1
        template_counts[r["framing_template"] or "other"] += 1

        if r["is_theme_sprinkle"]:
            sprinkle_count += 1
        if word_count(r["text_en"]) <= 28:
            concise_en_count += 1
        if int(r["rewrite_cycles"]) > 0:
            rewrote_count += 1
        if int(r["retranslation_cycles"]) > 0:
            retranslated_count += 1
        if (bool((r["follow_up_en"] or "").strip()) == bool((r["follow_up_ar"] or "").strip())) and (
            bool((r["twist_variant_en"] or "").strip()) == bool((r["twist_variant_ar"] or "").strip())
        ):
            follow_up_parity += 1

        vibes = json.loads(r["vibe_tags"] or "[]")
        rels = json.loads(r["relationship_tiers"] or "[]")
        themes = json.loads(r["theme_flavors"] or '["universal"]')
        for v in vibes:
            vibe_counts[v] += 1
        for rel in rels:
            rel_counts[rel] += 1
        for tf in themes:
            theme_counts[tf] += 1

        if validate_boundary_purity(r["boundary_tier"], vibes, rels, r["score_spice_unfiltered"], r["score_sensitivity"]):
            boundary_leaks += 1
        if check_cliche_banlist(r["text_en"]):
            cliche_leaks += 1
        if check_arabic_antipatterns(r["text_ar"]):
            ar_antipattern_leaks += 1

        quality_sum += r["quality_score"]
        playtest_sum += r["playtest_engagement_score"]
        orig_sum += r["originality_score"]
        trans_sum += r["translation_quality_score"]
        ar_nat_sum += r["arabic_naturalness_score"]

        for axis in SLIDER_AXES:
            v = int(r[axis])
            if v <= 20:
                quintiles[axis][0] += 1
            elif v <= 40:
                quintiles[axis][1] += 1
            elif v <= 60:
                quintiles[axis][2] += 1
            elif v <= 80:
                quintiles[axis][3] += 1
            else:
                quintiles[axis][4] += 1

    quintile_pcts = {
        axis: [round(100.0 * c / n, 2) for c in counts]
        for axis, counts in quintiles.items()
    }
    min_quintile_pct = min(min(pcts) for pcts in quintile_pcts.values())

    top_templates = [
        {"template": tpl, "count": cnt, "share_pct": round(100.0 * cnt / n, 3)}
        for tpl, cnt in template_counts.most_common(15)
    ]
    max_template_share = (template_counts.most_common(1)[0][1] / n) if template_counts else 0.0

    # Check acceptance gates
    gates = {
        "production_ge_10000": n >= 10000,
        "bilingual_parity_100pct": follow_up_parity == n and ar_antipattern_leaks == 0,
        "all_categories_ge_1000": all(cat_counts[c] >= 1000 for c in PRIMARY_CATEGORIES),
        "core_relationships_ge_2000": all(
            rel_counts[r] >= 2000 for r in ("strangers", "coworkers", "casual_friends", "close_friends", "best_friends")
        ),
        "tier5_ge_1200": tier_counts["tier_5_no_limits"] >= 1200,
        "zero_boundary_leaks": boundary_leaks == 0,
        "sprinkle_ratio_20_30pct": 20.0 <= (100.0 * sprinkle_count / n) <= 30.0,
        "all_12_themes_ge_150": all(theme_counts[t] >= 150 for t in NON_UNIVERSAL_THEMES),
        "all_slider_quintiles_ge_10pct": min_quintile_pct >= 10.0,
        "unique_domains_ge_250": len(domain_counts) >= 250,
        "max_template_le_2pct": max_template_share <= MAX_TEMPLATE_SHARE,
        "zero_cliche_leaks": cliche_leaks == 0,
        "concise_en_ge_90pct": (100.0 * concise_en_count / n) >= 90.0,
        "completed_waves_ge_2": sum(1 for w in waves if w["status"] == "completed") >= 2,
    }

    return {
        "production_count": n,
        "raw_candidates_total": raw_total,
        "raw_unique_domains": raw_domains,
        "production_unique_domains": len(domain_counts),
        "status_counts": all_status,
        "averages": {
            "quality_score": round(quality_sum / n, 2),
            "playtest_engagement_score": round(playtest_sum / n, 2),
            "originality_score": round(orig_sum / n, 2),
            "translation_quality_score": round(trans_sum / n, 2),
            "arabic_naturalness_score": round(ar_nat_sum / n, 2),
        },
        "concise_en_pct": round(100.0 * concise_en_count / n, 2),
        "sprinkle_count": sprinkle_count,
        "sprinkle_pct": round(100.0 * sprinkle_count / n, 2),
        "bilingual_parity_pct": round(100.0 * follow_up_parity / n, 2),
        "bounce_back_stats": {
            "rewritten_then_promoted": rewrote_count,
            "rewritten_pct": round(100.0 * rewrote_count / n, 2),
            "retranslated_then_promoted": retranslated_count,
            "retranslated_pct": round(100.0 * retranslated_count / n, 2),
        },
        "integrity_leaks": {
            "boundary_leaks": boundary_leaks,
            "cliche_leaks": cliche_leaks,
            "arabic_antipattern_leaks": ar_antipattern_leaks,
        },
        "primary_categories": {c: cat_counts[c] for c in PRIMARY_CATEGORIES},
        "boundary_tiers": {t: tier_counts[t] for t in BOUNDARY_TIERS},
        "relationship_tiers": {r: rel_counts[r] for r in RELATIONSHIP_TIERS},
        "theme_flavors": {t: theme_counts[t] for t in ("universal", *NON_UNIVERSAL_THEMES)},
        "vibe_tags": {v: vibe_counts[v] for v in VIBE_TAGS},
        "answer_mechanics": dict(mech_counts),
        "original_languages": dict(orig_lang_counts),
        "slider_quintiles_counts": quintiles,
        "slider_quintiles_pct": quintile_pcts,
        "min_quintile_pct": min_quintile_pct,
        "top_templates": top_templates,
        "max_template_share_pct": round(100.0 * max_template_share, 3),
        "top_domains": domain_counts.most_common(25),
        "rejection_funnel_top20": rej_reasons,
        "waves": waves,
        "acceptance_gates": gates,
        "all_gates_passed": all(gates.values()),
    }
