"""12-batch strategic elite top-up generator (model='pro') toward 9,000 zero-compromise bilingual questions."""

import json
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
OUT_DIR = ROOT / "data" / "topup_9k" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

BATCHES = [
    {
        "batch_id": "top9k_t1_charisma_icebreakers",
        "boundary_tier": "tier_1_universal_safe",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["icebreaker"],
        "themes": ["universal"],
        "sprinkle": False,
        "req_vibes": ["safe_for_anyone"],
        "sug_vibes": ["cool_casual", "zero_awkwardness", "warm_up", "instant_laugh", "learn_something_new"],
        "rels": ["strangers", "coworkers", "new_acquaintances", "casual_friends", "close_friends", "best_friends", "family"],
        "spice": [2, 18], "sens": [5, 22], "depth": [8, 35],
        "brief": "Warm, charismatic, zero-cringe adult icebreakers that immediately charm ANY table (everyday quirks, tiny pleasures, instant green flags, harmless obsessions, funny habits). ZERO corporate HR Zoom filler, ZERO WikiHow weirdness.",
    },
    {
        "batch_id": "top9k_t1_nostalgia_everyday",
        "boundary_tier": "tier_1_universal_safe",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["familiarity", "playful_debate"],
        "themes": ["universal"],
        "sprinkle": False,
        "req_vibes": ["safe_for_anyone"],
        "sug_vibes": ["cool_casual", "zero_awkwardness", "nostalgia_hit", "instant_laugh", "healthy_debate"],
        "rels": ["strangers", "coworkers", "new_acquaintances", "casual_friends", "close_friends", "best_friends", "family"],
        "spice": [2, 20], "sens": [5, 25], "depth": [12, 42],
        "brief": "Universally relatable childhood/growing-up memories, everyday pet peeves, and clever lighthearted debates anyone on Earth instantly answers with a smile. Zero US-only nostalgia (no prom/frat/DMV).",
    },
    {
        "batch_id": "top9k_t2_story_magnets",
        "boundary_tier": "tier_2_casual_candid",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["familiarity", "group_dynamic"],
        "themes": ["universal"],
        "sprinkle": False,
        "req_vibes": ["story_magnet"],
        "sug_vibes": ["instant_laugh", "playful_chaos", "guilty_pleasure", "nostalgia_hit", "friendly_roast"],
        "rels": ["new_acquaintances", "casual_friends", "close_friends", "best_friends", "couples", "family"],
        "spice": [12, 36], "sens": [12, 38], "depth": [12, 44],
        "brief": "Guaranteed laugh-out-loud real-life story prompts: hilarious misunderstandings, harmless bad luck, impulse purchases you still defend, funny travel detours, innocent blunders. Relatable to almost every adult!",
    },
    {
        "batch_id": "top9k_t2_playful_debates",
        "boundary_tier": "tier_2_casual_candid",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["playful_debate"],
        "themes": ["universal"],
        "sprinkle": False,
        "req_vibes": ["healthy_debate"],
        "sug_vibes": ["unpopular_truth", "instant_laugh", "playful_chaos", "perspective_shift", "learn_something_new"],
        "rels": ["new_acquaintances", "casual_friends", "close_friends", "best_friends", "couples"],
        "spice": [15, 40], "sens": [15, 40], "depth": [15, 48],
        "brief": "Sharp, fun room-splitters about modern habits, unspoken social etiquette, texting rules, friendships, weekends, and everyday trade-offs. Everyone picks a side in 2 seconds!",
    },
    {
        "batch_id": "top9k_t2_sprinkles_culture",
        "boundary_tier": "tier_2_casual_candid",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["familiarity", "playful_debate"],
        "themes": ["movies_tv", "music", "food", "travel"],
        "sprinkle": True,
        "req_vibes": ["story_magnet"],
        "sug_vibes": ["nostalgia_hit", "guilty_pleasure", "instant_laugh", "healthy_debate", "learn_something_new"],
        "rels": ["strangers", "coworkers", "new_acquaintances", "casual_friends", "close_friends", "best_friends"],
        "spice": [8, 32], "sens": [8, 28], "depth": [12, 46],
        "brief": "Accessible, fun hangout sprinkles evenly split across `movies_tv`, `music`, `food`, and `travel` (set `theme_flavors` to ONE of those 4 and `is_theme_sprinkle: true`!). Zero obscure trivia — human stories, emotional favorites, and fun debates even casual fans adore!",
    },
    {
        "batch_id": "top9k_t2_sprinkles_play",
        "boundary_tier": "tier_2_casual_candid",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["intellectual", "playful_debate", "familiarity"],
        "themes": ["books_ideas", "tech_ai", "sports", "gaming"],
        "sprinkle": True,
        "req_vibes": ["learn_something_new"],
        "sug_vibes": ["healthy_debate", "perspective_shift", "nostalgia_hit", "instant_laugh", "story_magnet"],
        "rels": ["strangers", "coworkers", "new_acquaintances", "casual_friends", "close_friends", "best_friends"],
        "spice": [8, 34], "sens": [8, 30], "depth": [18, 56],
        "brief": "Accessible, human-centered hangout sprinkles evenly split across `books_ideas`, `tech_ai`, `sports`, and `gaming` (set `theme_flavors` to ONE of those 4 and `is_theme_sprinkle: true`!). ZERO hardcore coding/esports/golf trivia — broad fun ideas every smart friend enjoys!",
    },
    {
        "batch_id": "top9k_t3_intellectual_spark",
        "boundary_tier": "tier_3_bold_personal",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["intellectual"],
        "themes": ["universal"],
        "sprinkle": False,
        "req_vibes": ["perspective_shift"],
        "sug_vibes": ["healthy_debate", "learn_something_new", "unpopular_truth", "midnight_talk", "bold_honesty"],
        "rels": ["casual_friends", "close_friends", "best_friends", "couples"],
        "spice": [26, 52], "sens": [25, 58], "depth": [48, 82],
        "brief": "Gripping 11 PM thought experiments, paradoxes, human nature, memory, time, free will, and modern life trade-offs — conversational and electric, NEVER dry textbook essays or economics lectures!",
    },
    {
        "batch_id": "top9k_t3_candid_life",
        "boundary_tier": "tier_3_bold_personal",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["familiarity", "deep_bond"],
        "themes": ["universal"],
        "sprinkle": False,
        "req_vibes": ["bold_honesty"],
        "sug_vibes": ["story_magnet", "ego_check", "life_defining", "midnight_talk", "perception_check"],
        "rels": ["casual_friends", "close_friends", "best_friends", "couples"],
        "spice": [30, 56], "sens": [35, 62], "depth": [42, 78],
        "brief": "Honest, relatable adulthood truths: outgrowing old goals, quiet turning points, friendship dynamics, pride vs vulnerability, habits that changed your decade, and advice you wish you'd ignored.",
    },
    {
        "batch_id": "top9k_t4_deep_2am",
        "boundary_tier": "tier_4_spicy_deep",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["deep_bond"],
        "themes": ["universal"],
        "sprinkle": False,
        "req_vibes": ["midnight_talk", "inner_circle_only"],
        "sug_vibes": ["bold_honesty", "life_defining", "slow_burn", "highly_sensitive", "perspective_shift"],
        "rels": ["close_friends", "best_friends", "couples"],
        "spice": [42, 68], "sens": [60, 88], "depth": [74, 96],
        "brief": "Tender, goosebump-worthy 2 AM questions about love, forgiveness, quiet courage, longing, unspoken gratitude, and how heartbreak reshaped what you trust. Effortless natural Arabic — zero stiff metaphors!",
    },
    {
        "batch_id": "top9k_t4_sharp_honesty",
        "boundary_tier": "tier_4_spicy_deep",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["spicy_unfiltered", "intellectual"],
        "themes": ["universal"],
        "sprinkle": False,
        "req_vibes": ["bold_honesty", "inner_circle_only"],
        "sug_vibes": ["ego_check", "unpopular_truth", "midnight_talk", "healthy_debate", "perspective_shift"],
        "rels": ["close_friends", "best_friends", "couples"],
        "spice": [48, 74], "sens": [55, 82], "depth": [58, 88],
        "brief": "Candid, relatable truths about ego, ambition, money stress, modern relationships, boundaries, and self-deception. Sharp and honest WITHOUT assuming players are villains or had bizarre rare traumas!",
    },
    {
        "batch_id": "top9k_t5_nonsex_relatable",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": False,
        "cats": ["spicy_unfiltered"],
        "themes": ["universal"],
        "sprinkle": False,
        "req_vibes": ["no_limits", "bold_honesty"],
        "sug_vibes": ["dark_humor", "taboo", "unpopular_truth", "ego_check", "midnight_talk"],
        "rels": ["close_friends", "best_friends", "couples"],
        "spice": [68, 92], "sens": [60, 88], "depth": [32, 78],
        "brief": "STRICTLY 100% NON-SEXUAL, RELATABLE, bold Tier 5 cards! Dark wit, honest unspoken truths about family/money/jealousy/mortality/forgiveness/hypocrisy, and impossible ethical choices that EVERY normal adult actually has an opinion or story for. Zero cartoon-villain premises, zero gore/shock bait!",
    },
    {
        "batch_id": "top9k_dynamic_all_tiers",
        "boundary_tier": "mixed_dynamic",
        "target_count": 42,
        "non_sexual": True,
        "is_dynamic": True,
        "cats": ["group_dynamic", "playful_debate", "deep_bond"],
        "themes": ["universal"],
        "sprinkle": False,
        "req_vibes": ["bold_honesty"],
        "sug_vibes": ["instant_laugh", "friendly_roast", "perception_check", "playful_chaos", "midnight_talk"],
        "rels": ["casual_friends", "close_friends", "best_friends", "couples"],
        "spice": [15, 78], "sens": [15, 75], "depth": [15, 78],
        "brief": "Elite dynamic player-name matchups across tiers (~10 `tier_1_universal_safe`, ~8 `tier_2_casual_candid`, ~8 `tier_3_bold_personal`, ~8 `tier_4_spicy_deep`, ~8 `tier_5_no_limits` non-sexual)! Mix `vs2`, `spotlight2`, and `rank3` evenly. Set accurate `boundary_tier` per card and match `vibe_tags` purity strictly (T1 needs `safe_for_anyone`, T5 needs `no_limits` + spice>=68, NO `safe_for_anyone` on T3/T4/T5). Provide BOTH dynamic text (`{p1}`, `{p2}`, optionally `{p3}`) AND clean standalone fallback `text_en`/`text_ar`!",
    },
]

