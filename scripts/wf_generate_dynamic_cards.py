"""Prong B workflow: generate 240 brand-new elite bilingual dynamic player-name cards across ALL 5 tiers (T1-T5)."""

import json
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
OUT_DIR = ROOT / "data" / "dynamic_expansion" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

BATCHES = [
    {
        "batch_id": "dyn_t1_safe_laughs",
        "boundary_tier": "tier_1_universal_safe",
        "target_count": 40,
        "non_sexual": True,
        "title": "Tier 1 Safe Laughs, Travel Quirks & Everyday Habits",
        "required_vibe_tags": ["safe_for_anyone"],
        "suggested_vibe_tags": ["cool_casual", "zero_awkwardness", "instant_laugh", "friendly_roast", "playful_chaos"],
        "allowed_rels": ["strangers", "coworkers", "new_acquaintances", "casual_friends", "close_friends", "best_friends", "family"],
        "spice_range": [2, 20],
        "sens_range": [5, 25],
        "depth_range": [5, 32],
        "brief": (
            "Hilarious, universal, zero-awkwardness dynamic player-name cards for ANY group (even mixed/new friends): "
            "travel quirks, airport chaos, cooking disasters, over-packing, group-chat texting speed, movie-plot survival, "
            "everyday superpowers, stubborn navigation, coffee/food habits. Mix ~18 `vs2`, ~12 `spotlight2` (warm/funny), ~10 `rank3`. "
            "ZERO childish WikiHow weirdness, ZERO corporate HR Zoom filler, ZERO US-only memes."
        ),
    },
    {
        "batch_id": "dyn_t2_casual_roasts",
        "boundary_tier": "tier_2_casual_candid",
        "target_count": 40,
        "non_sexual": True,
        "title": "Tier 2 Friendly Roasts, Group Trips & Personality Clashes",
        "required_vibe_tags": ["friendly_roast"],
        "suggested_vibe_tags": ["instant_laugh", "playful_chaos", "perception_check", "story_magnet", "bold_honesty"],
        "allowed_rels": ["casual_friends", "close_friends", "best_friends", "couples"],
        "spice_range": [15, 42],
        "sens_range": [15, 45],
        "depth_range": [12, 48],
        "brief": (
            "Sharp, affectionate, laugh-out-loud friend-group cards: group trip habits, splitting bills, accidentally causing "
            "harmless chaos, late-night decisions, negotiation skills, fake-confident storytelling, spotting bluffers, stubborn debates. "
            "Mix ~18 `vs2`, ~12 `spotlight2`, ~10 `rank3`. Zero cruelty, zero body/money-shaming, zero Reddit-only memes."
        ),
    },
    {
        "batch_id": "dyn_t3_bold_loyalty",
        "boundary_tier": "tier_3_bold_personal",
        "target_count": 40,
        "non_sexual": True,
        "title": "Tier 3 Bold Honesty, Loyalty & Candid Social Truths",
        "required_vibe_tags": ["bold_honesty"],
        "suggested_vibe_tags": ["perception_check", "ego_check", "story_magnet", "friendly_roast", "midnight_talk"],
        "allowed_rels": ["casual_friends", "close_friends", "best_friends", "couples"],
        "spice_range": [32, 58],
        "sens_range": [35, 65],
        "depth_range": [30, 68],
        "brief": (
            "Bold, unforgettable friend-group tests and candid reads: who holds the group together in a crisis, who caves under "
            "peer pressure, who gives the best harsh truth vs sweet lie, dating habits, ego moments, secrets-keeping, dramatic exits, "
            "who secretly remembers small details. Mix ~18 `vs2`, ~14 `spotlight2`, ~8 `rank3`. Zero bullying or loaded rare trauma."
        ),
    },
    {
        "batch_id": "dyn_t4_deep_perception",
        "boundary_tier": "tier_4_spicy_deep",
        "target_count": 40,
        "non_sexual": True,
        "title": "Tier 4 Warm Depth, Blind Spots & How Friends Truly See You",
        "required_vibe_tags": ["bold_honesty", "inner_circle_only"],
        "suggested_vibe_tags": ["midnight_talk", "perception_check", "ego_check", "life_defining", "perspective_shift"],
        "allowed_rels": ["close_friends", "best_friends", "couples"],
        "spice_range": [45, 72],
        "sens_range": [52, 82],
        "depth_range": [62, 94],
        "brief": (
            "Goosebump-worthy, emotionally honest dynamic cards that make close friends feel genuinely SEEN without ever turning cruel: "
            "`spotlight2` where `{p1}` names `{p2}`'s unseen strength, quiet fear, or blind spot; `vs2` comparing how two friends "
            "handle heartbreak, ambition, or forgiveness; `rank3` on deep resilience/emotional maturity. Effortless spoken Arabic — ZERO literary clichés!"
        ),
    },
    {
        "batch_id": "dyn_t5_unfiltered_chaos",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 40,
        "non_sexual": True,
        "title": "Tier 5 Non-Sexual Dark Wit, Money/Power & Chaotic Dilemmas",
        "required_vibe_tags": ["no_limits", "bold_honesty"],
        "suggested_vibe_tags": ["dark_humor", "playful_chaos", "taboo", "ego_check", "unpopular_truth"],
        "allowed_rels": ["close_friends", "best_friends", "couples"],
        "spice_range": [68, 92],
        "sens_range": [55, 85],
        "depth_range": [20, 68],
        "brief": (
            "STRICTLY 100% NON-SEXUAL unfiltered Tier 5 dynamic matchups! Hilarious dark wit, chaotic hypotheticals, ruthless "
            "money/power/integrity face-offs, betrayal/alibi/cover-up scenarios (fun-movie energy, not real harm!), petty pride tests, "
            "who cracks first under a truth serum. Mix ~20 `vs2`, ~10 `spotlight2`, ~10 `rank3`. Relatable & funny — ZERO cartoon-villain melodrama, ZERO gore/cruelty."
        ),
    },
    {
        "batch_id": "dyn_t5_spicy_adult",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 40,
        "non_sexual": False,
        "title": "Tier 5 Classy Unfiltered Adult Dating & Romance Face-Offs",
        "required_vibe_tags": ["no_limits", "spicy_adult"],
        "suggested_vibe_tags": ["bold_honesty", "instant_laugh", "playful_chaos", "taboo", "inner_circle_only"],
        "allowed_rels": ["close_friends", "best_friends", "couples"],
        "spice_range": [72, 95],
        "sens_range": [60, 88],
        "depth_range": [15, 55],
        "brief": (
            "Classy, witty, non-gross unfiltered adult dating/flirting/boldness matchups for close adult friend groups (18+): "
            "boldest first-date move, texting back at 2 AM, who catches feelings fastest vs plays it cool, who'd get busted checking an ex's profile, "
            "wildest romance confidence, who gives dangerously bold dating advice. Mix ~22 `vs2`, ~12 `spotlight2`, ~6 `rank3`. "
            "ZERO crude anatomical shock bait, ZERO harassing friends into discomfort!"
        ),
    },
]

