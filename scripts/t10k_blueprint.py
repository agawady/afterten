"""Generate the 48 micro-themed batch blueprint for the zero-compromise push to 10,000+ elite bilingual questions."""

from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = PROJECT_ROOT / "data" / "topup_10k" / "blueprint.json"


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
    # --- TIER 1: 8 batches (320 raw) ---
    _b("t1_ice_small_joys", "tier_1_universal_safe", ["icebreaker"], "Tiny everyday pleasures, underrated luxuries, instant mood boosters, and harmless joys everyone smiles about. Zero HR filler.", spice=(2, 18), sens=(4, 20), depth=(8, 30)),
    _b("t1_ice_first_impressions", "tier_1_universal_safe", ["icebreaker"], "Warm green flags, harmless habits people notice immediately, friendly charm quirks, and pleasant surprises when meeting someone new.", spice=(2, 18), sens=(5, 22), depth=(10, 35)),
    _b("t1_ice_cozy_rituals", "tier_1_universal_safe", ["icebreaker"], "Dream lazy-weekend rituals, clever light hypotheticals, cozy routines, and favorite calm moments of the day.", spice=(2, 16), sens=(4, 20), depth=(8, 32)),
    _b("t1_ice_childhood_magic", "tier_1_universal_safe", ["icebreaker"], "Universal childhood logic, funny kid misunderstandings, harmless school memories, and old family traditions. Zero US-only tropes.", spice=(2, 18), sens=(5, 22), depth=(12, 38)),
    _b("t1_fam_everyday_quirks", "tier_1_universal_safe", ["familiarity"], "Relatable adult habits: morning routines, shopping logic, packing quirks, harmless superstitions, and tiny personal rules.", spice=(4, 20), sens=(6, 22), depth=(10, 32)),
    _b("t1_deb_light_etiquette", "tier_1_universal_safe", ["playful_debate"], "Fun low-stakes social rules: hosting guests, gifting etiquette, arriving early vs late, small polite habits everyone debates.", spice=(4, 20), sens=(6, 24), depth=(10, 32), req_vibes=["safe_for_anyone", "healthy_debate"]),
    _b("t1_sprinkle_food_travel", "tier_1_universal_safe", ["familiarity"], "Warm universal food & travel stories: unforgettable meals, favorite street-food discoveries, dream quick getaways, hospitality memories. Split evenly between `food` and `travel`.", themes=["food", "travel"], sprinkle=True, spice=(3, 20), sens=(4, 20), depth=(10, 35)),
    _b("t1_dyn_safe_matchups", "tier_1_universal_safe", ["group_dynamic"], "Hilarious, zero-awkwardness dynamic player-name matchups (`vs2`, `spotlight2`, `rank3`): everyday habits, travel quirks, cooking, punctuality, movie nights. Safe for anyone!", dyn=True, spice=(4, 20), sens=(5, 22), depth=(6, 28), req_vibes=["safe_for_anyone", "instant_laugh"]),

    # --- TIER 2: 12 batches (480 raw) ---
    _b("t2_story_travel_chaos", "tier_2_casual_candid", ["familiarity"], "Laugh-out-loud travel detours, airport/hotel mishaps, wrong-turn adventures, and packing/navigation comedy. Universal!", spice=(12, 35), sens=(10, 32), depth=(12, 38)),
    _b("t2_story_social_blunders", "tier_2_casual_candid", ["familiarity"], "Harmless awkward misunderstandings, accidental comedy, confident misguesses, and relatable moments you laugh at later.", spice=(14, 38), sens=(15, 38), depth=(12, 38)),
    _b("t2_story_money_impulses", "tier_2_casual_candid", ["familiarity"], "Funny impulse buys, stubborn bargains, best/worst splurges, and hilarious spending logic every adult relates to.", themes=["money_lifestyle"], sprinkle=True, spice=(12, 36), sens=(12, 36), depth=(10, 38)),
    _b("t2_deb_modern_etiquette", "tier_2_casual_candid", ["playful_debate"], "Sharp debates on modern phone habits, group-chat norms, voice notes, leaving on read, splitting bills, and unspoken hangout rules.", spice=(15, 40), sens=(14, 38), depth=(15, 44), req_vibes=["healthy_debate"]),
    _b("t2_deb_city_vs_pace", "tier_2_casual_candid", ["playful_debate"], "Lifestyle choices that split a room: big city vs quiet town, spontaneous vs planned, owning less vs collecting memories, routine vs novelty.", spice=(12, 36), sens=(12, 36), depth=(20, 52), req_vibes=["healthy_debate"]),
    _b("t2_sprinkle_gaming_a", "tier_2_casual_candid", ["familiarity"], "Warm, accessible gaming memories: childhood consoles, couch co-op laughs, nostalgic soundtracks, games that taught patience or teamwork. Friendly to casual players — zero obscure esports trivia!", themes=["gaming"], sprinkle=True, spice=(8, 30), sens=(8, 28), depth=(15, 48)),
    _b("t2_sprinkle_gaming_b", "tier_2_casual_candid", ["playful_debate"], "Playful competitiveness across board, card, and video games: funniest lucky wins, house-rule wars, rage-quits, bluffing habits. Accessible to everyone!", themes=["gaming"], sprinkle=True, spice=(12, 36), sens=(10, 32), depth=(12, 42), req_vibes=["healthy_debate"]),
    _b("t2_sprinkle_sports_a", "tier_2_casual_candid", ["familiarity"], "Universal sports & fitness memories: backyard games, thrilling underdog moments, childhood coaches, crowd energy, rivalries. Broad & warm — zero obscure stat trivia!", themes=["sports"], sprinkle=True, spice=(8, 32), sens=(8, 28), depth=(15, 48)),
    _b("t2_sprinkle_sports_b", "tier_2_casual_candid", ["playful_debate"], "Fun debates on sportsmanship, fair play, die-hard fandom, clutch pressure, and workout personality types. Accessible globally!", themes=["sports"], sprinkle=True, spice=(12, 38), sens=(10, 34), depth=(15, 46), req_vibes=["healthy_debate"]),
    _b("t2_sprinkle_books_ideas", "tier_2_casual_candid", ["intellectual"], "Stories, books, and big ideas that shifted your outlook, unforgettable characters, reading habits, and lessons that stuck for years. Zero pretentious textbook tone!", themes=["books_ideas"], sprinkle=True, spice=(10, 32), sens=(12, 36), depth=(35, 68), req_vibes=["learn_something_new"]),
    _b("t2_sprinkle_movies_music", "tier_2_casual_candid", ["familiarity"], "Comfort rewatches, movie endings you still argue about, songs tied to exact eras, and concert/playlist confessions. Split evenly between `movies_tv` and `music`.", themes=["movies_tv", "music"], sprinkle=True, spice=(10, 34), sens=(10, 32), depth=(18, 52)),
    _b("t2_dyn_casual_roasts", "tier_2_casual_candid", ["group_dynamic"], "Affectionate, laugh-out-loud dynamic matchups (`vs2`, `spotlight2`, `rank3`): trip energy, storytelling exaggerations, negotiation skills, party habits. Zero cruelty!", dyn=True, spice=(15, 40), sens=(15, 40), depth=(12, 42), req_vibes=["friendly_roast", "instant_laugh"]),

    # --- TIER 3: 12 batches (480 raw) ---
    _b("t3_int_human_nature", "tier_3_bold_personal", ["intellectual"], "Psychology of trust, self-deception, hindsight, persuasion, and why smart people make surprisingly emotional choices.", spice=(26, 52), sens=(28, 58), depth=(48, 82), req_vibes=["perspective_shift"]),
    _b("t3_int_tech_ai_future", "tier_3_bold_personal", ["intellectual"], "Human-centered AI, digital memory, privacy, attention economy, and how tech quietly reshapes friendships and love.", themes=["tech_ai"], sprinkle=True, spice=(28, 54), sens=(28, 58), depth=(45, 78), req_vibes=["perspective_shift"]),
    _b("t3_int_time_meaning", "tier_3_bold_personal", ["intellectual"], "Time perception, why some years blur while others stretch, luck vs grit, and the quiet trade-offs of getting older.", spice=(26, 52), sens=(30, 62), depth=(55, 86), req_vibes=["perspective_shift"]),
    _b("t3_int_society_ethics", "tier_3_bold_personal", ["intellectual"], "Fairness, anonymity, reputation, social pressure, modern community, and everyday moral grey zones.", spice=(30, 56), sens=(32, 62), depth=(48, 80), req_vibes=["healthy_debate", "perspective_shift"]),
    _b("t3_int_art_taste", "tier_3_bold_personal", ["intellectual"], "How taste forms, nostalgia bias, why certain songs/stories wreck us, and separating art from ego. Split evenly between `books_ideas` and `pop_culture`.", themes=["books_ideas", "pop_culture"], sprinkle=True, spice=(24, 48), sens=(24, 52), depth=(42, 76), req_vibes=["perspective_shift"]),
    _b("t3_fam_adulthood_pivots", "tier_3_bold_personal", ["familiarity"], "Quiet turning points, outgrowing old ambitions, unexpected mentors, and adult lessons you learned the hard way.", spice=(28, 54), sens=(34, 62), depth=(48, 80)),
    _b("t3_fam_work_ambition", "tier_3_bold_personal", ["familiarity"], "Career crossroads, redefining success, burnout vs hunger, pride vs asking for help, and moments work humbled you.", themes=["work_ambition"], sprinkle=True, spice=(26, 52), sens=(30, 58), depth=(42, 74)),
    _b("t3_deb_friendship_code", "tier_3_bold_personal", ["playful_debate"], "Unspoken friendship laws: tough love vs polite silence, keeping secrets for a friend, outgrowing old circles, reliability.", spice=(30, 56), sens=(35, 62), depth=(42, 74), req_vibes=["healthy_debate", "bold_honesty"]),
    _b("t3_deep_self_awareness", "tier_3_bold_personal", ["deep_bond"], "Contradictions in your own personality, comfort zones that hold you back, habits that protect you, and how you calm down.", spice=(30, 54), sens=(38, 66), depth=(58, 86), req_vibes=["bold_honesty"]),
    _b("t3_deep_relationships_honest", "tier_3_bold_personal", ["deep_bond"], "Communication habits, green and yellow flags, apology styles, and what emotional maturity actually looks like up close.", spice=(32, 58), sens=(40, 68), depth=(56, 86), req_vibes=["bold_honesty"]),
    _b("t3_dyn_bold_loyalty", "tier_3_bold_personal", ["group_dynamic"], "Bold dynamic matchups (`vs2`, `spotlight2`, `rank3`): crisis teamwork, keeping a secret, tough-love honesty, dramatic exits, loyalty tests.", dyn=True, spice=(32, 58), sens=(35, 62), depth=(32, 66), req_vibes=["bold_honesty", "perception_check"]),
    _b("t3_dyn_spotlight_reads", "tier_3_bold_personal", ["group_dynamic"], "Warm, razor-sharp player-about-player reads (`spotlight2` and `rank3`): secret strengths, underrated habits, best advice, first impressions vs reality.", dyn=True, spice=(28, 54), sens=(32, 60), depth=(38, 70), req_vibes=["perception_check", "bold_honesty"]),

    # --- TIER 4: 8 batches (320 raw) ---
    _b("t4_deep_love_attachment", "tier_4_spicy_deep", ["deep_bond"], "Modern love, staying vs leaving, emotional safety, feeling truly chosen, and patterns you stopped repeating.", spice=(44, 70), sens=(58, 86), depth=(74, 96)),
    _b("t4_deep_forgiveness_closure", "tier_4_spicy_deep", ["deep_bond"], "Unsaid apologies, letting go without closure, forgiving people who never changed, and peace over being right.", spice=(42, 68), sens=(62, 88), depth=(76, 96)),
    _b("t4_deep_family_roots", "tier_4_spicy_deep", ["deep_bond"], "Complex love for family, breaking inherited habits, seeing parents as flawed humans, and unspoken expectations.", spice=(46, 72), sens=(62, 88), depth=(74, 96)),
    _b("t4_deep_quiet_courage", "tier_4_spicy_deep", ["deep_bond"], "Silent battles nobody noticed, choosing dignity over easy comfort, moments you outgrew approval, and real resilience.", spice=(42, 68), sens=(56, 84), depth=(74, 95)),
    _b("t4_spicy_ego_truths", "tier_4_spicy_deep", ["spicy_unfiltered"], "Honest ego blind spots, envy vs admiration, performing confidence while doubting yourself, and humbling moments.", spice=(48, 74), sens=(56, 84), depth=(58, 86)),
    _b("t4_spicy_money_values", "tier_4_spicy_deep", ["spicy_unfiltered"], "Emotional truth about money: security vs status, guilt around spending, comparison traps, and what enough feels like.", themes=["money_lifestyle"], sprinkle=True, spice=(46, 72), sens=(54, 82), depth=(55, 84)),
    _b("t4_int_hard_philosophies", "tier_4_spicy_deep", ["intellectual"], "Uncomfortable life philosophies: brutal truth vs gentle illusion, loyalty vs growth, fairness vs luck, radical self-responsibility.", spice=(46, 72), sens=(52, 80), depth=(66, 92), req_vibes=["inner_circle_only", "healthy_debate"]),
    _b("t4_dyn_soul_perception", "tier_4_spicy_deep", ["group_dynamic"], "Goosebump-worthy Tier 4 dynamic cards (`spotlight2`, `vs2`, `rank3`): unseen strength, quiet fear, how a friend matured, honest blind spots without cruelty.", dyn=True, spice=(46, 72), sens=(55, 82), depth=(65, 92), req_vibes=["inner_circle_only", "perception_check"]),

    # --- TIER 5 NON-SEXUAL: 8 batches (320 raw) ---
    _b("t5_dark_wit_life", "tier_5_no_limits", ["spicy_unfiltered"], "100% NON-SEXUAL sharp, clever gallows humor about aging, funerals, awkward timing, disasters, and human absurdity. Zero gore!", spice=(68, 92), sens=(55, 82), depth=(12, 42), req_vibes=["no_limits", "dark_humor"]),
    _b("t5_moral_impossible", "tier_5_no_limits", ["spicy_unfiltered"], "100% NON-SEXUAL high-stakes ethical collisions with real emotional teeth: loyalty vs truth, covering up for family, hard fairness choices. Relatable, zero gore!", spice=(68, 92), sens=(62, 88), depth=(42, 80), req_vibes=["no_limits", "taboo"]),
    _b("t5_unspoken_social_lies", "tier_5_no_limits", ["spicy_unfiltered"], "100% NON-SEXUAL polite lies society expects around marriage, grief, parenthood, success, charity, and aging. Sharp & universal!", spice=(68, 90), sens=(60, 86), depth=(35, 72), req_vibes=["no_limits", "unpopular_truth"]),
    _b("t5_pride_grudges_honest", "tier_5_no_limits", ["spicy_unfiltered"], "100% NON-SEXUAL grounded confessions about grudges, quiet satisfaction, boundaries you stopped apologizing for, and petty pride. NO cartoon-villain drama!", spice=(70, 92), sens=(58, 86), depth=(38, 76)),
    _b("t5_money_power_honesty", "tier_5_no_limits", ["spicy_unfiltered"], "100% NON-SEXUAL candid honesty about class envy, integrity under financial pressure, power dynamics, and selling out vs holding firm.", spice=(68, 92), sens=(58, 86), depth=(32, 72)),
    _b("t5_mortality_regret_raw", "tier_5_no_limits", ["deep_bond"], "100% NON-SEXUAL hauntingly honest midnight questions about mortality, wasted years, being forgotten, aging parents, and fear of settling. Zero suicide ideation!", spice=(68, 90), sens=(70, 94), depth=(72, 98), req_vibes=["no_limits", "midnight_talk"]),
    _b("t5_dyn_chaos_vs2", "tier_5_no_limits", ["group_dynamic"], "100% NON-SEXUAL hilarious unfiltered Tier 5 dynamic face-offs (`vs2`, `rank3`): alibis, truth serum, group-chat leaks, moral price tags, chaos survival. Zero cruelty/gore!", dyn=True, spice=(70, 94), sens=(55, 82), depth=(15, 50), req_vibes=["no_limits", "playful_chaos"]),
    _b("t5_dyn_truth_spotlight", "tier_5_no_limits", ["group_dynamic"], "100% NON-SEXUAL candid Tier 5 dynamic matchups (`spotlight2`, `vs2`): brutal honesty, stubborn pride, bluffing under pressure, secrets kept longest. Zero bullying!", dyn=True, spice=(68, 92), sens=(58, 85), depth=(28, 68), req_vibes=["no_limits", "bold_honesty"]),
]


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps({"batches": BATCHES}, ensure_ascii=False, indent=2), encoding="utf-8")
    by_t = {}
    dyn = 0
    for b in BATCHES:
        by_t[b["boundary_tier"]] = by_t.get(b["boundary_tier"], 0) + b["target_count"]
        if b["is_dynamic"]:
            dyn += b["target_count"]
    print(f"Wrote {len(BATCHES)} batches -> {OUT_PATH} | raw={sum(by_t.values())} | dyn={dyn} | by_tier={by_t}")


if __name__ == "__main__":
    main()
