"""Reusable 2-stage low-score / weak-Arabic 4-language polish & ultra-strict quarantine workflow (model='pro' ONLY).

Reads:
  - args['run_id']
  - data/auto_cycles/<run_id>/polish_targets.json (120 lowest-scoring live cards)
Stage 1: Parallel Senior Polishers decide KEEP / IMPROVE (rewriting EN/AR/NL/NL A2) / FLAG_QUARANTINE
Stage 2: Independent Confirmation Judge reviews ONLY FLAG_QUARANTINE cards — RESCUE_IMPROVE whenever salvageable, CONFIRM_QUARANTINE ONLY when truly hopeless!
Writes:
  - data/auto_cycles/<run_id>/polish/stage1_<k>.json
  - data/auto_cycles/<run_id>/polish/stage2_quarantine.json
"""

import json
import math
from pathlib import Path

ROOT = Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
RUN_ID = str(args["run_id"]).strip()
RUN_DIR = ROOT / "data" / "auto_cycles" / RUN_ID
TARGETS_PATH = RUN_DIR / "polish_targets.json"
OUT_DIR = RUN_DIR / "polish"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 20
CONCURRENCY = 6

STAGE1_SCHEMA = {
    "type": "object",
    "properties": {
        "actions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "action": {"type": "string", "enum": ["KEEP", "IMPROVE", "FLAG_QUARANTINE"]},
                    "issue_type": {"type": "string"},
                    "reason": {"type": "string"},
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
                    "playtest_engagement_score": {"type": "integer"},
                    "originality_score": {"type": "integer"},
                    "translation_quality_score": {"type": "integer"},
                    "arabic_naturalness_score": {"type": "integer"},
                },
                "required": ["id", "action", "reason"],
            },
        }
    },
    "required": ["actions"],
}

STAGE2_SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "verdict": {"type": "string", "enum": ["RESCUE_IMPROVE", "CONFIRM_QUARANTINE"]},
                    "quarantine_reason_code": {
                        "type": "string",
                        "enum": [
                            "loaded_or_unrelatable",
                            "boring_hr_or_flat",
                            "reddit_meme_or_us_niche",
                            "cringe_weird_filler",
                            "awkward_room_killer",
                            "low_effort_or_gross_shock",
                            "lost_in_arabic_translation",
                        ],
                    },
                    "stage2_judge_note": {"type": "string"},
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "text_nl": {"type": "string"},
                    "text_nl_a2": {"type": "string"},
                    "follow_up_ar": {"type": "string"},
                    "follow_up_nl": {"type": "string"},
                    "follow_up_nl_a2": {"type": "string"},
                    "twist_variant_ar": {"type": "string"},
                    "twist_variant_nl": {"type": "string"},
                    "twist_variant_nl_a2": {"type": "string"},
                    "quality_score": {"type": "integer"},
                    "arabic_naturalness_score": {"type": "integer"},
                    "translation_quality_score": {"type": "integer"},
                },
                "required": ["id", "verdict", "stage2_judge_note"],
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
        "q": c["quality_score"],
        "ar_nat": c["arabic_naturalness_score"],
        "orig": c["originality_score"],
        "dyn_mode": c.get("dynamic_mode", ""),
        "text_en": c["text_en"],
        "text_ar": c["text_ar"],
        "text_nl": c.get("text_nl", ""),
        "text_nl_a2": c.get("text_nl_a2", ""),
        "follow_up_en": c.get("follow_up_en", ""),
        "follow_up_ar": c.get("follow_up_ar", ""),
        "follow_up_nl": c.get("follow_up_nl", ""),
        "follow_up_nl_a2": c.get("follow_up_nl_a2", ""),
        "twist_variant_en": c.get("twist_variant_en", ""),
        "twist_variant_ar": c.get("twist_variant_ar", ""),
        "twist_variant_nl": c.get("twist_variant_nl", ""),
        "twist_variant_nl_a2": c.get("twist_variant_nl_a2", ""),
    }
    if c.get("dynamic_mode"):
        d["dynamic_text_en"] = c.get("dynamic_text_en", "")
        d["dynamic_text_ar"] = c.get("dynamic_text_ar", "")
        d["dynamic_text_nl"] = c.get("dynamic_text_nl", "")
        d["dynamic_text_nl_a2"] = c.get("dynamic_text_nl_a2", "")
    if c.get("choice_prompt_en"):
        d["choice_prompt_en"] = c.get("choice_prompt_en", "")
        d["choice_prompt_ar"] = c.get("choice_prompt_ar", "")
        d["choice_prompt_nl"] = c.get("choice_prompt_nl", "")
        d["choice_prompt_nl_a2"] = c.get("choice_prompt_nl_a2", "")
    return d


