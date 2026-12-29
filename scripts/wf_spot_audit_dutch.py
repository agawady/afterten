"""Stratified 160-card Native Dutch Director spot-audit (4 parallel model='pro' auditors) checking naturalness & CEFR A2 accuracy."""

import json
import random
from pathlib import Path

ROOT = Path(WORKSPACES[0]) / "question-engine" if WORKSPACES else Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
BASE_DIR = ROOT / "data" / "dutch_translate"
WORKLIST_PATH = BASE_DIR / "worklist.json"
CHUNKS_DIR = BASE_DIR / "chunks"
REPAIR_CHUNKS_DIR = BASE_DIR / "repair_chunks"
OUT_PATH = BASE_DIR / "spot_polishes.json"

SCHEMA = {
    "type": "object",
    "properties": {
        "nl_naturalness_avg": {"type": "number"},
        "nl_a2_clarity_avg": {"type": "number"},
        "fidelity_avg": {"type": "number"},
        "summary_notes": {"type": "string"},
        "polishes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "text_nl": {"type": "string"},
                    "text_nl_a2": {"type": "string"},
                    "dyn_nl": {"type": "string"},
                    "dyn_nl_a2": {"type": "string"},
                    "cp_nl": {"type": "string"},
                    "cp_nl_a2": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["id", "reason"],
            },
        },
    },
    "required": ["nl_naturalness_avg", "nl_a2_clarity_avg", "fidelity_avg", "summary_notes", "polishes"],
}

wl = json.loads(WORKLIST_PATH.read_text(encoding="utf-8"))
by_id_tr = {}
for d in (CHUNKS_DIR, REPAIR_CHUNKS_DIR):
    if d.exists():
        for f in sorted(d.glob("*.json")):
            for r in json.loads(f.read_text(encoding="utf-8")).get("translations", []):
                if r.get("id"):
                    by_id_tr[str(r["id"])] = r

random.seed(2026)
buckets = {"T1": [], "T2": [], "T3": [], "T4": [], "T5": []}
for src in wl["items"]:
    tr = by_id_tr.get(src["id"])
    if not tr:
        continue
    row = {
        "id": src["id"],
        "t": src["t"],
        "dm": src.get("dm", ""),
        "en": src["en"],
        "text_nl": tr.get("text_nl", ""),
        "text_nl_a2": tr.get("text_nl_a2", ""),
        "dyn_en": src.get("dyn", ""),
        "dyn_nl": tr.get("dyn_nl", ""),
        "dyn_nl_a2": tr.get("dyn_nl_a2", ""),
        "cp_en": src.get("cp", ""),
        "cp_nl": tr.get("cp_nl", ""),
        "cp_nl_a2": tr.get("cp_nl_a2", ""),
    }
    buckets.setdefault(src["t"], []).append(row)

sample = []
for t_key in ("T1", "T2", "T3", "T4", "T5"):
    pool = buckets.get(t_key, [])
    random.shuffle(pool)
    sample.extend(pool[:32])
random.shuffle(sample)

chunks = [(i + 1, sample[i * 40 : (i + 1) * 40]) for i in range(4)]


async def run_audit(item):
    cid, rows = item
    prompt = f"""You are a Native Dutch Editor-in-Chief & NT2 (CEFR A2) Examiner auditing sample batch {cid}/4 ({len(rows)} cards) of **AfterTen**'s new Dutch (`text_nl`) and Dutch A2 (`text_nl_a2`) translations.

Score on 0–100:
- `nl_naturalness_avg`: Does `*_nl` sound like real, warm, witty spoken Dutch at 10 PM (`je/jij`, zero English calques)?
- `nl_a2_clarity_avg`: Is `*_nl_a2` genuinely accessible for a CEFR A2 learner while preserving the humor/depth?
- `fidelity_avg`: Do both preserve the exact meaning & tone of English?

Only include a card in `polishes` if you can meaningfully improve it (and keep exact placeholders `{{p1}}`/`{{p2}}`/`{{p3}}` matching English!). Do NOT call file/shell tools. Return JSON via `finish`.

CARDS:
{json.dumps(rows, ensure_ascii=False)}"""
    return await agent(prompt, schema=SCHEMA, role=f"Dutch Spot Auditor {cid}", model="pro")


phase("Spot-Auditing 160 Stratified Dutch & Dutch A2 Cards (4 Pro Directors)")
res = await parallel(chunks, run_audit)

avg_nl = round(sum(r["nl_naturalness_avg"] for r in res) / len(res), 2)
avg_a2 = round(sum(r["nl_a2_clarity_avg"] for r in res) / len(res), 2)
avg_fid = round(sum(r["fidelity_avg"] for r in res) / len(res), 2)
polishes = [p for r in res for p in r.get("polishes", [])]

out = {
    "sample_size": len(sample),
    "nl_naturalness_avg": avg_nl,
    "nl_a2_clarity_avg": avg_a2,
    "fidelity_avg": avg_fid,
    "notes": [r["summary_notes"] for r in res],
    "polishes": polishes,
}
OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"sample_size": len(sample), "nl_naturalness_avg": avg_nl, "nl_a2_clarity_avg": avg_a2, "fidelity_avg": avg_fid, "polishes": len(polishes)}, indent=2))
