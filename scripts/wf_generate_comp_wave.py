"""30-batch Competition Mode (`choice_predict` triple-mode) generator (3 waves x 10 parallel model='pro' writers = 900 raw candidates)."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "comp_wave"
BLUEPRINT_PATH = BASE_DIR / "blueprint.json"
RAW_DIR = BASE_DIR / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

CONCURRENCY = 10

VALID_VIBE_TAGS = [
    "cool_casual", "safe_for_anyone", "coworker_friendly", "zero_awkwardness", "warm_up",
    "inner_circle_only", "highly_sensitive", "bold_honesty", "taboo", "dark_humor",
    "no_limits", "instant_laugh", "story_magnet", "friendly_roast", "playful_chaos",
    "healthy_debate", "midnight_talk", "slow_burn", "rapid_fire", "learn_something_new",
    "perception_check", "nostalgia_hit", "perspective_shift", "ego_check",
    "guilty_pleasure", "unpopular_truth", "life_defining",
]

# IMPORTANT: Never put empty string "" inside any JSON schema enum!
SCHEMA = {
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
                    "dynamic_mode": {"type": "string", "enum": ["predict1"]},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "choice_prompt_en": {"type": "string"},
                    "choice_prompt_ar": {"type": "string"},
                    "choice_options_en": {"type": "array", "items": {"type": "string"}},
                    "choice_options_ar": {"type": "array", "items": {"type": "string"}},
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
                    "text_en", "text_ar", "follow_up_en", "follow_up_ar",
                    "twist_variant_en", "twist_variant_ar",
                    "dynamic_mode", "dynamic_text_en", "dynamic_text_ar",
                    "choice_prompt_en", "choice_prompt_ar",
                    "choice_options_en", "choice_options_ar",
                    "primary_category", "boundary_tier", "vibe_tags",
                    "relationship_tiers", "theme_flavors", "is_theme_sprinkle",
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
    pillar = b["pillar"]
    sprinkle_line = (
        f"MUST set `is_theme_sprinkle=true` and `theme_flavors` to ONE of {b['theme_options']} (never `universal`)."
        if b["is_sprinkle"]
        else "MUST set `is_theme_sprinkle=false` and `theme_flavors=['universal']`."
    )
    rel_rule = (
        '["strangers", "coworkers", "new_acquaintances", "casual_friends", "close_friends", "best_friends", "family"]'
        if tier == "tier_1_universal_safe"
        else '["close_friends", "best_friends", "couples"]'
        if tier in ("tier_4_spicy_deep", "tier_5_no_limits")
        else '["new_acquaintances", "casual_friends", "close_friends", "best_friends", "couples"]'
    )
    pillar_hint = (
        "For `have_ever`, phrase `choice_prompt_*` as sharp 'Has {p1} ever...?' / 'هل سبق لـ{p1} أن...؟' with 2–3 tempting mutually exclusive choices (e.g., Definitely yes / Almost, stopped myself / Never — vary naturally!)."
        if pillar == "have_ever"
        else "Write sharp, laugh-or-debate-worthy 3–4 choice buttons that reveal who really knows {p1}!"
        if pillar == "taste_habits"
        else "Write juicy, painfully recognizable 2–4 choice buttons about how {p1} actually operates around people!"
        if pillar == "social_truths"
        else "Write crisp 2–3 option trade-offs with zero obvious 'good person' answer!"
    )
    return f"""Write EXACTLY {b['target_count']} **95+/100 screenshot-worthy, completely original, 100% NON-SEXUAL** triple-mode bilingual cards for AfterTen's brand-new **Competition Mode ("Who Knows Who Best?" / "مسابقة مين فاهم مين؟")**!

HOW EACH CARD PLAYS:
One player (`{ "{p1}" }`, e.g., حسن or سارة) is the target. Everyone — **including `{ "{p1}" }` themselves** — secretly taps ONE multiple-choice button predicting what `{ "{p1}" }` would genuinely pick/have done/prefer. When everyone locks in, answers reveal simultaneously and every right guess scores **+1 point**!

### BATCH SPEC
- `batch_id`: {b['batch_id']}
- `boundary_tier`: {tier} (EVERY card MUST use this exact tier!)
- `primary_category`: {b['primary_category']}
- `pillar`: {pillar} — {pillar_hint}
- Creative brief: {b['brief']}
- {sprinkle_line}

