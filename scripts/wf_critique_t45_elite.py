"""Dynamic run_workflow script: ruthless model='pro' Senior Editorial + Arabic QA gate on deduplicated T4/T5 candidates."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "t45_expansion"
DEDUPED_PATH = BASE_DIR / "deduped_candidates.json"
CRITIQUE_DIR = BASE_DIR / "critique"
CRITIQUE_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 48

VERDICT_SCHEMA = {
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
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "follow_up_en": {"type": "string"},
                    "follow_up_ar": {"type": "string"},
                    "twist_variant_en": {"type": "string"},
                    "twist_variant_ar": {"type": "string"},
                    "score_spice_unfiltered": {"type": "integer"},
                    "score_emotional_depth": {"type": "integer"},
                    "reason": {"type": "string"},
                },
                "required": [
                    "idx",
                    "verdict",
                    "quality_score",
                    "playtest_engagement_score",
                    "originality_score",
                    "translation_quality_score",
                    "arabic_naturalness_score",
                    "reason",
                ],
            },
        }
    },
    "required": ["decisions"],
}


def build_critic_prompt(chunk_id: int, items: list[dict]) -> str:
    compact = []
    for c in items:
        compact.append({
            "idx": c["_idx"],
            "batch": c["_batch_id"],
            "tier": c["boundary_tier"],
            "cat": c["primary_category"],
            "vibes": c["vibe_tags"],
            "spice": c["score_spice_unfiltered"],
            "depth": c["score_emotional_depth"],
            "en": c["text_en"],
            "ar": c["text_ar"],
            "fu_en": c["follow_up_en"],
            "fu_ar": c["follow_up_ar"],
            "tw_en": c["twist_variant_en"],
            "tw_ar": c["twist_variant_ar"],
        })
    cards_json = json.dumps(compact, ensure_ascii=False)
    return f"""You are the Senior Bilingual Editor-in-Chief & Playtest Critic for AfterTen (an elite bilingual EN + Light Modern Standard Arabic hangout game).

Review chunk #{chunk_id} ({len(items)} newly generated Tier 4 & non-sexual Tier 5 candidate cards).
Our user's explicit mandate: **ZERO QUALITY COMPROMISE — these cards must be HIGHER quality than our existing 9,947 production database!**

YOUR 3 POSSIBLE VERDICTS (return EXACTLY ONE decision for EVERY `idx` in this chunk):
1. `APPROVE` — Already a 92–99/100 banger! Sharp, fresh, punchy English; effortless spoken Light Modern Standard Arabic (`الفصحى الخفيفة العصرية`); follow-up digs deeper (never repeats); twist is genuinely fun; zero pointing/gender-lock/cliché/calque.
2. `POLISH` — Strong core concept worth keeping, BUT you can elevate its English punchiness, fix stiff/translated Arabic, sharpen a weak follow-up/twist, or recalibrate `score_spice_unfiltered`/`score_emotional_depth`. When returning `POLISH`, include ONLY the improved fields (`text_en`, `text_ar`, `follow_up_en`, `follow_up_ar`, `twist_variant_en`, `twist_variant_ar`, `score_spice_unfiltered`, `score_emotional_depth`). Make sure any polished `text_en` ends with `?`, Arabic uses natural MSA with ZERO banned calques/archaic words, and ZERO `point_at_someone` wording!
3. `REJECT` — Weak, forgettable, cliché, preachy, therapist-speak, too wordy, US-only trivia, repeats a tired angle, accidentally sexual in a non-sexual Tier 5 batch, gross-out/harmful, OR below 90/100 vs our best cards. Be genuinely ruthless — typically 8–18% of raw AI drafts deserve `REJECT`!

SCORING CALIBRATION (honest integer scores 0–100):
- For `APPROVE` / `POLISH`, only pass cards that genuinely earn:
  - `quality_score` >= 90 (typically 91–98; reserve 97–98 for absolute jaw-droppers!)
  - `playtest_engagement_score` >= 88
  - `originality_score` >= 86
  - `translation_quality_score` >= 92
  - `arabic_naturalness_score` >= 92
- For `REJECT`, score honestly below 88 so the downstream gate clearly sees why.

ARABIC (`الفصحى الخفيفة العصرية`) CHECKLIST — fix via `POLISH` if violated:
- Sound like real smart friends speaking Arabic at midnight (fluid, crisp, natural rhythm).
- ZERO calques: في نهاية المطاف / هل سبق لك أن قمت ب / قمت بارتكاب / في حال أتيحت لك الفرصة ل / لو كان بإمكانك أن تقوم ب / الشخص المتواجد في هذه الغرفة / بشكل فوري إلى حد ما.
- ZERO archaic words: يؤرقك / ينتابك / يعتريك / محض / بيد أن / ناهيك عن / إزاء / جلّ / حريّ / لعمري / غضون / البتة / برمته / شأنه.
- ZERO gender-locking (keep inclusive/masculine-generic MSA unless symmetric).
- ZERO pointing ("من في هذه الجلسة", "أشر إلى").
- ZERO escaped quotes or "none"/"لا يوجد".
- For `tier_5_no_limits`, keep `score_spice_unfiltered` >= 65.

Do NOT call any shell or file tools. Return the JSON matching the schema via `finish`.

CANDIDATE CARDS:
{cards_json}"""


async def run_chunk(item: tuple[int, list[dict]]):
    cid, chunk_cards = item
    out_file = CRITIQUE_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            existing = json.loads(out_file.read_text(encoding="utf-8"))
            if len(existing.get("decisions", [])) == len(chunk_cards):
                log(f"SKIP chunk {cid:02d}: already has {len(existing['decisions'])} verdicts")
                return {"chunk_id": cid, "count": len(existing["decisions"]), "skipped": True}
        except Exception:
            pass

    res = await agent(
        build_critic_prompt(cid, chunk_cards),
        schema=VERDICT_SCHEMA,
        role=f"Critic Chunk {cid:02d}",
        model="pro",
    )
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "expected": len(chunk_cards), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    approved = sum(1 for d in decisions if d.get("verdict") == "APPROVE")
    polished = sum(1 for d in decisions if d.get("verdict") == "POLISH")
    rejected = sum(1 for d in decisions if d.get("verdict") == "REJECT")
    log(f"SAVED chunk {cid:02d}: total={len(decisions)} (A={approved}, P={polished}, R={rejected})")
    return {"chunk_id": cid, "count": len(decisions), "approve": approved, "polish": polished, "reject": rejected}


data = json.loads(DEDUPED_PATH.read_text(encoding="utf-8"))
cards = data["cards"]
n_chunks = math.ceil(len(cards) / CHUNK_SIZE)
chunks = [(i + 1, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Loaded {len(cards)} deduped cards -> {n_chunks} critic chunks (size ~{CHUNK_SIZE})")

half = math.ceil(len(chunks) / 2)
wave1 = chunks[:half]
wave2 = chunks[half:]

phase(f"Critic Wave 1 ({len(wave1)} Pro Critics)")
r1 = await parallel(wave1, run_chunk)

phase(f"Critic Wave 2 ({len(wave2)} Pro Critics)")
r2 = await parallel(wave2, run_chunk)

all_r = r1 + r2
print(json.dumps({
    "chunks": len(all_r),
    "total_reviewed": sum(x.get("count", 0) for x in all_r),
    "approved": sum(x.get("approve", 0) for x in all_r),
    "polished": sum(x.get("polish", 0) for x in all_r),
    "rejected": sum(x.get("reject", 0) for x in all_r),
}, indent=2))
