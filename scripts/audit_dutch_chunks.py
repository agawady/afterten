"""Validate 100% coverage, field parity, placeholder safety, and non-English translation across all Dutch chunks."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BASE_DIR = PROJECT_ROOT / "data" / "dutch_translate"
WORKLIST_PATH = BASE_DIR / "worklist.json"
CHUNKS_DIR = BASE_DIR / "chunks"
REPAIR_CHUNKS_DIR = BASE_DIR / "repair_chunks"
REPAIR_OUT = BASE_DIR / "repair_list.json"
AUDIT_OUT = BASE_DIR / "audit_report.json"

NONE_RE = re.compile(r"^\s*(?:none|n/a|null|nil|undefined)\s*\.?\s*$", re.I)


def has_any_ph(s: str) -> bool:
    return any(p in s for p in ("{p1}", "{p2}", "{p3}"))


def check_dyn_ph(dm: str, s: str) -> bool:
    if dm == "predict1":
        return "{p1}" in s and "{p2}" not in s and "{p3}" not in s
    if dm in ("vs2", "spotlight2"):
        return "{p1}" in s and "{p2}" in s and "{p3}" not in s
    if dm == "rank3":
        return "{p1}" in s and "{p2}" in s and "{p3}" in s
    return False


def norm(v: object) -> str:
    return str(v or "").replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}").replace("```", "").strip()


def validate_one(src: dict, tr: dict | None) -> list[str]:
    errs: list[str] = []
    if not tr:
        return ["missing"]
    for lang in ("nl", "nl_a2"):
        txt = norm(tr.get(f"text_{lang}"))
        if not txt or NONE_RE.match(txt):
            errs.append(f"empty_text_{lang}")
        elif has_any_ph(txt):
            errs.append(f"ph_in_text_{lang}")
        elif len(src["en"]) > 20 and txt.lower() == src["en"].lower():
            errs.append(f"untranslated_text_{lang}")

        if src.get("fu"):
            fu = norm(tr.get(f"fu_{lang}"))
            if not fu or NONE_RE.match(fu):
                errs.append(f"empty_fu_{lang}")
            elif has_any_ph(fu):
                errs.append(f"ph_in_fu_{lang}")
        if src.get("tw"):
            tw = norm(tr.get(f"tw_{lang}"))
            if not tw or NONE_RE.match(tw):
                errs.append(f"empty_tw_{lang}")
            elif has_any_ph(tw):
                errs.append(f"ph_in_tw_{lang}")
        if src.get("dm") and src.get("dyn"):
            dyn = norm(tr.get(f"dyn_{lang}"))
            if not dyn or not check_dyn_ph(src["dm"], dyn):
                errs.append(f"bad_dyn_{lang}")
        if src.get("cp") and src.get("co"):
            cp = norm(tr.get(f"cp_{lang}"))
            if not cp or "{p1}" not in cp or "{p2}" in cp or "{p3}" in cp:
                errs.append(f"bad_cp_{lang}")
            co_raw = tr.get(f"co_{lang}") or []
            co = [norm(x) for x in co_raw if norm(x)]
            if len(co) != len(src["co"]):
                errs.append(f"bad_co_len_{lang}")
            elif any(has_any_ph(x) or NONE_RE.match(x) for x in co):
                errs.append(f"bad_co_val_{lang}")
    return errs


def load_all_translations() -> dict[str, dict]:
    by_id: dict[str, dict] = {}
    for d in (CHUNKS_DIR, REPAIR_CHUNKS_DIR):
        if not d.exists():
            continue
        for f in sorted(d.glob("*.json")):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                for r in data.get("translations", []):
                    rid = str(r.get("id", "")).strip()
                    if rid:
                        by_id[rid] = r
            except Exception as exc:
                print(f"WARN unreadable {f.name}: {exc}")
    return by_id


def main() -> None:
    wl = json.loads(WORKLIST_PATH.read_text(encoding="utf-8"))
    items = wl["items"]
    by_id = load_all_translations()

    err_counts: Counter[str] = Counter()
    repair_items: list[dict] = []
    ok = 0

    for src in items:
        tr = by_id.get(src["id"])
        errs = validate_one(src, tr)
        if errs:
            for e in errs:
                err_counts[e] += 1
            repair_items.append({**src, "_errs": errs})
        else:
            ok += 1

    REPAIR_OUT.write_text(json.dumps({"count": len(repair_items), "items": repair_items}, ensure_ascii=False, indent=2), encoding="utf-8")
    report = {
        "total": len(items),
        "ok": ok,
        "failed": len(repair_items),
        "coverage_pct": round((ok / max(1, len(items))) * 100, 3),
        "errors": dict(err_counts.most_common()),
    }
    AUDIT_OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
