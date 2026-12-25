"""Independent model='pro' double-check critic for Guess-My-Choice (choice_predict) drafts (>= 92/100 bar)."""

import json
import math
import re
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "choice_enrich"
CANDIDATES_PATH = BASE_DIR / "candidates.json"
DRAFTS_DIR = BASE_DIR / "drafts"
OUT_DIR = BASE_DIR / "critique"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE = 50
CONCURRENCY = 10

LAZY_OPT_RE = re.compile(
    r"^\s*(?:other|it depends|depends|none of the above|none|both|neither|all of the above|skip|something else|n/a|غير ذلك|حسب الموقف|حسب الظروف|لا شيء مما سبق|كلاهما|لا هذا ولا ذاك|الجميع|أخرى|شيء آخر)\s*\.?\s*$",
    re.I,
)
BANNED_AR_RE = re.compile(r"(?:في نهاية المطاف|هل سبق لك أن قمت ب|قمت بارتكاب|يؤرقك|ينتابك|يعتريك|محض|بيد أن|ناهيك عن|إزاء|برمته)")

SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "verdict": {"type": "string", "enum": ["APPROVE", "POLISH", "REJECT"]},
                    "choice_quality_score": {"type": "integer"},
                    "option_balance_score": {"type": "integer"},
                    "arabic_naturalness_score": {"type": "integer"},
                    "choice_prompt_en": {"type": "string"},
                    "choice_prompt_ar": {"type": "string"},
                    "choice_options_en": {"type": "array", "items": {"type": "string"}},
                    "choice_options_ar": {"type": "array", "items": {"type": "string"}},
                    "dynamic_text_en": {"type": "string"},
                    "dynamic_text_ar": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": [
                    "id", "verdict", "choice_quality_score", "option_balance_score",
                    "arabic_naturalness_score", "reason",
                ],
            },
        }
    },
    "required": ["decisions"],
}


def hyg_ok(d: dict, pool: str) -> bool:
    if not d.get("eligible"):
        return False
    pe = str(d.get("choice_prompt_en") or "").replace("{P1}", "{p1}").strip()
    pa = str(d.get("choice_prompt_ar") or "").replace("{P1}", "{p1}").strip()
    oe = [str(x or "").strip() for x in (d.get("choice_options_en") or []) if str(x or "").strip()]
    oa = [str(x or "").strip() for x in (d.get("choice_options_ar") or []) if str(x or "").strip()]
    if "{p1}" not in pe or "{p2}" in pe or "{p3}" in pe:
        return False
    if "{p1}" not in pa or "{p2}" in pa or "{p3}" in pa:
        return False
    if not (2 <= len(oe) <= 4 and len(oe) == len(oa)):
        return False
    if any(p in x for x in oe + oa for p in ("{p1}", "{p2}", "{p3}")):
        return False
    if any(LAZY_OPT_RE.match(x) for x in oe + oa):
        return False
    if len({x.lower() for x in oe}) < len(oe) or len(set(oa)) < len(oa):
        return False
    if BANNED_AR_RE.search(pa.replace("{p1}", "حسن") + " " + " ".join(oa)):
        return False
    if pool == "std_triple_upgrade":
        de = str(d.get("dynamic_text_en") or "").replace("{P1}", "{p1}").strip()
        da = str(d.get("dynamic_text_ar") or "").replace("{P1}", "{p1}").strip()
        if de and ("{p1}" not in de or "{p2}" in de or "{p3}" in de):
            return False
        if da and ("{p1}" not in da or "{p2}" in da or "{p3}" in da):
            return False
    return True


