"""Stage 1 full-corpus natural-Arabic & anti-overdetail sweep across ALL 12,705 live cards (128 chunks, 11 waves x 12 Pro Editors)."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "polish_sweep"
SNAPSHOT_PATH = BASE_DIR / "snapshot.json"
OUT_DIR = BASE_DIR / "stage1"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 100
CONCURRENCY = 12

# Token-efficient schema: omit clean KEEP cards entirely; only emit REWRITE or QUARANTINE!
# IMPORTANT: Never put empty string "" inside any JSON schema enum!
SCHEMA = {
    "type": "object",
    "properties": {
        "reviewed_count": {"type": "integer"},
        "actions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "action": {"type": "string", "enum": ["REWRITE", "QUARANTINE"]},
                    "issue_type": {"type": "string", "enum": ["stiff_arabic", "over_detailed", "both", "unsalvageable_narrow"]},
                    "text_en": {"type": "string"},
                    "text_ar": {"type": "string"},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "choice_prompt_en": {"type": "string"},
                    "choice_prompt_ar": {"type": "string"},
                    "choice_options_en": {"type": "array", "items": {"type": "string"}},
                    "choice_options_ar": {"type": "array", "items": {"type": "string"}},
                    "follow_up_ar": {"type": "string"},
                    "twist_variant_ar": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["id", "action", "issue_type", "reason"],
            },
        },
    },
    "required": ["reviewed_count", "actions"],
}


def compact_card(c: dict) -> dict:
    obj = {"id": c["id"], "tier": c["tier"], "en": c["text_en"], "ar": c["text_ar"]}
    if c.get("follow_up_ar"):
        obj["fu_ar"] = c["follow_up_ar"]
    if c.get("twist_variant_ar"):
        obj["tw_ar"] = c["twist_variant_ar"]
    if c.get("dynamic_mode"):
        obj["dm"] = c["dynamic_mode"]
        obj["d_en"] = c["dynamic_text_en"]
        obj["d_ar"] = c["dynamic_text_ar"]
    if c.get("choice_prompt_en"):
        obj["c_en"] = c["choice_prompt_en"]
        obj["c_ar"] = c["choice_prompt_ar"]
        obj["o_en"] = c["choice_options_en"]
        obj["o_ar"] = c["choice_options_ar"]
    return obj


def build_prompt(cid: int, total_chunks: int, items: list[dict]) -> str:
    compact = [compact_card(c) for c in items]
    return f"""You are the Chief Arabic Editor & Question Simplification Director auditing chunk {cid}/{total_chunks} ({len(items)} live AfterTen cards).

The user caught TWO specific quality issues and asked us to audit **every single card**:

### ISSUE 1: Stiff / Unnatural / Weird Arabic (`stiff_arabic`)
Arabic MUST sound like **simple, warm, effortless spoken Light Modern Standard Arabic (`الفصحى الخفيفة العصرية`)** — how smart normal friends actually talk at 10 PM!
**Rewrite immediately** if ANY Arabic field (`ar`, `d_ar`, `c_ar`, `o_ar`, `fu_ar`, `tw_ar`) contains:
- Literal English idioms or stiff metaphors: `القشة الأخيرة` ("final straw"), `نسختك السابقة` ("past self"), `لمحة غيرة` ("flash of jealousy"), `يكسر صمودك` ("breaks your resolve"), `فشلاً ذريعاً` ("bombs"), `في الخفاء` ("secretly"), `تنشق الأرض وتبتلعك` ("wanted to vanish"), `بنود الهامش` ("fine print"), `متحف مهذب` ("polite museum"), `حازوقة عنيفة` ("violent hiccups"), `بلا سبب منطقي` ("irrationally").
- Heavy/formal/news-anchor wording: `على نحو`, `بصورة`, `في خضم`, `في أعماق`, `في نهاية المطاف`, `هل سبق لك أن قمت ب`, `قمت بارتكاب`, `يؤرقك`, `ينتابك`, `يعتريك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `برمته`, `طوال الوقت`, `تتظاهر بأنك`, `تتكبّد`, `بصفتك`, `حيال`, `دونما`, `مما لا شك`, `ثنايا`, `غضون`, `تُرى`.
- Stiff long constructions instead of clean direct phrasing:
  - ❌ `ما أسخف حيلة تظاهرت فيها بالثقة لتبهر شخصاً كنت معجباً به في صغرك؟` → ✅ `إيه أغبى حاجة` no — keep Light MSA: `ما أغرب حركة عملتها في صغرك لتظهر واثقاً أمام شخص أعجبت به؟`
  - ❌ `ما القصة المضحكة جداً من حياتك التي تفشل فشلاً ذريعاً في كل مرة ترويها؟` → ✅ `ما الموقف المضحك في حياتك الذي لا يضحك أحداً كلما حكيته؟`
  - ❌ `في أي موقف متكرر تتظاهر بأنك لا تفهم أو لا تجيد التصرف؟` → ✅ `في أي موقف تتعمّد ألا تظهر مهارتك فيه حتى يفعله غيرك بدلاً منك؟`
- Keep gender-neutral!

### ISSUE 2: Over-Detailed / Hyper-Specific Scenarios (`over_detailed`)
The user said: *"في أسئلة بتبقى تفاصيلها كتير أوي — ما هي المرة التي عملت فيها كذا وخلاص، مش لازم تقعد تفصص في الموقف بحيث إنه يبقى حاجة مستحيل إنها تحصل!"*
**Simplify BOTH `text_en` AND `text_ar` (and `d_en`/`d_ar`, `c_en`/`c_ar` if present)** whenever a card:
- Stacks 2+ unnecessary conditions, numbers, time periods, or cinematic sub-clauses (*"Six quiet months after a peaceful breakup..."*, *"A year after a peaceful split, your ex calls during a family scare because you calm them best..."*, *"When you finally met someone in person after months of chatting..."*).
- Forces a hyper-specific setup that 70% of normal people can't relate to.
- Target crisp, direct, universally relatable 10 PM phrasing (**8–20 words EN**, one-breath AR)!
  - ❌ *"When you carry fresh warm bread home in a paper bag, how do you justify the mysteriously missing crispy corner?"* → ✅ *"Do you ever eat part of the fresh bread on the way home before anyone sees it?"* / `هل تأكل جزءاً من الخبز الطازج في الطريق للبيت قبل أن يصل؟`
  - Keep the **soul and punch** of great philosophical dilemmas & dynamic cards — just trim bloat!

### ISSUE 3: When to `QUARANTINE` (`unsalvageable_narrow`)
ONLY mark `action: "QUARANTINE"` if the **core premise itself** is so contrived, impossible, cartoon-villain, bizarre, or niche that simplifying it leaves nothing good behind. (Be thoughtful — prefer `REWRITE` if the core idea is fun!) Quarantined cards are moved safely to a side database (never permanently lost).

### RULES
- **DO NOT emit clean cards!** Only include cards needing `REWRITE` or `QUARANTINE` in `actions`. Keep `reviewed_count = {len(items)}`.
- **Only include fields you actually changed** (leave unchanged optional fields omitted!).
- **STRICT PLACEHOLDER PRESERVATION:**
  - If `dm == "predict1"`: keep exact `{ "{p1}" }` ONLY in `d_en`/`d_ar`.
  - If `dm` is `"vs2"` or `"spotlight2"`: keep exact `{ "{p1}" }` and `{ "{p2}" }` in `d_en`/`d_ar` (`و{ "{p2}" }` no space after `و`).
  - If `dm == "rank3"`: keep exact `{ "{p1}" }`, `{ "{p2}" }`, `{ "{p3}" }` in `d_en`/`d_ar`.
  - If `c_en` is present: keep exact `{ "{p1}" }` ONLY in `c_en`/`c_ar`; if changing `o_en`/`o_ar`, keep EXACT same count (2–4) and ZERO placeholders!
  - ZERO placeholders in `en`, `ar`, `fu_ar`, `tw_ar`!
- Keep `text_en` ending with `?`. Maintain strict tier safety (don't soften T5 to T1 or spice up T1!).

Do NOT call file/shell tools. Return JSON via `finish`.

CARDS:
{json.dumps(compact, ensure_ascii=False)}"""


async def run_chunk(item: tuple[int, int, list[dict]]):
    cid, total_chunks, chunk_cards = item
    out_file = OUT_DIR / f"chunk_{cid:03d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if ex.get("reviewed_count") == len(chunk_cards):
                log(f"SKIP s1 {cid:03d}/{total_chunks}")
                return ex
        except Exception:
            pass
    res = await agent(build_prompt(cid, total_chunks, chunk_cards), schema=SCHEMA, role=f"Polish S1 {cid:03d}", model="pro")
    actions = res.get("actions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "reviewed_count": len(chunk_cards), "actions": actions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    rw = sum(1 for a in actions if a.get("action") == "REWRITE")
    qr = sum(1 for a in actions if a.get("action") == "QUARANTINE")
    log(f"SAVED s1 {cid:03d}/{total_chunks}: REWRITE={rw}, QUARANTINE={qr}")
    return payload


data = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
cards = data["cards"]
n_chunks = math.ceil(len(cards) / CHUNK_SIZE)
chunks = [(i + 1, n_chunks, cards[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Stage 1 auditing {len(cards):,} live cards -> {n_chunks} chunks (concurrency={CONCURRENCY})")

n_waves = math.ceil(n_chunks / CONCURRENCY)
all_res = []
for w in range(n_waves):
    wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Polish Sweep S1 Wave {w + 1}/{n_waves} ({len(wave)} Pro Editors)")
    wr = await parallel(wave, run_chunk)
    all_res.extend(wr)

all_a = [a for r in all_res for a in r.get("actions", [])]
print(json.dumps({
    "reviewed": sum(r.get("reviewed_count", 0) for r in all_res),
    "rewrites": sum(1 for a in all_a if a.get("action") == "REWRITE"),
    "quarantine_flagged": sum(1 for a in all_a if a.get("action") == "QUARANTINE"),
    "by_issue": {
        k: sum(1 for a in all_a if a.get("issue_type") == k)
        for k in ("stiff_arabic", "over_detailed", "both", "unsalvageable_narrow")
    },
}, indent=2))