### TRIPLE-MODE PLACEHOLDER INVARIANTS (CRITICAL — AUTO-REJECTED IF BROKEN!)
1. `text_en`, `text_ar`, `follow_up_en`, `follow_up_ar`, `twist_variant_en`, `twist_variant_ar`: **COMPLETELY FREE of `{ "{p1}" }`, `{ "{p2}" }`, `{ "{p3}" }`**! (Solo/table discussion version.)
2. `dynamic_mode`: ALWAYS `"predict1"`.
3. `dynamic_text_en`, `dynamic_text_ar`: Open-ended `{ "{p1}" }`-only prediction prompt (**EXACT lowercase `{ "{p1}" }` ONLY — ZERO `{ "{p2}" }`, ZERO `{ "{p3}" }`**!).
4. `choice_prompt_en`, `choice_prompt_ar`: Crisp 8–22 word multiple-choice prompt targeting **`{ "{p1}" }` ONLY** (**ZERO `{ "{p2}" }`, ZERO `{ "{p3}" }`**!). End EN with `?`, AR with `؟`.
5. `choice_options_en` & `choice_options_ar`: **EXACTLY 2, 3, or 4** short, punchy, mutually exclusive options (2–9 words each; **exact same count & order** in EN and AR!).
   - **ZERO placeholders** inside options!
   - **ZERO lazy filler:** NO `Other`, `It depends`, `Both`, `Neither`, `None of the above`, `غير ذلك`, `حسب الموقف`, `كلاهما`, `لا هذا ولا ذاك`, `لا شيء مما سبق`.
   - **Equal temptation:** Every option must feel plausible for a real smart friend — NO cartoon-villain answers or obvious "right" choice!

### QUALITY, ARABIC & SAFETY RULES
- **100% NON-SEXUAL** (even on Tier 5: stick to dark humor, ego, money/power, betrayal, loyalty, moral grey areas, ruthless honesty).
- **Effortless Light Modern Standard Arabic (`الفصحى الخفيفة العصرية`):** Natural, warm, crisp, **gender-neutral** (works seamlessly for BOTH `حسن` AND `سارة` — prefer neutral noun phrasing like `اختيار {{p1}}` / `هل سبق لـ{{p1}} أن...` where easy!). NO literal English calques (`في نهاية المطاف`, `هل سبق لك أن قمت ب`, `قمت بارتكاب`), NO archaic words (`يؤرقك`, `ينتابك`, `يعتريك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `برمته`).
- Vary sentence openings aggressively across all {b['target_count']} cards! Keep cards concise (no over-detailed multi-clause scenarios).
- **ZERO** WikiHow weirdness, Reddit/US-only memes (HOA, tax bracket, prom, frat, DMV, tipping iPads), corporate HR filler, gross-out/gore, or textbook philosophy clichés (trolley problem, ship of Theseus, Rawls, Kant).
- `vibe_tags`: 3–5 slugs from {VALID_VIBE_TAGS}. Include ALL of {b['req_vibes']}. NO safe tags on T3–T5; NO `no_limits`/`spicy_adult`/`taboo`/`dark_humor` on T1–T2; NO `no_limits` on T3–T4; NO `spicy_adult` anywhere.
- `relationship_tiers`: subset of {rel_rule}. Sliders: spice {b['spice_range']}, sens {b['sens_range']}, depth {b['depth_range']}.

Do NOT call any file/shell tools. Return JSON via `finish`."""


async def run_batch(b: dict):
    out_file = RAW_DIR / f"{b['batch_id']}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("cards", [])) >= 24:
                log(f"SKIP {b['batch_id']}: {len(ex['cards'])}")
                return {"batch_id": b["batch_id"], "count": len(ex["cards"])}
        except Exception:
            pass
    res = await agent(build_prompt(b), schema=SCHEMA, role=f"Comp Writer {b['batch_id']}", model="pro")
    cards = res.get("cards", []) if isinstance(res, dict) else []
    for c in cards:
        c["_batch_id"] = b["batch_id"]
        c["_pillar"] = b["pillar"]
    out_file.write_text(json.dumps({"batch_id": b["batch_id"], "cards": cards}, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED {b['batch_id']}: {len(cards)} cards")
    return {"batch_id": b["batch_id"], "count": len(cards)}


bp = json.loads(BLUEPRINT_PATH.read_text(encoding="utf-8"))
batches = bp["batches"]
n_waves = math.ceil(len(batches) / CONCURRENCY)
log(f"Generating {len(batches)} Competition batches (~{bp['total_raw']} raw) in {n_waves} waves (model='pro', concurrency={CONCURRENCY})")

all_res = []
for w in range(n_waves):
    wave = batches[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Comp Wave {w + 1}/{n_waves} ({len(wave)} Pro Writers)")
    wr = await parallel(wave, run_batch)
    all_res.extend(wr)

print(json.dumps({"batches_done": len(all_res), "total_cards": sum(r["count"] for r in all_res), "details": all_res}, indent=2))
