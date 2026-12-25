"""Stage 2 independent model='pro' Confirmation Judge on Stage 1 QUARANTINE-flagged cards."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "polish_sweep"
SNAPSHOT_PATH = BASE_DIR / "snapshot.json"
STAGE1_DIR = BASE_DIR / "stage1"
OUT_DIR = BASE_DIR / "stage2"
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
                    "id": {"type": "string"},
                    "verdict": {"type": "string", "enum": ["CONFIRM_QUARANTINE", "RESCUE_REWRITE"]},
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "choice_prompt_en": {"type": "string"},
                    "choice_prompt_ar": {"type": "string"},
                    "choice_options_en": {"type": "array", "items": {"type": "string"}},
                    "choice_options_ar": {"type": "array", "items": {"string": "string"} if False else {"type": "string"}},
                    "reason": {"type": "string"},
                },
                "required": ["id", "verdict", "reason"],
            },
        }
    },
    "required": ["decisions"],
}


def build_prompt(cid: int, total_chunks: int, items: list[dict]) -> str:
    return f"""You are the Independent Senior Confirmation Judge reviewing chunk {cid}/{total_chunks} ({len(items)} cards) flagged for QUARANTINE during AfterTen's anti-overdetail & natural-Arabic sweep.

Your job is to **protect genuinely good ideas** from unnecessary deletion while **confidently quarantining** truly unsalvageable, contrived, impossibly narrow, or forced cards!

- `CONFIRM_QUARANTINE`: The premise itself is too hyper-specific, contrived, cartoonish, un-relatable, or weak even if simplified. (It goes safely into a local side database, never lost forever.)
- `RESCUE_REWRITE`: The core idea is actually **great** for 4–6 normal friends at 10 PM if stripped down to a simple, direct question (`8–20` words EN) with effortless spoken Light Modern Standard Arabic (`الفصحى الخفيفة العصرية`)! Provide the clean rewritten `text_en` & `text_ar` (plus `dynamic_text_*` / `choice_prompt_*` preserving exact placeholders if present!).

Strict placeholder rules on `RESCUE_REWRITE`:
- `predict1` / `choice_prompt_*`: `{ "{p1}" }` ONLY.
- `vs2` / `spotlight2`: `{ "{p1}" }` & `{ "{p2}" }` (`و{ "{p2}" }` no space after `و`).
- `rank3`: `{ "{p1}" }`, `{ "{p2}" }`, `{ "{p3}" }`.
- ZERO placeholders in `text_en`/`text_ar`/`choice_options_*`. End `text_en` with `?`.

Do NOT call file/shell tools. Return JSON via `finish`.

FLAGGED CARDS:
{json.dumps(items, ensure_ascii=False)}"""


async def run_chunk(item: tuple[int, int, list[dict]]):
    cid, total_chunks, chunk_items = item
    out_file = OUT_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("decisions", [])) == len(chunk_items):
                log(f"SKIP s2 {cid:02d}/{total_chunks}")
                return ex
        except Exception:
            pass
    res = await agent(build_prompt(cid, total_chunks, chunk_items), schema=SCHEMA, role=f"Polish Judge {cid:02d}", model="pro")
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "expected": len(chunk_items), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    q = sum(1 for d in decisions if d.get("verdict") == "CONFIRM_QUARANTINE")
    r = sum(1 for d in decisions if d.get("verdict") == "RESCUE_REWRITE")
    log(f"SAVED s2 {cid:02d}/{total_chunks}: CONFIRM_QUARANTINE={q}, RESCUE_REWRITE={r}")
    return payload


snap_by_id = {c["id"]: c for c in json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))["cards"]}
flagged = []
seen = set()
for f in sorted(STAGE1_DIR.glob("chunk_*.json")):
    for a in json.loads(f.read_text(encoding="utf-8")).get("actions", []):
        if a.get("action") == "QUARANTINE" and a.get("id") in snap_by_id and a["id"] not in seen:
            seen.add(a["id"])
            c = snap_by_id[a["id"]]
            obj = {
                "id": c["id"],
                "tier": c["tier"],
                "s1_reason": a.get("reason", ""),
                "text_en": c["text_en"],
                "text_ar": c["text_ar"],
            }
            if c.get("dynamic_mode"):
                obj["dm"] = c["dynamic_mode"]
                obj["dynamic_text_en"] = c["dynamic_text_en"]
                obj["dynamic_text_ar"] = c["dynamic_text_ar"]
            if c.get("choice_prompt_en"):
                obj["choice_prompt_en"] = c["choice_prompt_en"]
                obj["choice_prompt_ar"] = c["choice_prompt_ar"]
                obj["choice_options_en"] = c["choice_options_en"]
                obj["choice_options_ar"] = c["choice_options_ar"]
            flagged.append(obj)

log(f"Stage 2 judging {len(flagged)} QUARANTINE-flagged cards")
if not flagged:
    print(json.dumps({"flagged": 0, "confirmed": 0, "rescued": 0}, indent=2))
else:
    n_chunks = math.ceil(len(flagged) / CHUNK_SIZE)
    chunks = [(i + 1, n_chunks, flagged[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
    n_waves = math.ceil(n_chunks / CONCURRENCY)
    all_res = []
    for w in range(n_waves):
        wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
        phase(f"Polish Judge S2 Wave {w + 1}/{n_waves} ({len(wave)} Pro Judges)")
        wr = await parallel(wave, run_chunk)
        all_res.extend(wr)
    all_d = [d for r in all_res for d in r.get("decisions", [])]
    print(json.dumps({
        "flagged": len(flagged),
        "reviewed": len(all_d),
        "confirmed": sum(1 for d in all_d if d.get("verdict") == "CONFIRM_QUARANTINE"),
        "rescued": sum(1 for d in all_d if d.get("verdict") == "RESCUE_REWRITE"),
    }, indent=2))
