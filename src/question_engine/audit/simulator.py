"""50-Session Simulated Bilingual (25 EN + 25 AR) App Stress Test Harness."""

from __future__ import annotations

import json
from typing import Any

from ..db import Database
from ..filters import check_arabic_antipatterns, validate_boundary_purity, word_count

SESSION_PRESETS: list[dict[str, Any]] = [
    {
        "name": "Office Lunch (5 Coworkers — Tier 1 Safe)",
        "allowed_tiers": ["tier_1_universal_safe"],
        "relationship": "coworkers",
        "sprinkle_ratio": 0.15,
        "preferred_themes": ["food", "travel", "work_ambition"],
        "sliders": {
            "score_intellectual": 35,
            "score_embarrassing": 10,
            "score_emotional_depth": 18,
            "score_sensitivity": 8,
            "score_spice_unfiltered": 5,
            "score_familiarity_req": 10,
            "score_humor_playful": 70,
            "score_controversy": 25,
            "score_energy_pace": 65,
        },
    },
    {
        "name": "First-Time Strangers Mixer (Tier 1 Universal)",
        "allowed_tiers": ["tier_1_universal_safe"],
        "relationship": "strangers",
        "sprinkle_ratio": 0.20,
        "preferred_themes": ["movies_tv", "music", "travel"],
        "sliders": {
            "score_intellectual": 45,
            "score_embarrassing": 12,
            "score_emotional_depth": 22,
            "score_sensitivity": 10,
            "score_spice_unfiltered": 5,
            "score_familiarity_req": 8,
            "score_humor_playful": 68,
            "score_controversy": 30,
            "score_energy_pace": 60,
        },
    },
    {
        "name": "Casual Friends Movie & Travel Night (Tier 2-3 + Theme Sprinkle)",
        "allowed_tiers": ["tier_1_universal_safe", "tier_2_casual_candid", "tier_3_bold_personal"],
        "relationship": "casual_friends",
        "sprinkle_ratio": 0.25,
        "preferred_themes": ["movies_tv", "travel"],
        "sliders": {
            "score_intellectual": 45,
            "score_embarrassing": 45,
            "score_emotional_depth": 35,
            "score_sensitivity": 30,
            "score_spice_unfiltered": 30,
            "score_familiarity_req": 45,
            "score_humor_playful": 75,
            "score_controversy": 50,
            "score_energy_pace": 72,
        },
    },
    {
        "name": "Lively Debate & Hot-Take Dinner Party (Tier 2-3)",
        "allowed_tiers": ["tier_1_universal_safe", "tier_2_casual_candid", "tier_3_bold_personal"],
        "relationship": "casual_friends",
        "sprinkle_ratio": 0.25,
        "preferred_themes": ["pop_culture", "tech_ai", "money_lifestyle"],
        "sliders": {
            "score_intellectual": 65,
            "score_embarrassing": 25,
            "score_emotional_depth": 30,
            "score_sensitivity": 35,
            "score_spice_unfiltered": 25,
            "score_familiarity_req": 35,
            "score_humor_playful": 65,
            "score_controversy": 85,
            "score_energy_pace": 82,
        },
    },
    {
        "name": "Intellectual Salon & Curiosity Night (Tier 1-3)",
        "allowed_tiers": ["tier_1_universal_safe", "tier_2_casual_candid", "tier_3_bold_personal"],
        "relationship": "close_friends",
        "sprinkle_ratio": 0.25,
        "preferred_themes": ["books_ideas", "psychology", "tech_ai"],
        "sliders": {
            "score_intellectual": 90,
            "score_embarrassing": 15,
            "score_emotional_depth": 60,
            "score_sensitivity": 35,
            "score_spice_unfiltered": 15,
            "score_familiarity_req": 45,
            "score_humor_playful": 35,
            "score_controversy": 70,
            "score_energy_pace": 30,
        },
    },
    {
        "name": "Group Roast & Chaos Game Night (Tier 2-4)",
        "allowed_tiers": ["tier_2_casual_candid", "tier_3_bold_personal", "tier_4_spicy_deep"],
        "relationship": "close_friends",
        "sprinkle_ratio": 0.20,
        "preferred_themes": ["gaming", "sports", "pop_culture"],
        "sliders": {
            "score_intellectual": 20,
            "score_embarrassing": 75,
            "score_emotional_depth": 20,
            "score_sensitivity": 45,
            "score_spice_unfiltered": 55,
            "score_familiarity_req": 72,
            "score_humor_playful": 92,
            "score_controversy": 65,
            "score_energy_pace": 92,
        },
    },
    {
        "name": "2 AM Deep Vulnerability Circle (Tier 3-4)",
        "allowed_tiers": ["tier_3_bold_personal", "tier_4_spicy_deep"],
        "relationship": "close_friends",
        "sprinkle_ratio": 0.15,
        "preferred_themes": ["psychology", "books_ideas", "music"],
        "sliders": {
            "score_intellectual": 72,
            "score_embarrassing": 50,
            "score_emotional_depth": 92,
            "score_sensitivity": 82,
            "score_spice_unfiltered": 40,
            "score_familiarity_req": 85,
            "score_humor_playful": 12,
            "score_controversy": 35,
            "score_energy_pace": 12,
        },
    },
    {
        "name": "Couples Date Night Chemistry & Honesty (Tier 2-4)",
        "allowed_tiers": ["tier_2_casual_candid", "tier_3_bold_personal", "tier_4_spicy_deep"],
        "relationship": "couples",
        "sprinkle_ratio": 0.20,
        "preferred_themes": ["travel", "food", "music"],
        "sliders": {
            "score_intellectual": 45,
            "score_embarrassing": 60,
            "score_emotional_depth": 75,
            "score_sensitivity": 65,
            "score_spice_unfiltered": 65,
            "score_familiarity_req": 78,
            "score_humor_playful": 55,
            "score_controversy": 40,
            "score_energy_pace": 38,
        },
    },
    {
        "name": "Lifelong Best Friends — Maximum Unfiltered Mode (Tier 5)",
        "allowed_tiers": ["tier_5_no_limits"],
        "relationship": "best_friends",
        "sprinkle_ratio": 0.15,
        "preferred_themes": ["money_lifestyle", "pop_culture", "psychology"],
        "sliders": {
            "score_intellectual": 25,
            "score_embarrassing": 90,
            "score_emotional_depth": 55,
            "score_sensitivity": 85,
            "score_spice_unfiltered": 95,
            "score_familiarity_req": 92,
            "score_humor_playful": 70,
            "score_controversy": 78,
            "score_energy_pace": 80,
        },
    },
    {
        "name": "No-Limits Late-Night Chaos & Dark Humor (Tier 4-5)",
        "allowed_tiers": ["tier_4_spicy_deep", "tier_5_no_limits"],
        "relationship": "best_friends",
        "sprinkle_ratio": 0.20,
        "preferred_themes": ["movies_tv", "gaming", "work_ambition"],
        "sliders": {
            "score_intellectual": 35,
            "score_embarrassing": 85,
            "score_emotional_depth": 40,
            "score_sensitivity": 78,
            "score_spice_unfiltered": 92,
            "score_familiarity_req": 88,
            "score_humor_playful": 85,
            "score_controversy": 85,
            "score_energy_pace": 85,
        },
    },
]


