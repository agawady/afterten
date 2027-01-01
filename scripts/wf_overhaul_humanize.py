"""Phase 3: Neon XHigh (model='inherit') Deep Human-Voice & Clarity Overhaul.

Args:
  - pool: "t5" (100% of remaining Tier 5) or "t14" (all bloated/long/AI-slop Tier 1-4 cards)
  - start_chunk (optional int, 1-indexed)
  - end_chunk (optional int, inclusive)

For each card, Neon XHigh decides:
  - KEEP            : already crisp (<=14 AR words), crystal clear, unmistakably human, zero AI-slop
  - SHARPEN_REWRITE : great human spark buried under long/clumsy/metaphorical/mistranslated phrasing -> rewrite cleanly to 7-14 AR words + matching EN/NL/NL A2!
  - QUARANTINE      : un-human AI-slop, convoluted/meaningless, preachy sociology essay, weird/gross shock, or dull filler
"""

import json
import math
from pathlib import Path

ROOT = Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE = ROOT / "data" / "human_overhaul"
POOL = str(args.get("pool", "t5")).strip()
INPUT_PATH = BASE / f"audit_pool_{POOL}.json"
OUT_DIR = BASE / f"humanize_{POOL}"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 30 if POOL == "t5" else 35
CONCURRENCY = 10

SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "verdict": {"type": "string", "enum": ["KEEP", "SHARPEN_REWRITE", "QUARANTINE"]},
                    "quality_score": {"type": "integer"},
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
                },
                "required": ["id", "verdict", "quality_score"],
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
        "w_ar": len((c.get("text_ar") or "").split()),
        "adult": "spicy_adult" in (c.get("vibe_tags") or []),
        "dyn_mode": c.get("dynamic_mode", ""),
        "en": c["text_en"],
        "ar": c["text_ar"],
        "nl": c.get("text_nl", ""),
        "a2": c.get("text_nl_a2", ""),
        "fu_ar": c.get("follow_up_ar", ""),
        "tw_ar": c.get("twist_variant_ar", ""),
    }
    if c.get("dynamic_mode"):
        d["dyn_en"] = c.get("dynamic_text_en", "")
        d["dyn_ar"] = c.get("dynamic_text_ar", "")
        d["dyn_nl"] = c.get("dynamic_text_nl", "")
        d["dyn_a2"] = c.get("dynamic_text_nl_a2", "")
    if c.get("choice_prompt_en"):
        d["cp_en"] = c.get("choice_prompt_en", "")
        d["cp_ar"] = c.get("choice_prompt_ar", "")
        d["cp_nl"] = c.get("choice_prompt_nl", "")
        d["cp_a2"] = c.get("choice_prompt_nl_a2", "")
    return d


