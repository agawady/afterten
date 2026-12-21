"""Dynamic run_workflow script: generate 18 themed elite Tier 4 & non-sexual Tier 5 bilingual batches with model='pro'."""

import json
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "t45_expansion"
BLUEPRINT_PATH = BASE_DIR / "blueprint.json"
RAW_DIR = BASE_DIR / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

CARD_SCHEMA = {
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
                    "primary_category": {
                        "type": "string",
                        "enum": [
                            "familiarity",
                            "playful_debate",
                            "intellectual",
                            "deep_bond",
                            "spicy_unfiltered",
                            "group_dynamic",
                        ],
                    },
                    "boundary_tier": {
                        "type": "string",
                        "enum": ["tier_4_spicy_deep", "tier_5_no_limits"],
                    },
                    "vibe_tags": {"type": "array", "items": {"type": "string"}},
                    "relationship_tiers": {"type": "array", "items": {"type": "string"}},
                    "group_formats": {"type": "array", "items": {"type": "string"}},
                    "theme_flavors": {"type": "array", "items": {"type": "string"}},
                    "is_theme_sprinkle": {"type": "boolean"},
                    "answer_mechanic": {
                        "type": "string",
                        "enum": [
                            "story",
                            "confession",
                            "hot_take",
                            "hypothetical",
                            "prediction",
                            "ranking",
                            "perception_check",
                            "philosophy",
                        ],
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
                    "text_en",
                    "text_ar",
                    "follow_up_en",
                    "follow_up_ar",
                    "twist_variant_en",
                    "twist_variant_ar",
                    "primary_category",
                    "boundary_tier",
                    "vibe_tags",
                    "relationship_tiers",
                    "group_formats",
                    "theme_flavors",
                    "is_theme_sprinkle",
                    "answer_mechanic",
                    "est_discussion_mins",
                    "concept_cluster_id",
                    "score_intellectual",
                    "score_embarrassing",
                    "score_emotional_depth",
                    "score_sensitivity",
                    "score_spice_unfiltered",
                    "score_familiarity_req",
                    "score_humor_playful",
                    "score_controversy",
                    "score_energy_pace",
                ],
            },
        }
    },
    "required": ["cards"],
}

VALID_VIBE_TAGS = [
    "inner_circle_only", "highly_sensitive", "bold_honesty", "taboo", "dark_humor", "no_limits",
    "instant_laugh", "story_magnet", "friendly_roast", "playful_chaos", "healthy_debate",
    "midnight_talk", "slow_burn", "rapid_fire", "learn_something_new", "perception_check",
    "nostalgia_hit", "perspective_shift", "ego_check", "guilty_pleasure", "unpopular_truth",
    "life_defining",
]