VALID_VIBE_TAGS = [
    "cool_casual", "safe_for_anyone", "coworker_friendly", "zero_awkwardness", "warm_up",
    "inner_circle_only", "highly_sensitive", "bold_honesty", "spicy_adult", "taboo",
    "dark_humor", "no_limits", "instant_laugh", "story_magnet", "friendly_roast",
    "playful_chaos", "healthy_debate", "midnight_talk", "slow_burn", "rapid_fire",
    "learn_something_new", "perception_check", "nostalgia_hit", "perspective_shift",
    "ego_check", "guilty_pleasure", "unpopular_truth", "life_defining",
]

CARD_SCHEMA = {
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
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "follow_up_en": {"type": "string"},
                    "follow_up_ar": {"type": "string"},
                    "twist_variant_en": {"type": "string"},
                    "twist_variant_ar": {"type": "string"},
                    "primary_category": {
                        "type": "string",
                        "enum": ["familiarity", "playful_debate", "intellectual", "deep_bond", "spicy_unfiltered", "group_dynamic"],
                    },
                    "boundary_tier": {"type": "string"},
                    "vibe_tags": {"type": "array", "items": {"type": "string"}},
                    "relationship_tiers": {"type": "array", "items": {"type": "string"}},
                    "answer_mechanic": {
                        "type": "string",
                        "enum": ["story", "confession", "hot_take", "hypothetical", "prediction", "ranking", "perception_check"],
                    },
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
                    "dynamic_mode", "dynamic_text_en", "dynamic_text_ar",
                    "text_en", "text_ar", "follow_up_en", "follow_up_ar",
                    "twist_variant_en", "twist_variant_ar", "primary_category",
                    "boundary_tier", "vibe_tags", "relationship_tiers",
                    "answer_mechanic", "est_discussion_mins", "concept_cluster_id",
                    "score_intellectual", "score_embarrassing", "score_emotional_depth",
                    "score_sensitivity", "score_spice_unfiltered", "score_familiarity_req",
                    "score_humor_playful", "score_controversy", "score_energy_pace",
                ],
            },
        }
    },
    "required": ["cards"],
}


