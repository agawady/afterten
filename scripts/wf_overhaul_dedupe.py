"""Phase 2: Neon XHigh (model='inherit') Semantic Duplicate Arbiter across tight micro-groups.

Reads data/human_overhaul/dup_groups.json and for every group decides which cards are TRUE meaning duplicates
(same question asked in different words) -> ARCHIVE_DUPLICATE, keeping the single punchiest/clearest/upvoted winner!
"""

import json
import math
from pathlib import Path

ROOT = Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE = ROOT / "data" / "human_overhaul"
GROUPS_PATH = BASE / "dup_groups.json"
OUT_DIR = BASE / "dup_verdicts"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 20
CONCURRENCY = 10

SCHEMA = {
    "type": "object",
    "properties": {
        "archives": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "duplicate_of": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["id", "duplicate_of", "reason"],
            },
        }
    },
    "required": ["archives"],
}


def build_prompt(groups: list[dict], chunk_no: int, total: int) -> str:
    payload = json.dumps(groups, ensure_ascii=False, indent=2)
    return f"""You are the Chief Anti-Repetition Editor for AfterTen (chunk {chunk_no}/{total}).
Players complained about **repeated meanings** appearing in the same deck (e.g., *"fastest record meeting someone to bed"* AND *"fastest record matching on an app to bed"*, or *"weird fetish you can't explain"* AND *"bizarre kink hard to explain"*).

Each group below contains 2–6 live questions flagged by semantic embeddings (`max_cos >= 0.74–0.78`).

### YOUR TASK
Inside EACH group, inspect the cards in BOTH Arabic (`ar`) and English (`en`):
1. If two or more cards ask **essentially the same question / trigger the exact same answer or story**:
   - **KEEP ONLY ONE WINNER**:
     - ALWAYS keep an `upvoted: true` card over a non-upvoted twin!
     - Otherwise prefer the **shortest, punchiest, clearest, most natural human wording** (`w_ar <= 14`) — and prefer `has_choice: true` / `has_dyn: true` when quality is equal!
   - List EVERY redundant twin in `archives` with `{{"id": "<loser_id>", "duplicate_of": "<winner_id>", "reason": "<short reason>"}}`.
   - NEVER archive a card that has `"upvoted": true` unless TWO cards in the same group are BOTH `upvoted: true` and are literal word-for-word twins!
2. If two cards merely share a general theme (e.g., both about money or dating or work) but ask **genuinely distinct, fresh questions with different answers**: keep BOTH (do NOT include them in `archives`)!
3. Never archive ALL cards in a group — every duplicate cluster must leave at least 1 winner alive!

### GROUPS
{payload}

Do NOT call any file/shell tools. Return JSON via `finish`."""


async def run_chunk(item: tuple[int, list[dict]], total: int):
    idx, groups = item
    out_file = OUT_DIR / f"chunk_{idx:03d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if "archives" in ex:
                log(f"SKIP dup chunk {idx:03d}: {len(ex['archives'])} archived")
                return ex["archives"]
        except Exception:
            pass
    res = await agent(build_prompt(groups, idx, total), schema=SCHEMA, role=f"Dup Arbiter c{idx:03d}", model="inherit")
    archs = res.get("archives", []) if isinstance(res, dict) else []
    out_file.write_text(json.dumps({"chunk": idx, "archives": archs}, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED dup chunk {idx:03d}: {len(archs)} archived")
    return archs


groups = json.loads(GROUPS_PATH.read_text(encoding="utf-8")).get("groups", [])
chunks = [(i + 1, groups[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(math.ceil(len(groups) / CHUNK_SIZE))]
n_waves = math.ceil(len(chunks) / CONCURRENCY)
all_archs = []
for w in range(n_waves):
    wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Phase 2: Dup Arbiter Wave {w + 1}/{n_waves} ({len(wave)} Neon XHigh Arbiters)")
    res_lists = await parallel(wave, lambda it: run_chunk(it, len(chunks)))
    for lst in res_lists:
        all_archs.extend(lst)
    log(f"Wave {w + 1} done: cumulative archived_duplicates={len(all_archs)}")

print(json.dumps({"groups_checked": len(groups), "total_archived_duplicates": len(all_archs)}, indent=2))
