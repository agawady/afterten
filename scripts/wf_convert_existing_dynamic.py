"""Prong A workflow: convert best existing pointing/group_dynamic cards into dynamic player-name matchups ({p1} vs {p2} / rank3)."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "dynamic_expansion"
INPUT_PATH = BASE_DIR / "existing_pointing_candidates.json"
OUT_DIR = BASE_DIR / "convert"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 85

SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "action": {"type": "string", "enum": ["CONVERT", "SKIP"]},
                    "dynamic_mode": {"type": "string", "enum": ["vs2", "spotlight2", "rank3", "none"]},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["id", "action", "dynamic_mode", "dynamic_text_en", "dynamic_text_ar", "reason"],
            },
        }
    },
    "required": ["decisions"],
}


def build_prompt(cid: int, items: list[dict]) -> str:
    compact = [
        {"id": c["id"], "tier": c["boundary_tier"].replace("tier_", "T")[:2], "en": c["text_en"], "ar": c["text_ar"]}
        for c in items
    ]
    cards_json = json.dumps(compact, ensure_ascii=False)
    return f"""You are a world-class bilingual (EN + Light Modern Standard Arabic) party-game designer converting existing AfterTen "Who in this room..." cards into **DYNAMIC PLAYER-NAME MATCHUP CARDS**!

When 3+ friends play AfterTen together, the app plugs their REAL names into `{ "{p1}" }`, `{ "{p2}" }` (and `{ "{p3}" }` for `rank3`)!

### 3 ALLOWED MODES (keep placeholders EXACTLY as `{ "{p1}" }`, `{ "{p2}" }`, `{ "{p3}" }` — lowercase!)
1. **`vs2`** (most common & super fun! 3+ players):
   - EN example: *"Between { "{p1}" } and { "{p2}" }, who would survive longer lost in a foreign city with zero phone battery?"*
   - AR example: *"بين { "{p1}" } و{ "{p2}" }، من سيصمد أكثر لو تاه في مدينة غريبة وهاتفه مغلق؟"*
2. **`rank3`** (great for playful rankings! 4+ players):
   - EN example: *"Rank { "{p1}" }, { "{p2}" }, and { "{p3}" } from most likely to forget their passport to most over-prepared."*
   - AR example: *"رتّب { "{p1}" } و{ "{p2}" } و{ "{p3}" } من أكثر واحد ممكن ينسى جواز سفره إلى أكثر واحد مستعد زيادة."*
3. **`spotlight2`** (for personal/trust questions directed at one player about another! 3+ players):
   - EN example: *"{ "{p1}" }: what's one thing people underestimate about { "{p2}" }?"*
   - AR example: *"{ "{p1}" }: ما أكثر شيء يستخف به الناس أو لا يلاحظونه في { "{p2}" }؟"*

### RULES FOR `CONVERT` vs `SKIP`
- **`CONVERT`** every card that becomes **EVEN FUNNIER, warmer, or punchier** when turned into a real head-to-head matchup (`vs2`) or friendly ranking (`rank3`)! Most good "Who in this room..." cards shine in `vs2`!
- **`SKIP`** any card that (set `dynamic_mode: "none"` and empty strings for `dynamic_text_en`/`dynamic_text_ar`):
  - feels cruel, mean, body-shaming, or genuinely embarrassing when aimed at a specific named friend
  - sounds weird/awkward/silly with names inserted (WikiHow filler, Reddit-meme niche, forced drama)
  - relies on "who would you call / trust with X" ONLY if forcing 2 random names breaks the meaning (though *"Between { "{p1}" } and { "{p2}" }, who would you rather call at 3 AM from a police station?"* IS hilarious and works great in `vs2`!)
- **ARABIC QUALITY (`الفصحى الخفيفة العصرية`):** Natural, effortless spoken Arabic that reads smoothly when Arabic OR English names are inserted (don't assume gender! Keep gender-neutral MSA like *"من أكثر واحد ممكن..."*, *"بين { "{p1}" } و{ "{p2}" }، من..."*). ZERO literal English idioms, ZERO archaic words (`يؤرقك`, `ينتابك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `برمته`), ZERO calques (`في نهاية المطاف`, `هل سبق لك أن قمت ب`).
- **PLACEHOLDER PARITY:**
  - `vs2` / `spotlight2`: BOTH `dynamic_text_en` AND `dynamic_text_ar` MUST contain `{ "{p1}" }` AND `{ "{p2}" }` (and NOT `{ "{p3}" }`).
  - `rank3`: BOTH `dynamic_text_en` AND `dynamic_text_ar` MUST contain `{ "{p1}" }`, `{ "{p2}" }`, AND `{ "{p3}" }`.
  - Use NO space between `و` and `{ "{p2}" }` in Arabic (`و{ "{p2}" }`) for clean Arabic typography!
  - Every `dynamic_text_en` MUST end with `?` (or `.` only for `rank3` imperatives — actually prefer ending `vs2`/`spotlight2` with `?`!).

Do NOT call any file/shell tools. Return exactly ONE decision per `id` in chunk #{cid} ({len(items)} cards).

CARDS:
{cards_json}"""


async def run_chunk(item: tuple[int, list[dict]]):
    cid, chunk_cards = item
    out_file = OUT_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if ex.get("expected") == len(chunk_cards) and len(ex.get("decisions", [])) == len(chunk_cards):
                conv = sum(1 for d in ex["decisions"] if d.get("action") == "CONVERT")
                log(f"SKIP convert chunk {cid:02d}: already done (CONVERT={conv})")
                return {"chunk_id": cid, "converted": conv, "skipped": len(chunk_cards) - conv}
        except Exception:
            pass

    res = await agent(
        build_prompt(cid, chunk_cards),
        schema=SCHEMA,
        role=f"Dyn Convert {cid:02d}",
        model="pro",
    )
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    valid_ids = {c["id"] for c in chunk_cards}
    decisions = [d for d in decisions if d.get("id") in valid_ids]
    payload = {"chunk_id": cid, "expected": len(chunk_cards), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    conv = sum(1 for d in decisions if d.get("action") == "CONVERT")
    log(f"SAVED convert chunk {cid:02d}: CONVERT={conv}/{len(decisions)}")
    return {"chunk_id": cid, "converted": conv, "skipped": len(decisions) - conv}


data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
cards = data["cards"]
n_chunks = math.ceil(len(cards) / CHUNK_SIZE)
chunks = [(i + 1, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Converting {len(cards)} existing pointing cards -> {n_chunks} chunks")

phase("Prong A — Convert Existing Pointing Cards")
results = await parallel(chunks, run_chunk)
print(json.dumps({
    "chunks": len(results),
    "converted": sum(r["converted"] for r in results),
    "skipped": sum(r["skipped"] for r in results),
}, indent=2))
