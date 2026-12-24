"""Strict >=92 model='pro' editorial, anti-cliché, anti-silly & spoken-Arabic gate for Wave 13k."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "topup_13k"
INPUT_PATH = BASE_DIR / "deduped_13k.json"
OUT_DIR = BASE_DIR / "critique"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 50
CONCURRENCY = 10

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


def build_prompt(cid: int, total_chunks: int, items: list[dict]) -> str:
    compact = [
        {
            "idx": c["_idx"],
            "tier": c["boundary_tier"].replace("tier_", "T")[:2],
            "cat": c["primary_category"],
            "pillar": c.get("_pillar", ""),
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
    return f"""You are the Final Editor-in-Chief & Native Arabic Director reviewing chunk {cid}/{total_chunks} ({len(items)} cards) of AfterTen's Wave 13k (Player-Familiarity `predict1`, Mutual Reads, & Non-Cliché Philosophical/Internet Dilemmas).
Our live repo averages **89.01/100** — Wave 13k MUST sit clearly **ABOVE** average with a strict **>= 92/100** bar and effortless spoken Arabic (`الفصحى الخفيفة العصرية`)!

- `REJECT` anything merely "fine" (80–91), cliché (textbook Trolley Problem / Ship of Theseus / Schrödinger), overly academic/jargony, boring, HR, WikiHow-weird, Reddit/US-niche, overly dramatic/unrelatable, cruel, crude, or awkwardly translated!
- `POLISH` genuine winners into effortless spoken Arabic (zero literal English idioms/calques/archaic words!) and razor-sharp English.
  - If `dyn_mode == "predict1"`: KEEP exact `{ "{p1}" }` ONLY (**NO `{ "{p2}" }`, NO `{ "{p3}" }`**) in BOTH `dynamic_text_en` & `dynamic_text_ar`. Ensure smooth, gender-neutral Arabic when any player name like `حسن` or `سارة` replaces `{ "{p1}" }`! ZERO placeholders in `text_en`/`text_ar`/`fu_ar`/`tw_ar`.
  - If `dyn_mode` is `vs2`/`spotlight2`/`rank3`: keep exact `{ "{p1}" }`, `{ "{p2}" }` (and `{ "{p3}" }` for `rank3`) in `dynamic_text_en`/`ar`, write `و{ "{p2}" }` with no space after `و`, ZERO placeholders in `text_en`/`text_ar`/`fu_ar`/`tw_ar`.
- `APPROVE` ONLY if already 92–99/100 in both languages with genuine 10 PM hangout spark!

STRICT Passing bar:
- `quality_score >= 92`
- `playtest_engagement_score >= 90`
- `originality_score >= 88`
- `translation_quality_score >= 94`
- `arabic_naturalness_score >= 94`

Do NOT call file/shell tools. Return JSON via `finish`.

CARDS:
{json.dumps(compact, ensure_ascii=False)}"""


async def run_chunk(item: tuple[int, int, list[dict]]):
    cid, total_chunks, chunk_cards = item
    out_file = OUT_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("decisions", [])) == len(chunk_cards):
                log(f"SKIP 13k critic {cid:02d}/{total_chunks}")
                return ex
        except Exception:
            pass
    res = await agent(build_prompt(cid, total_chunks, chunk_cards), schema=SCHEMA, role=f"13k Critic {cid:02d}", model="pro")
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "expected": len(chunk_cards), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED 13k critic {cid:02d}/{total_chunks}: A={sum(d.get('verdict')=='APPROVE' for d in decisions)}, P={sum(d.get('verdict')=='POLISH' for d in decisions)}, R={sum(d.get('verdict')=='REJECT' for d in decisions)}")
    return payload


data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
cards = data["cards"]
n_chunks = math.ceil(len(cards) / CHUNK_SIZE)
chunks = [(i + 1, n_chunks, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Critiquing {len(cards)} deduped 13k cards -> {n_chunks} chunks (concurrency={CONCURRENCY})")

n_waves = math.ceil(n_chunks / CONCURRENCY)
all_res = []
for w in range(n_waves):
    wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"13k Critic Wave {w + 1}/{n_waves} ({len(wave)} Pro Editors)")
    wr = await parallel(wave, run_chunk)
    all_res.extend(wr)

all_d = [d for r in all_res for d in r.get("decisions", [])]
print(json.dumps({
    "reviewed": len(all_d),
    "approve": sum(d.get("verdict") == "APPROVE" for d in all_d),
    "polish": sum(d.get("verdict") == "POLISH" for d in all_d),
    "reject": sum(d.get("verdict") == "REJECT" for d in all_d),
}, indent=2))
