"""Back up DB, migrate 12 Dutch columns (nl + nl_a2), apply all validated translations (+ spot-audit polishes), and verify 100% invariants."""

from __future__ import annotations

import json
import shutil
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH
from question_engine.db import utcnow_iso

BASE_DIR = PROJECT_ROOT / "data" / "dutch_translate"
WORKLIST_PATH = BASE_DIR / "worklist.json"
CHUNKS_DIR = BASE_DIR / "chunks"
REPAIR_CHUNKS_DIR = BASE_DIR / "repair_chunks"
SPOT_PATH = BASE_DIR / "spot_polishes.json"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_dutch.sqlite"
REPORT_PATH = BASE_DIR / "apply_report_dutch.json"

DUTCH_COLS = [
    ("text_nl", "TEXT NOT NULL DEFAULT ''"),
    ("follow_up_nl", "TEXT NOT NULL DEFAULT ''"),
    ("twist_variant_nl", "TEXT NOT NULL DEFAULT ''"),
    ("dynamic_text_nl", "TEXT NOT NULL DEFAULT ''"),
    ("choice_prompt_nl", "TEXT NOT NULL DEFAULT ''"),
    ("choice_options_nl", "TEXT NOT NULL DEFAULT '[]'"),
    ("text_nl_a2", "TEXT NOT NULL DEFAULT ''"),
    ("follow_up_nl_a2", "TEXT NOT NULL DEFAULT ''"),
    ("twist_variant_nl_a2", "TEXT NOT NULL DEFAULT ''"),
    ("dynamic_text_nl_a2", "TEXT NOT NULL DEFAULT ''"),
    ("choice_prompt_nl_a2", "TEXT NOT NULL DEFAULT ''"),
    ("choice_options_nl_a2", "TEXT NOT NULL DEFAULT '[]'"),
]


def norm(v: object) -> str:
    return str(v or "").replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}").replace("```", "").strip()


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


def main() -> None:
    if not BACKUP_PATH.exists():
        shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
        print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")
    else:
        print(f"Backup already exists: {BACKUP_PATH}")

    wl = json.loads(WORKLIST_PATH.read_text(encoding="utf-8"))
    src_by_id = {x["id"]: x for x in wl["items"]}

    by_id: dict[str, dict] = {}
    for d in (CHUNKS_DIR, REPAIR_CHUNKS_DIR):
        if not d.exists():
            continue
        for f in sorted(d.glob("*.json")):
            data = json.loads(f.read_text(encoding="utf-8"))
            for r in data.get("translations", []):
                rid = str(r.get("id", "")).strip()
                if rid:
                    by_id[rid] = r

    # Apply optional spot-audit polishes safely (only if placeholder invariants hold)
    spot_applied = 0
    if SPOT_PATH.exists():
        spot = json.loads(SPOT_PATH.read_text(encoding="utf-8"))
        for p in spot.get("polishes", []):
            pid = str(p.get("id", "")).strip()
            src = src_by_id.get(pid)
            tr = by_id.get(pid)
            if not src or not tr:
                continue
            changed = False
            for lang in ("nl", "nl_a2"):
                nt = norm(p.get(f"text_{lang}"))
                if nt and not has_any_ph(nt):
                    tr[f"text_{lang}"] = nt
                    changed = True
                if src.get("dm") and src.get("dyn"):
                    nd = norm(p.get(f"dyn_{lang}"))
                    if nd and check_dyn_ph(src["dm"], nd):
                        tr[f"dyn_{lang}"] = nd
                        changed = True
                if src.get("cp") and src.get("co"):
                    nc = norm(p.get(f"cp_{lang}"))
                    if nc and "{p1}" in nc and "{p2}" not in nc and "{p3}" not in nc:
                        tr[f"cp_{lang}"] = nc
                        changed = True
            if changed:
                spot_applied += 1

    conn = sqlite3.connect(str(DEFAULT_DB_PATH))
    existing = {r[1] for r in conn.execute("PRAGMA table_info(questions)").fetchall()}
    added_cols = []
    for col, typedef in DUTCH_COLS:
        if col not in existing:
            conn.execute(f"ALTER TABLE questions ADD COLUMN {col} {typedef}")
            added_cols.append(col)

    now = utcnow_iso()
    rows_to_update = []
    for qid, src in src_by_id.items():
        tr = by_id.get(qid)
        if not tr:
            raise RuntimeError(f"Missing Dutch translation for {qid}")
        co_nl = [norm(x) for x in (tr.get("co_nl") or []) if norm(x)] if src.get("co") else []
        co_a2 = [norm(x) for x in (tr.get("co_nl_a2") or []) if norm(x)] if src.get("co") else []
        rows_to_update.append((
            norm(tr.get("text_nl")),
            norm(tr.get("fu_nl")) if src.get("fu") else "",
            norm(tr.get("tw_nl")) if src.get("tw") else "",
            norm(tr.get("dyn_nl")) if src.get("dyn") else "",
            norm(tr.get("cp_nl")) if src.get("cp") else "",
            json.dumps(co_nl, ensure_ascii=False),
            norm(tr.get("text_nl_a2")),
            norm(tr.get("fu_nl_a2")) if src.get("fu") else "",
            norm(tr.get("tw_nl_a2")) if src.get("tw") else "",
            norm(tr.get("dyn_nl_a2")) if src.get("dyn") else "",
            norm(tr.get("cp_nl_a2")) if src.get("cp") else "",
            json.dumps(co_a2, ensure_ascii=False),
            now,
            qid,
        ))

    conn.executemany(
        """
        UPDATE questions SET
            text_nl=?, follow_up_nl=?, twist_variant_nl=?,
            dynamic_text_nl=?, choice_prompt_nl=?, choice_options_nl=?,
            text_nl_a2=?, follow_up_nl_a2=?, twist_variant_nl_a2=?,
            dynamic_text_nl_a2=?, choice_prompt_nl_a2=?, choice_options_nl_a2=?,
            updated_at=?
        WHERE id=?
        """,
        rows_to_update,
    )
    conn.commit()

    # Verify invariants directly from SQLite
    tot = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
    got_nl = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND text_nl != ''").fetchone()[0]
    got_a2 = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND text_nl_a2 != ''").fetchone()[0]
    bad_ph = conn.execute("""
        SELECT COUNT(*) FROM questions WHERE status='production' AND (
            text_nl LIKE '%{p1}%' OR text_nl_a2 LIKE '%{p1}%'
            OR follow_up_nl LIKE '%{p1}%' OR follow_up_nl_a2 LIKE '%{p1}%'
            OR twist_variant_nl LIKE '%{p1}%' OR twist_variant_nl_a2 LIKE '%{p1}%'
            OR choice_options_nl LIKE '%{p1}%' OR choice_options_nl_a2 LIKE '%{p1}%'
            OR (choice_prompt_en != '' AND (choice_prompt_nl NOT LIKE '%{p1}%' OR choice_prompt_nl_a2 NOT LIKE '%{p1}%'))
        )
    """).fetchone()[0]
    conn.close()

    report = {
        "added_cols": added_cols,
        "updated": len(rows_to_update),
        "spot_polishes_applied": spot_applied,
        "production_total": tot,
        "with_text_nl": got_nl,
        "with_text_nl_a2": got_a2,
        "bad_placeholders": bad_ph,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    assert got_nl == tot and got_a2 == tot, f"Coverage mismatch: nl={got_nl}, a2={got_a2}, tot={tot}"
    assert bad_ph == 0, f"bad_placeholders={bad_ph}"


if __name__ == "__main__":
    main()