def build_prompt(cid: int, total_chunks: int, items: list[dict]) -> str:
    return f"""You are the Final Editor-in-Chief & Native Arabic Director double-checking chunk {cid}/{total_chunks} ({len(items)} cards) of AfterTen's interactive **"Guess My Choice" (`choice_predict`)** cards.

Mandate: **ZERO quality compromise — pass ONLY genuinely fun, balanced, natural `>= 92/100` cards!**
- `REJECT` if options feel forced, redundant, unbalanced, have an obvious "good person" vs "cartoon villain" answer, contain dry filler, feel stiff in Arabic, or score below threshold.
- `POLISH` great concepts to tighten punchy options (2–10 words each, mutually exclusive, tempting!), sharpen EN/AR prompts (exact `{ "{p1}" }` ONLY, ZERO `{ "{p2}" }`/`{ "{p3}" }`), and make Arabic effortless spoken Light MSA (`الفصحى الخفيفة العصرية`, gender-neutral for any name like `حسن` or `سارة`).
- `APPROVE` ONLY if already 92–99/100 in both languages with balanced, laugh/debate-worthy options!
- Keep `2–4` matched EN & AR options (exact same count/order, ZERO placeholders inside options, ZERO lazy filler). For `std_triple_upgrade`, keep `{ "{p1}" }` ONLY inside `dynamic_text_en`/`dynamic_text_ar` if present.

STRICT Passing bar:
- `choice_quality_score >= 92`
- `option_balance_score >= 90`
- `arabic_naturalness_score >= 94`

Do NOT call file/shell tools. Return JSON via `finish`.

DRAFTS:
{json.dumps(items, ensure_ascii=False)}"""


async def run_chunk(item: tuple[int, int, list[dict]]):
    cid, total_chunks, chunk_items = item
    out_file = OUT_DIR / f"chunk_{cid:02d}.json"
    if out_file.exists():
        try:
            ex = json.loads(out_file.read_text(encoding="utf-8"))
            if len(ex.get("decisions", [])) == len(chunk_items):
                log(f"SKIP choice critic {cid:02d}/{total_chunks}")
                return ex
        except Exception:
            pass
    res = await agent(build_prompt(cid, total_chunks, chunk_items), schema=SCHEMA, role=f"Choice Critic {cid:02d}", model="pro")
    decisions = res.get("decisions", []) if isinstance(res, dict) else []
    payload = {"chunk_id": cid, "expected": len(chunk_items), "decisions": decisions}
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log(
        f"SAVED choice critic {cid:02d}/{total_chunks}: "
        f"A={sum(d.get('verdict')=='APPROVE' for d in decisions)}, "
        f"P={sum(d.get('verdict')=='POLISH' for d in decisions)}, "
        f"R={sum(d.get('verdict')=='REJECT' for d in decisions)}"
    )
    return payload


cands_by_id = {c["id"]: c for c in json.loads(CANDIDATES_PATH.read_text(encoding="utf-8"))["candidates"]}
drafts = [d for f in sorted(DRAFTS_DIR.glob("chunk_*.json")) for d in json.loads(f.read_text(encoding="utf-8")).get("decisions", [])]

hyg_items = []
for d in drafts:
    meta = cands_by_id.get(d.get("id"))
    if not meta:
        continue
    if hyg_ok(d, meta["pool"]):
        hyg_items.append({
            "id": d["id"],
            "pool": meta["pool"],
            "tier": meta["boundary_tier"].replace("tier_", "T")[:2],
            "base_en": meta["text_en"],
            "choice_prompt_en": d["choice_prompt_en"],
            "choice_prompt_ar": d["choice_prompt_ar"],
            "choice_options_en": d["choice_options_en"],
            "choice_options_ar": d["choice_options_ar"],
            "dynamic_text_en": d.get("dynamic_text_en", ""),
            "dynamic_text_ar": d.get("dynamic_text_ar", ""),
        })

log(f"Loaded {len(drafts)} drafts -> {len(hyg_items)} passed deterministic hygiene for Pro double-check")

n_chunks = math.ceil(len(hyg_items) / CHUNK_SIZE)
chunks = [(i + 1, n_chunks, hyg_items[i * CHUNK_SIZE : (i + 1) * CHUNK_SIZE]) for i in range(n_chunks)]
n_waves = math.ceil(n_chunks / CONCURRENCY)
all_res = []
for w in range(n_waves):
    wave = chunks[w * CONCURRENCY : (w + 1) * CONCURRENCY]
    phase(f"Choice Critic Wave {w + 1}/{n_waves} ({len(wave)} Pro Critics)")
    wr = await parallel(wave, run_chunk)
    all_res.extend(wr)

all_d = [d for r in all_res for d in r.get("decisions", [])]
print(json.dumps({
    "hygienic_in": len(hyg_items),
    "reviewed": len(all_d),
    "approve": sum(d.get("verdict") == "APPROVE" for d in all_d),
    "polish": sum(d.get("verdict") == "POLISH" for d in all_d),
    "reject": sum(d.get("verdict") == "REJECT" for d in all_d),
}, indent=2))