def build_prompt(b: dict) -> str:
    tier = b["boundary_tier"]
    is_t5 = tier == "tier_5_no_limits"
    non_sex_rule = (
        "STRICTLY 100% NON-SEXUAL: Do NOT write about sex, bedrooms, kinks, hookups, nudes, orgasms, cheating physically in bed, "
        "erotic fantasies, or sexual body parts. Our database already has 837 sexual Tier 5 cards — this wave exists SPECIFICALLY "
        "to deliver world-class NON-SEXUAL unfiltered Tier 5 brilliance!"
        if b["non_sexual"]
        else "Keep this mature, emotionally sharp, and relationship-deep — avoid crude explicit sex or shock bait."
    )
    forbidden_tags = (
        "FORBIDDEN vibe_tags: spicy_adult, safe_for_anyone, coworker_friendly, zero_awkwardness, cool_casual, warm_up."
        if is_t5
        else "FORBIDDEN vibe_tags: no_limits, safe_for_anyone, coworker_friendly, zero_awkwardness, cool_casual, warm_up."
    )
    if b["batch_id"] == "t4_modern_love_scars":
        forbidden_tags += " (Avoid spicy_adult unless genuinely tasteful/mature.)"
    allowed_rels = '["close_friends", "best_friends", "couples"]' if is_t5 else '["close_friends", "best_friends", "couples"] (you may occasionally add "casual_friends" ONLY on non-intimate debates)'
    sprinkle_note = (
        f"Sprinkle mix: around 8-12 cards should use is_theme_sprinkle=true with theme_flavors from {b['allow_sprinkles']} (NO 'universal' alone). "
        "All remaining cards must use is_theme_sprinkle=false and theme_flavors=['universal']."
        if b["allow_sprinkles"]
        else "All cards in this batch must use is_theme_sprinkle=false and theme_flavors=['universal']."
    )
    return f"""You are a world-class bilingual (English + Light Modern Standard Arabic) party-game & deep-conversation card designer writing for AfterTen.

TASK: Write EXACTLY {b['target_count']} ELITE, screenshot-worthy, unforgettable question cards for this batch:
- batch_id: {b['batch_id']}
- title: {b['title']}
- boundary_tier: {tier} (EVERY card MUST have this exact boundary_tier)
- creative brief: {b['brief']}

ABSOLUTE QUALITY BAR (ZERO COMPROMISE):
1. Every single card must feel like a 95/100 question that stops a room dead at midnight — sharp, specific, psychologically revealing, darkly funny, or dangerously honest. Zero filler, zero therapy-worksheet clichés, zero boring generic prompts, zero Reddit-speak (no "AITA", "Redditors", "What screams", "serious replies only"), zero trivia, zero basic clichés ("desert island", "lottery", "superpower", "two truths and a lie").
2. {non_sex_rule}
3. ZERO gross-out shock bait: no feces, poop, vomit, urine, cannibalism, gore, mutilation, sulfuric acid, torture, suicide encouragement, or slurs.
4. ZERO `point_at_someone`: NEVER write "Who in this room", "Who at this table", "Who here", "Point at", "من في هذه الجلسة", "من بيننا", "أشر إلى" anywhere in main text, follow_up, OR twist_variant!
5. ZERO gender-locking: keep both English and Arabic gender-neutral / inclusive (no "a guy you were into", "your wife", "your husband", "كيف ستشعرين", "هل سبق لكِ"). Use natural masculine-generic/inclusive second-person MSA for Arabic as standard.
6. VARIED OPENINGS (anti-repetition!): Do NOT start more than 2 cards with the same 3-word stem (avoid repeating "What is the", "Have you ever", "Would you rather"). Vary structures heavily: "Which...", "When did...", "At what point...", "How much...", "If you discovered...", "Suppose...", "Whose...", "What quiet...", "Be honest—", "Why do...", "Where do...", "Between X and Y...", etc. Every `text_en` MUST end with `?` and stay crisp (roughly 10-28 words).
7. BILINGUAL ARABIC (`الفصحى الخفيفة العصرية` — Light Modern Standard Arabic):
   - Write crisp, natural, spoken-ready Modern Standard Arabic that real educated friends would actually say aloud at 11 PM. NOT Google Translate, NOT stiff classical poetry, NOT hyper-local street slang.
   - BANNED calques (never use): في نهاية المطاف / هل سبق لك أن قمت ب / قمت بارتكاب / في حال أتيحت لك الفرصة ل / لو كان بإمكانك أن تقوم ب / الشخص المتواجد في هذه الغرفة / بشكل فوري إلى حد ما / ما هو أكثر شيء يثير لديك شعور
   - BANNED archaic words (never use): يؤرقك / ينتابك / يعتريك / محض / بيد أن / ناهيك عن / إزاء / جلّ / حريّ / لعمري / غضون / البتة / برمته / شأنه
   - Never leave 3+ English words untranslated inside Arabic text.
   - Zero escaped quotes (\\") and zero "none" / "لا يوجد".
8. HIGH-VALUE `follow_up` AND `twist_variant` (ALL 4 fields non-empty, bilingual parity, crisp & punchy):
   - `follow_up_en` / `follow_up_ar`: MUST push one layer deeper or flip the angle — NEVER just rephrase the main question! Match tense/pronouns cleanly.
   - `twist_variant_en` / `twist_variant_ar`: A genuinely fun playable game-night twist (e.g., "Answer in one brutal sentence with zero excuses.", "Everyone guesses your threshold before you reveal it.", "Name the year it happened before explaining."). Never use pointing-at-someone mechanics.
9. STRICT SCHEMA & ENUM RULES:
   - `primary_category`: prefer {b['primary_categories']} (NEVER "icebreaker").
   - `vibe_tags`: 3-5 slugs ONLY from {VALID_VIBE_TAGS}. MUST include ALL of {b['required_vibe_tags']}. Prefer mixing in {b['suggested_vibe_tags']}. {forbidden_tags}
   - `relationship_tiers`: subset of {allowed_rels}. NEVER include "strangers", "coworkers", or "new_acquaintances".
   - `group_formats`: MUST include "everyone_answers" plus 2-3 others from ["1_on_1", "small_group_3_5", "medium_group_6_10", "party_large", "hot_seat"]. NEVER include "point_at_someone".
   - {sprinkle_note}
   - `answer_mechanic`: story | confession | hot_take | hypothetical | prediction | ranking | perception_check | philosophy (mix them up!).
   - `est_discussion_mins`: integer 4..10.
   - `concept_cluster_id`: concise snake_case topic slug unique to the micro-concept (e.g., "{b['batch_id']}_funeral_playlist_bet").
   - Continuous 0..100 integer sliders calibrated honestly per card:
     - `score_spice_unfiltered`: MUST be within {b['spice_range']}! (For Tier 5 this measures unfiltered rawness/taboo/dark edge, NOT sex!)
     - `score_emotional_depth`: typically within {b['emotional_range']}.
     - Calibrate the other 7 axes (`score_intellectual`, `score_embarrassing`, `score_sensitivity`, `score_familiarity_req`, `score_humor_playful`, `score_controversy`, `score_energy_pace`) accurately so room sliders work brilliantly!

IMPORTANT: Do NOT call any file/shell tools — simply think carefully, craft {b['target_count']} truly extraordinary cards with zero duplicates among them, and return them via your `finish` tool matching the JSON schema exactly."""


