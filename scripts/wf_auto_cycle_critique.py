"""Reusable strict >=92/100 4-language editorial critique workflow (model='pro' ONLY).

Reads:
  - args['run_id']
  - data/auto_cycles/<run_id>/deduped.json
Writes resumable chunks to data/auto_cycles/<run_id>/critique/chunk_<k>.json
"""

import json
import math
from pathlib import Path

ROOT = Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
RUN_ID = str(args["run_id"]).strip()
RUN_DIR = ROOT / "data" / "auto_cycles" / RUN_ID
DEDUPED_PATH = RUN_DIR / "deduped.json"
OUT_DIR = RUN_DIR / "critique"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 25
CONCURRENCY = 6

CRITIQUE_SCHEMA = {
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
                    "nl_naturalness_score": {"type": "integer"},
                    "nl_a2_clarity_score": {"type": "integer"},
                    "reason": {"type": "string"},
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "text_nl": {"type": "string"},
                    "text_nl_a2": {"type": "string"},
                    "follow_up_ar": {"type": "string"},
                    "follow_up_nl": {"type": "string"},
                    "follow_up_nl_a2": {"type": "string"},
                    "twist_variant_ar": {"type": "string"},
                    "twist_variant_nl": {"type": "string"},
                    "twist_variant_nl_a2": {"type": "string"},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "dynamic_text_nl": {"type": "string"},
                    "dynamic_text_nl_a2": {"type": "string"},
                    "choice_prompt_en": {"type": "string"},
                    "choice_prompt_ar": {"type": "string"},
                    "choice_prompt_nl": {"type": "string"},
                    "choice_prompt_nl_a2": {"type": "string"},
                    "choice_options_en": {"type": "array", "items": {"type": "string"}},
                    "choice_options_ar": {"type": "array", "items": {"type": "string"}},
                    "choice_options_nl": {"type": "array", "items": {"type": "string"}},
                    "choice_options_nl_a2": {"type": "array", "items": {"type": "string"}},
                },
                "required": [
                    "idx", "verdict", "quality_score", "playtest_engagement_score",
                    "originality_score", "translation_quality_score",
                    "arabic_naturalness_score", "nl_naturalness_score",
                    "nl_a2_clarity_score", "reason",
                ],
            },
        }
    },
    "required": ["decisions"],
}


def compact_card(c: dict) -> dict:
    d = {
        "idx": c["_idx"],
        "tier": c["boundary_tier"],
        "cat": c["primary_category"],
        "mode": c.get("_mode_kind", "standard"),
        "dyn": c.get("dynamic_mode", ""),
        "en": c["text_en"], "ar": c["text_ar"], "nl": c["text_nl"], "a2": c["text_nl_a2"],
        "fu_ar": c["follow_up_ar"], "fu_nl": c["follow_up_nl"], "fu_a2": c["follow_up_nl_a2"],
        "tw_ar": c["twist_variant_ar"], "tw_nl": c["twist_variant_nl"], "tw_a2": c["twist_variant_nl_a2"],
    }
    if c.get("dynamic_mode"):
        d["dyn_en"] = c.get("dynamic_text_en", "")
        d["dyn_ar"] = c.get("dynamic_text_ar", "")
        d["dyn_nl"] = c.get("dynamic_text_nl", "")
        d["dyn_a2"] = c.get("dynamic_text_nl_a2", "")
    if c.get("_mode_kind") == "choice_predict":
        d["cp_en"] = c.get("choice_prompt_en", "")
        d["cp_ar"] = c.get("choice_prompt_ar", "")
        d["cp_nl"] = c.get("choice_prompt_nl", "")
        d["cp_a2"] = c.get("choice_prompt_nl_a2", "")
        d["co_en"] = c.get("choice_options_en", [])
        d["co_ar"] = c.get("choice_options_ar", [])
        d["co_nl"] = c.get("choice_options_nl", [])
        d["co_a2"] = c.get("choice_options_nl_a2", [])
    return d


