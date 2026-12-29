"""Translate all 13,279 AfterTen cards into BOTH natural spoken Dutch (`nl`) AND clear CEFR A2 Dutch (`nl_a2`) using model='pro' ONLY."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "dutch_translate"
WORKLIST_PATH = BASE_DIR / "worklist.json"
CHUNKS_DIR = BASE_DIR / "chunks"
CHUNKS_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 50
CONCURRENCY = 12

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


def build_prompt(cid: int, total_chunks: int, items: list[dict]) -> str:
    return f"""You are a Senior Native Dutch Copywriter & CEFR A2 Dutch Language Specialist translating chunk {cid}/{total_chunks} ({len(items)} cards) of **AfterTen** — a witty, warm, honest late-night hangout & party-game question deck.

Translate EVERY card in `ITEMS` into **BOTH**:
1. **`*_nl` (Nederlands — Natural Hangout Dutch):**
   - Effortless, idiomatic, contemporary spoken Dutch of smart friends hanging out at 10 PM (`je/jij`, NEVER formal `u`).
   - Sharp, warm, natural rhythm — ZERO stiff literal English calques!
   - Gender-neutral (must fit ANY player name like `Hassan`, `Sara`, `Daan`, `Lotte`).
   - For possessives with placeholders, prefer natural `van {{p1}}` (e.g., `de beste vriend van {{p1}}`) instead of `{{p1}}'s` so it always reads cleanly for every name!
2. **`*_nl_a2` (Nederlands A2 — Clear CEFR A2 Dutch for Learners):**
   - Use common, high-frequency A2 everyday vocabulary and short, direct active-voice sentences (1–2 simple clauses!).
   - Replace rare/C1/idiomatic words (`verbloemen`, `rechtvaardigen`, `terugdeinzen`, `wrok koesteren`, `ontmaskeren`, `compromitteren`, `bevoorrechten`, `onverbloemd`) with clear A2 equivalents (`verstoppen`, `goed praten`, `bang zijn om`, `boos blijven`, `eerlijk zeggen`, etc.).
   - **Keep the exact same humor, honesty, soul, and adult vibe!** Never turn a fun or deep question into childish baby-talk; if a modern concept genuinely needs a common familiar word (like *respect*, *jaloers*, *privacy*, *relatie*, *stress*, *keuze*), keep it naturally.
   - Always informal `je/jij`, gender-neutral. Prefer `van {{p1}}` for possessives.

### STRICT FIELD & PLACEHOLDER INVARIANTS (CRITICAL — AUTO-CHECKED!)
- Return **EXACTLY {len(items)} objects**, matching every `id` verbatim.
- Only translate optional fields that are present in each input object:
  - Always provide `text_nl` & `text_nl_a2` (from `en`).
  - If `fu` is present → provide `fu_nl` & `fu_nl_a2`. Otherwise omit or `""`.
  - If `tw` is present → provide `tw_nl` & `tw_nl_a2`. Otherwise omit or `""`.
  - If `dyn` is present → provide `dyn_nl` & `dyn_nl_a2` keeping the **EXACT same lowercase placeholders** (`predict1`: `{{p1}}` only; `vs2`/`spotlight2`: `{{p1}}` & `{{p2}}` only; `rank3`: `{{p1}}`, `{{p2}}`, `{{p3}}`). Otherwise omit or `""`.
  - If `cp` is present → provide `cp_nl` & `cp_nl_a2` with **`{{p1}}` ONLY** (zero `{{p2}}`/`{{p3}}`). Otherwise omit or `""`.
  - If `co` is present → provide `co_nl` & `co_nl_a2` with the **EXACT same array length and order** (punchy, mutually exclusive, ZERO placeholders inside options!). Otherwise omit or `[]`.
- **NEVER put `{{p1}}`, `{{p2}}`, or `{{p3}}` inside `text_*`, `fu_*`, `tw_*`, or `co_*`!**
- Do NOT return `"None"`, `"null"`, `"N/A"`, or leave text untranslated in English.
- Keep trailing `?` on questions.

Do NOT call any file/shell tools. Return JSON via `finish`.

ITEMS:
{json.dumps(items, ensure_ascii=False)}"""


def chunk_is_complete(path: Path, expected_ids: set[str]) -> bool:
    if not path.exists():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data.get("translations", [])
        got_ids = {str(r.get("id", "")) for r in rows if r.get("text_nl") and r.get("text_nl_a2")}
        return expected_ids.issubset(got_ids)
    except Exception:
        return False


async def run_chunk(item: tuple[int, int, list[dict]]):
    cid, total_chunks, chunk_items = item
    out_file = CHUNKS_DIR / f"chunk_{cid:03d}.json"
    expected_ids = {x["id"] for x in chunk_items}
    if chunk_is_complete(out_file, expected_ids):
        log(f"SKIP chunk {cid:03d}/{total_chunks} (already complete)")
        return {"chunk_id": cid, "count": len(chunk_items), "skipped": True}

    res = await agent(
        build_prompt(cid, total_chunks, chunk_items),
        schema=SCHEMA,
        role=f"Dutch Translator {cid:03d}",
        model="pro",
    )
    rows = res.get("translations", []) if isinstance(res, dict) else []
    out_file.write_text(
        json.dumps({"chunk_id": cid, "expected": len(chunk_items), "translations": rows}, ensure_ascii=False),
        encoding="utf-8",
    )
    log(f"SAVED chunk {cid:03d}/{total_chunks}: {len(rows)}/{len(chunk_items)}")
    return {"chunk_id": cid, "count": len(rows), "skipped": False}


wl = json.loads(WORKLIST_PATH.read_text(encoding="utf-8"))
all_items = wl["items"]
total_chunks = math.ceil(len(all_items) / CHUNK_SIZE)

start_c = int((args or {}).get("start_chunk", 1))
end_c = int((args or {}).get("end_chunk", total_chunks))
start_c = max(1, start_c)
end_c = min(total_chunks, end_c)

chunks = [
    (cid, total_chunks, all_items[(cid - 1) * CHUNK_SIZE : cid * CHUNK_SIZE])
    for cid in range(start_c, end_c + 1)
]
log(f"Translating chunks {start_c}..{end_c} / {total_chunks} ({len(chunks)} chunks, model='pro', concurrency={CONCURRENCY})")

n_waves = math.ceil(len(chunks) / CONCURRENCY)
results = []
for w in range(n_waves):
    wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Dutch Translate Wave {w + 1}/{n_waves} (chunks {wave[0][0]:03d}-{wave[-1][0]:03d})")
    wr = await parallel(wave, run_chunk)
    results.extend(wr)

print(json.dumps({
    "range": f"{start_c}-{end_c}",
    "chunks_processed": len(results),
    "skipped": sum(1 for r in results if r.get("skipped")),
    "translated_rows": sum(r["count"] for r in results),
}, indent=2))
