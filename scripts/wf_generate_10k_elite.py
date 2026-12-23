"""48-batch elite generator (4 waves of 12 parallel model='pro' writers = 1,920 raw candidates)."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "topup_10k"
BLUEPRINT_PATH = BASE_DIR / "blueprint.json"
RAW_DIR = BASE_DIR / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

CONCURRENCY = 12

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
    "primary_category": {"type": "string", "enum": ["icebreaker", "familiarity", "playful_debate", "intellectual", "deep_bond", "spicy_unfiltered", "group_dynamic"]},
    "boundary_tier": {"type": "string", "enum": ["tier_1_universal_safe", "tier_2_casual_candid", "tier_3_bold_personal", "tier_4_spicy_deep", "tier_5_no_limits"]},
    "vibe_tags": {"type": "array", "items": {"type": "string"}},
    "relationship_tiers": {"type": "array", "items": {"type": "string"}},
    "theme_flavors": {"type": "array", "items": {"type": "string"}},
    "is_theme_sprinkle": {"type": "boolean"},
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
    tier = b["boundary_tier"]
    is_dyn = b["is_dynamic"]
    sprinkle_line = (
        f"MUST set `is_theme_sprinkle=true` and `theme_flavors` to ONE of {b['theme_options']} (no `universal`)."
        if b["is_sprinkle"]
        else "MUST set `is_theme_sprinkle=false` and `theme_flavors=['universal']`."
    )
    dyn_line = (
        "DYNAMIC RULES: Include `dynamic_mode` (`vs2`, `spotlight2`, or `rank3`), `dynamic_text_en`, `dynamic_text_ar` with exact lowercase `{p1}`, `{p2}` (and `{p3}` for `rank3`). Write `و{p2}` with no space after `و` in Arabic. Keep `text_en`, `text_ar`, `follow_up_*`, `twist_variant_*` completely free of placeholders!"
        if is_dyn
        else "NO `point_at_someone`: NEVER write 'who in this room', 'who here', 'من في هذه الجلسة', 'من بيننا', 'أشر إلى'."
    )
    rel_rule = (
        '["strangers", "coworkers", "new_acquaintances", "casual_friends", "close_friends", "best_friends", "family"]'
        if tier == "tier_1_universal_safe"
        else '["close_friends", "best_friends", "couples"]'
        if tier in ("tier_4_spicy_deep", "tier_5_no_limits")
        else '["new_acquaintances", "casual_friends", "close_friends", "best_friends", "couples"]'
    )
    return f"""Write EXACTLY {b['target_count']} **95/100 screenshot-worthy, completely original, 100% NON-SEXUAL** bilingual (EN + effortless spoken Light Modern Standard Arabic) question cards for AfterTen!

- batch_id: {b['batch_id']}
- boundary_tier: {tier} (EVERY card must use this exact tier!)
- primary_category: {b['primary_categories'][0]}
- creative brief: {b['brief']}
- {sprinkle_line}
- {dyn_line}

### ZERO-COMPROMISE QUALITY RULES (remember our 2,000-card silly purge!)
- Every single card must spark real laughter, debate, stories, or warmth for **4–6 smart normal friends at 10 PM**.
- **ZERO** WikiHow weirdness, Reddit/TikTok/US-only memes (tax bracket, HOA, tipping iPads, prom, frat, DMV), corporate HR Zoom filler, cartoon-villain premises, gross-out/gore, gender-locking, or clichés.
- **Effortless spoken Arabic (`الفصحى الخفيفة العصرية`):** NO literal English idioms (`fine print`, `switched off`, `museum`), NO calques (`في نهاية المطاف`, `هل سبق لك أن قمت ب`, `قمت بارتكاب`, `الشخص المتواجد في هذه الغرفة`), NO archaic words (`يؤرقك`, `ينتابك`, `يعتريك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `برمته`). Keep gender-neutral!
- Vary sentence openings heavily! `text_en` crisp (10–25 words) ending with `?`. Non-redundant `follow_up` + fun playable `twist_variant` in both EN & AR.
- `vibe_tags`: 3–5 slugs from {VALID_VIBE_TAGS}. Include ALL of {b['req_vibes']}. NO safe tags on T3/T4/T5; NO `no_limits`/`spicy_adult`/`taboo`/`dark_humor` on T1/T2; NO `no_limits` on T3/T4; NO `spicy_adult` anywhere.
- `relationship_tiers`: subset of {rel_rule}. Sliders: spice {b['spice_range']}, sens {b['sens_range']}, depth {b['depth_range']}.

Do NOT call any file/shell tools. Return JSON via `finish`."""


async def run_batch(b: dict):
    out_file = RAW_DIR / f"{b['batch_id']}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("cards", [])) >= 30:
                log(f"SKIP {b['batch_id']}: {len(ex['cards'])}")
                return {"batch_id": b["batch_id"], "count": len(ex["cards"])}
        except Exception:
            pass
    schema = DYN_SCHEMA if b["is_dynamic"] else STD_SCHEMA
    res = await agent(build_prompt(b), schema=schema, role=f"10k Writer {b['batch_id']}", model="pro")
    cards = res.get("cards", []) if isinstance(res, dict) else []
    for c in cards:
        c["_batch_id"] = b["batch_id"]
        c["_is_dynamic"] = bool(b["is_dynamic"])
        c["_non_sexual_target"] = True
    out_file.write_text(json.dumps({"batch_id": b["batch_id"], "cards": cards}, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED {b['batch_id']}: {len(cards)}")
    return {"batch_id": b["batch_id"], "count": len(cards)}


batches = json.loads(BLUEPRINT_PATH.read_text(encoding="utf-8"))["batches"]
n_waves = math.ceil(len(batches) / CONCURRENCY)
results = []
for w in range(n_waves):
    wave = batches[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"10k Gen Wave {w + 1}/{n_waves} ({len(wave)} Pro Writers)")
    wr = await parallel(wave, run_batch)
    results.extend(wr)
    log(f"Wave {w + 1} done: cumulative raw={sum(x['count'] for x in results)}")

print(json.dumps({"batches": len(results), "total_raw": sum(x["count"] for x in results)}, indent=2))
