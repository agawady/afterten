"""Round 2 high-yield 5-batch elite refill (model='pro', 200 raw cards) focusing on 81-88% pass-rate categories."""

import json
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
OUT_DIR = ROOT / "data" / "topup_9k_r2" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

BATCHES = [
    {
        "batch_id": "r2_t3_intellectual_dilemmas",
        "boundary_tier": "tier_3_bold_personal",
        "target_count": 40,
        "is_dynamic": False,
        "cats": ["intellectual"],
        "req_vibes": ["perspective_shift"],
        "sug_vibes": ["healthy_debate", "learn_something_new", "unpopular_truth", "midnight_talk", "bold_honesty"],
        "rels": ["casual_friends", "close_friends", "best_friends", "couples"],
        "spice": [26, 52], "sens": [25, 58], "depth": [50, 84],
        "brief": "Electric late-night thought experiments, paradoxes of human nature, memory, identity, regret, freedom, and modern choices. Crisp, personal, zero textbook lectures.",
    },
    {
        "batch_id": "r2_t3_real_life_confessions",
        "boundary_tier": "tier_3_bold_personal",
        "target_count": 40,
        "is_dynamic": False,
        "cats": ["familiarity", "deep_bond"],
        "req_vibes": ["bold_honesty"],
        "sug_vibes": ["story_magnet", "ego_check", "midnight_talk", "life_defining", "perception_check"],
        "rels": ["casual_friends", "close_friends", "best_friends", "couples"],
        "spice": [30, 56], "sens": [35, 62], "depth": [45, 78],
        "brief": "Sharp, relatable adulthood truths everyone recognizes instantly: funny-but-real contradictions, pride vs asking for help, friendship shifts, quiet turning points, and honest habits.",
    },
    {
        "batch_id": "r2_t4_2am_heart",
        "boundary_tier": "tier_4_spicy_deep",
        "target_count": 40,
        "is_dynamic": False,
        "cats": ["deep_bond"],
        "req_vibes": ["midnight_talk", "inner_circle_only"],
        "sug_vibes": ["bold_honesty", "life_defining", "slow_burn", "highly_sensitive", "perspective_shift"],
        "rels": ["close_friends", "best_friends", "couples"],
        "spice": [42, 68], "sens": [58, 86], "depth": [74, 96],
        "brief": "Tender, unforgettable 2 AM questions about love, forgiveness, loyalty, healing, unspoken gratitude, and letting go of old versions of yourself. Effortless spoken Arabic — zero stiff metaphors!",
    },
    {
        "batch_id": "r2_t5_nonsex_relatable",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 40,
        "is_dynamic": False,
        "cats": ["spicy_unfiltered"],
        "req_vibes": ["no_limits", "bold_honesty"],
        "sug_vibes": ["dark_humor", "taboo", "unpopular_truth", "ego_check", "midnight_talk"],
        "rels": ["close_friends", "best_friends", "couples"],
        "spice": [68, 92], "sens": [58, 86], "depth": [32, 78],
        "brief": "100% NON-SEXUAL, grounded, relatable Tier 5 unfiltered cards: dark wit, honest unspoken truths about family, money, envy, mortality, hypocrisy, and tough moral trade-offs that normal adults actually answer immediately. Zero cartoon-villain premises, zero gore!",
    },
    {
        "batch_id": "r2_dynamic_t2_t5",
        "boundary_tier": "mixed_dynamic",
        "target_count": 40,
        "is_dynamic": True,
        "cats": ["group_dynamic", "playful_debate", "deep_bond"],
        "req_vibes": ["bold_honesty"],
        "sug_vibes": ["instant_laugh", "friendly_roast", "perception_check", "playful_chaos", "midnight_talk"],
        "rels": ["casual_friends", "close_friends", "best_friends", "couples"],
        "spice": [18, 82], "sens": [20, 78], "depth": [18, 80],
        "brief": "Hilarious & sharp dynamic player-name matchups across T2-T5 (~10 T2, ~10 T3, ~10 T4, ~10 T5 non-sexual)! Mix `vs2`, `spotlight2`, `rank3` evenly with exact `{p1}`, `{p2}` (and `{p3}` for `rank3`) placeholders plus clean placeholder-free standalone fallbacks. Strictly non-sexual!",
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

BASE_PROPS = {
    "text_en": {"type": "string"}, "text_ar": {"type": "string"},
    "follow_up_en": {"type": "string"}, "follow_up_ar": {"type": "string"},
    "twist_variant_en": {"type": "string"}, "twist_variant_ar": {"type": "string"},
    "primary_category": {"type": "string", "enum": ["familiarity", "playful_debate", "intellectual", "deep_bond", "spicy_unfiltered", "group_dynamic"]},
    "boundary_tier": {"type": "string", "enum": ["tier_2_casual_candid", "tier_3_bold_personal", "tier_4_spicy_deep", "tier_5_no_limits"]},
    "vibe_tags": {"type": "array", "items": {"type": "string"}},
    "relationship_tiers": {"type": "array", "items": {"type": "string"}},
    "answer_mechanic": {"type": "string", "enum": ["story", "confession", "hot_take", "hypothetical", "prediction", "ranking", "perception_check", "philosophy"]},
    "est_discussion_mins": {"type": "integer"},
    "concept_cluster_id": {"type": "string"},
    "score_intellectual": {"type": "integer"}, "score_embarrassing": {"type": "integer"},
    "score_emotional_depth": {"type": "integer"}, "score_sensitivity": {"type": "integer"},
    "score_spice_unfiltered": {"type": "integer"}, "score_familiarity_req": {"type": "integer"},
    "score_humor_playful": {"type": "integer"}, "score_controversy": {"type": "integer"},
    "score_energy_pace": {"type": "integer"},
}
BASE_REQ = list(BASE_PROPS.keys())

STD_SCHEMA = {"type": "object", "properties": {"cards": {"type": "array", "items": {"type": "object", "properties": BASE_PROPS, "required": BASE_REQ}}}, "required": ["cards"]}
DYN_SCHEMA = {"type": "object", "properties": {"cards": {"type": "array", "items": {"type": "object", "properties": {"dynamic_mode": {"type": "string", "enum": ["vs2", "spotlight2", "rank3"]}, "dynamic_text_en": {"type": "string"}, "dynamic_text_ar": {"type": "string"}, **BASE_PROPS}, "required": ["dynamic_mode", "dynamic_text_en", "dynamic_text_ar"] + BASE_REQ}}}, "required": ["cards"]}


def build_prompt(b: dict) -> str:
    dyn = (
        "DYNAMIC RULES: Every card MUST include `dynamic_mode` (`vs2`, `spotlight2`, or `rank3`), `dynamic_text_en`, `dynamic_text_ar` with exact lowercase `{p1}`, `{p2}` (and `{p3}` for `rank3`). Write `و{p2}` with no space after `و`. Keep `text_en`, `text_ar`, `follow_up_*`, `twist_variant_*` completely free of placeholders."
        if b["is_dynamic"]
        else "NEVER write 'who in this room', 'who here', 'من في هذه الجلسة', 'من بيننا', 'أشر إلى'."
    )
    return f"""Write EXACTLY {b['target_count']} **95/100 screenshot-worthy, completely original, 100% NON-SEXUAL** bilingual (EN + effortless spoken Light Modern Standard Arabic) question cards for AfterTen.

- batch_id: {b['batch_id']}
- boundary_tier: {'mixed T2-T5 per brief' if b['is_dynamic'] else b['boundary_tier']}
- primary_category: prefer {b['cats']}
- brief: {b['brief']}
- {dyn}

STRICT QUALITY MANDATE:
- Every card must hit like a real 11 PM conversation spark among smart normal friends. ZERO WikiHow weirdness, ZERO Reddit/US-only memes, ZERO HR Zoom filler, ZERO cartoon-villain premises, ZERO gross-out/gore, ZERO gender-locking, ZERO clichés.
- Effortless spoken Arabic (`الفصحى الخفيفة العصرية`) — NO literal English idioms (`fine print`, `switched off`, `museum`), NO calques (`في نهاية المطاف`, `هل سبق لك أن قمت ب`, `قمت بارتكاب`), NO archaic words (`يؤرقك`, `ينتابك`, `يعتريك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `برمته`).
- Vary sentence openings heavily! `text_en` crisp (10–26 words) ending with `?`.
- `vibe_tags`: 3–5 slugs from {VALID_VIBE_TAGS}. Include {b['req_vibes']} (match each card's tier strictly: NO safe tags on T3/T4/T5; T5 MUST have `no_limits` + spice>=68; NO `spicy_adult`).
- `relationship_tiers`: subset of {b['rels']}. Sliders: spice {b['spice']}, sens {b['sens']}, depth {b['depth']}.

Do NOT call any file/shell tools. Return JSON via `finish`."""


async def run_batch(b: dict):
    out_file = OUT_DIR / f"{b['batch_id']}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("cards", [])) >= 30:
                log(f"SKIP {b['batch_id']}")
                return {"batch_id": b["batch_id"], "count": len(ex["cards"])}
        except Exception:
            pass
    schema = DYN_SCHEMA if b["is_dynamic"] else STD_SCHEMA
    res = await agent(build_prompt(b), schema=schema, role=f"R2 Writer {b['batch_id']}", model="pro")
    cards = res.get("cards", []) if isinstance(res, dict) else []
    for c in cards:
        c["_batch_id"] = b["batch_id"]
        c["_is_dynamic"] = bool(b["is_dynamic"])
        c["_non_sexual_target"] = True
    out_file.write_text(json.dumps({"batch_id": b["batch_id"], "cards": cards}, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED {b['batch_id']}: {len(cards)} cards")
    return {"batch_id": b["batch_id"], "count": len(cards)}


phase("Round 2 High-Yield Refill (5 Pro Writers)")
res = await parallel(BATCHES, run_batch)
print(json.dumps({"total_raw": sum(x["count"] for x in res), "batches": res}, indent=2))
