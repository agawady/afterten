"""Generate the 50 ultra-fresh micro-themed batch blueprint for the 11k+ elite bilingual wave (>=92/100 bar)."""

from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = PROJECT_ROOT / "data" / "topup_11k" / "blueprint.json"


def _b(
    bid: str,
    tier: str,
    cats: list[str],
    brief: str,
    *,
    dyn: bool = False,
    themes: list[str] | None = None,
    sprinkle: bool = False,
    spice: tuple[int, int] = (20, 45),
    sens: tuple[int, int] = (20, 45),
    depth: tuple[int, int] = (20, 55),
    req_vibes: list[str] | None = None,
    non_sexual: bool = True,
) -> dict:
    if req_vibes is None:
        if tier == "tier_1_universal_safe":
            req_vibes = ["safe_for_anyone"]
        elif tier == "tier_5_no_limits":
            req_vibes = ["no_limits", "bold_honesty"]
        elif tier == "tier_4_spicy_deep":
            req_vibes = ["inner_circle_only", "bold_honesty"]
        else:
            req_vibes = ["story_magnet"] if cats[0] in ("familiarity", "icebreaker") else ["bold_honesty"]
    return {
        "batch_id": bid,
        "boundary_tier": tier,
        "target_count": 40,
        "is_dynamic": dyn,
        "non_sexual_target": non_sexual,
        "primary_categories": cats,
        "theme_options": themes or ["universal"],
        "is_sprinkle": sprinkle,
        "req_vibes": req_vibes,
        "spice_range": list(spice),
        "sens_range": list(sens),
        "depth_range": list(depth),
        "brief": brief,
    }