VALID_VIBE_TAGS = [
    "cool_casual", "safe_for_anyone", "coworker_friendly", "zero_awkwardness", "warm_up",
    "inner_circle_only", "highly_sensitive", "bold_honesty", "taboo", "dark_humor",
    "no_limits", "instant_laugh", "story_magnet", "friendly_roast", "playful_chaos",
    "healthy_debate", "midnight_talk", "slow_burn", "rapid_fire", "learn_something_new",
    "perception_check", "nostalgia_hit", "perspective_shift", "ego_check",
    "guilty_pleasure", "unpopular_truth", "life_defining",
]

STANDARD_SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "follow_up_en": {"type": "string"},
                    "follow_up_ar": {"type": "string"},
                    "twist_variant_en": {"type": "string"},
                    "twist_variant_ar": {"type": "string"},
                    "primary_category": {"type": "string", "enum": ["icebreaker", "familiarity", "playful_debate", "intellectual", "deep_bond", "spicy_unfiltered", "group_dynamic"]},
                    "boundary_tier": {"type": "string", "enum": ["tier_1_universal_safe", "tier_2_casual_candid", "tier_3_bold_personal", "tier_4_spicy_deep", "tier_5_no_limits"]},
                    "vibe_tags": {"type": "array", "items": {"type": "string"}},
                    "relationship_tiers": {"type": "array", "items": {"type": "string"}},
                    "theme_flavors": {"type": "array", "items": {"type": "string"}},
                    "is_theme_sprinkle": {"type": "boolean"},
                    "answer_mechanic": {"type": "string", "enum": ["story", "confession", "hot_take", "hypothetical", "prediction", "ranking", "perception_check", "philosophy"]},
                    "est_discussion_mins": {"type": "integer"},
                    "concept_cluster_id": {"type": "string"},
                    "score_intellectual": {"type": "integer"},
                    "score_embarrassing": {"type": "integer"},
                    "score_emotional_depth": {"type": "integer"},
                    "score_sensitivity": {"type": "integer"},
                    "score_spice_unfiltered": {"type": "integer"},
                    "score_familiarity_req": {"type": "integer"},
                    "score_humor_playful": {"type": "integer"},
                    "score_controversy": {"type": "integer"},
                    "score_energy_pace": {"type": "integer"},
                },
                "required": [
                    "text_en", "text_ar", "follow_up_en", "follow_up_ar", "twist_variant_en", "twist_variant_ar",
                    "primary_category", "boundary_tier", "vibe_tags", "relationship_tiers", "theme_flavors",
                    "is_theme_sprinkle", "answer_mechanic", "est_discussion_mins", "concept_cluster_id",
                    "score_intellectual", "score_embarrassing", "score_emotional_depth", "score_sensitivity",
                    "score_spice_unfiltered", "score_familiarity_req", "score_humor_playful", "score_controversy", "score_energy_pace",
                ],
            },
        }
    },
    "required": ["cards"],
}

