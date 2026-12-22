"""Stage 2 dynamic run_workflow: High-Precision Devil's Advocate Confirmation Judge on Stage 1 flagged cards."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "silly_audit"
ALL_CARDS_PATH = BASE_DIR / "all_production_10479.json"
S1_DIR = BASE_DIR / "stage1"
OUT_DIR = BASE_DIR / "stage2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 90
WAVE_CONCURRENCY = 10

REASON_CODES = [
    "cringe_weird_filler",
    "reddit_meme_or_us_niche",
    "loaded_or_unrelatable",
    "boring_hr_or_flat",
    "awkward_room_killer",
    "lost_in_arabic_translation",
    "low_effort_or_gross_shock",
]

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "verdict": {"type": "string", "enum": ["CONFIRM_QUARANTINE", "RESCUE_KEEP"]},
                    "final_reason_code": {"type": "string", "enum": REASON_CODES},
                    "judge_note": {"type": "string"},
                },
                "required": ["id", "verdict", "final_reason_code", "judge_note"],
            },
        }
    },
    "required": ["decisions"],
}


def build_prompt(chunk_id: int, total_chunks: int, items: list[dict]) -> str:
    payload = [
        {
            "id": c["id"],
            "tier": c["boundary_tier"].replace("tier_", "T")[:2],
            "dom": c["source_domain"],
            "q": c["quality_score"],
            "en": c["text_en"],
            "ar": c["text_ar"],
            "s1_code": c["s1_code"],
            "s1_reason": c["s1_reason"],
        }
        for c in items
    ]
    cards_json = json.dumps(payload, ensure_ascii=False)
    return f"""You are the Final Quality Confirmation Judge (Devil's Advocate) for AfterTen — reviewing Stage 2 chunk {chunk_id}/{total_chunks} ({len(items)} cards flagged by Stage 1).

Remember: The quarantined cards are NOT deleted forever — they are moved to a **side database (`quarantined_silly_questions.sqlite`)** so only genuinely GREAT, natural, playable hangout cards remain on the live site!

For EVERY card below, carefully weigh Stage 1's complaint and decide:
- **`CONFIRM_QUARANTINE`** — Stage 1 is RIGHT. If this card pops up in a real living-room hangout with smart friends (in EN or AR), it genuinely feels silly, cringe, forced-weird (WikiHow energy), Reddit-meme-only/US-niche, loaded/unrelatable ("never happened to me"), HR-boring/flat, awkward/class-shaming, juvenile gross shock, OR lost/clunky in Arabic translation. Remove it from the live deck!
- **`RESCUE_KEEP`** — Stage 1 was TOO HARSH. Despite the flag, this card is actually funny, relatable, intriguing, warm, bold, or sparks genuine conversation at a real hangout in both EN and AR. Keep it live!

### CALIBRATION ANCHORS (definitely `CONFIRM_QUARANTINE`)
1. *"What's the pettiest way you've punished a friend who flaked on plans at the last second?"* → `loaded_or_unrelatable`
2. *"What's the funniest 'we definitely did not grow up in the same tax bracket' moment you've had with a friend?"* → `reddit_meme_or_us_niche`
3. *"How would the dynamic in this room shift if we were all holding hands right now?"* → `cringe_weird_filler`

Return EXACTLY ONE verdict per `id` in this chunk (`len(decisions) == {len(items)}`). Keep `judge_note` crisp (1 short sentence). Do NOT call any file/shell tools.

FLAGGED CARDS:
{cards_json}"""


async def run_chunk(item: tuple[int, int, list[dict]]):
    cid, total_chunks, chunk_cards = item
    out_file = OUT_DIR / f"judge_{cid:02d}.json"
    if out_file.exists():
        try:
            existing = json.loads(out_file.read_text(encoding="utf-8"))
            if existing.get("expected") == len(chunk_cards) and len(existing.get("decisions", [])) == len(chunk_cards):
                cq = sum(1 for d in existing["decisions"] if d.get("verdict") == "CONFIRM_QUARANTINE")
                rk = len(existing["decisions"]) - cq
                log(f"SKIP s2 judge {cid:02d}/{total_chunks}: already done (Q={cq}, KEEP={rk})")
                return {"chunk_id": cid, "total": len(existing["decisions"]), "quarantine": cq, "rescue": rk}
        except Exception:
            pass

    res = await agent(
        build_prompt(cid, total_chunks, chunk_cards),
        schema=JUDGE_SCHEMA,
        role=f"S2 Judge {cid:02d}",
        model="pro",
    )
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    valid_ids = {c["id"] for c in chunk_cards}
    decisions = [d for d in decisions if d.get("id") in valid_ids]
    payload = {"chunk_id": cid, "expected": len(chunk_cards), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    cq = sum(1 for d in decisions if d.get("verdict") == "CONFIRM_QUARANTINE")
    rk = sum(1 for d in decisions if d.get("verdict") == "RESCUE_KEEP")
    log(f"SAVED s2 judge {cid:02d}/{total_chunks}: Q={cq}, RESCUE={rk}")
    return {"chunk_id": cid, "total": len(decisions), "quarantine": cq, "rescue": rk}


all_data = json.loads(ALL_CARDS_PATH.read_text(encoding="utf-8"))
card_map = {c["id"]: c for c in all_data["cards"]}

flagged_items = []
seen_ids = set()
for f in sorted(S1_DIR.glob("chunk_*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    for fl in d.get("flagged", []):
        fid = fl.get("id")
        if fid in card_map and fid not in seen_ids:
            seen_ids.add(fid)
            c = dict(card_map[fid])
            c["s1_code"] = fl.get("reason_code", "cringe_weird_filler")
            c["s1_reason"] = fl.get("reason", "")
            flagged_items.append(c)

n_chunks = math.ceil(len(flagged_items) / CHUNK_SIZE)
chunks = [(i + 1, n_chunks, flagged_items[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Stage 2 Confirmation Judge: {len(flagged_items)} unique Stage-1 flagged cards -> {n_chunks} chunks (concurrency={WAVE_CONCURRENCY})")

results = []
n_waves = math.ceil(n_chunks / WAVE_CONCURRENCY)
for w in range(n_waves):
    wave_items = chunks[w * WAVE_CONCURRENCY : (w + 1) * WAVE_CONCURRENCY]
    phase(f"Stage 2 Wave {w + 1}/{n_waves} ({len(wave_items)} Pro Judges)")
    wr = await parallel(wave_items, run_chunk)
    results.extend(wr)

print(json.dumps({
    "unique_flagged_reviewed": sum(x["total"] for x in results),
    "confirmed_quarantine": sum(x["quarantine"] for x in results),
    "rescued_keep": sum(x["rescue"] for x in results),
}, indent=2))
