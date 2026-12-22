"""Strict >=91 Pro critique gate for Round 2 high-yield 9k refill."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "topup_9k_r2"
INPUT_PATH = BASE_DIR / "deduped_r2.json"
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
                    "text_en": {"type": "string"}, "text_ar": {"type": "string"},
                    "dynamic_text_en": {"type": "string"}, "dynamic_text_ar": {"type": "string"},
                    "follow_up_ar": {"type": "string"}, "twist_variant_ar": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["idx", "verdict", "quality_score", "playtest_engagement_score", "originality_score", "translation_quality_score", "arabic_naturalness_score", "reason"],
            },
        }
    },
    "required": ["decisions"],
}


def build_prompt(cid: int, items: list[dict]) -> str:
    compact = [
        {"idx": c["_idx"], "tier": c["boundary_tier"].replace("tier_", "T")[:2], "cat": c["primary_category"], "dyn_mode": c.get("dynamic_mode", ""), "dyn_en": c.get("dynamic_text_en", ""), "dyn_ar": c.get("dynamic_text_ar", ""), "en": c["text_en"], "ar": c["text_ar"], "fu_ar": c["follow_up_ar"], "tw_ar": c["twist_variant_ar"]}
        for c in items
    ]
    return f"""You are the Final Editor-in-Chief & Native Arabic Director reviewing Round 2 chunk #{cid} ({len(items)} cards).
Mandate: **ZERO quality compromise — pass ONLY genuine >= 91/100 cards with effortless spoken Arabic (`الفصحى الخفيفة العصرية`).**

- `REJECT` anything boring, cliché, HR, WikiHow-weird, Reddit/US-only, overly dramatic/unrelatable, mean, or < 91/100.
- `POLISH` great ideas to effortless spoken Arabic (no translated English idioms!) and crisp English. Keep exact `{ "{p1}" }`, `{ "{p2}" }` (and `{ "{p3}" }` for `rank3`) in `dynamic_text_en`/`ar` when `dyn_mode` is non-empty, NO placeholders in `text_en`/`text_ar`/`fu_ar`/`tw_ar`, and write `و{ "{p2}" }` with no space after `و`.
- `APPROVE` only if already 92–99/100.

Passing bar: `quality_score >= 91`, `playtest_engagement_score >= 89`, `originality_score >= 87`, `translation_quality_score >= 93`, `arabic_naturalness_score >= 93`.
Do NOT call file/shell tools. Return JSON via `finish`.

CARDS:
{json.dumps(compact, ensure_ascii=False)}"""


async def run_chunk(item: tuple[int, list[dict]]):
    cid, chunk_cards = item
    out_file = OUT_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("decisions", [])) == len(chunk_cards):
                log(f"SKIP r2 critic {cid:02d}")
                return ex
        except Exception:
            pass
    res = await agent(build_prompt(cid, chunk_cards), schema=SCHEMA, role=f"R2 Critic {cid:02d}", model="pro")
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "expected": len(chunk_cards), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED r2 critic {cid:02d}: A={sum(d.get('verdict')=='APPROVE' for d in decisions)}, P={sum(d.get('verdict')=='POLISH' for d in decisions)}, R={sum(d.get('verdict')=='REJECT' for d in decisions)}")
    return payload


data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
cards = data["cards"]
n_chunks = math.ceil(len(cards) / CHUNK_SIZE)
chunks = [(i + 1, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
phase(f"Round 2 Strict Pro Critique ({n_chunks} Chunks)")
res_all = await parallel(chunks, run_chunk)
all_d = [d for r in res_all for d in r.get("decisions", [])]
print(json.dumps({
    "reviewed": len(all_d),
    "approve": sum(d.get("verdict") == "APPROVE" for d in all_d),
    "polish": sum(d.get("verdict") == "POLISH" for d in all_d),
    "reject": sum(d.get("verdict") == "REJECT" for d in all_d),
}, indent=2))
