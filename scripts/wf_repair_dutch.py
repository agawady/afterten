"""Repair any missing or validation-failing Dutch / Dutch A2 translations via model='pro'."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "dutch_translate"
REPAIR_PATH = BASE_DIR / "repair_list.json"
OUT_DIR = BASE_DIR / "repair_chunks"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 40
CONCURRENCY = 10

SCHEMA = {
    "type": "object",
    "properties": {
        "translations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "text_nl": {"type": "string"},
                    "text_nl_a2": {"type": "string"},
                    "fu_nl": {"type": "string"},
                    "fu_nl_a2": {"type": "string"},
                    "tw_nl": {"type": "string"},
                    "tw_nl_a2": {"type": "string"},
                    "dyn_nl": {"type": "string"},
                    "dyn_nl_a2": {"type": "string"},
                    "cp_nl": {"type": "string"},
                    "cp_nl_a2": {"type": "string"},
                    "co_nl": {"type": "array", "items": {"type": "string"}},
                    "co_nl_a2": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["id", "text_nl", "text_nl_a2"],
            },
        }
    },
    "required": ["translations"],
}


def build_prompt(cid: int, total: int, items: list[dict]) -> str:
    return f"""You are repairing chunk {cid}/{total} ({len(items)} cards) of **AfterTen** Dutch (`*_nl` natural spoken hangout Dutch, `je/jij`) + Dutch A2 (`*_nl_a2` clear CEFR A2 Dutch, simple short clauses, same soul/humor).

Pay special attention to each card's `_errs` field so EVERY SINGLE invariant passes 100%!
- Return ALL {len(items)} items with exact `id`.
- Translate EVERY present field (`en` -> `text_nl`/`text_nl_a2`, `fu` -> `fu_nl`/`fu_nl_a2`, `tw` -> `tw_nl`/`tw_nl_a2`, `dyn` -> `dyn_nl`/`dyn_nl_a2`, `cp` -> `cp_nl`/`cp_nl_a2`, `co` -> `co_nl`/`co_nl_a2`).
- Placeholders:
  - ZERO `{{p1}}`/`{{p2}}`/`{{p3}}` in `text_*`, `fu_*`, `tw_*`, `co_*`!
  - `dyn_*`: exact required lowercase placeholders (`predict1`: `{{p1}}` only; `vs2`/`spotlight2`: `{{p1}}` & `{{p2}}` only; `rank3`: `{{p1}}`, `{{p2}}`, `{{p3}}`).
  - `cp_*`: exact lowercase `{{p1}}` ONLY (zero `{{p2}}`/`{{p3}}`).
  - `co_nl` & `co_nl_a2`: EXACT same length as `co`, non-empty, zero placeholders.
- Prefer `van {{p1}}` for possessives. Never return `"None"`/`"null"` or leave text untranslated in English.

Do NOT call file/shell tools. Return JSON via `finish`.

ITEMS:
{json.dumps(items, ensure_ascii=False)}"""


async def run_chunk(item: tuple[int, int, list[dict]]):
    cid, total, chunk_items = item
    res = await agent(build_prompt(cid, total, chunk_items), schema=SCHEMA, role=f"Dutch Repair {cid:02d}", model="pro")
    rows = res.get("translations", []) if isinstance(res, dict) else []
    out_file = OUT_DIR / f"repair_{cid:03d}.json"
    out_file.write_text(json.dumps({"chunk_id": cid, "translations": rows}, ensure_ascii=False), encoding="utf-8")
    log(f"REPAIRED chunk {cid:02d}/{total}: {len(rows)}/{len(chunk_items)}")
    return {"chunk_id": cid, "count": len(rows)}


data = json.loads(REPAIR_PATH.read_text(encoding="utf-8"))
items = data["items"]
if not items:
    print("No repairs needed!")
else:
    n_chunks = math.ceil(len(items) / CHUNK_SIZE)
    chunks = [(i + 1, n_chunks, items[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
    n_waves = math.ceil(n_chunks / CONCURRENCY)
    all_res = []
    for w in range(n_waves):
        wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
        phase(f"Dutch Repair Wave {w + 1}/{n_waves}")
        all_res.extend(await parallel(wave, run_chunk))
    print(json.dumps({"repaired_rows": sum(r["count"] for r in all_res), "chunks": len(all_res)}, indent=2))