def build_prompt(cards: list[dict], chunk_no: int, total_chunks: int) -> str:
    payload = json.dumps([compact_card(c) for c in cards], ensure_ascii=False, indent=2)
    return f"""You are a ruthless Senior Editor & Multilingual Native Reviewer (EN / Light Modern AR / Natural Dutch NL / NT2 CEFR A2 Dutch) vetting AfterTen's new candidate cards (chunk {chunk_no}/{total_chunks}).

### STRICT >= 92/100 HUMAN-VOICE GATE
Reward **punchy, crystal-clear, 1-breath spoken questions (`7–14` AR words, `7–16` EN words)** that make real friends immediately laugh, gasp, or confess!
REJECT or aggressively shorten (`POLISH`) ANY card (expect ~25–40% rejection!) that triggers ANY of these failure modes:
1. **AI Sociology Essay / Wordiness (>15 AR words):** Multi-clause lectures (`حين...، كم من... وكم من...`, `أين ينتهي... ويبدأ...`), colon-metaphor intros, em-dash lists, or poetic prose nobody says aloud.
2. **Unclear / Nonsensical / Literal Translation:** Clumsy Arabic that makes you re-read twice to figure out what it even means.
3. Forced-weird WikiHow filler (`holding hands right now`, `Muppet`).
4. Reddit/TikTok/US-only tropes (`tax bracket`, `HOA`, `tipping iPad`, `prom`, `DMV`).
5. Loaded/accusatory or cartoon-villain premises most normal adults never experienced.
6. Boring HR Zoom icebreaker, coder trivia, or flat dead-air yes/no.
7. Gross-out shock bait (dirty socks, orgies, gore, body fluids), self-harm, or cliché textbook philosophy names.

### VERDICTS
- `APPROVE`: Already crisp (<= 14 AR words), unmistakably human, and 92+/100 across all 4 languages.
- `POLISH`: Great real human spark, but tighten down to 7–14 clear Arabic words & 7–16 EN words (plus crisp NL & NL A2). Keep ALL `{{p1}}`/`{{p2}}`/`{{p3}}` placeholders intact!
- `REJECT`: Wordy AI-slop, vague/nonsensical, cliché, or boring — score honestly below 90!

### SCORING BARS (for APPROVE/POLISH promotion)
`quality_score >= 92`, `playtest_engagement_score >= 90`, `originality_score >= 88`, `translation_quality_score >= 94`, `arabic_naturalness_score >= 94`, `nl_naturalness_score >= 90`, `nl_a2_clarity_score >= 88`.

### CARDS
{payload}

Do NOT call any file/shell tools. Return JSON via `finish`."""


async def run_chunk(item: tuple[int, list[dict]], total_chunks: int):
    chunk_no, cards = item
    out_file = OUT_DIR / f"chunk_{chunk_no:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("decisions", [])) >= len(cards):
                log(f"SKIP critique chunk {chunk_no}: {len(ex['decisions'])}")
                return len(ex["decisions"])
        except Exception:
            pass
    res = await agent(build_prompt(cards, chunk_no, total_chunks), schema=CRITIQUE_SCHEMA, role=f"Auto8h Critic c{chunk_no:02d}", model="pro")
    decs = res.get("decisions", []) if isinstance(res, dict) else []
    out_file.write_text(json.dumps({"chunk": chunk_no, "decisions": decs}, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"SAVED critique chunk {chunk_no}: {len(decs)}")
    return len(decs)


cards = json.loads(DEDUPED_PATH.read_text(encoding="utf-8")).get("cards", [])
chunks = [(i + 1, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(math.ceil(len(cards) / CHUNK_SIZE))]
n_waves = math.ceil(len(chunks) / CONCURRENCY)
total = 0
for w in range(n_waves):
    wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Auto8h Critique Wave {w + 1}/{n_waves} ({len(wave)} Pro Critics)")
    counts = await parallel(wave, lambda it: run_chunk(it, len(chunks)))
    total += sum(counts)

print(json.dumps({"run_id": RUN_ID, "chunks": len(chunks), "total_verdicts": total}, indent=2))
