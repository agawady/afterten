"""Stage 1 dynamic run_workflow: Deep Room-Vibe Scout across ALL 10,479 production questions using model='pro'."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "silly_audit"
INPUT_PATH = BASE_DIR / "all_production_10479.json"
OUT_DIR = BASE_DIR / "stage1"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 125
WAVE_CONCURRENCY = 12

REASON_CODES = [
    "cringe_weird_filler",
    "reddit_meme_or_us_niche",
    "loaded_or_unrelatable",
    "boring_hr_or_flat",
    "awkward_room_killer",
    "lost_in_arabic_translation",
    "low_effort_or_gross_shock",
]

SCOUT_SCHEMA = {
    "type": "object",
    "properties": {
        "reviewed_count": {"type": "integer"},
        "flagged": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "reason_code": {"type": "string", "enum": REASON_CODES},
                    "reason": {"type": "string"},
                },
                "required": ["id", "reason_code", "reason"],
            },
        },
    },
    "required": ["reviewed_count", "flagged"],
}


def build_prompt(chunk_id: int, total_chunks: int, items: list[dict]) -> str:
    compact = [
        {
            "id": c["id"],
            "tier": c["boundary_tier"].replace("tier_", "T")[:2],
            "cat": c["primary_category"],
            "dom": c["source_domain"],
            "en": c["text_en"],
            "ar": c["text_ar"],
        }
        for c in items
    ]
    cards_json = json.dumps(compact, ensure_ascii=False)
    return f"""You are a ruthless, deeply experienced Party-Game Producer & Bilingual (EN + Arabic) Room-Vibe Scout auditing chunk {chunk_id}/{total_chunks} ({len(items)} cards) of AfterTen.

Picture **4–6 smart, normal adult friends sitting in a cafe or living room at 10 PM** speaking Arabic or English. Read EVERY card carefully (both EN and AR) and ask:
> *"If this exact card popped up on screen right now, would people lean in, laugh, debate, or tell a real story — OR would they cringe, look confused, feel awkward, say 'never happened to me', or hit Skip immediately?"*

### EXACT USER-FLAGGED EXAMPLES (calibrate your radar on these!)
1. **FLAG (`loaded_or_unrelatable`):** *"What's the pettiest way you've punished a friend who flaked on plans at the last second?"* / *"ما أتفه طريقة عاقبت بها صديقاً ألغى خططكما في اللحظة الأخيرة؟"* — Assumes people punish their friends + petty loses its playful tone in Arabic and sounds harsh/weird.
2. **FLAG (`reddit_meme_or_us_niche`):** *"What's the funniest 'we definitely did not grow up in the same tax bracket' moment you've had with a friend?"* / *"ما أطرف موقف عشته مع صديق جعلك تدرك أنكما لم تكبرا في المستوى المادي نفسه أبداً؟"* — Reddit/TikTok meme; awkward class comparison face-to-face + cold literal Arabic.
3. **FLAG (`cringe_weird_filler`):** *"How would the dynamic in this room shift if we were all holding hands right now?"* / *"كيف سيتغير جو هذه الجلسة لو أمسكنا جميعاً بأيدي بعضنا الآن؟"* — Forced-weird WikiHow filler with zero real conversation value.

