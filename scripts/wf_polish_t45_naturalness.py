"""Dynamic run_workflow script: Pass 2 surgical Pro polish for Tier 5 relatability + effortless spoken Arabic."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "t45_expansion"
INPUT_PATH = BASE_DIR / "pass2_input.json"
OUT_DIR = BASE_DIR / "pass2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 49

SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "action": {"type": "string", "enum": ["KEEP", "EDIT", "DROP"]},
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "follow_up_en": {"type": "string"},
                    "follow_up_ar": {"type": "string"},
                    "twist_variant_en": {"type": "string"},
                    "twist_variant_ar": {"type": "string"},
                    "note": {"type": "string"},
                },
                "required": ["id", "action", "note"],
            },
        }
    },
    "required": ["decisions"],
}


def build_prompt(chunk_id: int, items: list[dict]) -> str:
    payload = [
        {
            "id": c["id"],
            "tier": c["boundary_tier"],
            "en": c["text_en"],
            "ar": c["text_ar"],
            "fu_en": c["follow_up_en"],
            "fu_ar": c["follow_up_ar"],
            "tw_en": c["twist_variant_en"],
            "tw_ar": c["twist_variant_ar"],
        }
        for c in items
    ]
    cards_json = json.dumps(payload, ensure_ascii=False)
    return f"""You are the Head Native Arabic Editor & Relatability Director for AfterTen (bilingual EN + Light Modern Standard Arabic hangout card game).

Our user just spot-checked our newly added Tier 4 & non-sexual Tier 5 cards and caught TWO REAL flaws you must fix cleanly across chunk #{chunk_id} ({len(items)} cards):

### FLAW 1 — Over-dramatic / Villain-coded / Unrelatable Premises (especially Tier 5)
When AI writes "no-limits non-sexual Tier 5", it sometimes assumes people are cartoon villains or lived through rare, exaggerated situations that kill a real room because everyone says "uh, never happened to me."
- **BAD (too extreme/rare):**
  *"When did a tiny crumb of authority make you secretly enjoy watching someone wait, ask politely, or sweat for your approval?"*
  → *"متى جعلك فتات صغير من السلطة تستمتع في سرك برؤية شخص ينتظر أو يترجى أو يتصبب عرقاً لينال موافقتك؟"*
- **FIXED (bold, honest, AND relatable to normal people):**
  EN: *"Have you ever secretly enjoyed having a small edge or power over someone who usually looks down on you—even for a minute?"*
  AR: *"هل شعرت يوماً بنشوة خفية عندما امتلكت أفضلية أو سلطة صغيرة على شخص يتعالى عليك عادةً، ولو لدقيقة؟"*
  (Only use `DROP` if the core premise is truly unsalvageably extreme/weird/unrelatable — aim for very few drops, at most 0-2 per chunk! Prefer `EDIT` to ground the premise so real friends instantly have a real answer!)

### FLAW 2 — Literary / English-Calque Arabic (MUST sound like effortless spoken Arabic at a midnight hangout!)
Do NOT translate English metaphors word-for-word! Rewrite metaphors into plain, crisp, natural Light Modern Standard Arabic (`الفصحى الخفيفة العصرية`) that real educated friends actually say aloud without sounding like a translated novel.
Look at the exact user-flagged anchors:
- **BAD Arabic:** *"ما الجملة الواحدة التي قالها شخص كنت تحبه، بهدوء ودون صراخ، فأطفأت فوراً رغبتك في تمنّي الخير له والوقوف في صفه؟"* ("switched off your urge to root for them" translated literally!)
- **GOOD Arabic:** *"ما الجملة التي قالها شخص كنت تحبه، بهدوء ودون صراخ، وجعلتك تتوقف فجأة عن تمنّي الخير له؟"*
- **BAD Arabic:** *"حب من نشأت وأنت تظنه بلا شروط حتى كشفت لك الحياة البنود الصغيرة المكتوبة في الهامش؟"* ("handed you the fine print" — nobody says that in Arabic!)
- **GOOD Arabic:** *"من الشخص الذي كنت تظن أن حبه لك بلا شروط، ثم اكتشفت مع الوقت أن له شروطاً خفية؟"*
- **BAD Arabic:** *"يصغر حجمه ويقترب وقته فعلاً"* ("shrinking and running out of time")
- **GOOD Arabic:** *"يكبر في السن فعلاً وأن وقتنا معه محدود"*
- **BAD Arabic:** *"يتصبب عرقاً لينال موافقتك"*, *"فتات صغير من السلطة"*, *"ما القصة العائلية القاسية... تتجمّد الجلسة"* (heavy dramatic phrasing!) → simplify to natural warm/sharp conversational Arabic (*"يتوتر لينال موافقتك"*, *"يتغير الجو تماماً لو حكيتها بجدية"*).

