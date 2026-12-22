"""Strict model='pro' editorial, anti-silly & natural spoken Arabic gate (>= 91/100 bar) for 9k elite top-up."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "topup_9k"
INPUT_PATH = BASE_DIR / "deduped_9k.json"
OUT_DIR = BASE_DIR / "critique"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 48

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
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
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
            "cat": c["primary_category"],
            "dyn_mode": c.get("dynamic_mode", ""),
            "dyn_en": c.get("dynamic_text_en", ""),
            "dyn_ar": c.get("dynamic_text_ar", ""),
            "en": c["text_en"],
            "ar": c["text_ar"],
            "fu_ar": c["follow_up_ar"],
            "tw_ar": c["twist_variant_ar"],
        }
        for c in items
    ]
    cards_json = json.dumps(compact, ensure_ascii=False)
    return f"""You are the Final Editor-in-Chief & Native Arabic Director reviewing chunk #{cid} ({len(items)} cards) of our 9,000-question elite top-up for AfterTen.

The user explicitly told us: **"If you can't reach 9,000 with genuinely high-quality cards, DO NOT hit 9,000! Zero compromise on quality."**

For EVERY `idx`, return `APPROVE`, `POLISH`, or `REJECT`:
- **`REJECT`** ruthlessly if a card is boring, corporate HR, WikiHow-weird, Reddit/US-only meme, overly dramatic/unrelatable, cliché, dry trivia, mean, OR below `91/100`!
- **`POLISH`** if the concept is a genuine winner, elevating Arabic into effortless spoken Light MSA (`الفصحى الخفيفة العصرية` — zero translated English metaphors like "fine print"/"switched off", zero calques/archaic words!) and tightening English if needed. If `dyn_mode` is non-empty, keep exact `{ "{p1}" }`, `{ "{p2}" }` (and `{ "{p3}" }` for `rank3`) in `dynamic_text_en`/`ar`, NO placeholders in `text_en`/`text_ar`/`fu_ar`/`tw_ar`! Use `و{ "{p2}" }` with no space after `و`.
- **`APPROVE`** ONLY if already a 92–99/100 knockout in both English and natural spoken Arabic!

Strict passing bar for `APPROVE`/`POLISH`:
`quality_score >= 91`, `playtest_engagement_score >= 89`, `originality_score >= 87`, `translation_quality_score >= 93`, `arabic_naturalness_score >= 93`.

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
                log(f"SKIP 9k critic {cid:02d}")
                return ex
        except Exception:
            pass
    res = await agent(build_prompt(cid, chunk_cards), schema=SCHEMA, role=f"9k Critic {cid:02d}", model="pro")
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "expected": len(chunk_cards), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    a = sum(1 for d in decisions if d.get("verdict") == "APPROVE")
    p = sum(1 for d in decisions if d.get("verdict") == "POLISH")
    r = sum(1 for d in decisions if d.get("verdict") == "REJECT")
    log(f"SAVED 9k critic {cid:02d}: A={a}, P={p}, R={r}")
    return payload


data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
cards = data["cards"]
n_chunks = math.ceil(len(cards) / CHUNK_SIZE)
chunks = [(i + 1, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Critiquing {len(cards)} deduped 9k cards -> {n_chunks} chunks")

half = math.ceil(len(chunks) / 2)
phase("9k Critic Wave 1")
r1 = await parallel(chunks[:half], run_chunk)
phase("9k Critic Wave 2")
r2 = await parallel(chunks[half:], run_chunk)

all_d = [d for r in (r1 + r2) for d in r.get("decisions", [])]
print(json.dumps({
    "reviewed": len(all_d),
    "approve": sum(1 for d in all_d if d.get("verdict") == "APPROVE"),
    "polish": sum(1 for d in all_d if d.get("verdict") == "POLISH"),
    "reject": sum(1 for d in all_d if d.get("verdict") == "REJECT"),
}, indent=2))
