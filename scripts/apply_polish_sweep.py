"""Back up DB, apply natural-Arabic & anti-overdetail rewrites, quarantine confirmed unsalvageable cards to side DB, re-embed changed rows, rebuild FTS & verify invariants."""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH
from question_engine.db import Database, utcnow_iso
from question_engine.embeddings import EmbeddingEngine
from question_engine.filters import check_arabic_antipatterns, extract_framing_template, normalize_whitespace

BASE_DIR = PROJECT_ROOT / "data" / "polish_sweep"
STAGE1_DIR = BASE_DIR / "stage1"
STAGE2_DIR = BASE_DIR / "stage2"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_polish_sweep.sqlite"
SIDE_DB_PATH = PROJECT_ROOT / "data" / "quarantined_overdetailed_or_stiff_questions.sqlite"
REPORT_PATH = BASE_DIR / "apply_report_polish.json"

LAZY_OPT_RE = re.compile(
    r"^\s*(?:other|it depends|depends|none of the above|none|both|neither|all of the above|skip|something else|n/a|غير ذلك|حسب الموقف|حسب الظروف|لا شيء مما سبق|كلاهما|لا هذا ولا ذاك|الجميع|أخرى|شيء آخر)\s*\.?\s*$",
    re.I,
)


def clean_str(v: object) -> str:
    return normalize_whitespace(str(v or "").replace('\\"', '"').replace("\\'", "'").replace("```", ""))


def check_ph(mode: str, txt: str) -> bool:
    if mode == "predict1":
        return "{p1}" in txt and "{p2}" not in txt and "{p3}" not in txt
    if mode in ("vs2", "spotlight2"):
        return "{p1}" in txt and "{p2}" in txt and "{p3}" not in txt
    if mode == "rank3":
        return "{p1}" in txt and "{p2}" in txt and "{p3}" in txt
    return False


def has_any_ph(txt: str) -> bool:
    return any(p in txt for p in ("{p1}", "{p2}", "{p3}"))


def export_side_db(conn: sqlite3.Connection) -> int:
    if SIDE_DB_PATH.exists():
        SIDE_DB_PATH.unlink()
    qrows = conn.execute("SELECT * FROM questions WHERE status = 'quarantined_overdetailed'").fetchall()
    if not qrows:
        return 0
    cols = [d[0] for d in conn.execute("SELECT * FROM questions LIMIT 0").description]
    dst = sqlite3.connect(str(SIDE_DB_PATH))
    col_defs = ", ".join(f'"{c}" TEXT' if c == "id" else f'"{c}"' for c in cols)
    dst.execute(f"CREATE TABLE quarantined_questions ({col_defs}, quarantine_reason TEXT, quarantined_at TEXT)")
    placeholders = ", ".join(["?"] * (len(cols) + 2))
    now = utcnow_iso()
    data_rows = []
    for r in qrows:
        d = dict(r)
        data_rows.append([d[c] for c in cols] + [d.get("rejection_reason") or "", now])
    dst.executemany(f"INSERT INTO quarantined_questions VALUES ({placeholders})", data_rows)
    dst.commit()
    dst.close()
    return len(qrows)