### ALSO CHECK `follow_up_ar` AND `twist_variant_ar`!
If the main Arabic is great but `fu_ar` or `tw_ar` has clunky/translated/literary phrasing or English idioms translated literally, return `action="EDIT"` and provide ONLY the updated fields!

### HARD RULES
1. Return EXACTLY ONE decision for EVERY `id` in this chunk (`KEEP`, `EDIT`, or `DROP`).
2. Keep `KEEP` for cards that are already genuinely relatable AND read completely naturally aloud in Arabic (no forced idioms, no theatrical melodrama).
3. For `EDIT`, include ONLY the fields you actually changed. Every edited `text_en` MUST end with `?`. NEVER introduce:
   - pointing prompts (`who in this room`, `من في هذه الجلسة`, `من بيننا`, `أشر إلى`)
   - gender-locking (`كيف ستشعرين`, `your wife/husband`)
   - sexual content in non-sexual Tier 5 cards
   - banned Arabic calques (`في نهاية المطاف`, `هل سبق لك أن قمت ب`, `قمت بارتكاب`, `الشخص المتواجد في هذه الغرفة`, `في حال أتيحت لك الفرصة ل`, `لو كان بإمكانك أن تقوم ب`) or archaic words (`يؤرقك`, `ينتابك`, `يعتريك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `جلّ`, `حريّ`, `لعمري`, `غضون`, `البتة`, `برمته`, `شأنه`)
   - escaped quotes or `"none"`/`"لا يوجد"`.
4. Do NOT preserve a stiff metaphor just because the English has one — make the Arabic breathe naturally!

Do NOT call any file/shell tools. Return JSON via `finish`.

CARDS:
{cards_json}"""


async def run_chunk(item: tuple[int, list[dict]]):
    cid, chunk_cards = item
    out_file = OUT_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            existing = json.loads(out_file.read_text(encoding="utf-8"))
            if len(existing.get("decisions", [])) == len(chunk_cards):
                log(f"SKIP pass2 chunk {cid:02d}: already done ({len(existing['decisions'])})")
                return existing
        except Exception:
            pass

    res = await agent(
        build_prompt(cid, chunk_cards),
        schema=SCHEMA,
        role=f"Pass2 Editor {cid:02d}",
        model="pro",
    )
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "expected": len(chunk_cards), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    k = sum(1 for d in decisions if d.get("action") == "KEEP")
    e = sum(1 for d in decisions if d.get("action") == "EDIT")
    dr = sum(1 for d in decisions if d.get("action") == "DROP")
    log(f"SAVED pass2 chunk {cid:02d}: total={len(decisions)} (KEEP={k}, EDIT={e}, DROP={dr})")
    return payload


data = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
cards = data["cards"]
n_chunks = math.ceil(len(cards) / CHUNK_SIZE)
chunks = [(i + 1, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Loaded {len(cards)} cards -> {n_chunks} Pass 2 chunks")

wave1 = chunks[:6]
wave2 = chunks[6:]

phase(f"Pass 2 Wave 1 ({len(wave1)} Pro Editors)")
r1 = await parallel(wave1, run_chunk)

phase(f"Pass 2 Wave 2 ({len(wave2)} Pro Editors)")
r2 = await parallel(wave2, run_chunk)

all_d = [d for r in (r1 + r2) for d in r.get("decisions", [])]
print(json.dumps({
    "chunks": len(r1 + r2),
    "total": len(all_d),
    "keep": sum(1 for d in all_d if d.get("action") == "KEEP"),
    "edit": sum(1 for d in all_d if d.get("action") == "EDIT"),
    "drop": sum(1 for d in all_d if d.get("action") == "DROP"),
}, indent=2))
