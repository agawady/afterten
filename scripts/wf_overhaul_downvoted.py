"""Phase 1: Ruthless Neon XHigh (model='inherit') triage of all 171 user-downvoted live cards.

Decides per card:
  - QUARANTINE (default for bloated AI sociology essays, unclear/mistranslated Arabic, forced metaphors, weird/gross extremes, boring filler)
  - SHARPEN_REWRITE (ONLY if the core human idea is genuinely awesome and can be rescued into 7-13 crisp spoken words across all 4 languages!)
"""

import json
import math
from pathlib import Path

ROOT = Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE = ROOT / "data" / "human_overhaul"
TARGETS_PATH = BASE / "downvoted_targets.json"
OUT_DIR = BASE / "downvoted_verdicts"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 25
CONCURRENCY = 8

SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "verdict": {"type": "string", "enum": ["QUARANTINE", "SHARPEN_REWRITE"]},
                    "quarantine_reason_code": {
                        "type": "string",
                        "enum": [
                            "ai_slop_verbose_essay",
                            "unclear_or_awkward_arabic",
                            "loaded_or_unrelatable",
                            "boring_hr_or_flat",
                            "cringe_weird_filler",
                            "low_effort_or_gross_shock",
                            "awkward_room_killer",
                            "reddit_meme_or_us_niche",
                        ],
                    },
                    "judge_note": {"type": "string"},
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "text_nl": {"type": "string"},
                    "text_nl_a2": {"type": "string"},
                    "follow_up_en": {"type": "string"},
                    "follow_up_ar": {"type": "string"},
                    "follow_up_nl": {"type": "string"},
                    "follow_up_nl_a2": {"type": "string"},
                    "twist_variant_en": {"type": "string"},
                    "twist_variant_ar": {"type": "string"},
                    "twist_variant_nl": {"type": "string"},
                    "twist_variant_nl_a2": {"type": "string"},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "dynamic_text_nl": {"type": "string"},
                    "dynamic_text_nl_a2": {"type": "string"},
                    "choice_prompt_en": {"type": "string"},
                    "choice_prompt_ar": {"type": "string"},
                    "choice_prompt_nl": {"type": "string"},
                    "choice_prompt_nl_a2": {"type": "string"},
                    "quality_score": {"type": "integer"},
                },
                "required": ["id", "verdict", "judge_note"],
            },
        }
    },
    "required": ["decisions"],
}


def compact(c: dict) -> dict:
    d = {
        "id": c["id"],
        "tier": c["boundary_tier"],
        "cat": c["primary_category"],
        "wave": c.get("wave_id", ""),
        "q": c["quality_score"],
        "down_reasons": c.get("down_reasons", []),
        "dyn_mode": c.get("dynamic_mode", ""),
        "en": c["text_en"],
        "ar": c["text_ar"],
        "nl": c.get("text_nl", ""),
        "a2": c.get("text_nl_a2", ""),
    }
    if c.get("dynamic_mode"):
        d["dyn_en"] = c.get("dynamic_text_en", "")
        d["dyn_ar"] = c.get("dynamic_text_ar", "")
    if c.get("choice_prompt_en"):
        d["cp_en"] = c.get("choice_prompt_en", "")
        d["cp_ar"] = c.get("choice_prompt_ar", "")
    return d


