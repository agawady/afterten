"""Reusable 4-language (EN + AR + NL + NL A2) batch generator workflow (model='pro' ONLY).

Reads:
  - args['run_id']
  - data/auto_cycles/<run_id>/plan.json
  - data/auto_cycles/<run_id>/web_inspirations.json (optional fresh multilingual web seeds)
Writes resumable batches to data/auto_cycles/<run_id>/raw/<batch_id>.json
"""

import json
import math
from pathlib import Path

ROOT = Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
RUN_ID = str(args["run_id"]).strip()
RUN_DIR = ROOT / "data" / "auto_cycles" / RUN_ID
PLAN_PATH = RUN_DIR / "plan.json"
WEB_PATH = RUN_DIR / "web_inspirations.json"
RAW_DIR = RUN_DIR / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

CONCURRENCY = 6

VALID_VIBE_TAGS = [
    "cool_casual", "safe_for_anyone", "coworker_friendly", "zero_awkwardness", "warm_up",
    "inner_circle_only", "highly_sensitive", "bold_honesty", "taboo", "dark_humor",
    "no_limits", "instant_laugh", "story_magnet", "friendly_roast", "playful_chaos",
    "healthy_debate", "midnight_talk", "slow_burn", "rapid_fire", "learn_something_new",
    "perception_check", "nostalgia_hit", "perspective_shift", "ego_check",
    "guilty_pleasure", "unpopular_truth", "life_defining", "spicy_adult",
]

BASE_PROPS = {
    "text_en": {"type": "string"}, "text_ar": {"type": "string"},
    "text_nl": {"type": "string"}, "text_nl_a2": {"type": "string"},
    "follow_up_en": {"type": "string"}, "follow_up_ar": {"type": "string"},
    "follow_up_nl": {"type": "string"}, "follow_up_nl_a2": {"type": "string"},
    "twist_variant_en": {"type": "string"}, "twist_variant_ar": {"type": "string"},
    "twist_variant_nl": {"type": "string"}, "twist_variant_nl_a2": {"type": "string"},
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

STD_SCHEMA = {
    "type": "object",
    "properties": {"cards": {"type": "array", "items": {"type": "object", "properties": BASE_PROPS, "required": BASE_REQ}}},
    "required": ["cards"],
}

PRED1_SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "dynamic_mode": {"type": "string", "enum": ["predict1"]},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "dynamic_text_nl": {"type": "string"},
                    "dynamic_text_nl_a2": {"type": "string"},
                    **BASE_PROPS,
                },
                "required": ["dynamic_mode", "dynamic_text_en", "dynamic_text_ar", "dynamic_text_nl", "dynamic_text_nl_a2"] + BASE_REQ,
            },
        }
    },
    "required": ["cards"],
}

MULTI_SCHEMA = {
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
                    "dynamic_text_nl": {"type": "string"},
                    "dynamic_text_nl_a2": {"type": "string"},
                    **BASE_PROPS,
                },
                "required": ["dynamic_mode", "dynamic_text_en", "dynamic_text_ar", "dynamic_text_nl", "dynamic_text_nl_a2"] + BASE_REQ,
            },
        }
    },
    "required": ["cards"],
}

CHOICE_SCHEMA = {
    "type": "object",
    "properties": {
        "cards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "dynamic_mode": {"type": "string", "enum": ["predict1"]},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "dynamic_text_nl": {"type": "string"},
                    "dynamic_text_nl_a2": {"type": "string"},
                    "choice_prompt_en": {"type": "string"},
                    "choice_prompt_ar": {"type": "string"},
                    "choice_prompt_nl": {"type": "string"},
                    "choice_prompt_nl_a2": {"type": "string"},
                    "choice_options_en": {"type": "array", "items": {"type": "string"}},
                    "choice_options_ar": {"type": "array", "items": {"type": "string"}},
                    "choice_options_nl": {"type": "array", "items": {"type": "string"}},
                    "choice_options_nl_a2": {"type": "array", "items": {"type": "string"}},
                    **BASE_PROPS,
                },
                "required": [
                    "dynamic_mode", "dynamic_text_en", "dynamic_text_ar", "dynamic_text_nl", "dynamic_text_nl_a2",
                    "choice_prompt_en", "choice_prompt_ar", "choice_prompt_nl", "choice_prompt_nl_a2",
                    "choice_options_en", "choice_options_ar", "choice_options_nl", "choice_options_nl_a2",
                ] + BASE_REQ,
            },
        }
    },
    "required": ["cards"],
}


def load_web_inspirations_text() -> str:
    if not WEB_PATH.exists():
        return "None provided — draw on fresh global cultural insights, psychology, and real late-night human behavior."
    try:
        data = json.loads(WEB_PATH.read_text(encoding="utf-8"))
        seeds = data.get("inspirations") or data.get("seeds") or []
        if not seeds:
            return json.dumps(data, ensure_ascii=False)[:1800]
        lines = []
        for s in seeds[:24]:
            if isinstance(s, dict):
                lines.append(f"- [{s.get('locale', '')}] {s.get('idea', s.get('summary', ''))}")
            else:
                lines.append(f"- {s}")
        return "\n".join(lines)[:2400]
    except Exception:
        return "None provided."