def run_50_session_stress_test(db: Database, deck_size: int = 40) -> dict[str, Any]:
    """Run 50 simulated app sessions (25 EN + 25 AR), pulling 40-question decks each."""
    sessions: list[dict[str, Any]] = []
    seen_by_preset_lang: dict[str, set[str]] = {}
    total_boundary_leaks = 0
    total_cluster_dupes = 0
    total_ar_issues = 0
    total_decks_full = 0

    for idx in range(50):
        lang = "en" if idx < 25 else "ar"
        preset = SESSION_PRESETS[idx % len(SESSION_PRESETS)]
        key = f"{preset['name']}::{lang}"
        seen = seen_by_preset_lang.setdefault(key, set())

        deck = db.query_deck_weighted_soft_ranking(
            allowed_boundary_tiers=preset["allowed_tiers"],
            target_sliders=preset["sliders"],
            required_relationship=preset["relationship"],
            theme_sprinkle_ratio=preset["sprinkle_ratio"],
            preferred_themes=preset["preferred_themes"],
            seen_ids=seen,
            deck_size=deck_size,
        )
        for q in deck:
            seen.add(q["id"])

        clusters = [q["concept_cluster_id"] for q in deck if q["concept_cluster_id"] != "unclustered"]
        cluster_dupes = len(clusters) - len(set(clusters))
        boundary_leaks = 0
        ar_issues = 0
        avg_words = 0.0
        avg_quality = 0.0
        avg_ar_nat = 0.0

        for q in deck:
            if q["boundary_tier"] not in preset["allowed_tiers"]:
                boundary_leaks += 1
            vibes = json.loads(q["vibe_tags"] or "[]")
            rels = json.loads(q["relationship_tiers"] or "[]")
            if validate_boundary_purity(q["boundary_tier"], vibes, rels, q["score_spice_unfiltered"], q["score_sensitivity"]):
                boundary_leaks += 1
            if lang == "ar":
                if check_arabic_antipatterns(q["text_ar"]):
                    ar_issues += 1
                avg_words += word_count(q["text_ar"])
            else:
                avg_words += word_count(q["text_en"])
            avg_quality += q["quality_score"]
            avg_ar_nat += q["arabic_naturalness_score"]

        dlen = max(1, len(deck))
        if len(deck) >= deck_size:
            total_decks_full += 1
        total_boundary_leaks += boundary_leaks
        total_cluster_dupes += cluster_dupes
        total_ar_issues += ar_issues

        sessions.append(
            {
                "session_num": idx + 1,
                "language": lang,
                "preset": preset["name"],
                "deck_size": len(deck),
                "unique_clusters": len(set(clusters)),
                "cluster_duplicates": cluster_dupes,
                "boundary_leaks": boundary_leaks,
                "ar_antipattern_issues": ar_issues,
                "avg_word_count": round(avg_words / dlen, 1),
                "avg_quality_score": round(avg_quality / dlen, 1),
                "avg_arabic_naturalness": round(avg_ar_nat / dlen, 1),
                "sample_question": (deck[0]["text_ar"] if lang == "ar" else deck[0]["text_en"]) if deck else "",
            }
        )

    return {
        "total_sessions": len(sessions),
        "en_sessions": 25,
        "ar_sessions": 25,
        "full_40q_decks": total_decks_full,
        "total_boundary_leaks": total_boundary_leaks,
        "total_cluster_duplicates": total_cluster_dupes,
        "total_ar_issues": total_ar_issues,
        "passed": (total_boundary_leaks == 0 and total_cluster_dupes == 0 and total_ar_issues == 0 and total_decks_full == 50),
        "sessions": sessions,
    }