### THE 7 QUARANTINE REASON CODES (return ONLY flagged cards — omit good cards!)
- `cringe_weird_filler`: Forced-weird WikiHow/randomness prompts with no real story or laugh (holding hands, "what kitchen appliance are you", pretend-you're-a-ghost icebreakers, weird acting exercises, silly unfunny absurdity).
- `reddit_meme_or_us_niche`: AskReddit/TikTok/US-only tropes that die face-to-face ("tax bracket", HOA, prom/frat/sorority, US retail/tipping/DMV jokes, "what screams poor/rich", Reddit comment-bait formats).
- `loaded_or_unrelatable`: Narrow or accusatory presuppositions where ~80% of normal people say "that never happened to me / I don't do that" (punishing friends, specific rare trauma/situations, villain-coded confessions).
- `boring_hr_or_flat`: Lifeless corporate HR icebreakers, dry StackExchange advice queries, HackerNews tech trivia, textbook philosophy prompts, dull survey questions, or flat dead-air yes/no questions.
- `awkward_room_killer`: Class/money-shaming, body-shaming, creepy, preachy, or pointlessly uncomfortable prompts that kill the mood with no real depth, warmth, or humor.
- `lost_in_arabic_translation`: English puns, idioms, slang, or humor that collapse into stiff, weird, nonsensical, or cringey Arabic when spoken aloud.
- `low_effort_or_gross_shock`: Juvenile gross-out shock bait, disgusting bodily humor, dumb unfunny hypotheticals, or recycled filler.

### IMPORTANT ANTI-OVER-FLAGGING CALIBRATION
- **DO NOT** flag a card merely for being light/easy (T1/T2 warm-ups, fun debates, nostalgia, travel/food/movie tastes, quirky-but-funny hypotheticals that genuinely spark laughs!).
- **DO NOT** flag a card merely for being bold, taboo, emotional, or spicy/adult (T4/T5 deep confessions, dark humor, honest relationship/dating talk, tasteful adult intimacy are core AfterTen strengths!).
- **DO** flag genuinely silly, cringe, weird-for-the-sake-of-weird, Reddit-only, hyper-niche, HR-boring, loaded/unrelatable, awkward-in-real-life, gross-shock, or badly-translated cards!
- Typical healthy flag rate for mixed web-scraped pools is roughly **10–25%** (may be higher on `wikihow.com`/`icebreakerideas.com`/`reddit.com` and lower on `afterten_pro_curated`, judge every card strictly on its own merit!).

Do NOT call any shell or file tools. Return JSON via `finish` with `reviewed_count: {len(items)}` and concise 1-sentence `reason` per flagged card.

CARDS:
{cards_json}"""


async def run_chunk(item: tuple[int, int, list[dict]]):
    cid, total_chunks, chunk_cards = item
    out_file = OUT_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            existing = json.loads(out_file.read_text(encoding="utf-8"))
            if existing.get("expected") == len(chunk_cards) and isinstance(existing.get("flagged"), list):
                log(f"SKIP s1 chunk {cid:02d}/{total_chunks}: already done (flagged={len(existing['flagged'])})")
                return {"chunk_id": cid, "reviewed": len(chunk_cards), "flagged": len(existing["flagged"]), "skipped": True}
        except Exception:
            pass

    res = await agent(
        build_prompt(cid, total_chunks, chunk_cards),
        schema=SCOUT_SCHEMA,
        role=f"S1 Scout {cid:02d}",
        model="pro",
    )
    flagged = res.get("flagged", []) if isinstance(res, dict) else []
    valid_ids = {c["id"] for c in chunk_cards}
    flagged = [f for f in flagged if f.get("id") in valid_ids]
    payload = {
        "chunk_id": cid,
        "expected": len(chunk_cards),
        "reviewed_count": int(res.get("reviewed_count", len(chunk_cards))) if isinstance(res, dict) else len(chunk_cards),
        "flagged": flagged,
    }
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED s1 chunk {cid:02d}/{total_chunks}: flagged={len(flagged)}/{len(chunk_cards)}")
    return {"chunk_id": cid, "reviewed": len(chunk_cards), "flagged": len(flagged), "skipped": False}


data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
cards = data["cards"]
n_chunks = math.ceil(len(cards) / CHUNK_SIZE)
chunks = [(i + 1, n_chunks, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Stage 1 Deep Audit: {len(cards)} cards -> {n_chunks} chunks (size ~{CHUNK_SIZE}, concurrency={WAVE_CONCURRENCY})")

results = []
n_waves = math.ceil(n_chunks / WAVE_CONCURRENCY)
for w in range(n_waves):
    wave_items = chunks[w * WAVE_CONCURRENCY : (w + 1) * WAVE_CONCURRENCY]
    phase(f"Stage 1 Wave {w + 1}/{n_waves} ({len(wave_items)} Pro Scouts)")
    wr = await parallel(wave_items, run_chunk)
    results.extend(wr)
    log(f"Wave {w + 1}/{n_waves} done: cumulative flagged={sum(x['flagged'] for x in results)}/{sum(x['reviewed'] for x in results)}")

total_rev = sum(x["reviewed"] for x in results)
total_flg = sum(x["flagged"] for x in results)
print(json.dumps({
    "chunks": n_chunks,
    "total_reviewed": total_rev,
    "total_flagged": total_flg,
    "flag_rate_pct": round(total_flg * 100.0 / max(1, total_rev), 2),
}, indent=2))