def build_prompt(b: dict, web_txt: str) -> str:
    tier = b["boundary_tier"]
    mode_kind = b["mode_kind"]
    dyn_kind = b["dyn_kind"]
    sprinkle_line = (
        f"MUST set `is_theme_sprinkle=true` and `theme_flavors` to ONE of {b['theme_options']} (no `universal`)."
        if b["is_sprinkle"]
        else "MUST set `is_theme_sprinkle=false` and `theme_flavors=['universal']`."
    )

    if mode_kind == "choice_predict":
        mode_line = (
            "TRIPLE-MODE `choice_predict` RULES (CRITICAL):\n"
            "- Set `dynamic_mode='predict1'`. Write `dynamic_text_{en,ar,nl,nl_a2}` using EXACT lowercase `{p1}` ONLY (zero `{p2}`, zero `{p3}`).\n"
            "- Write `choice_prompt_{en,ar,nl,nl_a2}` using `{p1}` ONLY as a crisp secret-vote guess about `{p1}`.\n"
            "- Write `choice_options_{en,ar,nl,nl_a2}` as matched arrays of 3 punchy, mutually exclusive options (same length in all 4 languages, ZERO lazy options like Other/It depends/حسب الموقف/Anders, ZERO placeholders inside options).\n"
            "- Keep base `text_*`, `follow_up_*`, `twist_variant_*` COMPLETELY FREE of `{p1}`/`{p2}`/`{p3}`."
        )
    elif mode_kind == "dynamic" and dyn_kind == "predict1":
        mode_line = (
            "DYNAMIC `predict1` RULES: Set `dynamic_mode='predict1'`. Write `dynamic_text_{en,ar,nl,nl_a2}` using EXACT lowercase `{p1}` ONLY. "
            "Keep base `text_*`, `follow_up_*`, `twist_variant_*` COMPLETELY FREE of placeholders."
        )
    elif mode_kind == "dynamic" and dyn_kind == "multi":
        mode_line = (
            "DYNAMIC MULTI RULES: Mix `vs2`, `spotlight2`, `rank3` across the batch. Include exact `{p1}`, `{p2}` (and `{p3}` ONLY for `rank3`) in ALL 4 `dynamic_text_*` fields. "
            "In Arabic write `و{p2}` (and `و{p3}`) with NO space after `و`. Keep base `text_*`, `follow_up_*`, `twist_variant_*` placeholder-free."
        )
    else:
        mode_line = "STANDARD MODE: NO `point_at_someone` phrasing ('who in this room', 'who here', 'من في هذه الجلسة', 'من بيننا', 'أشر إلى') and NO placeholders anywhere."

    rel_rule = (
        '["strangers", "coworkers", "new_acquaintances", "casual_friends", "close_friends", "best_friends", "family"]'
        if tier == "tier_1_universal_safe"
        else '["close_friends", "best_friends", "couples"]'
        if tier in ("tier_4_spicy_deep", "tier_5_no_limits")
        else '["new_acquaintances", "casual_friends", "close_friends", "best_friends", "couples"]'
    )

    return f"""Write EXACTLY {b['target_count']} **95+/100 screenshot-worthy, completely original** question cards for AfterTen in **ALL 4 LANGUAGES (`en`, `ar`, `nl`, `nl_a2`)** simultaneously!

- batch_id: {b['batch_id']}
- boundary_tier: {tier} (EVERY card must use this exact tier!)
- primary_category: {b['primary_category']}
- creative brief: {b['brief']}
- {sprinkle_line}
- {mode_line}

### FRESH MULTILINGUAL WEB INSPIRATIONS (re-imagine deeply, NEVER copy verbatim):
{web_txt}

### HARD HUMAN-VOICE & BREVITY RULES (LEARNED FROM REAL PLAYTESTING!)
Our players LOVE punchy, crystal-clear, 1-breath questions (7–14 Arabic words -> 65–85% upvote!) and HATE long AI sociology essays (19+ words -> 85–100% downvote!).
- **REAL LOVED EXAMPLES (match this exact punch & clarity!):**
  - ✅ `أي اعتذار وصلك جعلك تغضب أكثر بدل أن يهدّئ خاطرك؟` (10 words, instant hit!)
  - ✅ `لو لاحظت أن شخصاً أذاك يتجه لغلطة كبيرة في عمله، هل تنبّهه؟` (12 words, direct dilemma!)
  - ✅ `إلى أي حد تتعمّد الغياب فقط لتختبر كم سيقلق أحدهم عليك؟` (11 words, real human behavior!)
  - ✅ `بعد الانتهاء مباشرة، هل أنت من عشاق الاحتضان أم من أبطال الهروب السريع؟` (13 words, witty & relatable!)
- **BANNED AI-SLOP EXAMPLES (NEVER write anything like these!):**
  - ❌ `المشجعون يتمسكون بفرق خاسرة لعقود طويلة: أي حلم يحتضر ما زلت تهتف له بدافع الكبرياء؟` (fake colon metaphor!)
  - ❌ `حين يتصدّر أحدهم دور المعيل الكريم في عائلته، كم من عطائه حب صافٍ وكم منه رغبة في الكلمة العليا؟` (sociology lecture!)
  - ❌ `ما الإشارة البسيطة — الصمت، أو طي المنديل، أو النظر للساعة — التي تكشف أن بطاريتك الاجتماعية انتهت؟` (parenthetical em-dash list + English meme!)

### 4-LANGUAGE QUALITY STANDARDS (ZERO COMPROMISE)
1. **English (`en`)**: STRICTLY **7–16 words** (hard cap 18!), ONE direct crystal-clear question ending with `?`. Real 10 PM hangout voice — zero colon metaphors, zero textbook jargon, zero WikiHow/Reddit/US-only tropes, zero HR Zoom icebreakers, zero gross-out/gore/self-harm, gender-neutral.
2. **Arabic (`ar` — الفصحى الخفيفة العصرية)**: STRICTLY **7–14 words** (hard cap 15!), ONE natural spoken breath! NEVER start with `حين ` / `عندما ` / `في عالم ` / `بعد الثلاثين` / `على مائدة `. ZERO semicolons (`؛`), ZERO em-dash lists (`— ... —`), ZERO `وكم منه` / `أين ينتهي`. NO calques (`في نهاية المطاف`, `هل سبق لك أن قمت ب`, `الشخص المتواجد في هذه الغرفة`) and NO archaic words (`يؤرقك`, `ينتابك`, `يعتريك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `برمته`). Gender-neutral!
3. **Nederlands (`nl`)**: Crisp, natural, witty 10 PM spoken Dutch (`je`/`jij`), 7–16 words — zero stiff English calques, correct `de`/`het`.
4. **Nederlands A2 (`nl_a2`)**: Simple, friendly CEFR A2 Dutch with short clear sentences and everyday vocabulary — same soul and punch!
- Write concise, non-redundant `follow_up` and fun playable `twist_variant` in ALL 4 languages.
- `vibe_tags`: 3–5 slugs from {VALID_VIBE_TAGS}. Include ALL of {b['req_vibes']}. NO safe tags on T3–T5; NO `no_limits`/`taboo`/`dark_humor`/`spicy_adult` on T1–T2; NO `no_limits`/`spicy_adult` on T3–T4; use `spicy_adult` ONLY if batch brief explicitly asks for 18+ bold adult questions.
- `relationship_tiers`: subset of {rel_rule}. Sliders: spice {b['spice_range']}, sens {b['sens_range']}, depth {b['depth_range']}.

Do NOT call any file/shell tools. Return JSON via `finish`."""