def build_prompt(cards: list[dict], chunk_no: int, total: int) -> str:
    payload = json.dumps([compact(c) for c in cards], ensure_ascii=False, indent=2)
    t5_note = (
        "\n- **TIER 5 CALIBRATION:** Players LOVE bold, crisp, witty, relatable 18+ or unfiltered questions (`7–14` words!) and HATE long moralizing sociology lectures (`حين... كم من... وكم من...`), forced poetic metaphors, or gross/weird shock (`dirty socks`, `orgies`, `sex toys breaking`). Keep real, human, sharp Tier 5 gems — shorten bloated ones ruthlessly or QUARANTINE un-human AI-slop!"
        if POOL == "t5"
        else "\n- **BLOATED T1–T4 CLEANUP:** Every card in this chunk was flagged for being TOO LONG (`16+` AR words / `19+` EN words) or having AI-essay structure (`حين... / ؛ / — / colon-metaphor`). Almost NONE of these should be `KEEP` as-is — either `SHARPEN_REWRITE` them down to **7–14 crystal-clear spoken Arabic words** (+ matching EN, NL, NL A2) OR `QUARANTINE` them if the premise is pure AI-slop!"
    )
    return f"""You are the Chief Human-Voice Editor for AfterTen executing a ruthless quality overhaul ({POOL.upper()} chunk {chunk_no}/{total}).
Real playtesting proved:
- **≤ 10 Arabic words → 84.6% UPVOTE**
- **11–14 Arabic words → 43.6% UPVOTE**
- **19–22 Arabic words → 80.2% DOWNVOTE**
- **23+ Arabic words → 100.0% DOWNVOTE!**

### REAL LOVED HUMAN EXAMPLES (MATCH THIS VOICE!):
- ✅ `أي اعتذار وصلك جعلك تغضب أكثر بدل أن يهدّئ خاطرك؟` (10 words)
- ✅ `إلى أي حد تتعمّد الغياب فقط لتختبر كم سيقلق أحدهم عليك؟` (11 words)
- ✅ `بعد الانتهاء مباشرة، هل أنت من عشاق الاحتضان أم من أبطال الهروب السريع؟` (13 words)
- ✅ `لو لاحظت أن شخصاً أذاك يتجه لغلطة كبيرة في عمله، هل تنبّهه؟` (12 words)
- ✅ `متى نمت مع شخص لم تكن تطيقه أصلاً، ولماذا أكملت الأمر؟` (11 words)
- ✅ `لو عدت للحياة كشبح مشاغب، من ستطارد وكيف ستزعجه؟` (9 words)

### REAL HATED AI-SLOP (FIX OR QUARANTINE!):
- ❌ `المشجعون يتمسكون بفرق خاسرة لعقود طويلة: أي حلم يحتضر ما زلت تهتف له بدافع الكبرياء؟` (colon-metaphor slop!)
- ❌ `بعد الثلاثين، كم من الأكل الصحي هو حب حقيقي للحياة، وكم منه مجرد مساومة وهمية مع جسم يعرف النهاية؟` (pretentious AI poetry!)
- ❌ `حين يتصدّر أحدهم دور المعيل الكريم في عائلته، كم من عطائه حبّ صافٍ وكم منه رغبة صامتة في امتلاك الكلمة العليا؟` (sociology essay!)
- ❌ `ما الإشارة البسيطة — الصمت المفاجئ، أو طي المنديل بهدوء، أو النظر للساعة — التي تكشف لأصدقائك المقربين أن بطاريتك الاجتماعية وصلت لعشرة بالمئة؟` (24-word em-dash list + English meme!)
{t5_note}

### STRICT RULES FOR EVERY CARD:
1. **`KEEP`**: ONLY if `text_ar` is ALREADY crisp (`<= 14` words), crystal-clear on first read, zero AI-slop/calques, and genuinely human & fun! Give calibrated human-taste `quality_score` (`88–97` — punchy human gems deserve `92–97`!).
2. **`SHARPEN_REWRITE`**: Has a genuinely good human spark, but is too long, vague, metaphorical, or awkwardly worded.
   - Rewrite `text_ar` to **7–14 crystal-clear, effortless spoken Arabic words** (ONE breath, zero `؛`, zero `— ... —`, zero `حين... كم من... وكم منه`, zero archaic words/calques, gender-neutral!).
   - Rewrite `text_en` to **7–16 crisp spoken English words** ending with `?`.
   - Rewrite `text_nl` (natural witty 10 PM spoken Dutch, `je/jij`) AND `text_nl_a2` (simple clear CEFR A2 Dutch) to match the tightened question cleanly!
   - If the card has `dyn_mode` (`predict1`/`vs2`/`spotlight2`/`rank3`) or `choice_prompt` (`cp_*`), preserve ALL `{{p1}}`/`{{p2}}`/`{{p3}}` placeholders accurately when tightening them (or omit `dynamic_text_*`/`choice_prompt_*` if they are already short & crisp). NEVER put `{{p1}}`/`{{p2}}`/`{{p3}}` inside base `text_*`!
   - Give calibrated `quality_score` (`89–96`).
3. **`QUARANTINE`**: Pure AI-slop, convoluted/meaningless premise, sociology essay with zero hangout fun, forced metaphor, cringe/gross/extreme (`orgies`, `dirty socks`, `body fluids`, `weird fetish drills`), or boring filler! Provide `quarantine_reason_code` + clear 1-sentence `judge_note` + honest `quality_score` (`< 80`).

### CARDS
{payload}

Do NOT call any file/shell tools. Return JSON via `finish`."""


async def run_chunk(item: tuple[int, list[dict]], total: int):
    idx, cards = item
    out_file = OUT_DIR / f"chunk_{idx:03d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("decisions", [])) >= len(cards) - 1:
                log(f"SKIP {POOL} chunk {idx:03d}: {len(ex['decisions'])}")
                return ex["decisions"]
        except Exception:
            pass
    res = await agent(build_prompt(cards, idx, total), schema=SCHEMA, role=f"Humanize {POOL.upper()} c{idx:03d}", model="inherit")
    decs = res.get("decisions", []) if isinstance(res, dict) else []
    out_file.write_text(json.dumps({"chunk": idx, "decisions": decs}, ensure_ascii=False, indent=2), encoding="utf-8")
    k = sum(1 for d in decs if d.get("verdict") == "KEEP")
    r = sum(1 for d in decs if d.get("verdict") == "SHARPEN_REWRITE")
    q = sum(1 for d in decs if d.get("verdict") == "QUARANTINE")
    log(f"SAVED {POOL} c{idx:03d}: keep={k} rewrite={r} quar={q}")
    return decs


cards = json.loads(INPUT_PATH.read_text(encoding="utf-8")).get("cards", [])
all_chunks = [(i + 1, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(math.ceil(len(cards) / CHUNK_SIZE))]
start_c = int(args.get("start_chunk", 1))
end_c = int(args.get("end_chunk", len(all_chunks)))
sel_chunks = [c for c in all_chunks if start_c <= c[0] <= end_c]

n_waves = math.ceil(len(sel_chunks) / CONCURRENCY)
totals = {"KEEP": 0, "SHARPEN_REWRITE": 0, "QUARANTINE": 0}
for w in range(n_waves):
    wave = sel_chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Phase 3 ({POOL.upper()}): Wave {w + 1}/{n_waves} (chunks {wave[0][0]}..{wave[-1][0]}, Neon XHigh)")
    res_lists = await parallel(wave, lambda it: run_chunk(it, len(all_chunks)))
    for lst in res_lists:
        for d in lst:
            vd = d.get("verdict", "")
            if vd in totals:
                totals[vd] += 1
    log(f"Wave {w + 1} done: cumulative={totals}")

print(json.dumps({"pool": POOL, "chunks_run": len(sel_chunks), "total_chunks": len(all_chunks), **totals}, indent=2))
