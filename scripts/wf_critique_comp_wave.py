"""Independent model='pro' double-check critics for Competition Wave triple-mode cards (>= 92/100 bar)."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "comp_wave"
DEDUPED_PATH = BASE_DIR / "deduped_comp.json"
OUT_DIR = BASE_DIR / "critique"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 35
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
                    "choice_balance_score": {"type": "integer"},
                    "arabic_naturalness_score": {"type": "integer"},
                    "translation_quality_score": {"type": "integer"},
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "choice_prompt_en": {"type": "string"},
                    "choice_prompt_ar": {"type": "string"},
                    "choice_options_en": {"type": "array", "items": {"type": "string"}},
                    "choice_options_ar": {"type": "array", "items": {"type": "string"}},
                    "follow_up_ar": {"type": "string"},
                    "twist_variant_ar": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": [
                    "idx", "verdict", "quality_score", "choice_balance_score",
                    "arabic_naturalness_score", "translation_quality_score", "reason",
                ],
            },
        }
    },
    "required": ["decisions"],
}


def build_prompt(cid: int, total_chunks: int, items: list[dict]) -> str:
    compact = [
        {
            "idx": x["_idx"],
            "tier": x["boundary_tier"].replace("tier_", "T")[:2],
            "cat": x["primary_category"],
            "pillar": x.get("_pillar", ""),
            "en": x["text_en"],
            "ar": x["text_ar"],
            "dyn_en": x["dynamic_text_en"],
            "dyn_ar": x["dynamic_text_ar"],
            "cp_en": x["choice_prompt_en"],
            "cp_ar": x["choice_prompt_ar"],
            "co_en": x["choice_options_en"],
            "co_ar": x["choice_options_ar"],
            "fu_ar": x["follow_up_ar"],
            "tw_ar": x["twist_variant_ar"],
        }
        for x in items
    ]
    return f"""You are the Final Editor-in-Chief & Native Arabic Director auditing chunk {cid}/{total_chunks} ({len(items)} triple-mode cards) for AfterTen's **"Who Knows Who Best?" Competition Mode**!

Mandate: **ZERO quality compromise — pass ONLY genuinely hilarious, sharp, balanced, natural `>= 92/100` cards!**
- `REJECT` if: boring/generic, too niche/Reddit-weird, sexually explicit, unbalanced/obvious "good guy vs villain" choices, lazy filler options (`Other`, `It depends`, `Both`, `غير ذلك`), stiff translated Arabic, repetitive phrasing, or scores below threshold.
- `POLISH` great concepts to tighten punchy options (`2–4` matched EN/AR items, 2–9 words each, mutually exclusive & tempting!), sharpen concise EN/AR prompts, and make Arabic effortless spoken Light MSA (`الفصحى الخفيفة العصرية`, **gender-neutral** for ANY name like `حسن` or `سارة`).
  - Only supply fields you actually changed; keep `{ "{p1}" }` ONLY inside `dynamic_text_*` and `choice_prompt_*` (NEVER in `text_*`, `follow_up_*`, `twist_variant_*`, or `choice_options_*`; ZERO `{ "{p2}" }`/`{ "{p3}" }` anywhere!).
- `APPROVE` ONLY if already 92–99/100 in both languages!

STRICT Passing bar:
- `quality_score >= 92`
- `choice_balance_score >= 90`
- `arabic_naturalness_score >= 94`
- `translation_quality_score >= 94`

Do NOT call file/shell tools. Return JSON via `finish`.

CARDS:
{json.dumps(compact, ensure_ascii=False)}"""


async def run_chunk(item: tuple[int, int, list[dict]]):
    cid, total_chunks, chunk_items = item
    out_file = OUT_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("decisions", [])) == len(chunk_items):
                log(f"SKIP comp critic {cid:02d}/{total_chunks}")
                return ex
        except Exception:
            pass
    res = await agent(build_prompt(cid, total_chunks, chunk_items), schema=SCHEMA, role=f"Comp Critic {cid:02d}", model="pro")
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "expected": len(chunk_items), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    ap = sum(1 for d in decisions if d.get("verdict") == "APPROVE")
    po = sum(1 for d in decisions if d.get("verdict") == "POLISH")
    rj = sum(1 for d in decisions if d.get("verdict") == "REJECT")
    log(f"SAVED comp critic {cid:02d}/{total_chunks}: APPROVE={ap}, POLISH={po}, REJECT={rj}")
    return payload


data = json.loads(DEDUPED_PATH.read_text(encoding="utf-8"))
items = data["cards"]
n_chunks = math.ceil(len(items) / CHUNK_SIZE)
chunks = [(i + 1, n_chunks, items[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Critiquing {len(items)} comp_wave cards -> {n_chunks} chunks (model='pro', concurrency={CONCURRENCY})")

n_waves = math.ceil(n_chunks / CONCURRENCY)
all_res = []
for w in range(n_waves):
    wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Comp Critic Wave {w + 1}/{n_waves} ({len(wave)} Pro Critics)")
    wr = await parallel(wave, run_chunk)
    all_res.extend(wr)

all_d = [d for r in all_res for d in r.get("decisions", [])]
print(json.dumps({
    "reviewed": len(all_d),
    "APPROVE": sum(1 for d in all_d if d.get("verdict") == "APPROVE"),
    "POLISH": sum(1 for d in all_d if d.get("verdict") == "POLISH"),
    "REJECT": sum(1 for d in all_d if d.get("verdict") == "REJECT"),
}, indent=2))