async def run_batch(b: dict, web_txt: str):
    out_file = RAW_DIR / f"{b['batch_id']}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("cards", [])) >= max(8, int(b["target_count"]) - 5):
                log(f"SKIP {b['batch_id']}: {len(ex['cards'])}")
                return {"batch_id": b["batch_id"], "count": len(ex["cards"])}
        except Exception:
            pass
    schema = (
        CHOICE_SCHEMA
        if b["mode_kind"] == "choice_predict"
        else PRED1_SCHEMA
        if b["dyn_kind"] == "predict1"
        else MULTI_SCHEMA
        if b["dyn_kind"] == "multi"
        else STD_SCHEMA
    )
    res = await agent(build_prompt(b, web_txt), schema=schema, role=f"Auto8h Writer {b['batch_id']}", model="pro")
    cards = res.get("cards", []) if isinstance(res, dict) else []
    for c in cards:
        c["_batch_id"] = b["batch_id"]
        c["_pillar"] = b.get("pillar", "")
        c["_mode_kind"] = b["mode_kind"]
        c["_dyn_kind"] = b["dyn_kind"]
        c["_is_dynamic"] = b["mode_kind"] != "standard"
        c["_allow_spicy_adult"] = bool(b.get("allow_spicy_adult"))
    out_file.write_text(json.dumps({"batch_id": b["batch_id"], "cards": cards}, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED {b['batch_id']}: {len(cards)}")
    return {"batch_id": b["batch_id"], "count": len(cards)}


plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
batches = plan["batches"]
web_txt = load_web_inspirations_text()
n_waves = math.ceil(len(batches) / CONCURRENCY)
results = []
for w in range(n_waves):
    wave = batches[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Auto8h Gen Wave {w + 1}/{n_waves} ({len(wave)} Pro Writers)")
    wr = await parallel(wave, lambda b: run_batch(b, web_txt))
    results.extend(wr)

print(json.dumps({"run_id": RUN_ID, "batches": len(results), "total_raw": sum(x["count"] for x in results)}, indent=2))