def build_prompt(cards: list[dict], chunk_no: int, total: int) -> str:
    payload = json.dumps([compact(c) for c in cards], ensure_ascii=False, indent=2)
    return f"""You are the Chief Human-Taste Editor for AfterTen triaging REAL user-downvoted cards (chunk {chunk_no}/{total}).
Every single card below was explicitly DOWNVOTED (👎) by the founder during a real hangout session!

### WHAT THE USER LOVED (UPVOTED) vs HATED (DOWNVOTED):
- **LOVED (65–85% UP):** Crisp, 1-breath, unmistakable human questions (7–14 Arabic words):
  - ✅ `أي اعتذار وصلك جعلك تغضب أكثر بدل أن يهدّئ خاطرك؟`
  - ✅ `إلى أي حد تتعمّد الغياب فقط لتختبر كم سيقلق أحدهم عليك؟`
  - ✅ `بعد الانتهاء مباشرة، هل أنت من عشاق الاحتضان أم من أبطال الهروب السريع؟`
  - ✅ `لو لاحظت أن شخصاً أذاك يتجه لغلطة كبيرة في عمله، هل تنبّهه؟`
  - ✅ `متى نمت مع شخص لم تكن تطيقه أصلاً، ولماذا أكملت الأمر؟`
- **HATED (80–100% DOWN):**
  - ❌ Long AI sociology lectures (`حين يتصدّر أحدهم... كم من عطائه حب صافٍ وكم منه...`)
  - ❌ Pretentious poetry / forced metaphors (`بعد الثلاثين، كم من الأكل الصحي... مساومة وهمية مع جسم يعرف النهاية`)
  - ❌ Unclear, convoluted, or literally translated Arabic you have to read twice
  - ❌ Weird/gross/extreme 18+ (`بيع جواربك المتسخة`, `حفلة جنس جماعي`, `لعبتك الجنسية تتوقف`, `التقبيل بعد الجنس الفموي`)

### YOUR STRICT RULE FOR THESE 171 DOWNVOTED CARDS:
- **DEFAULT TO `QUARANTINE`** (expect ~75–88% quarantined!). If it is an AI sociology essay, vague/nonsensical, clumsy Arabic, forced metaphor, over-detailed scenario, gross/weird extreme, or flat filler → choose `QUARANTINE`, set `quarantine_reason_code`, and write a 1-sentence `judge_note`.
- Choose **`SHARPEN_REWRITE` ONLY** (~12–25%) when there is an unmistakably brilliant, relatable 10 PM hangout spark trapped inside clunky/long wording. Rewrite it into **ONE razor-sharp spoken question (7–13 Arabic words, 7–15 EN words)** + matching natural Dutch (`nl`) + true CEFR A2 Dutch (`nl_a2`) + concise `follow_up` & `twist_variant` in all 4 languages! Preserve ALL `{{p1}}`/`{{p2}}`/`{{p3}}` placeholders if present. Give honest calibrated `quality_score` (89–95).

### DOWNVOTED CARDS
{payload}

Do NOT call any file/shell tools. Return JSON via `finish`."""


async def run_chunk(item: tuple[int, list[dict]], total: int):
    idx, cards = item
    out_file = OUT_DIR / f"chunk_{idx:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("decisions", [])) >= len(cards):
                log(f"SKIP downvoted chunk {idx}: {len(ex['decisions'])}")
                return ex["decisions"]
        except Exception:
            pass
    res = await agent(build_prompt(cards, idx, total), schema=SCHEMA, role=f"Downvoted Triage c{idx:02d}", model="inherit")
    decs = res.get("decisions", []) if isinstance(res, dict) else []
    out_file.write_text(json.dumps({"chunk": idx, "decisions": decs}, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED downvoted chunk {idx}: {len(decs)}")
    return decs


cards = json.loads(TARGETS_PATH.read_text(encoding="utf-8")).get("cards", [])
chunks = [(i + 1, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(math.ceil(len(cards) / CHUNK_SIZE))]
phase(f"Phase 1: Neon XHigh Triage of {len(cards)} Downvoted Cards ({len(chunks)} chunks)")
res_lists = await parallel(chunks, lambda it: run_chunk(it, len(chunks)))
all_decs = [d for sub in res_lists for d in sub]

print(json.dumps({
    "total": len(all_decs),
    "quarantine": sum(1 for d in all_decs if d.get("verdict") == "QUARANTINE"),
    "sharpen_rewrite": sum(1 for d in all_decs if d.get("verdict") == "SHARPEN_REWRITE"),
}, indent=2))
