"""Generate the 75 micro-themed batch blueprint for Wave 13k: Player-Familiarity (predict1 + mutual) & Non-Cliché Philosophical/Internet Dilemmas."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = PROJECT_ROOT / "data" / "topup_13k" / "blueprint.json"


def _b(
    bid: str,
    tier: str,
    cats: list[str],
    brief: str,
    *,
    dyn_kind: str = "none",  # "none" | "predict1" | "multi"
    themes: list[str] | None = None,
    sprinkle: bool = False,
    spice: tuple[int, int] = (20, 45),
    sens: tuple[int, int] = (20, 45),
    depth: tuple[int, int] = (20, 55),
    req_vibes: list[str] | None = None,
    pillar: str = "familiarity",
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
    if dyn_kind in ("predict1", "multi") and "perception_check" not in req_vibes:
        req_vibes = list(req_vibes) + ["perception_check"]
    return {
        "batch_id": bid,
        "pillar": pillar,
        "boundary_tier": tier,
        "target_count": 40,
        "dyn_kind": dyn_kind,
        "is_dynamic": dyn_kind != "none",
        "non_sexual_target": True,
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
    # =========================================================================
    # PILLAR A: 30 `predict1` Player-Familiarity Batches (6 per tier = 1,200 raw)
    # =========================================================================
    # --- Tier 1 (6 batches) ---
    _b(
        "t1_pred_everyday_habits", "tier_1_universal_safe", ["familiarity"],
        "Warm, laugh-out-loud `predict1` familiarity scenarios where the group guesses what {p1} actually does in everyday life: morning alarms, grocery runs, losing keys, packing style, queue patience, weekend energy. Zero awkwardness!",
        dyn_kind="predict1", pillar="predict1_fam", spice=(2, 18), sens=(4, 20), depth=(8, 28),
        req_vibes=["safe_for_anyone", "instant_laugh"],
    ),
    _b(
        "t1_pred_hospitality_hosting", "tier_1_universal_safe", ["familiarity"],
        "Charming `predict1` guesses about how {p1} hosts guests, arrives as a guest, picks gifts, orders for a table, reacts to surprise visitors, or handles leftovers. Everyone guesses first, then {p1} confirms!",
        dyn_kind="predict1", pillar="predict1_fam", spice=(2, 18), sens=(4, 20), depth=(8, 30),
        req_vibes=["safe_for_anyone"],
    ),
    _b(
        "t1_pred_travel_food_vibes", "tier_1_universal_safe", ["familiarity"],
        "Fun `predict1` guesses about {p1}'s travel & food instincts: airport arrival buffer, street-food curiosity, map vs wandering, souvenir choices, cafe loyalties, midnight snack moves. Split evenly between `travel` and `food`.",
        dyn_kind="predict1", pillar="predict1_fam", themes=["travel", "food"], sprinkle=True, spice=(3, 18), sens=(4, 20), depth=(10, 32),
        req_vibes=["safe_for_anyone"],
    ),
    _b(
        "t1_pred_small_windfalls", "tier_1_universal_safe", ["icebreaker"],
        "Playful `predict1` scenarios: if {p1} unexpectedly gets a free afternoon, a tiny cash bonus, a front-row upgrade, or a free flight, what's {p1}'s exact first move? Wholesome and specific!",
        dyn_kind="predict1", pillar="predict1_fam", spice=(2, 16), sens=(4, 18), depth=(8, 28),
        req_vibes=["safe_for_anyone", "instant_laugh"],
    ),
    _b(
        "t1_pred_social_warmth", "tier_1_universal_safe", ["icebreaker"],
        "Delightful `predict1` familiarity checks: what small detail makes {p1}'s day instantly, what compliment secretly makes {p1} grin, how {p1} breaks the ice with someone shy, and {p1}'s instant comfort ritual.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(2, 16), sens=(5, 22), depth=(12, 34),
        req_vibes=["safe_for_anyone"],
    ),
    _b(
        "t1_pred_cozy_games_movies", "tier_1_universal_safe", ["familiarity"],
        "Light, accessible `predict1` guesses about {p1}'s movie-night & game-night habits: picking the film, skipping intros, board-game sportsmanship, pause-button etiquette, nostalgia favorites. Split evenly between `movies_tv` and `gaming`.",
        dyn_kind="predict1", pillar="predict1_fam", themes=["movies_tv", "gaming"], sprinkle=True, spice=(3, 18), sens=(4, 20), depth=(8, 30),
        req_vibes=["safe_for_anyone"],
    ),

    # --- Tier 2 (6 batches) ---
    _b(
        "t2_pred_social_comedy", "tier_2_casual_candid", ["familiarity"],
        "Hilarious `predict1` guesses about how {p1} handles harmless awkward moments: forgetting a name, waving back at the wrong person, cancelling plans gracefully, escaping a long hallway chat, or bluffing through small talk.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(14, 38), sens=(14, 36), depth=(10, 34),
        req_vibes=["story_magnet", "instant_laugh"],
    ),
    _b(
        "t2_pred_money_shopping", "tier_2_casual_candid", ["familiarity"],
        "Relatable `predict1` guesses about {p1}'s spending logic: haggling style, impulse splurges, price-checking 12 tabs, cheaping out vs investing, splitting an uneven bill, forgetting unused subscriptions.",
        dyn_kind="predict1", pillar="predict1_fam", themes=["money_lifestyle"], sprinkle=True, spice=(14, 38), sens=(14, 36), depth=(12, 38),
        req_vibes=["instant_laugh"],
    ),
    _b(
        "t2_pred_work_deadlines", "tier_2_casual_candid", ["familiarity"],
        "Sharp, funny `predict1` guesses about {p1} in work/study crunch mode: last-minute sprint vs early finish, Slack/email tone when annoyed, surviving a pointless meeting, asking for a raise, saying no to extra tasks.",
        dyn_kind="predict1", pillar="predict1_fam", themes=["work_ambition"], sprinkle=True, spice=(14, 38), sens=(12, 36), depth=(14, 42),
    ),
    _b(
        "t2_pred_travel_chaos", "tier_2_casual_candid", ["familiarity"],
        "Laugh-out-loud `predict1` scenarios about {p1} when a trip goes sideways: lost luggage, missed train, terrible hotel room, wrong-language menu, flat tire, overly chatty seatmate. Group predicts {p1}'s move!",
        dyn_kind="predict1", pillar="predict1_fam", themes=["travel"], sprinkle=True, spice=(14, 38), sens=(12, 36), depth=(12, 36),
        req_vibes=["instant_laugh"],
    ),
    _b(
        "t2_pred_digital_habits", "tier_2_casual_candid", ["playful_debate"],
        "Modern, relatable `predict1` phone-habit guesses: leaving on read, 4-minute voice notes, double-texting, archiving chats, doomscrolling guilty pleasures, screenshot habits, unsend panic.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(16, 40), sens=(14, 38), depth=(12, 36),
        req_vibes=["healthy_debate", "instant_laugh"],
    ),
    _b(
        "t2_pred_competitive_energy", "tier_2_casual_candid", ["group_dynamic"],
        "Fun `predict1` predictions about {p1}'s competitive streak: board-game alliances, bluffing poker face, friendly trash talk, buzzer pressure, taking a loss, celebrating an unlikely win. Split evenly between `gaming` and `sports`.",
        dyn_kind="predict1", pillar="predict1_fam", themes=["gaming", "sports"], sprinkle=True, spice=(14, 40), sens=(12, 34), depth=(10, 36),
        req_vibes=["friendly_roast", "instant_laugh"],
    ),

    # --- Tier 3 (6 batches) ---
    _b(
        "t3_pred_conflict_pressure", "tier_3_bold_personal", ["group_dynamic"],
        "Candid `predict1` predictions about how {p1} acts when real tension hits: calling out unfairness calmly vs venting later, confronting a flake, mediating friends who fight, cooling down after an argument, apologizing first.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(30, 56), sens=(34, 62), depth=(38, 68),
    ),
    _b(
        "t3_pred_career_risk", "tier_3_bold_personal", ["familiarity"],
        "Bold `predict1` guesses about {p1}'s ambition & risk tolerance: quitting a safe dead-end job, taking a scary promotion, rejecting toxic prestige, relocating alone for opportunity, defending credit fairly.",
        dyn_kind="predict1", pillar="predict1_fam", themes=["work_ambition"], sprinkle=True, spice=(28, 54), sens=(32, 60), depth=(42, 74),
    ),
    _b(
        "t3_pred_friendship_tests", "tier_3_bold_personal", ["group_dynamic"],
        "Sharp `predict1` friendship loyalty tests: delivering hard truth kindly, keeping an awkward secret, lending a big sum, showing up at 2 AM, letting a drifting friendship fade vs confronting it.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(32, 58), sens=(36, 64), depth=(42, 72),
    ),
    _b(
        "t3_pred_stress_coping", "tier_3_bold_personal", ["deep_bond"],
        "Insightful `predict1` guesses about {p1}'s hidden stress tell: going quiet vs talking nonstop, overworking, cleaning frantically, canceling plans, humor as armor, asking for help last.",
        dyn_kind="predict1", pillar="predict1_fam", themes=["psychology"], sprinkle=True, spice=(30, 54), sens=(38, 66), depth=(54, 82),
    ),
    _b(
        "t3_pred_dating_reads", "tier_3_bold_personal", ["deep_bond"],
        "Mature, non-explicit `predict1` guesses about how {p1} navigates early romance: noticing yellow flags, pacing emotional trust, confessing feelings first, handling mixed signals, staying friends with an ex.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(34, 58), sens=(40, 68), depth=(52, 80),
    ),
    _b(
        "t3_pred_future_pivots", "tier_3_bold_personal", ["intellectual"],
        "Clever `predict1` predictions about how {p1}'s mind works on big life bets: optimizing certainty vs adventure, changing a stubborn belief, choosing a mentor, reacting to sudden luck, living completely off-grid.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(28, 54), sens=(30, 58), depth=(46, 78),
        req_vibes=["perspective_shift"],
    ),

    # --- Tier 4 (6 batches) ---
    _b(
        "t4_pred_vulnerability_trust", "tier_4_spicy_deep", ["deep_bond"],
        "Moving, honest `predict1` familiarity guesses about what finally cracks {p1}'s calm exterior, what earns {p1}'s deep trust, what kind of loyalty hits hardest, and when {p1} silently needs reassurance.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(44, 70), sens=(58, 86), depth=(74, 96),
    ),
    _b(
        "t4_pred_family_boundaries", "tier_4_spicy_deep", ["deep_bond"],
        "Deep `predict1` scenarios about how {p1} navigates family expectations, protecting personal boundaries without guilt, forgiving flawed parents, or keeping peace at a tense family table.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(46, 72), sens=(62, 88), depth=(74, 95),
    ),
    _b(
        "t4_pred_ego_humility", "tier_4_spicy_deep", ["spicy_unfiltered"],
        "Brave, affectionate `predict1` guesses about {p1}'s ego blind spots: admitting being completely wrong, feeling quiet envy, accepting charity or help, taking harsh truthful feedback without shutting down. Zero cruelty!",
        dyn_kind="predict1", pillar="predict1_fam", themes=["psychology"], sprinkle=True, spice=(48, 74), sens=(58, 84), depth=(58, 86),
    ),
    _b(
        "t4_pred_love_hard_choices", "tier_4_spicy_deep", ["deep_bond"],
        "Heartfelt `predict1` dilemmas about love & sacrifice: staying vs leaving when comfort replaces spark, forgiving betrayal once, relocating for a partner, choosing honesty over keeping someone happy.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(46, 72), sens=(62, 88), depth=(76, 96),
    ),
    _b(
        "t4_pred_money_values_deep", "tier_4_spicy_deep", ["spicy_unfiltered"],
        "Grounded `predict1` honesty about {p1} and money: turning down a life-changing sum with ugly strings, hiding financial stress from friends, generous guilt vs healthy limits, choosing time over status.",
        dyn_kind="predict1", pillar="predict1_fam", themes=["money_lifestyle"], sprinkle=True, spice=(46, 72), sens=(56, 84), depth=(56, 84),
    ),
    _b(
        "t4_pred_quiet_courage", "tier_4_spicy_deep", ["deep_bond"],
        "Goosebump-worthy `predict1` reads about {p1}'s inner backbone: walking away from sunk costs, standing alone for principle, outgrowing applause, starting over from zero at 35 without bitterness.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(44, 70), sens=(58, 84), depth=(74, 95),
    ),

    # --- Tier 5 (6 batches, 100% NON-SEXUAL) ---
    _b(
        "t5_pred_moral_fire", "tier_5_no_limits", ["spicy_unfiltered"],
        "100% NON-SEXUAL high-stakes `predict1` moral-fire tests: covering up a serious mistake for someone {p1} loves, blowing the whistle on a mentor, pulling one unfair favor in a crisis, trading clean conscience for family security. Zero gore!",
        dyn_kind="predict1", pillar="predict1_fam", spice=(70, 94), sens=(64, 88), depth=(46, 82),
        req_vibes=["no_limits", "taboo"],
    ),
    _b(
        "t5_pred_dark_wit_chaos", "tier_5_no_limits", ["spicy_unfiltered"],
        "100% NON-SEXUAL razor-sharp gallows-humor `predict1` scenarios: what {p1} whispers at an absurdly awkward funeral, {p1}'s emergency escape plan from a catastrophic dinner, {p1}'s honest obituary line. Zero gore/self-harm!",
        dyn_kind="predict1", pillar="predict1_fam", spice=(70, 92), sens=(56, 82), depth=(14, 46),
        req_vibes=["no_limits", "dark_humor"],
    ),
    _b(
        "t5_pred_taboo_honesty", "tier_5_no_limits", ["spicy_unfiltered"],
        "100% NON-SEXUAL unfiltered `predict1` truth-serum scenarios: what polite social lie {p1} secretly hates most, which taboo opinion {p1} defends quietly, what brutally honest verdict {p1} gives when forced.",
        dyn_kind="predict1", pillar="predict1_fam", spice=(68, 92), sens=(62, 86), depth=(38, 76),
        req_vibes=["no_limits", "unpopular_truth"],
    ),
    _b(
        "t5_pred_pride_revenge", "tier_5_no_limits", ["spicy_unfiltered"],
        "100% NON-SEXUAL candid `predict1` predictions about {p1}'s stubborn pride: holding a quiet grudge, staying silent when someone digs their own hole, refusing a fake apology, cutting someone off cleanly. Zero cartoon-villain tropes!",
        dyn_kind="predict1", pillar="predict1_fam", spice=(70, 92), sens=(60, 86), depth=(36, 74),
    ),
    _b(
        "t5_pred_power_temptation", "tier_5_no_limits", ["spicy_unfiltered"],
        "100% NON-SEXUAL sharp `predict1` temptations: if {p1} held invisible uncatchable power, total insider knowledge, or a secret truth button for 24 hours, what exact line does {p1} refuse to cross — and what tempts {p1} first?",
        dyn_kind="predict1", pillar="predict1_fam", spice=(70, 94), sens=(60, 86), depth=(38, 78),
    ),
    _b(
        "t5_pred_mortality_legacy", "tier_5_no_limits", ["deep_bond"],
        "100% NON-SEXUAL hauntingly beautiful 2 AM `predict1` questions: knowing life has one exact year left, what promise does {p1} break, who does {p1} call first, and what quiet fear finally stops mattering to {p1}? Zero suicide/self-harm!",
        dyn_kind="predict1", pillar="predict1_fam", spice=(68, 90), sens=(72, 95), depth=(76, 98),
        req_vibes=["no_limits", "midnight_talk"],
    ),

    # =========================================================================
    # PILLAR B: 10 Mutual-Familiarity `multi` Batches (2 per tier = 400 raw)
    # =========================================================================
    _b(
        "t1_mut_know_favorites", "tier_1_universal_safe", ["group_dynamic"],
        "Warm `spotlight2`/`vs2`/`rank3` mutual-familiarity prompts testing how well friends know each other's tiny favorites: {p1} guesses {p2}'s comfort meal, Sunday ritual, dream getaway, or guilty-pleasure song. Mix all 3 modes!",
        dyn_kind="multi", pillar="mutual_fam", spice=(2, 18), sens=(4, 20), depth=(8, 30),
        req_vibes=["safe_for_anyone", "instant_laugh"],
    ),
    _b(
        "t1_mut_gift_playlist", "tier_1_universal_safe", ["group_dynamic"],
        "Charming `spotlight2`/`vs2`/`rank3` familiarity checks: who picks the exact right gift for {p1}, who remembers small details best, what song/movie title captures {p2}'s mood. Wholesome & funny!",
        dyn_kind="multi", pillar="mutual_fam", spice=(2, 18), sens=(4, 20), depth=(10, 32),
        req_vibes=["safe_for_anyone"],
    ),
    _b(
        "t2_mut_secret_tells", "tier_2_casual_candid", ["group_dynamic"],
        "Playful `spotlight2`/`vs2`/`rank3` tells: {p1} tries to spot {p2}'s exact tell when bluffing, pretending to listen, annoyed politely, or about to make an impulse buy. Affectionate, zero cruelty!",
        dyn_kind="multi", pillar="mutual_fam", spice=(16, 40), sens=(15, 38), depth=(14, 40),
        req_vibes=["friendly_roast", "instant_laugh"],
    ),
    _b(
        "t2_mut_social_scripts", "tier_2_casual_candid", ["group_dynamic"],
        "Laugh-out-loud `spotlight2`/`vs2`/`rank3` familiarity games: predict the exact catchphrase {p2} uses to bail early, how {p1} & {p2} act at a wedding/dinner/airport, ranking whose texting style is easiest to impersonate.",
        dyn_kind="multi", pillar="mutual_fam", spice=(16, 40), sens=(14, 38), depth=(12, 38),
        req_vibes=["instant_laugh"],
    ),
    _b(
        "t3_mut_mind_reading", "tier_3_bold_personal", ["group_dynamic"],
        "Razor-sharp `spotlight2`/`vs2`/`rank3` mind-reading cards: {p1} predicts what {p2} actually changed their mind about this year, who understands unspoken moods fastest, whose first impression fooled everyone longest.",
        dyn_kind="multi", pillar="mutual_fam", spice=(30, 56), sens=(34, 62), depth=(40, 72),
    ),
    _b(
        "t3_mut_stress_triggers", "tier_3_bold_personal", ["group_dynamic"],
        "Candid `spotlight2`/`vs2`/`rank3` familiarity prompts: {p1} guesses what drains {p2}'s social battery fastest, who asks for help last, who secretly overthinks harmless texts, ranking composure in a crisis.",
        dyn_kind="multi", pillar="mutual_fam", spice=(30, 56), sens=(36, 64), depth=(44, 74),
    ),
    _b(
        "t4_mut_deep_mirror", "tier_4_spicy_deep", ["group_dynamic"],
        "Goosebump-inducing `spotlight2`/`vs2`/`rank3` deep familiarity reads: what {p1} noticed about {p2} that {p2} rarely gives themselves credit for, how {p1} predicts {p2} protects a fragile heart, unspoken growth.",
        dyn_kind="multi", pillar="mutual_fam", spice=(46, 72), sens=(58, 86), depth=(68, 94),
    ),
    _b(
        "t4_mut_loyalty_chapters", "tier_4_spicy_deep", ["group_dynamic"],
        "Moving `spotlight2`/`vs2`/`rank3` loyalty reflections: the exact moment {p1} realized {p2} was real family-level trustworthy, what {p1} would bet {p2} never compromises on, gentle blind spots without sting.",
        dyn_kind="multi", pillar="mutual_fam", spice=(46, 72), sens=(58, 86), depth=(68, 95),
    ),
    _b(
        "t5_mut_unfiltered_reads", "tier_5_no_limits", ["group_dynamic"],
        "100% NON-SEXUAL bold `spotlight2`/`vs2`/`rank3` unfiltered familiarity reads: what polite mask {p1} catches {p2} dropping after midnight, ranking who actually breaks a taboo first under pressure, sharpest truth bet.",
        dyn_kind="multi", pillar="mutual_fam", spice=(70, 94), sens=(60, 86), depth=(32, 72),
    ),
    _b(
        "t5_mut_confession_bet", "tier_5_no_limits", ["group_dynamic"],
        "100% NON-SEXUAL high-stakes `spotlight2`/`vs2`/`rank3` bets: {p1} predicts the exact price or moral line where {p2} bends, who keeps the darker secret longer, who refuses to forgive longest. Zero cruelty/gore!",
        dyn_kind="multi", pillar="mutual_fam", spice=(70, 94), sens=(62, 86), depth=(34, 76),
    ),

    # =========================================================================
    # PILLAR C-1: 25 Standard Philosophical & Famous-Dilemma Batches (1,000 raw)
    # =========================================================================
    # --- Tier 1 (3 batches) ---
    _b(
        "t1_phil_playful_paradoxes", "tier_1_universal_safe", ["playful_debate"],
        "Sparkling, light, zero-jargon everyday paradoxes & brain-ticklers (inspired by Sorites heap, Buridan's ass, unexpected rules, fairness puzzles) rewritten as vivid 10 PM hangout debates. NO Trolley Problem, NO Ship of Theseus, NO textbooks!",
        pillar="phil_std", spice=(4, 22), sens=(4, 20), depth=(18, 44),
        req_vibes=["safe_for_anyone", "healthy_debate"],
    ),
    _b(
        "t1_phil_time_memory_light", "tier_1_universal_safe", ["icebreaker"],
        "Charming, accessible thought experiments about time, nostalgia, memory loops, and alternate harmless timelines (e.g., Library of Babel lite, infinite replay button, keeping one skill). Zero dry philosophy names!",
        pillar="phil_std", themes=["books_ideas"], sprinkle=True, spice=(4, 18), sens=(4, 22), depth=(22, 48),
        req_vibes=["safe_for_anyone", "learn_something_new"],
    ),
    _b(
        "t1_phil_everyday_game_theory", "tier_1_universal_safe", ["playful_debate"],
        "Delightful everyday game-theory puzzles rewritten for a dinner table: cake-cutting fairness, beauty-contest guessing, split-or-share desserts, last-seat etiquette, coordination traps. Fun, fast, zero math jargon!",
        pillar="phil_std", spice=(4, 22), sens=(5, 22), depth=(16, 40),
        req_vibes=["safe_for_anyone", "healthy_debate"],
    ),

    # --- Tier 2 (5 batches) ---
    _b(
        "t2_phil_behavioral_econ", "tier_2_casual_candid", ["playful_debate"],
        "Addictive behavioral-economics & viral internet decision puzzles: ultimatum-game pride, Newcomb's two boxes reimagined, dollar-auction stubbornness, loss-aversion traps, sunken-cost comedies. Zero dry jargon!",
        pillar="phil_std", themes=["money_lifestyle"], sprinkle=True, spice=(14, 38), sens=(12, 34), depth=(28, 58),
        req_vibes=["healthy_debate", "learn_something_new"],
    ),
    _b(
        "t2_phil_social_dilemmas", "tier_2_casual_candid", ["playful_debate"],
        "Clever social dilemmas everyone argues about: tragedy of the commons in modern life, bystander silence, white-lie economics, tipping/charity paradoxes, minor promise vs big emergency (Ross paradox). Fresh & grounded!",
        pillar="phil_std", spice=(16, 40), sens=(16, 38), depth=(26, 56),
        req_vibes=["healthy_debate"],
    ),
    _b(
        "t2_phil_identity_mind_light", "tier_2_casual_candid", ["intellectual"],
        "Mind-bending yet playful consciousness & identity thought experiments (Avicenna's floating man, inverted color spectrum, teleportation copy glitch, Mary's black-and-white room) rewritten without jargon or Ship of Theseus!",
        pillar="phil_std", themes=["psychology"], sprinkle=True, spice=(12, 34), sens=(14, 36), depth=(42, 72),
        req_vibes=["learn_something_new", "perspective_shift"],
    ),
    _b(
        "t2_phil_tech_sim_dilemmas", "tier_2_casual_candid", ["intellectual"],
        "Viral internet tech thought experiments: digital clones, memory backups, AI literal-rule genie traps (paperclip maximizer made funny & human!), algorithmic predictions that alter choices, fake-news perfection.",
        pillar="phil_std", themes=["tech_ai"], sprinkle=True, spice=(14, 38), sens=(14, 38), depth=(40, 68),
        req_vibes=["perspective_shift", "healthy_debate"],
    ),
    _b(
        "t2_phil_decision_puzzles", "tier_2_casual_candid", ["intellectual"],
        "Addictive logic/intuition paradoxes turned into human choices: unexpected-surprise test, sleeping-beauty probability wager, Monty-Hall gut vs math, survivor bias illusions, choosing blind vs knowing the odds.",
        pillar="phil_std", spice=(12, 36), sens=(12, 32), depth=(38, 66),
        req_vibes=["learn_something_new", "healthy_debate"],
    ),

    # --- Tier 3 (6 batches) ---
    _b(
        "t3_phil_experience_machine", "tier_3_bold_personal", ["intellectual"],
        "Modern variations of the bliss-simulation dilemma (Nozick's experience machine, red-pill comfort vs messy truth, guaranteed peace vs real grief, editing out embarrassment). Vivid, personal, ZERO jargon or clichés!",
        pillar="phil_std", spice=(28, 54), sens=(32, 60), depth=(56, 86),
        req_vibes=["perspective_shift", "bold_honesty"],
    ),
    _b(
        "t3_phil_veil_of_ignorance", "tier_3_bold_personal", ["intellectual"],
        "Creative society-design & fairness dilemmas (veil of ignorance reimagined: designing school, dating rules, healthcare, justice, wealth caps, or fame without knowing which seat you'd be born into). Sharp & playable!",
        pillar="phil_std", spice=(30, 56), sens=(32, 60), depth=(52, 82),
        req_vibes=["healthy_debate", "perspective_shift"],
    ),
    _b(
        "t3_phil_ring_of_gyges", "tier_3_bold_personal", ["intellectual"],
        "Modern invisibility & zero-consequence honesty tests (Ring of Gyges for today: anonymous power, uncatchable shortcuts, spotless alibis, surveillance paradox). Reveals what people really do when nobody watches!",
        pillar="phil_std", spice=(32, 58), sens=(34, 62), depth=(48, 78),
        req_vibes=["bold_honesty", "perspective_shift"],
    ),
    _b(
        "t3_phil_promises_duties", "tier_3_bold_personal", ["playful_debate"],
        "Sharp moral-obligation paradoxes: Kant's murderer-at-the-door modernized, broken minor promises for huge causes, intent vs outcome, moral credit for reluctant goodness, loyalty to friends vs strangers.",
        pillar="phil_std", spice=(30, 56), sens=(34, 60), depth=(44, 74),
        req_vibes=["healthy_debate", "bold_honesty"],
    ),
    _b(
        "t3_phil_ai_alignment_future", "tier_3_bold_personal", ["intellectual"],
        "Fresh internet ethics dilemmas on AI & future humans: self-fulfilling predictive algorithms, mourning AI avatars of loved ones, outsourcing moral judgment, mind uploads, digital privacy after death.",
        pillar="phil_std", themes=["tech_ai"], sprinkle=True, spice=(30, 56), sens=(32, 60), depth=(52, 82),
        req_vibes=["perspective_shift", "healthy_debate"],
    ),
    _b(
        "t3_phil_free_will_fate", "tier_3_bold_personal", ["intellectual"],
        "Personal thought experiments on free will, determinism, and counterfactual lives: Laplace's predictor knowing your regrets, infinite parallel versions of you, moral blame when habits were inherited.",
        pillar="phil_std", themes=["books_ideas"], sprinkle=True, spice=(28, 52), sens=(34, 62), depth=(58, 88),
        req_vibes=["perspective_shift"],
    ),

    # --- Tier 4 (5 batches) ---
    _b(
        "t4_phil_memory_pain_erasure", "tier_4_spicy_deep", ["deep_bond"],
        "Unforgettable viral dilemmas on memory & suffering (memory-eraser anesthesia surgery, deleting heartbreak while keeping lessons, erasing shame vs losing empathy, painless illusion vs honest scar). Deeply human!",
        pillar="phil_std", spice=(46, 72), sens=(60, 86), depth=(74, 96),
    ),
    _b(
        "t4_phil_moral_luck_love", "tier_4_spicy_deep", ["deep_bond"],
        "Heart-stopping dilemmas on moral luck & partiality in love: saving one loved one vs ten strangers (Bernard Williams' one-thought-too-many vibe), forgiving someone saved by pure luck, loving a flaw that could hurt others.",
        pillar="phil_std", spice=(46, 72), sens=(62, 88), depth=(76, 96),
    ),
    _b(
        "t4_phil_regret_authenticity", "tier_4_spicy_deep", ["deep_bond"],
        "Haunting existential dilemmas: Nietzsche's eternal-return test made painfully concrete, unlived roads, trading your deepest passion for lifelong safety, dying admired for a persona nobody actually knew.",
        pillar="phil_std", spice=(44, 70), sens=(60, 88), depth=(78, 97),
    ),
    _b(
        "t4_phil_forgiveness_justice", "tier_4_spicy_deep", ["intellectual"],
        "Deep ethical collisions around forgiveness, revenge, mercy, and redemption: does genuine remorse erase debt, punishing a changed person who forgot their crime, truth that destroys peace vs quiet mercy.",
        pillar="phil_std", spice=(48, 74), sens=(60, 86), depth=(68, 94),
        req_vibes=["inner_circle_only", "perspective_shift"],
    ),
    _b(
        "t4_phil_loyalty_truth_clash", "tier_4_spicy_deep", ["spicy_unfiltered"],
        "Razor-honest clashes between personal loyalty and cold fairness: exposing a friend's quiet deceit, protecting family dignity vs telling a painful truth, drowning-child vs drowning-stranger honesty.",
        pillar="phil_std", spice=(48, 74), sens=(60, 86), depth=(62, 90),
    ),

    # --- Tier 5 (6 batches, 100% NON-SEXUAL) ---
    _b(
        "t5_phil_omelas_sacrifice", "tier_5_no_limits", ["spicy_unfiltered"],
        "100% NON-SEXUAL fresh twists on *Omelas* and systemic scapegoating: utopia funded by one silent innocent's misery, walking away vs staying to fix it, scaled utilitarian trades with real human cost. ZERO gore or cliché trolley!",
        pillar="phil_std", spice=(72, 94), sens=(66, 90), depth=(54, 88),
        req_vibes=["no_limits", "taboo"],
    ),
    _b(
        "t5_phil_extreme_utilitarian", "tier_5_no_limits", ["intellectual"],
        "100% NON-SEXUAL viral internet philosophy extremes: dust-speck vs cosmic-suffering scaling traps, repugnant conclusion (billion barely-happy lives vs million blissful), utility monsters, drowning-stranger math breaks. Zero gore!",
        pillar="phil_std", spice=(70, 92), sens=(64, 88), depth=(58, 90),
        req_vibes=["no_limits", "taboo"],
    ),
    _b(
        "t5_phil_dark_game_theory", "tier_5_no_limits", ["spicy_unfiltered"],
        "100% NON-SEXUAL ruthless game-theory traps: prisoner's dilemma with real loved ones, brinkmanship chicken games, blackmail paradoxes (Bostrom/Pascal mugging vibe), poisoning the well vs folding first. Zero gore!",
        pillar="phil_std", spice=(72, 94), sens=(64, 88), depth=(42, 78),
        req_vibes=["no_limits", "bold_honesty"],
    ),
    _b(
        "t5_phil_forbidden_ethics", "tier_5_no_limits", ["intellectual"],
        "100% NON-SEXUAL uncomfortable philosophical truths: non-identity paradox (would a harsher past erase you?), moral limits of empathy, whether pure altruism exists, harsh Kantian traps when lying prevents ruin.",
        pillar="phil_std", spice=(70, 92), sens=(62, 88), depth=(58, 90),
        req_vibes=["no_limits", "unpopular_truth"],
    ),
    _b(
        "t5_phil_mortality_void", "tier_5_no_limits", ["deep_bond"],
        "100% NON-SEXUAL breathtaking existential 2 AM paradoxes: Epicurean symmetry (time before birth vs after death), digital immortality trap, being completely forgotten in 80 years, ending a story at its peak vs dragging on. Zero suicide/self-harm!",
        pillar="phil_std", spice=(68, 90), sens=(74, 96), depth=(78, 98),
        req_vibes=["no_limits", "midnight_talk"],
    ),
    _b(
        "t5_phil_uncomfortable_society", "tier_5_no_limits", ["spicy_unfiltered"],
        "100% NON-SEXUAL unfiltered philosophical critiques of human society: necessary lies civilization rests on, whether democracy breaks under pure honesty, wealth-redistribution paradoxes, selective compassion.",
        pillar="phil_std", spice=(70, 92), sens=(64, 88), depth=(52, 86),
        req_vibes=["no_limits", "unpopular_truth"],
    ),

    # =========================================================================
    # PILLAR C-2: 10 `predict1` Philosophical-Dilemma Hybrids (2/tier = 400 raw)
    # =========================================================================
    _b(
        "t1_pred_phil_light_a", "tier_1_universal_safe", ["icebreaker"],
        "Playful `predict1` thought-experiment guesses: everyone predicts what {p1} picks in a fun harmless paradox (infinite replay hour, magic bookstore, forgetting one great movie to rewatch it, free teleport with a funny catch). Zero jargon!",
        dyn_kind="predict1", pillar="phil_pred1", spice=(4, 20), sens=(4, 20), depth=(18, 44),
        req_vibes=["safe_for_anyone", "instant_laugh"],
    ),
    _b(
        "t1_pred_phil_light_b", "tier_1_universal_safe", ["playful_debate"],
        "Fun `predict1` fairness & game-theory guesses: how {p1} splits an uneven prize, picks a secret number in a room contest, handles a surprise gift loophole, or chooses between certainty and playful odds.",
        dyn_kind="predict1", pillar="phil_pred1", spice=(4, 22), sens=(5, 22), depth=(16, 42),
        req_vibes=["safe_for_anyone", "healthy_debate"],
    ),
    _b(
        "t2_pred_phil_econ_a", "tier_2_casual_candid", ["playful_debate"],
        "Addictive `predict1` behavioral-econ guesses: does {p1} take both boxes or one box (Newcomb vibe), reject a tiny unfair split out of pride (ultimatum game), stop bidding in a dollar auction, or chase sunk costs?",
        dyn_kind="predict1", pillar="phil_pred1", themes=["money_lifestyle"], sprinkle=True, spice=(16, 40), sens=(14, 36), depth=(28, 58),
        req_vibes=["healthy_debate"],
    ),
    _b(
        "t2_pred_phil_social_b", "tier_2_casual_candid", ["playful_debate"],
        "Vivid `predict1` social-dilemma guesses: what {p1} does when a shared rule collapses, when a small promise collides with an emergency, or when telling a white lie saves awkwardness for everyone.",
        dyn_kind="predict1", pillar="phil_pred1", spice=(16, 40), sens=(16, 38), depth=(26, 56),
        req_vibes=["healthy_debate"],
    ),
    _b(
        "t3_pred_phil_mind_a", "tier_3_bold_personal", ["intellectual"],
        "Mind-bending `predict1` tech/identity predictions: would {p1} step through a cloning teleporter, keep an AI backup of their voice/texts, accept a flawless bliss simulation, or keep brutal messy reality? Group guesses first!",
        dyn_kind="predict1", pillar="phil_pred1", themes=["tech_ai"], sprinkle=True, spice=(30, 56), sens=(32, 60), depth=(52, 82),
        req_vibes=["perspective_shift"],
    ),
    _b(
        "t3_pred_phil_ethics_b", "tier_3_bold_personal", ["intellectual"],
        "Sharp `predict1` Ring-of-Gyges & veil-of-ignorance choices: what society rule {p1} writes blind, what {p1} does with zero witnesses, whether {p1} picks truth or harmony when forced to choose one.",
        dyn_kind="predict1", pillar="phil_pred1", spice=(32, 58), sens=(34, 62), depth=(50, 82),
        req_vibes=["bold_honesty", "perspective_shift"],
    ),
    _b(
        "t4_pred_phil_deep_a", "tier_4_spicy_deep", ["deep_bond"],
        "Deep `predict1` memory-and-pain dilemmas: would {p1} erase a brutal heartbreak, take memory-erasing anesthesia that still hurts in the moment, or relive life exactly as it was (eternal return)?",
        dyn_kind="predict1", pillar="phil_pred1", themes=["psychology"], sprinkle=True, spice=(46, 72), sens=(60, 88), depth=(74, 96),
    ),
    _b(
        "t4_pred_phil_loyalty_b", "tier_4_spicy_deep", ["deep_bond"],
        "Heart-wrenching `predict1` partiality & forgiveness dilemmas: how {p1} chooses between one loved one and fairness to ten strangers, mercy vs accountability, painful truth vs gentle silence that preserves peace.",
        dyn_kind="predict1", pillar="phil_pred1", spice=(46, 72), sens=(62, 88), depth=(74, 96),
    ),
    _b(
        "t5_pred_phil_omelas_a", "tier_5_no_limits", ["spicy_unfiltered"],
        "100% NON-SEXUAL brutal `predict1` Omelas/utilitarian tests: would {p1} walk away from a utopia built on one silent victim, press the dust-speck-vs-catastrophe button, or cut one ruthless deal to save thousands? Zero gore!",
        dyn_kind="predict1", pillar="phil_pred1", spice=(72, 94), sens=(66, 90), depth=(54, 88),
        req_vibes=["no_limits", "taboo"],
    ),
    _b(
        "t5_pred_phil_power_b", "tier_5_no_limits", ["spicy_unfiltered"],
        "100% NON-SEXUAL unfiltered `predict1` power & game-theory tests: in a high-stakes prisoner's dilemma, brinkmanship bluff, or secret lie-detector button, does {p1} cooperate, strike first, or blow up the table? Zero gore!",
        dyn_kind="predict1", pillar="phil_pred1", spice=(72, 94), sens=(64, 88), depth=(44, 82),
        req_vibes=["no_limits", "bold_honesty"],
    ),
]


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps({"batches": BATCHES}, ensure_ascii=False, indent=2), encoding="utf-8")
    by_t: Counter[str] = Counter()
    by_dk: Counter[str] = Counter()
    by_p: Counter[str] = Counter()
    for b in BATCHES:
        by_t[b["boundary_tier"]] += b["target_count"]
        by_dk[b["dyn_kind"]] += b["target_count"]
        by_p[b["pillar"]] += b["target_count"]
    print(
        f"Wrote {len(BATCHES)} batches -> {OUT_PATH} | raw={sum(by_t.values())} | "
        f"std={by_dk['none']} | predict1={by_dk['predict1']} | multi={by_dk['multi']} | "
        f"by_pillar={dict(by_p)} | by_tier={dict(sorted(by_t.items()))}"
    )


if __name__ == "__main__":
    main()