def build_stage1_prompt(cards: list[dict], chunk_no: int, total_chunks: int) -> str:
    payload = json.dumps([compact(c) for c in cards], ensure_ascii=False, indent=2)
    return f"""You are a Senior Multilingual Editor upgrading AfterTen's **lowest-scoring / weakest-Arabic live questions** (chunk {chunk_no}/{total_chunks}) across ALL 4 languages (`en`, `ar`, `nl`, `nl_a2`).

For EACH card choose ONE action:
1. **`IMPROVE`** (preferred whenever the core spark is good!): Rewrite stiff Arabic into effortless spoken Light Modern Standard Arabic (`الفصحى الخفيفة العصرية` — zero calques, zero archaic words, gender-neutral), trim over-detailed English (`10–26` words ending with `?`), fix any English calques or `de`/`het` slips in `nl`, simplify B1/B2 words in `nl_a2` to true CEFR A2 without losing soul, and preserve ALL `{{p1}}`/`{{p2}}`/`{{p3}}` placeholders exactly! Provide honest updated integer scores (e.g. `quality_score` 87–95).
2. **`KEEP`**: Only if all 4 languages are already warm, crisp, natural, and genuinely fun.
3. **`FLAG_QUARANTINE`** (use sparingly — ONLY when truly unsalvageable / مفيش منها رجا!): e.g. broken nonsense, cringe forced-weird WikiHow filler, hyper-niche US/Reddit trivia, boring HR filler, or gross/creepy premise with zero real hangout spark.

### CARDS
{payload}

Do NOT call any file/shell tools. Return JSON via `finish`."""


def build_stage2_prompt(flagged: list[dict]) -> str:
    payload = json.dumps(flagged, ensure_ascii=False, indent=2)
    return f"""You are the Independent Stage 2 Chief Quality Judge for AfterTen.
Another editor flagged these live cards as potentially unsalvageable (`FLAG_QUARANTINE`).

**YOUR BIAS IS TO SAVE GOOD CARDS!** We never delete a question unless it is truly hopeless (*مفيش منها رجا*).
- If the card can be saved with a smarter, cleaner rewrite in `en`/`ar`/`nl`/`nl_a2`: choose **`RESCUE_IMPROVE`** and supply the polished rewrite + updated scores!
- ONLY if the core premise itself is genuinely dead, cringe, Reddit/US-only niche, boring HR filler, or unfixably awkward: choose **`CONFIRM_QUARANTINE`**, pick the best `quarantine_reason_code`, and write a clear 1-sentence `stage2_judge_note`.

### FLAGGED CARDS
{payload}

Do NOT call any file/shell tools. Return JSON via `finish`."""


async def run_s1_chunk(item: tuple[int, list[dict]], total_chunks: int):
    chunk_no, cards = item
    out_file = OUT_DIR / f"stage1_{chunk_no:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("actions", [])) >= len(cards):
                log(f"SKIP polish s1_{chunk_no:02d}: {len(ex['actions'])}")
                return ex["actions"]
        except Exception:
            pass
    res = await agent(build_stage1_prompt(cards, chunk_no, total_chunks), schema=STAGE1_SCHEMA, role=f"Auto8h Polish s1_{chunk_no:02d}", model="pro")
    actions = res.get("actions", []) if isinstance(res, dict) else []
    out_file.write_text(json.dumps({"chunk": chunk_no, "actions": actions}, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED polish s1_{chunk_no:02d}: {len(actions)}")
    return actions


targets = json.loads(TARGETS_PATH.read_text(encoding="utf-8")).get("cards", [])
target_map = {c["id"]: c for c in targets}
chunks = [(i + 1, targets[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(math.ceil(len(targets) / CHUNK_SIZE))]
n_waves = math.ceil(len(chunks) / CONCURRENCY)
all_actions = []
for w in range(n_waves):
    wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Auto8h Polish Stage 1 Wave {w + 1}/{n_waves} ({len(wave)} Pro Polishers)")
    res_lists = await parallel(wave, lambda it: run_s1_chunk(it, len(chunks)))
    for lst in res_lists:
        all_actions.extend(lst)

flagged = []
for a in all_actions:
    if a.get("action") == "FLAG_QUARANTINE" and a.get("id") in target_map:
        flagged.append({"card": compact(target_map[a["id"]]), "stage1_reason": a.get("reason", ""), "stage1_issue": a.get("issue_type", "")})

s2_out = OUT_DIR / "stage2_quarantine.json"
s2_decisions = []
if flagged:
    phase(f"Auto8h Polish Stage 2 Confirmation Judge ({len(flagged)} flagged cards)")
    res2 = await agent(build_stage2_prompt(flagged), schema=STAGE2_SCHEMA, role="Auto8h Stage 2 Quarantine Judge", model="pro")
    s2_decisions = res2.get("decisions", []) if isinstance(res2, dict) else []
s2_out.write_text(json.dumps({"run_id": RUN_ID, "flagged_count": len(flagged), "decisions": s2_decisions}, ensure_ascii=False, indent=2), encoding="utf-8")

print(json.dumps({
    "run_id": RUN_ID,
    "audited": len(targets),
    "s1_improve": sum(1 for a in all_actions if a.get("action") == "IMPROVE"),
    "s1_keep": sum(1 for a in all_actions if a.get("action") == "KEEP"),
    "s1_flagged": len(flagged),
    "s2_rescued": sum(1 for d in s2_decisions if d.get("verdict") == "RESCUE_IMPROVE"),
    "s2_confirmed_quarantine": sum(1 for d in s2_decisions if d.get("verdict") == "CONFIRM_QUARANTINE"),
}, indent=2))