def build_prompt(b: dict) -> str:
    tier = b["boundary_tier"]
    non_sex_note = (
        "STRICTLY 100% NON-SEXUAL (zero bedroom/kink/sex/hookup/nude content)."
        if b["non_sexual"]
        else "Classy, witty adult boldness — ZERO crude gore, body fluids, or gross shock bait."
    )
    return f"""You are a world-class bilingual (EN + Light Modern Standard Arabic) party-game writer creating **{b['target_count']} ELITE, screenshot-worthy DYNAMIC PLAYER-NAME CARDS** for AfterTen!

- batch_id: {b['batch_id']}
- boundary_tier: {tier} (EVERY card MUST have this exact value!)
- creative brief: {b['brief']}
- content boundary: {non_sex_note}

### EACH CARD NEEDS BOTH:
1. **`dynamic_text_en` & `dynamic_text_ar`** (uses EXACT placeholders `{ "{p1}" }`, `{ "{p2}" }`, and `{ "{p3}" }` for `rank3`):
   - `vs2`: BOTH EN & AR contain `{ "{p1}" }` and `{ "{p2}" }` (NO `{ "{p3}" }`). E.g. *"Between { "{p1}" } and { "{p2}" }, who would survive longer lost without GPS?"* / *"بين { "{p1}" } و{ "{p2}" }، من سيصمد أكثر لو تاه دون خرائط؟"*
   - `spotlight2`: BOTH EN & AR contain `{ "{p1}" }` and `{ "{p2}" }` (NO `{ "{p3}" }`). E.g. *"{ "{p1}" }: what's a hidden talent { "{p2}" } totally downplays?"* / *"{ "{p1}" }: ما الموهبة المخفية لدى { "{p2}" } والتي يقلل من شأنها دائماً؟"*
   - `rank3`: BOTH EN & AR contain `{ "{p1}" }`, `{ "{p2}" }`, and `{ "{p3}" }`. E.g. *"Rank { "{p1}" }, { "{p2}" }, and { "{p3}" } from calmest in a crisis to instant panic mode."* / *"رتّب { "{p1}" } و{ "{p2}" } و{ "{p3}" } من الأهدأ وقت الأزمة إلى الأسرع توتراً."*
2. **`text_en` & `text_ar`** (standalone clean fallback WITHOUT placeholders — e.g. *"Who in this room would survive longer lost without GPS?"* — ending with `?` in EN, zero `{ "{p1}" }` placeholders!).
3. **`follow_up_en` / `follow_up_ar` AND `twist_variant_en` / `twist_variant_ar`**: NO placeholders (`{ "{p1}" }`, etc.) inside follow-ups or twists! Keep them sharp, playable, deepening, and natural in Arabic.

### QUALITY MANDATE — REMEMBER OUR 2,000-CARD SILLY PURGE!
Picture **4–6 smart normal friends sitting in a living room at 10 PM**. Every single card MUST spark immediate laughter, lively debate, or warm honesty — **ZERO**:
- WikiHow forced-weirdness (holding hands, animal fusions, Muppets, kitchen appliances)
- Reddit / TikTok / US-only memes (tax brackets, HOA, tipping iPads, prom, frat, DMV)
- Corporate HR Zoom icebreakers (emoji mood, home office setup)
- Unrelatable rare presuppositions (punishing flaking friends, petty crimes, cartoon-villain drama)
- Gross-out shock bait or cruel/mean bullying aimed at a named friend
- Stiff literal English-idiom Arabic! Write **effortless, spoken-ready Light Modern Standard Arabic (`الفصحى الخفيفة العصرية`)** — no `في نهاية المطاف`, no `هل سبق لك أن قمت ب`, no `قمت بارتكاب`, no `يؤرقك`, `ينتابك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `برمته`. Keep Arabic gender-neutral so ANY male or female friend's name fits seamlessly! And write `و{ "{p2}" }` with NO space after `و`.

### ENUM & CALIBRATION RULES
- `primary_category`: strongly prefer `group_dynamic`, `playful_debate`, `deep_bond`, or `spicy_unfiltered` (NEVER `icebreaker`).
- `vibe_tags`: 3–5 slugs from {VALID_VIBE_TAGS}. MUST include ALL of {b['required_vibe_tags']}. Prefer {b['suggested_vibe_tags']}.
  - NEVER put `safe_for_anyone`/`coworker_friendly`/`zero_awkwardness`/`cool_casual` on T3/T4/T5!
  - NEVER put `no_limits`/`spicy_adult`/`taboo`/`dark_humor`/`inner_circle_only`/`highly_sensitive` on T1!
  - NEVER put `no_limits`/`spicy_adult`/`taboo`/`dark_humor` on T2!
  - NEVER put `no_limits` on T3/T4!
- `relationship_tiers`: subset of {b['allowed_rels']}.
- `score_spice_unfiltered`: in {b['spice_range']}. `score_sensitivity`: in {b['sens_range']}. `score_emotional_depth`: in {b['depth_range']}.
- `est_discussion_mins`: integer 3..9.

Do NOT call any file/shell tools. Return JSON via `finish` matching the schema exactly."""


async def run_batch(b: dict):
    out_file = OUT_DIR / f"{b['batch_id']}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("cards", [])) >= 30:
                log(f"SKIP {b['batch_id']}: already has {len(ex['cards'])} cards")
                return {"batch_id": b["batch_id"], "count": len(ex["cards"])}
        except Exception:
            pass

    res = await agent(
        build_prompt(b),
        schema=CARD_SCHEMA,
        role=f"Dyn Writer {b['batch_id']}",
        model="pro",
    )
    cards = res.get("cards", []) if isinstance(res, dict) else []
    for c in cards:
        c["_batch_id"] = b["batch_id"]
        c["_non_sexual_target"] = bool(b["non_sexual"])
    payload = {"batch_id": b["batch_id"], "boundary_tier": b["boundary_tier"], "non_sexual": b["non_sexual"], "cards": cards}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED {b['batch_id']}: {len(cards)} cards")
    return {"batch_id": b["batch_id"], "count": len(cards)}


phase("Prong B — Generate 240 Brand-New Elite Dynamic Player-Name Cards (6 Pro Writers)")
results = await parallel(BATCHES, run_batch)
print(json.dumps({"total_raw": sum(r["count"] for r in results), "batches": results}, indent=2))
