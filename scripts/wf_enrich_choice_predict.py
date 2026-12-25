"""Enrich ~1,978 high-quality cards in-place with Guess-My-Choice (choice_predict) prompts & options via model='pro'."""

import json
import math
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "choice_enrich"
CANDIDATES_PATH = BASE_DIR / "candidates.json"
OUT_DIR = BASE_DIR / "drafts"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 50
CONCURRENCY = 10

SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "eligible": {"type": "boolean"},
                    "choice_prompt_en": {"type": "string"},
                    "choice_prompt_ar": {"type": "string"},
                    "choice_options_en": {"type": "array", "items": {"type": "string"}},
                    "choice_options_ar": {"type": "array", "items": {"type": "string"}},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": [
                    "id", "eligible", "choice_prompt_en", "choice_prompt_ar",
                    "choice_options_en", "choice_options_ar", "dynamic_text_en", "dynamic_text_ar", "reason",
                ],
            },
        }
    },
    "required": ["decisions"],
}


def build_prompt(cid: int, total_chunks: int, items: list[dict]) -> str:
    compact = [
        {
            "id": x["id"],
            "pool": x["pool"],
            "tier": x["boundary_tier"].replace("tier_", "T")[:2],
            "cat": x["primary_category"],
            "en": x["text_en"],
            "ar": x["text_ar"],
            "dyn_en": x["existing_dynamic_text_en"],
            "dyn_ar": x["existing_dynamic_text_ar"],
        }
        for x in items
    ]
    return f"""You are a Senior Game Designer & Native Arabic Writer enriching chunk {cid}/{total_chunks} ({len(items)} cards) of AfterTen with our new interactive **"Guess My Choice" (`choice_predict`)** mode!

HOW `choice_predict` PLAYS:
One player (`{ "{p1}" }`, e.g. Hassan) is in the spotlight. Every player — **including `{ "{p1}" }` themselves** — secretly picks one multiple-choice button predicting what `{ "{p1}" }` would ACTUALLY do/choose/say. Once everyone locks in, all answers reveal simultaneously showing whether friends read `{ "{p1}" }` right!

### STRICT DESIGN & QUALITY RULES
1. **Never force contrived options!** Set `eligible: false` (with empty strings/arrays) if the card ONLY works as an open-ended memory/story where 2–4 choices would feel awkward, generic, or ruined.
2. For `eligible: true`:
   - `choice_prompt_en` & `choice_prompt_ar`: crisp 10–26 word question targeting **`{ "{p1}" }` ONLY** (**ZERO `{ "{p2}" }`, ZERO `{ "{p3}" }`**!). End EN with `?`. Keep gender-neutral so ANY name (`حسن`, `سارة`, `Omar`) reads naturally!
   - `choice_options_en` & `choice_options_ar`: **EXACTLY 2, 3, or 4** short, punchy, mutually exclusive options (2–10 words each; exact same count & order in EN and AR!).
     - Prefer **3** options for rich nuanced choices, **2** for razor-sharp binary dilemmas, **4** for hilarious personality splits.
     - **Every option must be genuinely plausible and tempting!** ZERO cartoon-villain options, ZERO obviously "right" answer, ZERO placeholders (`{ "{p1}" }` etc.) inside options!
     - **ZERO lazy filler options:** NO `"Other"`, `"It depends"`, `"None of the above"`, `"Both"`, `"Neither"`, `"غير ذلك"`, `"حسب الموقف"`, `"لا شيء مما سبق"`.
3. **Pool-specific `dynamic_text_en`/`dynamic_text_ar` rules:**
   - If `pool == "std_triple_upgrade"`: ALSO write a natural open-ended `{ "{p1}" }`-only prediction prompt (`dynamic_text_en` & `dynamic_text_ar`, ZERO `{ "{p2}" }`/`{ "{p3}" }`) so this single row upgrades to triple-mode (`standard` + `predict1` + `choice_predict`)!
   - If `pool == "predict1_upgrade"` or `pool == "multi_triple_upgrade"`: return `""` for `dynamic_text_en` and `dynamic_text_ar` (we keep their existing dynamic text untouched!).
4. **Effortless spoken Light Modern Standard Arabic (`الفصحى الخفيفة العصرية`):** Natural, warm, human phrasing! NO literal English idioms/calques (`في نهاية المطاف`, `هل سبق لك أن قمت ب`, `قمت بارتكاب`), NO archaic words (`يؤرقك`, `ينتابك`, `يعتريك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `برمته`). Keep gender-neutral!

Do NOT call any file/shell tools. Return JSON via `finish`.

CARDS:
{json.dumps(compact, ensure_ascii=False)}"""


async def run_chunk(item: tuple[int, int, list[dict]]):
    cid, total_chunks, chunk_items = item
    out_file = OUT_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("decisions", [])) == len(chunk_items):
                log(f"SKIP choice draft {cid:02d}/{total_chunks}")
                return ex
        except Exception:
            pass
    res = await agent(build_prompt(cid, total_chunks, chunk_items), schema=SCHEMA, role=f"Choice Writer {cid:02d}", model="pro")
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "expected": len(chunk_items), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    elig = sum(1 for d in decisions if d.get("eligible"))
    log(f"SAVED choice draft {cid:02d}/{total_chunks}: eligible={elig}/{len(decisions)}")
    return payload


data = json.loads(CANDIDATES_PATH.read_text(encoding="utf-8"))
items = data["candidates"]
n_chunks = math.ceil(len(items) / CHUNK_SIZE)
chunks = [(i + 1, n_chunks, items[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
log(f"Enriching {len(items)} candidate cards -> {n_chunks} chunks (concurrency={CONCURRENCY})")

n_waves = math.ceil(n_chunks / CONCURRENCY)
all_res = []
for w in range(n_waves):
    wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Choice Draft Wave {w + 1}/{n_waves} ({len(wave)} Pro Designers)")
    wr = await parallel(wave, run_chunk)
    all_res.extend(wr)

all_d = [d for r in all_res for d in r.get("decisions", [])]
print(json.dumps({
    "reviewed": len(all_d),
    "eligible": sum(1 for d in all_d if d.get("eligible")),
    "skipped": sum(1 for d in all_d if not d.get("eligible")),
}, indent=2))