DYN_SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "dynamic_mode": {"type": "string", "enum": ["vs2", "spotlight2", "rank3"]},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    **STANDARD_SCHEMA["properties"]["cards"]["items"]["properties"],
                },
                "required": ["dynamic_mode", "dynamic_text_en", "dynamic_text_ar"] + STANDARD_SCHEMA["properties"]["cards"]["items"]["required"],
            },
        }
    },
    "required": ["cards"],
}


def build_prompt(b: dict) -> str:
    dyn_block = (
        "DYNAMIC PLACEHOLDER RULES: Every card MUST include `dynamic_mode` (`vs2`, `spotlight2`, or `rank3`), `dynamic_text_en`, and `dynamic_text_ar` "
        "with exact lowercase `{p1}`, `{p2}` (and `{p3}` for `rank3`). Write `و{p2}` with no space after `و` in Arabic. "
        "Keep `text_en`, `text_ar`, `follow_up_*`, and `twist_variant_*` completely free of `{p1}`/`{p2}`/`{p3}` placeholders!"
        if b["is_dynamic"]
        else "NO `point_at_someone`: NEVER write 'who in this room', 'who here', 'من في هذه الجلسة', 'من بيننا', 'أشر إلى' anywhere!"
    )
    tier_line = "mixed per brief (T1-T5)" if b["is_dynamic"] else b["boundary_tier"]
    sprinkle_line = (
        f"MUST set `is_theme_sprinkle=true` and `theme_flavors` to ONE of {b['themes']} (no `universal`)."
        if b["sprinkle"]
        else "MUST set `is_theme_sprinkle=false` and `theme_flavors=['universal']`."
    )
    return f"""You are the Head Party-Game Writer for AfterTen, crafting **{b['target_count']} ELITE, unforgettable bilingual (EN + Light Modern Standard Arabic) question cards** to take the site past 9,000 zero-compromise cards!

- batch_id: {b['batch_id']}
- boundary_tier: {tier_line}
- primary_category: prefer {b['cats']}
- creative brief: {b['brief']}
- {sprinkle_line}
- {dyn_block}

### ANTI-SILLY MANDATE (we just purged 2,000 silly cards — ZERO regressions!)
Every card must feel awesome to **4–6 smart normal friends sitting in a cafe or living room at 10 PM**:
- **ZERO** WikiHow forced-weirdness (holding hands, animal fusions, Muppets, weird objects)
- **ZERO** Reddit / TikTok / US-only memes (tax bracket, tipping iPads, HOA, prom, frat, DMV)
- **ZERO** corporate HR Zoom icebreakers (emoji mood, Slack/home office trivia)
- **ZERO** overly dramatic/villain-coded/rare presuppositions where 80% of people say "never happened to me"
- **ZERO** gross-out shock bait, cruelty, or sexual content (all 12 batches here are 100% NON-SEXUAL!)
- **ZERO** cliché openers ("desert island", "lottery", "superpower", "two truths and a lie", "favorite movie")
- **EFFORTLESS SPOKEN ARABIC (`الفصحى الخفيفة العصرية`):** Natural, warm, spoken-ready Modern Standard Arabic. **NO** literal English metaphors (`fine print`, `switched off your urge`, `tax bracket`, `museum` calques)! **NO** banned calques (`في نهاية المطاف`, `هل سبق لك أن قمت ب`, `قمت بارتكاب`) or archaic words (`يؤرقك`, `ينتابك`, `يعتريك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `برمته`). Keep Arabic gender-neutral!

### SCHEMA & CALIBRATION
- `text_en` MUST end with `?`, crisp (10–26 words). Vary sentence openings heavily!
- `follow_up_en`/`ar` deepens (never repeats); `twist_variant_en`/`ar` is a genuinely fun game-night modifier.
- `vibe_tags`: 3–5 slugs ONLY from {VALID_VIBE_TAGS}. Include {b['req_vibes']} (except on mixed dynamic cards where you match each card's own tier strictly!).
- `relationship_tiers`: subset of {b['rels']}.
- Sliders calibrated honestly: `score_spice_unfiltered` in {b['spice']}, `score_sensitivity` in {b['sens']}, `score_emotional_depth` in {b['depth']}.

Do NOT call any file/shell tools. Return JSON via `finish` matching the schema exactly."""