async def run_batch(b: dict):
    out_file = RAW_DIR / f"{b['batch_id']}.json"
    if out_file.exists():
        try:
            existing = json.loads(out_file.read_text(encoding="utf-8"))
            if len(existing.get("cards", [])) >= 35:
                log(f"SKIP {b['batch_id']}: already has {len(existing['cards'])} cards")
                return {"batch_id": b["batch_id"], "count": len(existing["cards"]), "skipped": True}
        except Exception:
            pass

    res = await agent(
        build_prompt(b),
        schema=CARD_SCHEMA,
        role=f"Writer {b['batch_id']}",
        model="pro",
    )
    cards = res.get("cards", []) if isinstance(res, dict) else []
    for c in cards:
        c["_batch_id"] = b["batch_id"]
        c["_non_sexual_target"] = bool(b["non_sexual"])
    payload = {"batch_id": b["batch_id"], "boundary_tier": b["boundary_tier"], "non_sexual": b["non_sexual"], "cards": cards}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED {b['batch_id']}: {len(cards)} cards -> {out_file.name}")
    return {"batch_id": b["batch_id"], "count": len(cards), "skipped": False}


bp = json.loads(BLUEPRINT_PATH.read_text(encoding="utf-8"))
batches = bp["batches"]
wave1 = batches[:9]
wave2 = batches[9:]

phase("Wave 1 — Tier 5 Non-Sexual Unfiltered (9 Pro Writers)")
r1 = await parallel(wave1, run_batch)
log(f"Wave 1 done: {sum(x['count'] for x in r1)} cards across {len(r1)} batches")

phase("Wave 2 — Remaining Tier 5 + Tier 4 Deep (9 Pro Writers)")
r2 = await parallel(wave2, run_batch)
log(f"Wave 2 done: {sum(x['count'] for x in r2)} cards across {len(r2)} batches")

total = sum(x["count"] for x in r1 + r2)
print(json.dumps({"total_raw_cards": total, "wave1": r1, "wave2": r2}, ensure_ascii=False, indent=2))