def main() -> None:
    shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
    print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")

    db = Database(DEFAULT_DB_PATH)
    with db.connect() as conn:
        live_rows = {
            r["id"]: dict(r)
            for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()
        }
    before_total = len(live_rows)
    before_avg_en_w = round(sum(len(r["text_en"].split()) for r in live_rows.values()) / max(1, before_total), 2)
    before_avg_ar_w = round(sum(len(r["text_ar"].split()) for r in live_rows.values()) / max(1, before_total), 2)

    s1_rewrites: dict[str, dict] = {}
    s1_quar_reason: dict[str, str] = {}
    for f in sorted(STAGE1_DIR.glob("chunk_*.json")):
        for a in json.loads(f.read_text(encoding="utf-8")).get("actions", []):
            qid = a.get("id")
            if qid not in live_rows:
                continue
            if a.get("action") == "REWRITE":
                s1_rewrites[qid] = a
            elif a.get("action") == "QUARANTINE":
                s1_quar_reason[qid] = f"{a.get('issue_type', 'unsalvageable_narrow')}:{clean_str(a.get('reason', ''))[:180]}"

    s2_confirm: dict[str, str] = {}
    s2_rescue: dict[str, dict] = {}
    for f in sorted(STAGE2_DIR.glob("chunk_*.json")):
        for d in json.loads(f.read_text(encoding="utf-8")).get("decisions", []):
            qid = d.get("id")
            if qid not in live_rows:
                continue
            if d.get("verdict") == "CONFIRM_QUARANTINE":
                s2_confirm[qid] = s1_quar_reason.get(qid) or clean_str(d.get("reason", ""))[:180]
            elif d.get("verdict") == "RESCUE_REWRITE":
                s2_rescue[qid] = d

    # Combine rewrites (Stage 2 rescues override Stage 1 quarantines)
    all_rw: dict[str, tuple[str, dict]] = {}
    for qid, a in s1_rewrites.items():
        if qid not in s2_confirm:
            all_rw[qid] = (a.get("issue_type", "both"), a)
    for qid, d in s2_rescue.items():
        if qid not in s2_confirm:
            all_rw[qid] = ("rescued_rewrite", d)

    drops: Counter[str] = Counter()
    issue_counts: Counter[str] = Counter()
    field_counts: Counter[str] = Counter()
    changed_en_ids: list[str] = []
    changed_en_texts: list[str] = []
    samples_ar: list[dict] = []
    samples_simp: list[dict] = []
    samples_quar: list[dict] = []
    now = utcnow_iso()

    with db.connect() as conn:
        for qid, (issue_type, rw) in all_rw.items():
            orig = live_rows[qid]
            updates: dict[str, str] = {}

            # 1. text_en / text_ar
            new_en = clean_str(rw.get("text_en", ""))
            new_ar = clean_str(rw.get("text_ar", ""))
            if new_en and new_en != orig["text_en"]:
                if not new_en.endswith("?"):
                    new_en = new_en.rstrip(".!") + "?"
                if not has_any_ph(new_en) and 4 <= len(new_en.split()) <= 30:
                    updates["text_en"] = new_en
                    updates["framing_template"] = extract_framing_template(new_en)
                else:
                    drops["bad_text_en"] += 1
            if new_ar and new_ar != orig["text_ar"]:
                if not has_any_ph(new_ar) and not check_arabic_antipatterns(new_ar) and len(new_ar) >= 8:
                    updates["text_ar"] = new_ar
                else:
                    drops["bad_text_ar"] += 1

            # 2. follow_up_ar / twist_variant_ar
            for fld in ("follow_up_ar", "twist_variant_ar"):
                val = clean_str(rw.get(fld, ""))
                if val and val != (orig.get(fld) or ""):
                    if not has_any_ph(val) and not check_arabic_antipatterns(val):
                        updates[fld] = val
                    else:
                        drops[f"bad_{fld}"] += 1

            # 3. dynamic_text_en / dynamic_text_ar
            dm = orig.get("dynamic_mode") or ""
            if dm:
                de = clean_str(rw.get("dynamic_text_en", "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
                da = clean_str(rw.get("dynamic_text_ar", "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
                if de and de != (orig.get("dynamic_text_en") or ""):
                    if dm in ("predict1", "vs2", "spotlight2") and not de.endswith("?"):
                        de = de.rstrip(".!") + "?"
                    if check_ph(dm, de):
                        updates["dynamic_text_en"] = de
                    else:
                        drops["bad_dyn_en"] += 1
                if da and da != (orig.get("dynamic_text_ar") or ""):
                    if check_ph(dm, da) and not check_arabic_antipatterns(da.replace("{p1}", "حسن").replace("{p2}", "سارة").replace("{p3}", "عمر")):
                        updates["dynamic_text_ar"] = da
                    else:
                        drops["bad_dyn_ar"] += 1

            # 4. choice_prompt_en / choice_prompt_ar / choice_options_en / choice_options_ar
            if orig.get("choice_prompt_en"):
                ce = clean_str(rw.get("choice_prompt_en", "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
                ca = clean_str(rw.get("choice_prompt_ar", "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
                if ce and ce != orig["choice_prompt_en"]:
                    if not ce.endswith("?"):
                        ce = ce.rstrip(".!") + "?"
                    if check_ph("predict1", ce):
                        updates["choice_prompt_en"] = ce
                    else:
                        drops["bad_choice_en"] += 1
                if ca and ca != orig["choice_prompt_ar"]:
                    if check_ph("predict1", ca) and not check_arabic_antipatterns(ca.replace("{p1}", "حسن")):
                        updates["choice_prompt_ar"] = ca
                    else:
                        drops["bad_choice_ar"] += 1
                oe_raw = rw.get("choice_options_en") or []
                oa_raw = rw.get("choice_options_ar") or []
                if oe_raw and oa_raw:
                    oe = [clean_str(x) for x in oe_raw if clean_str(x)]
                    oa = [clean_str(x) for x in oa_raw if clean_str(x)]
                    if (
                        2 <= len(oe) <= 4
                        and len(oe) == len(oa)
                        and not any(has_any_ph(x) for x in oe + oa)
                        and not any(LAZY_OPT_RE.match(x) for x in oe + oa)
                        and len({x.lower() for x in oe}) == len(oe)
                        and len(set(oa)) == len(oa)
                        and not check_arabic_antipatterns(" ".join(oa))
                    ):
                        updates["choice_options_en"] = json.dumps(oe, ensure_ascii=False)
                        updates["choice_options_ar"] = json.dumps(oa, ensure_ascii=False)
                    else:
                        drops["bad_choice_opts"] += 1

            if not updates:
                continue

            set_clause = ", ".join(f"{k} = ?" for k in updates)
            vals = list(updates.values()) + [now, qid]
            conn.execute(f"UPDATE questions SET {set_clause}, updated_at = ? WHERE id = ? AND status = 'production'", vals)
            issue_counts[issue_type] += 1
            for k in updates:
                field_counts[k] += 1
            if "text_en" in updates:
                changed_en_ids.append(qid)
                changed_en_texts.append(updates["text_en"])

            if issue_type == "stiff_arabic" and "text_ar" in updates and len(samples_ar) < 6:
                samples_ar.append({"tier": orig["boundary_tier"], "before_ar": orig["text_ar"], "after_ar": updates["text_ar"], "en": updates.get("text_en", orig["text_en"])})
            elif issue_type in ("over_detailed", "both", "rescued_rewrite") and "text_en" in updates and "text_ar" in updates and len(orig["text_en"].split()) >= len(updates["text_en"].split()) + 4 and len(samples_simp) < 6:
                samples_simp.append({"tier": orig["boundary_tier"], "before_en": orig["text_en"], "after_en": updates["text_en"], "before_ar": orig["text_ar"], "after_ar": updates["text_ar"]})

        # Quarantine confirmed unsalvageable cards safely
        for qid, reason in s2_confirm.items():
            orig = live_rows[qid]
            conn.execute(
                "UPDATE questions SET status = 'quarantined_overdetailed', rejection_reason = ?, updated_at = ? WHERE id = ? AND status = 'production'",
                (f"polish_sweep:{reason}", now, qid),
            )
            if len(samples_quar) < 8:
                samples_quar.append({"tier": orig["boundary_tier"], "en": orig["text_en"], "ar": orig["text_ar"], "reason": reason})

        side_count = export_side_db(conn)

    if changed_en_ids:
        emb = EmbeddingEngine(db)
        vecs = emb.encode(changed_en_texts, batch_size=128)
        emb.save_embeddings("question", changed_en_ids, np.asarray(vecs, dtype=np.float32))
    rebuild_stats = db.rebuild_all_fts_and_clusters()

    with db.connect() as conn:
        after_rows = conn.execute("SELECT text_en, text_ar FROM questions WHERE status='production'").fetchall()
        after_total = len(after_rows)
        after_avg_en_w = round(sum(len(r["text_en"].split()) for r in after_rows) / max(1, after_total), 2)
        after_avg_ar_w = round(sum(len(r["text_ar"].split()) for r in after_rows) / max(1, after_total), 2)
        tier_totals = {r["boundary_tier"]: r["c"] for r in conn.execute("SELECT boundary_tier, COUNT(*) c FROM questions WHERE status='production' GROUP BY boundary_tier ORDER BY boundary_tier").fetchall()}
        dyn_totals = {(r["dynamic_mode"] or "standard"): r["c"] for r in conn.execute("SELECT dynamic_mode, COUNT(*) c FROM questions WHERE status='production' GROUP BY dynamic_mode").fetchall()}
        choice_live = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND choice_prompt_en != ''").fetchone()[0]

        broken_choice = 0
        for r in conn.execute("SELECT choice_prompt_en, choice_prompt_ar, choice_options_en, choice_options_ar FROM questions WHERE status='production' AND choice_prompt_en != ''").fetchall():
            try:
                oe = json.loads(r["choice_options_en"] or "[]")
                oa = json.loads(r["choice_options_ar"] or "[]")
            except Exception:
                broken_choice += 1
                continue
            if not (2 <= len(oe) <= 4 and len(oe) == len(oa) and check_ph("predict1", r["choice_prompt_en"]) and check_ph("predict1", r["choice_prompt_ar"])):
                broken_choice += 1

        invariants = {
            "json_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%{\"%' OR text_ar LIKE '%{\"%')").fetchone()[0],
            "none_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(TRIM(COALESCE(follow_up_en,''))) IN ('none','n/a','null') OR LOWER(TRIM(COALESCE(twist_variant_en,''))) IN ('none','n/a','null'))").fetchone()[0],
            "esc_quote_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%\\\"%' OR text_ar LIKE '%\\\"%')").fetchone()[0],
            "broken_placeholders": conn.execute(
                """
                SELECT COUNT(*) FROM questions
                WHERE status='production' AND dynamic_mode != '' AND (
                    (dynamic_mode = 'predict1' AND (
                        dynamic_text_en NOT LIKE '%{p1}%' OR dynamic_text_en LIKE '%{p2}%' OR dynamic_text_en LIKE '%{p3}%'
                        OR dynamic_text_ar NOT LIKE '%{p1}%' OR dynamic_text_ar LIKE '%{p2}%' OR dynamic_text_ar LIKE '%{p3}%'
                    ))
                    OR (dynamic_mode IN ('vs2','spotlight2') AND (
                        dynamic_text_en NOT LIKE '%{p1}%' OR dynamic_text_en NOT LIKE '%{p2}%'
                        OR dynamic_text_ar NOT LIKE '%{p1}%' OR dynamic_text_ar NOT LIKE '%{p2}%'
                    ))
                    OR (dynamic_mode = 'rank3' AND (
                        dynamic_text_en NOT LIKE '%{p1}%' OR dynamic_text_en NOT LIKE '%{p2}%' OR dynamic_text_en NOT LIKE '%{p3}%'
                        OR dynamic_text_ar NOT LIKE '%{p1}%' OR dynamic_text_ar LIKE '%{p2}%' OR dynamic_text_ar LIKE '%{p3}%'
                    ))
                )
                """
            ).fetchone()[0],
            "broken_choice_cards": broken_choice,
        }

    report = {
        "before_total": before_total,
        "after_total": after_total,
        "rewritten_cards": sum(issue_counts.values()),
        "rescued_from_quarantine": len(s2_rescue),
        "quarantined_confirmed": len(s2_confirm),
        "side_db_path": str(SIDE_DB_PATH),
        "side_db_count": side_count,
        "avg_en_words": {"before": before_avg_en_w, "after": after_avg_en_w},
        "avg_ar_words": {"before": before_avg_ar_w, "after": after_avg_ar_w},
        "by_issue_type": dict(issue_counts),
        "by_field_updated": dict(field_counts),
        "drops": dict(drops),
        "reembedded_count": len(changed_en_ids),
        "tier_totals": tier_totals,
        "live_by_dynamic_mode": dyn_totals,
        "choice_live": choice_live,
        "invariants": invariants,
        "rebuild_stats": rebuild_stats,
        "samples_arabic_polish": samples_ar,
        "samples_simplified": samples_simp,
        "samples_quarantined": samples_quar,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== FULL-CORPUS POLISH SWEEP APPLIED ===")
    print(f"Prod: {before_total} -> {after_total} | rewritten={sum(issue_counts.values())} | rescued={len(s2_rescue)} | quarantined={len(s2_confirm)} (side DB={side_count})")
    print(f"Avg words EN: {before_avg_en_w} -> {after_avg_en_w} | AR: {before_avg_ar_w} -> {after_avg_ar_w}")
    print(f"By issue: {dict(issue_counts)}")
    print(f"By field: {dict(field_counts)}")
    print(f"Drops: {dict(drops)}")
    print(f"Invariants: {invariants}")
    print(f"Choice live: {choice_live} | Dynamic: {dyn_totals}")


if __name__ == "__main__":
    main()