async def run_batch(b: dict):
    out_file = OUT_DIR / f"{b['batch_id']}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("cards", [])) >= 35:
                log(f"SKIP {b['batch_id']}: already has {len(ex['cards'])} cards")
                return {"batch_id": b["batch_id"], "count": len(ex["cards"])}
        except Exception:
            pass

    schema = DYN_SCHEMA if b["is_dynamic"] else STANDARD_SCHEMA
    res = await agent(build_prompt(b), schema=schema, role=f"9k Writer {b['batch_id']}", model="pro")
    cards = res.get("cards", []) if isinstance(res, dict) else []
    for c in cards:
        c["_batch_id"] = b["batch_id"]
        c["_is_dynamic"] = bool(b["is_dynamic"])
        c["_non_sexual_target"] = True
    out_file.write_text(json.dumps({"batch_id": b["batch_id"], "cards": cards}, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED {b['batch_id']}: {len(cards)} cards")
    return {"batch_id": b["batch_id"], "count": len(cards)}


phase("Wave 1 — 6 Elite 9k Writers (T1, T2, Sprinkles)")
r1 = await parallel(BATCHES[:6], run_batch)

phase("Wave 2 — 6 Elite 9k Writers (T3, T4, T5 Non-Sex, Dynamic)")
r2 = await parallel(BATCHES[6:], run_batch)

all_r = r1 + r2
print(json.dumps({"total_raw": sum(x["count"] for x in all_r), "batches": all_r}, indent=2))
