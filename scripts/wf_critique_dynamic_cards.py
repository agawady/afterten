"""Ruthless anti-silly + natural spoken Arabic model='pro' critic gate on new dynamic player-name cards."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "dynamic_expansion"
INPUT_PATH = BASE_DIR / "deduped_dynamic.json"
OUT_DIR = BASE_DIR / "critique"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 45

SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "idx": {"type": "integer"},
                    "verdict": {"type": "string", "enum": ["APPROVE", "POLISH", "REJECT"]},
                    "quality_score": {"type": "integer"},
                    "playtest_engagement_score": {"type": "integer"},
                    "originality_score": {"type": "integer"},
                    "translation_quality_score": {"type": "integer"},
                    "arabic_naturalness_score": {"type": "integer"},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "follow_up_ar": {"type": "string"},
                    "twist_variant_ar": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": [
                    "idx", "verdict", "quality_score", "playtest_engagement_score",
                    "originality_score", "translation_quality_score", "arabic_naturalness_score", "reason",
                ],
            },
        }
    },
    "required": ["decisions"],
}


def build_prompt(cid: int, items: list[dict]) -> str:
    compact = [
        {
            "idx": c["_idx"],
            "tier": c["boundary_tier"].replace("tier_", "T")[:2],
            "mode": c["dynamic_mode"],
            "dyn_en": c["dynamic_text_en"],
            "dyn_ar": c["dynamic_text_ar"],
            "en": c["text_en"],
            "ar": c["text_ar"],
            "fu_ar": c["follow_up_ar"],
            "tw_ar": c["twist_variant_ar"],
        }
        for c in items
    ]
    cards_json = json.dumps(compact, ensure_ascii=False)
    return f"""You are the Final Quality & Anti-Silly Gatekeeper for AfterTen's NEW **DYNAMIC PLAYER-NAME CARDS** (chunk #{cid}, {len(items)} cards).

Our user's explicit mandate: **QUALITY IS #1 — NEVER let silly/cringe/WikiHow/Reddit-only/mean/stiff-Arabic cards sneak back in!**

For EVERY `idx`, return `APPROVE`, `POLISH`, or `REJECT`:
- **`REJECT`** if the card is ANY of:
  1. WikiHow forced-weirdness or childish filler
  2. Reddit / TikTok / US-only trope that falls flat in Arabic rooms
  3. Corporate HR / Zoom icebreaker
  4. Cruel, mean, body-shaming, money-shaming, or genuinely embarrassing when aimed at a real friend's name!
  5. Overly dramatic/unrelatable premise where normal friends say "huh?"
  6. Weak/boring/repetitive question below 90/100!
- **`POLISH`** if the core idea is GREAT and funny/warm/bold, but Arabic sounds translated/literary/stiff OR EN can be punchier! Rewrite ONLY the improved fields (`dynamic_text_en`, `dynamic_text_ar`, `text_en`, `text_ar`, `follow_up_ar`, `twist_variant_ar`). Keep EXACT `{ "{p1}" }`, `{ "{p2}" }` (and `{ "{p3}" }` for `rank3`) placeholders in `dynamic_text_en` & `dynamic_text_ar`, NO placeholders in `text_en`/`text_ar`/`fu_ar`/`tw_ar`! Use `و{ "{p2}" }` with no space after `و`.
- **`APPROVE`** if already a 92–99/100 laugh-out-loud or goosebump-worthy card with effortless spoken Arabic (`الفصحى الخفيفة العصرية`)!

Honest scoring for `APPROVE`/`POLISH`:
`quality_score >= 90`, `playtest_engagement_score >= 88`, `originality_score >= 86`, `translation_quality_score >= 92`, `arabic_naturalness_score >= 92`.

Do NOT call any file/shell tools. Return JSON via `finish`.

CARDS:
{cards_json}"""


async def run_chunk(item: tuple[int, list[dict]]):
    cid, chunk_cards = item
    out_file = OUT_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("decisions", [])) == len(chunk_cards):
                log(f"SKIP dyn critic {cid:02d}")
                return ex
        except Exception:
            pass
    res = await agent(build_prompt(cid, chunk_cards), schema=SCHEMA, role=f"Dyn Critic {cid:02d}", model="pro")
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "expected": len(chunk_cards), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    a = sum(1 for d in decisions if d.get("verdict") == "APPROVE")
    p = sum(1 for d in decisions if d.get("verdict") == "POLISH")
    r = sum(1 for d in decisions if d.get("verdict") == "REJECT")
    log(f"SAVED dyn critic {cid:02d}: A={a}, P={p}, R={r}")
    return payload


data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
cards = data["cards"]
n_chunks = math.ceil(len(cards) / CHUNK_SIZE)
chunks = [(i + 1, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Critiquing {len(cards)} deduped dynamic cards -> {n_chunks} chunks")

phase("Ruthless Anti-Silly & Arabic Pro Critique Gate")
res_all = await parallel(chunks, run_chunk)
all_d = [d for r in res_all for d in r.get("decisions", [])]
print(json.dumps({
    "reviewed": len(all_d),
    "approve": sum(1 for d in all_d if d.get("verdict") == "APPROVE"),
    "polish": sum(1 for d in all_d if d.get("verdict") == "POLISH"),
    "reject": sum(1 for d in all_d if d.get("verdict") == "REJECT"),
}, indent=2))