BATCHES: list[dict] = [
    # --- TIER 1: 8 batches (320 raw = 6 std + 2 dyn) ---
    _b(
        "t1_ice_micro_luxuries",
        "tier_1_universal_safe",
        ["icebreaker"],
        "Tiny zero-cost everyday pleasures, underrated sensory comforts, instant smiles, and small habits that make ordinary days feel weirdly rich. Zero HR icebreaker tropes.",
        spice=(2, 16), sens=(4, 18), depth=(8, 28),
    ),
    _b(
        "t1_ice_nostalgic_sounds",
        "tier_1_universal_safe",
        ["icebreaker"],
        "Universal childhood/teen nostalgia triggers: smells, street sounds, old household objects, innocent myths you believed as a kid, and timeless weekend memories. Zero US-only tropes.",
        spice=(2, 18), sens=(4, 20), depth=(12, 34),
        req_vibes=["safe_for_anyone", "nostalgia_hit"],
    ),
    _b(
        "t1_fam_travel_rituals",
        "tier_1_universal_safe",
        ["familiarity"],
        "Charming travel & city-exploring habits: souvenir logic, window-vs-aisle philosophies, wandering without maps, best bakery/street-food detours, and favorite airport/train station rituals.",
        themes=["travel"], sprinkle=True, spice=(4, 18), sens=(4, 20), depth=(10, 32),
    ),
    _b(
        "t1_fam_food_comforts",
        "tier_1_universal_safe",
        ["familiarity"],
        "Warm, laugh-out-loud food stories: late-night snack inventions, kitchen disasters you salvaged, dishes tied to people you love, and unapologetic flavor preferences.",
        themes=["food"], sprinkle=True, spice=(4, 20), sens=(4, 20), depth=(10, 32),
    ),
    _b(
        "t1_deb_hospitality_rules",
        "tier_1_universal_safe",
        ["playful_debate"],
        "Delightful low-stakes hosting, visiting, gifting, and coffee-shop etiquette debates that get an entire table nodding and laughing without any tension.",
        spice=(4, 20), sens=(5, 22), depth=(10, 30),
        req_vibes=["safe_for_anyone", "healthy_debate"],
    ),
    _b(
        "t1_sprinkle_gaming_cozy",
        "tier_1_universal_safe",
        ["familiarity"],
        "Warm, wholesome, universally accessible gaming & board-game moments: family game nights, nostalgic childhood games, playful luck streaks, charming game worlds, and cozy puzzle/party favorites. Zero obscure esports jargon!",
        themes=["gaming"], sprinkle=True, spice=(4, 20), sens=(4, 20), depth=(10, 34),
        req_vibes=["safe_for_anyone", "nostalgia_hit"],
    ),
    _b(
        "t1_dyn_whimsical_awards",
        "tier_1_universal_safe",
        ["group_dynamic"],
        "Charming, heartwarming, instant-laugh dynamic player-name matchups (`vs2`, `spotlight2`, `rank3`): cozy hosting skills, road-trip playlists, baking surprises, keeping plants alive, best coffee recs, friendly charm. Safe for anyone!",
        dyn=True, spice=(4, 18), sens=(5, 20), depth=(6, 26),
        req_vibes=["safe_for_anyone", "instant_laugh"],
    ),
    _b(
        "t1_dyn_everyday_roles",
        "tier_1_universal_safe",
        ["group_dynamic"],
        "Playful low-stakes dynamic player-name matchups (`vs2`, `spotlight2`, `rank3`): packing styles, spotting the best café, remembering birthdays, picking the movie, winning a trivia night, friendly superpowers. Zero awkwardness!",
        dyn=True, spice=(4, 20), sens=(5, 22), depth=(8, 28),
        req_vibes=["safe_for_anyone", "instant_laugh"],
    ),

    # --- TIER 2: 12 batches (480 raw = 9 std + 3 dyn) ---
    _b(
        "t2_story_comedy_of_errors",
        "tier_2_casual_candid",
        ["familiarity"],
        "Hilarious real-life misunderstandings, confident wrong turns, accidental double-bookings, autocorrect disasters, and harmless mix-ups you still laugh telling friends.",
        spice=(14, 38), sens=(14, 36), depth=(10, 34),
        req_vibes=["story_magnet", "instant_laugh"],
    ),
    _b(
        "t2_story_hotel_flight_chaos",
        "tier_2_casual_candid",
        ["familiarity"],
        "Unforgettable travel comedy: bizarre fellow travelers, language-barrier wins, wild detours, overpacked luggage regrets, and spontaneous plans that unexpectedly beat the itinerary.",
        themes=["travel"], sprinkle=True, spice=(12, 36), sens=(12, 34), depth=(12, 38),
    ),
    _b(
        "t2_story_music_eras",
        "tier_2_casual_candid",
        ["familiarity"],
        "Songs, concerts, car sing-alongs, guilty-pleasure playlists, and eras of your life forever glued to one melody or lyric.",
        themes=["music"], sprinkle=True, spice=(10, 34), sens=(12, 34), depth=(18, 48),
        req_vibes=["story_magnet", "nostalgia_hit"],
    ),
    _b(
        "t2_deb_screen_life",
        "tier_2_casual_candid",
        ["playful_debate"],
        "Sharp, funny debates on modern phone habits: voice notes vs texts, unsend timing, muting group chats, sending reels without context, replying mentally and forgetting.",
        spice=(16, 40), sens=(14, 38), depth=(14, 42),
        req_vibes=["healthy_debate", "instant_laugh"],
    ),
    _b(
        "t2_deb_movies_storytelling",
        "tier_2_casual_candid",
        ["playful_debate"],
        "Spirited debates on movies, TV shows, pacing, plot twists, comfort rewatches, spoilers, and characters everyone defends for no logical reason.",
        themes=["movies_tv"], sprinkle=True, spice=(12, 38), sens=(10, 34), depth=(16, 46),
        req_vibes=["healthy_debate"],
    ),
    _b(
        "t2_sprinkle_gaming_competitive",
        "tier_2_casual_candid",
        ["playful_debate"],
        "Hilarious competitive gaming & tabletop moments: bluffing in card games, house-rule wars, trash-talk limits, heartbreaking last-second losses, and co-op chaos. Accessible to casual players!",
        themes=["gaming"], sprinkle=True, spice=(14, 38), sens=(10, 32), depth=(12, 40),
        req_vibes=["healthy_debate", "instant_laugh"],
    ),
    _b(
        "t2_sprinkle_sports_culture",
        "tier_2_casual_candid",
        ["playful_debate"],
        "Fun global debates on sports energy, rivalries, underdog miracles, gym personalities, friendly trash talk, and hilarious recreational-league moments. Zero niche stat trivia!",
        themes=["sports"], sprinkle=True, spice=(14, 38), sens=(10, 34), depth=(14, 44),
        req_vibes=["healthy_debate"],
    ),
    _b(
        "t2_int_everyday_curiosity",
        "tier_2_casual_candid",
        ["intellectual"],
        "Light, sparkling curiosity questions: accidental inventions, skills everyone secretly wishes schools taught, myths adults still believe, and clever 'what if' scenarios.",
        themes=["books_ideas"], sprinkle=True, spice=(10, 32), sens=(10, 32), depth=(32, 62),
        req_vibes=["learn_something_new"],
    ),
    _b(
        "t2_fam_money_quirks",
        "tier_2_casual_candid",
        ["familiarity"],
        "Relatable everyday money comedy: splurges you swear were 'investments', tiny things you refuse to cheap out on, subscription amnesia, and funny bargaining stories.",
        themes=["money_lifestyle"], sprinkle=True, spice=(14, 38), sens=(14, 36), depth=(14, 40),
    ),
    _b(
        "t2_dyn_trip_survival",
        "tier_2_casual_candid",
        ["group_dynamic"],
        "Laugh-out-loud dynamic player-name matchups (`vs2`, `spotlight2`, `rank3`): surviving a lost passport, negotiating street markets, inventing a group excuse, reading maps, managing the trip budget. Zero cruelty!",
        dyn=True, spice=(16, 40), sens=(14, 38), depth=(10, 36),
        req_vibes=["friendly_roast", "instant_laugh"],
    ),
    _b(
        "t2_dyn_storyteller_habits",
        "tier_2_casual_candid",
        ["group_dynamic"],
        "Affectionate dynamic matchups (`vs2`, `spotlight2`, `rank3`): dramatic storytelling, texting speed, falling asleep mid-movie, picking controversial restaurants, over-researching tiny buys.",
        dyn=True, spice=(16, 40), sens=(14, 38), depth=(12, 38),
        req_vibes=["friendly_roast", "instant_laugh"],
    ),
    _b(
        "t2_dyn_game_night_chaos",
        "tier_2_casual_candid",
        ["group_dynamic"],
        "Playful dynamic matchups (`vs2`, `spotlight2`, `rank3`) around competitiveness, bluffing, board-game alliances, lucky guesses, escaping a heist, or winning a spontaneous debate.",
        dyn=True, spice=(16, 40), sens=(14, 38), depth=(10, 36),
        req_vibes=["instant_laugh", "playful_chaos"],
    ),

    # --- TIER 3: 12 batches (480 raw = 9 std + 3 dyn) ---
    _b(
        "t3_int_cognitive_traps",
        "tier_3_bold_personal",
        ["intellectual"],
        "Fascinating everyday psychology: why confidence beats accuracy, memory editing, sunk-cost traps in life, how mood rewrites the past, and hidden biases you caught yourself in.",
        themes=["psychology"], sprinkle=True, spice=(28, 52), sens=(30, 58), depth=(52, 84),
        req_vibes=["perspective_shift"],
    ),
    _b(
        "t3_int_ai_human_identity",
        "tier_3_bold_personal",
        ["intellectual"],
        "Sharp, human-centered questions about AI, algorithms, digital doubles, outsourcing memory/creativity, and what stays irreplaceably human in friendships and art.",
        themes=["tech_ai"], sprinkle=True, spice=(28, 54), sens=(28, 58), depth=(48, 82),
        req_vibes=["perspective_shift", "healthy_debate"],
    ),
    _b(
        "t3_int_paradoxes_choices",
        "tier_3_bold_personal",
        ["intellectual"],
        "Mind-bending life paradoxes: too much freedom vs peace, ambition vs contentment, knowing too much vs mystery, planning the future vs actually living it.",
        spice=(28, 54), sens=(30, 60), depth=(56, 88),
        req_vibes=["perspective_shift"],
    ),
    _b(
        "t3_int_culture_taste_shifts",
        "tier_3_bold_personal",
        ["intellectual"],
        "Why beloved books, ideas, and stories hit completely differently ten years later; how we outgrow heroes; and the quiet power of changing your mind publicly.",
        themes=["books_ideas"], sprinkle=True, spice=(26, 50), sens=(28, 56), depth=(48, 80),
        req_vibes=["perspective_shift"],
    ),
    _b(
        "t3_int_work_status_games",
        "tier_3_bold_personal",
        ["intellectual"],
        "Candid, sharp debates on modern work, prestige, hustle illusions, imposter syndrome, mentorship, and why people stay in jobs they quietly outgrew.",
        themes=["work_ambition"], sprinkle=True, spice=(28, 54), sens=(32, 60), depth=(46, 78),
        req_vibes=["healthy_debate", "perspective_shift"],
    ),
    _b(
        "t3_deb_modern_friendship",
        "tier_3_bold_personal",
        ["playful_debate"],
        "Unspoken rules of adult friendship: drifting vs breaking up, brutally honest feedback, defending friends who are wrong, lending money, and disappearing when stressed.",
        spice=(32, 58), sens=(36, 64), depth=(44, 76),
        req_vibes=["healthy_debate", "bold_honesty"],
    ),
    _b(
        "t3_fam_quiet_reinventions",
        "tier_3_bold_personal",
        ["familiarity"],
        "Surprising personal chapters: beliefs you flipped 180 degrees, moments luck rescued you, hobbies that unexpectedly healed you, and compliments that rewired your confidence.",
        spice=(28, 52), sens=(34, 62), depth=(48, 80),
    ),
    _b(
        "t3_deep_emotional_habits",
        "tier_3_bold_personal",
        ["deep_bond"],
        "How you actually handle silence, conflict, disappointment, asking for help, and feeling misunderstood — honest yet warm, never overly heavy.",
        spice=(30, 56), sens=(38, 66), depth=(58, 86),
        req_vibes=["bold_honesty"],
    ),
    _b(
        "t3_deep_dating_green_yellow",
        "tier_3_bold_personal",
        ["deep_bond"],
        "Mature, non-explicit relationship insight: subtle green flags, early yellow flags people excuse, apology languages, and what real consistency looks like.",
        spice=(34, 58), sens=(40, 68), depth=(56, 84),
        req_vibes=["bold_honesty"],
    ),
    _b(
        "t3_dyn_sharp_reads",
        "tier_3_bold_personal",
        ["group_dynamic"],
        "Insightful, razor-sharp dynamic player-name matchups (`spotlight2`, `vs2`, `rank3`): hidden talents, who reads a room fastest, who gives the wisest 2 AM advice, first impression vs true self.",
        dyn=True, spice=(30, 54), sens=(32, 60), depth=(38, 70),
        req_vibes=["perception_check", "bold_honesty"],
    ),
    _b(
        "t3_dyn_trust_pressure",
        "tier_3_bold_personal",
        ["group_dynamic"],
        "Bold dynamic matchups (`vs2`, `spotlight2`, `rank3`): keeping calm in an emergency, spotting a liar, calling out BS kindly, starting over in a new country, earning instant respect.",
        dyn=True, spice=(32, 58), sens=(34, 62), depth=(36, 68),
        req_vibes=["perception_check", "bold_honesty"],
    ),
    _b(
        "t3_dyn_future_predictions",
        "tier_3_bold_personal",
        ["group_dynamic"],
        "Clever dynamic predictions (`vs2`, `spotlight2`, `rank3`): writing a bestseller, pivoting careers completely, thriving off-grid for a year, hosting a chaotic dinner, keeping an unlikely promise.",
        dyn=True, spice=(28, 54), sens=(30, 58), depth=(32, 64),
        req_vibes=["perception_check", "instant_laugh"],
    ),

    # --- TIER 4: 9 batches (360 raw = 7 std + 2 dyn) ---
    _b(
        "t4_deep_chosen_family",
        "tier_4_spicy_deep",
        ["deep_bond"],
        "Deep emotional honesty about real loyalty: who showed up when things got unglamorous, outgrowing old versions of friends, and the rare relief of being fully known.",
        spice=(44, 70), sens=(58, 86), depth=(76, 96),
    ),
    _b(
        "t4_deep_love_after_hurt",
        "tier_4_spicy_deep",
        ["deep_bond"],
        "Vulnerability after heartbreak: armor you still forget to take off, trusting again slowly, choosing peace over chemistry, and truths you only learned after losing someone.",
        spice=(46, 72), sens=(62, 88), depth=(78, 97),
    ),
    _b(
        "t4_deep_parents_as_humans",
        "tier_4_spicy_deep",
        ["deep_bond"],
        "Nuanced, deeply moving family questions: noticing your parents' hidden fears, repeating habits you swore you'd break, loving someone while setting firm boundaries.",
        spice=(46, 72), sens=(62, 88), depth=(76, 96),
    ),
    _b(
        "t4_deep_identity_shifts",
        "tier_4_spicy_deep",
        ["deep_bond"],
        "Quiet identity revolutions: versions of yourself you secretly grieve, ambitions that belonged to someone else, and moments you stopped auditioning for approval.",
        spice=(44, 70), sens=(58, 86), depth=(76, 96),
    ),
    _b(
        "t4_spicy_uncomfortable_mirror",
        "tier_4_spicy_deep",
        ["spicy_unfiltered"],
        "Razor-honest ego truths: subtle hypocrisy you caught in yourself, envy that revealed what you secretly want, self-sabotage patterns, and hard feedback that turned out right.",
        themes=["psychology"], sprinkle=True, spice=(48, 74), sens=(58, 84), depth=(60, 88),
    ),
    _b(
        "t4_spicy_money_dignity",
        "tier_4_spicy_deep",
        ["spicy_unfiltered"],
        "Raw, grounded honesty about money, security, generosity, class friction, unspoken financial shame, and the exact cost of maintaining appearances.",
        themes=["money_lifestyle"], sprinkle=True, spice=(46, 72), sens=(56, 84), depth=(58, 86),
    ),
    _b(
        "t4_int_tough_truths",
        "tier_4_spicy_deep",
        ["intellectual"],
        "Unflinching philosophical honesty: comfort vs growth, radical forgiveness vs accountability, whether closure is a myth, and hard dilemmas with no painless choice.",
        spice=(46, 72), sens=(54, 82), depth=(68, 94),
        req_vibes=["inner_circle_only", "perspective_shift"],
    ),
    _b(
        "t4_dyn_unseen_depth",
        "tier_4_spicy_deep",
        ["group_dynamic"],
        "Goosebump-inducing Tier 4 dynamic cards (`spotlight2`, `vs2`, `rank3`): quiet courage others overlook, what makes someone truly feel safe, how a friend grew most this decade, hidden tenderness.",
        dyn=True, spice=(46, 72), sens=(56, 84), depth=(68, 94),
        req_vibes=["inner_circle_only", "perception_check"],
    ),
    _b(
        "t4_dyn_honest_mirrors",
        "tier_4_spicy_deep",
        ["group_dynamic"],
        "Brave, affectionate Tier 4 dynamic cards (`spotlight2`, `vs2`, `rank3`): gentle blind spots, over-protecting pride, who hides hurt behind humor best, who deserves more credit than they take. Zero cruelty!",
        dyn=True, spice=(48, 74), sens=(58, 86), depth=(66, 92),
        req_vibes=["inner_circle_only", "perception_check"],
    ),

    # --- TIER 5: 9 batches (360 raw = 7 std non-sex + 1 dyn non-sex + 1 dyn classy adult) ---
    _b(
        "t5_dark_wit_absurdity",
        "tier_5_no_limits",
        ["spicy_unfiltered"],
        "100% NON-SEXUAL razor-sharp gallows humor about aging, disaster timing, awkward funerals, terrible luck, and human absurdity. Clever & laugh-out-loud — zero gore/self-harm!",
        spice=(70, 92), sens=(56, 82), depth=(12, 42),
        req_vibes=["no_limits", "dark_humor"],
    ),
    _b(
        "t5_moral_pressure_cooker",
        "tier_5_no_limits",
        ["spicy_unfiltered"],
        "100% NON-SEXUAL unforgettable ethical collisions with real emotional weight: protecting someone you love vs doing what's right, hard whistleblowing, impossible fairness trades. Zero gore!",
        spice=(70, 94), sens=(64, 88), depth=(44, 82),
        req_vibes=["no_limits", "taboo"],
    ),
    _b(
        "t5_taboo_social_masks",
        "tier_5_no_limits",
        ["spicy_unfiltered"],
        "100% NON-SEXUAL blunt truths nobody admits aloud about marriage pressure, parenthood fatigue, grief fatigue, envy of close friends, and fake politeness.",
        spice=(68, 92), sens=(62, 86), depth=(38, 76),
        req_vibes=["no_limits", "unpopular_truth"],
    ),
    _b(
        "t5_petty_pride_confessions",
        "tier_5_no_limits",
        ["spicy_unfiltered"],
        "100% NON-SEXUAL candid, deeply relatable confessions about silent grudges, satisfaction when someone proves you right, boundaries you refuse to soften, and stubborn pride. Zero cartoon-villain tropes!",
        spice=(70, 92), sens=(60, 86), depth=(36, 74),
    ),
    _b(
        "t5_power_greed_integrity",
        "tier_5_no_limits",
        ["spicy_unfiltered"],
        "100% NON-SEXUAL unfiltered conversations about status anxiety, selling out for peace, quiet class resentment, unfair privilege, and compromises power tempts people to make.",
        spice=(68, 92), sens=(60, 86), depth=(34, 74),
    ),
    _b(
        "t5_midnight_mortality",
        "tier_5_no_limits",
        ["deep_bond"],
        "100% NON-SEXUAL breathtaking 2 AM questions about finite time, being forgotten, watching loved ones age, unlived lives, and what truly scares you about regret. Zero suicide/self-harm!",
        spice=(68, 90), sens=(72, 95), depth=(76, 98),
        req_vibes=["no_limits", "midnight_talk"],
    ),
    _b(
        "t5_int_forbidden_ideas",
        "tier_5_no_limits",
        ["intellectual"],
        "100% NON-SEXUAL spicy philosophical contrarian questions: illusions society needs to survive, uncomfortable truths about empathy, meritocracy myths, and privacy vs truth.",
        spice=(68, 90), sens=(60, 86), depth=(58, 90),
        req_vibes=["no_limits", "unpopular_truth"],
    ),
    _b(
        "t5_dyn_unfiltered_chaos",
        "tier_5_no_limits",
        ["group_dynamic"],
        "100% NON-SEXUAL hilarious unfiltered Tier 5 dynamic face-offs (`vs2`, `spotlight2`, `rank3`): bulletproof alibis, truth-serum confessions, leaked notes apps, bluffing under interrogation, petty standoffs. Zero cruelty/gore!",
        dyn=True, spice=(70, 94), sens=(56, 82), depth=(16, 52),
        req_vibes=["no_limits", "playful_chaos"],
    ),
    _b(
        "t5_dyn_adult_bold",
        "tier_5_no_limits",
        ["group_dynamic"],
        "Classy, witty, playful adult-bold dynamic player-name matchups (`vs2`, `spotlight2`, `rank3`) about flirting confidence, shameless charm, bold romantic moves, ex-texting restraint, dating audacity, and chemistry reads. Keep it tasteful, cheeky, PG-16/R-light — ZERO crude/explicit/pornographic language!",
        dyn=True, spice=(72, 94), sens=(60, 86), depth=(16, 54),
        req_vibes=["no_limits", "spicy_adult"],
        non_sexual=False,
    ),
]


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps({"batches": BATCHES}, ensure_ascii=False, indent=2), encoding="utf-8")
    by_t: dict[str, int] = {}
    dyn = 0
    non_sex = 0
    for b in BATCHES:
        by_t[b["boundary_tier"]] = by_t.get(b["boundary_tier"], 0) + b["target_count"]
        if b["is_dynamic"]:
            dyn += b["target_count"]
        if b["non_sexual_target"]:
            non_sex += b["target_count"]
    print(
        f"Wrote {len(BATCHES)} batches -> {OUT_PATH} | raw={sum(by_t.values())} | "
        f"std={sum(by_t.values()) - dyn} | dyn={dyn} | non_sex={non_sex} | by_tier={by_t}"
    )


if __name__ == "__main__":
    main()
