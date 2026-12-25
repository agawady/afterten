"""Back up DB, migrate 4 choice_* columns, apply double-checked >=92 Guess-My-Choice enrichments in-place, rebuild FTS & verify invariants."""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import DEFAULT_DB_PATH
from question_engine.db import Database, utcnow_iso
from question_engine.filters import check_arabic_antipatterns, normalize_whitespace

BASE_DIR = PROJECT_ROOT / "data" / "choice_enrich"
CANDIDATES_PATH = BASE_DIR / "candidates.json"
DRAFTS_DIR = BASE_DIR / "drafts"
CRITIQUE_DIR = BASE_DIR / "critique"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_choice_enrich.sqlite"
REPORT_PATH = BASE_DIR / "apply_report_choice.json"

LAZY_OPT_RE = re.compile(
    r"^\s*(?:other|it depends|depends|none of the above|none|both|neither|all of the above|skip|something else|n/a|غير ذلك|حسب الموقف|حسب الظروف|لا شيء مما سبق|كلاهما|لا هذا ولا ذاك|الجميع|أخرى|شيء آخر)\s*\.?\s*$",
    re.I,
)


def clean_str(v: object) -> str:
    return normalize_whitespace(str(v or "").replace('\\"', '"').replace("\\'", "'").replace("```", ""))


def validate_choice_fields(pe: str, pa: str, oe: list[str], oa: list[str]) -> bool:
    if not pe or not pa:
        return False
    if "{p1}" not in pe or "{p2}" in pe or "{p3}" in pe:
        return False
    if "{p1}" not in pa or "{p2}" in pa or "{p3}" in pa:
        return False
    if not (2 <= len(oe) <= 4 and len(oe) == len(oa)):
        return False
    if any(not x for x in oe + oa):
        return False
    if any(p in x for x in oe + oa for p in ("{p1}", "{p2}", "{p3}")):
        return False
    if any(LAZY_OPT_RE.match(x) for x in oe + oa):
        return False
    if len({x.lower() for x in oe}) < len(oe) or len(set(oa)) < len(oa):
        return False
    if check_arabic_antipatterns(pa.replace("{p1}", "حسن") + " " + " ".join(oa)):
        return False
    return True


def ensure_columns(conn: sqlite3.Connection) -> list[str]:
    existing = {r[1] for r in conn.execute("PRAGMA table_info(questions)").fetchall()}
    added = []
    for col, typedef in (
        ("choice_prompt_en", "TEXT NOT NULL DEFAULT ''"),
        ("choice_prompt_ar", "TEXT NOT NULL DEFAULT ''"),
        ("choice_options_en", "TEXT NOT NULL DEFAULT '[]'"),
        ("choice_options_ar", "TEXT NOT NULL DEFAULT '[]'"),
    ):
        if col not in existing:
            conn.execute(f"ALTER TABLE questions ADD COLUMN {col} {typedef}")
            added.append(col)
    return added


def main() -> None:
    shutil.copy2(DEFAULT_DB_PATH, BACKUP_PATH)
    print(f"Backed up DB -> {BACKUP_PATH} ({BACKUP_PATH.stat().st_size:,} bytes)")

    cands_by_id = {c["id"]: c for c in json.loads(CANDIDATES_PATH.read_text(encoding="utf-8"))["candidates"]}
    drafts_by_id = {
        d["id"]: d
        for f in sorted(DRAFTS_DIR.glob("chunk_*.json"))
        for d in json.loads(f.read_text(encoding="utf-8")).get("decisions", [])
    }
    verdicts_by_id = {
        d["id"]: d
        for f in sorted(CRITIQUE_DIR.glob("chunk_*.json"))
        for d in json.loads(f.read_text(encoding="utf-8")).get("decisions", [])
    }

    v_counts: Counter[str] = Counter()
    drops: Counter[str] = Counter()
    updates: list[dict] = []

    for qid, v in verdicts_by_id.items():
        vd = v.get("verdict", "REJECT")
        v_counts[vd] += 1
        if vd not in ("APPROVE", "POLISH"):
            continue
        cq = int(v.get("choice_quality_score", 0))
        ob = int(v.get("option_balance_score", 0))
        ar = int(v.get("arabic_naturalness_score", 0))
        if cq < 92 or ob < 90 or ar < 94:
            drops["below_bar"] += 1
            continue

        meta = cands_by_id.get(qid)
        draft = drafts_by_id.get(qid)
        if not meta or not draft:
            drops["missing_meta"] += 1
            continue

        # Merge POLISH overrides if non-empty, otherwise fall back cleanly to draft
        pe = clean_str((v.get("choice_prompt_en") if vd == "POLISH" else "") or draft.get("choice_prompt_en", "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
        pa = clean_str((v.get("choice_prompt_ar") if vd == "POLISH" else "") or draft.get("choice_prompt_ar", "")).replace("{P1}", "{p1}").replace("{P2}", "{p2}").replace("{P3}", "{p3}")
        oe_raw = (v.get("choice_options_en") if vd == "POLISH" and v.get("choice_options_en") else None) or draft.get("choice_options_en") or []
        oa_raw = (v.get("choice_options_ar") if vd == "POLISH" and v.get("choice_options_ar") else None) or draft.get("choice_options_ar") or []
        oe = [clean_str(x) for x in oe_raw]
        oa = [clean_str(x) for x in oa_raw]
        if pe and not pe.endswith("?"):
            pe = pe.rstrip(".!") + "?"

        if not validate_choice_fields(pe, pa, oe, oa):
            # Fallback to draft if POLISH broke format/ar check
            dpe = clean_str(draft.get("choice_prompt_en", "")).replace("{P1}", "{p1}")
            dpa = clean_str(draft.get("choice_prompt_ar", "")).replace("{P1}", "{p1}")
            doe = [clean_str(x) for x in (draft.get("choice_options_en") or [])]
            doa = [clean_str(x) for x in (draft.get("choice_options_ar") or [])]
            if dpe and not dpe.endswith("?"):
                dpe = dpe.rstrip(".!") + "?"
            if vd == "POLISH" and validate_choice_fields(dpe, dpa, doe, doa):
                pe, pa, oe, oa = dpe, dpa, doe, doa
            else:
                drops["validation"] += 1
                continue

        dyn_en = ""
        dyn_ar = ""
        upgrade_pred1 = False
        if meta["pool"] == "std_triple_upgrade" and not meta["existing_dynamic_mode"]:
            de = clean_str((v.get("dynamic_text_en") if vd == "POLISH" else "") or draft.get("dynamic_text_en", "")).replace("{P1}", "{p1}")
            da = clean_str((v.get("dynamic_text_ar") if vd == "POLISH" else "") or draft.get("dynamic_text_ar", "")).replace("{P1}", "{p1}")
            if de and not de.endswith("?"):
                de = de.rstrip(".!") + "?"
            if (
                "{p1}" in de and "{p2}" not in de and "{p3}" not in de
                and "{p1}" in da and "{p2}" not in da and "{p3}" not in da
                and not check_arabic_antipatterns(da.replace("{p1}", "حسن"))
            ):
                dyn_en, dyn_ar, upgrade_pred1 = de, da, True

        updates.append(
            {
                "id": qid,
                "pool": meta["pool"],
                "tier": meta["boundary_tier"],
                "cat": meta["primary_category"],
                "existing_dynamic_mode": meta["existing_dynamic_mode"],
                "pe": pe,
                "pa": pa,
                "oe": oe,
                "oa": oa,
                "upgrade_pred1": upgrade_pred1,
                "dyn_en": dyn_en,
                "dyn_ar": dyn_ar,
                "cq": min(99, cq),
                "ob": min(99, ob),
                "ar": min(99, ar),
                "verdict": vd,
            }
        )

    db = Database(DEFAULT_DB_PATH)
    now = utcnow_iso()
    with db.connect() as conn:
        added_cols = ensure_columns(conn)
        for u in updates:
            if u["upgrade_pred1"]:
                conn.execute(
                    """
                    UPDATE questions
                    SET choice_prompt_en = ?, choice_prompt_ar = ?, choice_options_en = ?, choice_options_ar = ?,
                        dynamic_mode = 'predict1', dynamic_text_en = ?, dynamic_text_ar = ?, updated_at = ?
                    WHERE id = ? AND status = 'production'
                    """,
                    (
                        u["pe"], u["pa"],
                        json.dumps(u["oe"], ensure_ascii=False), json.dumps(u["oa"], ensure_ascii=False),
                        u["dyn_en"], u["dyn_ar"], now, u["id"],
                    ),
                )
            else:
                conn.execute(
                    """
                    UPDATE questions
                    SET choice_prompt_en = ?, choice_prompt_ar = ?, choice_options_en = ?, choice_options_ar = ?, updated_at = ?
                    WHERE id = ? AND status = 'production'
                    """,
                    (
                        u["pe"], u["pa"],
                        json.dumps(u["oe"], ensure_ascii=False), json.dumps(u["oa"], ensure_ascii=False),
                        now, u["id"],
                    ),
                )

    rebuild_stats = db.rebuild_all_fts_and_clusters()

    by_pool = Counter(u["pool"] for u in updates)
    by_tier = Counter(u["tier"] for u in updates)
    by_opt_count = Counter(len(u["oe"]) for u in updates)
    upgraded_std_to_pred1 = sum(1 for u in updates if u["upgrade_pred1"])

    with db.connect() as conn:
        total_prod = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        choice_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND choice_prompt_en != ''").fetchone()[0]
        triple_mode = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND choice_prompt_en != '' AND dynamic_mode != ''").fetchone()[0]
        dual_choice_only = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND choice_prompt_en != '' AND dynamic_mode = ''").fetchone()[0]
        dyn_totals = {
            (r["dynamic_mode"] or "standard"): r["c"]
            for r in conn.execute("SELECT dynamic_mode, COUNT(*) c FROM questions WHERE status='production' GROUP BY dynamic_mode").fetchall()
        }
        broken_choice = 0
        for r in conn.execute("SELECT choice_prompt_en, choice_prompt_ar, choice_options_en, choice_options_ar FROM questions WHERE status='production' AND choice_prompt_en != ''").fetchall():
            try:
                oe = json.loads(r["choice_options_en"] or "[]")
                oa = json.loads(r["choice_options_ar"] or "[]")
            except Exception:
                broken_choice += 1
                continue
            if not (2 <= len(oe) <= 4 and len(oe) == len(oa) and "{p1}" in r["choice_prompt_en"] and "{p1}" in r["choice_prompt_ar"] and "{p2}" not in r["choice_prompt_en"] and "{p2}" not in r["choice_prompt_ar"]):
                broken_choice += 1
        invariants = {
            "json_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%{\"%' OR text_ar LIKE '%{\"%')").fetchone()[0],
            "none_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (LOWER(TRIM(COALESCE(follow_up_en,''))) IN ('none','n/a','null') OR LOWER(TRIM(COALESCE(twist_variant_en,''))) IN ('none','n/a','null'))").fetchone()[0],
            "esc_quote_leaks": conn.execute("SELECT COUNT(*) FROM questions WHERE status='production' AND (text_en LIKE '%\\\"%' OR text_ar LIKE '%\\\"%')").fetchone()[0],
            "broken_choice_cards": broken_choice,
        }

    # Pick 10 diverse standout samples (2 per tier)
    samples = []
    seen_tiers: Counter[str] = Counter()
    for u in sorted(updates, key=lambda x: (-(x["cq"] + x["ob"] + x["ar"]), x["tier"])):
        if seen_tiers[u["tier"]] < 2:
            samples.append({
                "tier": u["tier"],
                "pool": u["pool"],
                "quality": u["cq"],
                "balance": u["ob"],
                "arabic": u["ar"],
                "prompt_en": u["pe"],
                "prompt_ar": u["pa"],
                "options_en": u["oe"],
                "options_ar": u["oa"],
                "upgraded_to_predict1": u["upgrade_pred1"],
            })
            seen_tiers[u["tier"]] += 1
            if len(samples) >= 10:
                break

    avg_cq = round(sum(u["cq"] for u in updates) / max(1, len(updates)), 2)
    avg_ob = round(sum(u["ob"] for u in updates) / max(1, len(updates)), 2)
    avg_ar = round(sum(u["ar"] for u in updates) / max(1, len(updates)), 2)

    report = {
        "added_columns": added_cols,
        "total_prod": total_prod,
        "choice_enriched_this_run": len(updates),
        "choice_total_live": choice_total,
        "triple_mode_live": triple_mode,
        "dual_choice_only_live": dual_choice_only,
        "upgraded_std_to_predict1": upgraded_std_to_pred1,
        "live_by_dynamic_mode": dyn_totals,
        "avg_choice_quality": avg_cq,
        "avg_option_balance": avg_ob,
        "avg_arabic_naturalness": avg_ar,
        "verdicts": dict(v_counts),
        "drops": dict(drops),
        "by_pool": dict(sorted(by_pool.items())),
        "by_tier": dict(sorted(by_tier.items())),
        "by_option_count": dict(sorted(by_opt_count.items())),
        "invariants": invariants,
        "rebuild_stats": rebuild_stats,
        "samples": samples,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== GUESS-MY-CHOICE ENRICHMENT APPLIED ===")
    print(f"Total prod (unchanged rows!): {total_prod} | added_cols={added_cols}")
    print(f"Enriched in-place: {len(updates)} (triple_mode={triple_mode}, dual_choice={dual_choice_only}, std->predict1={upgraded_std_to_pred1})")
    print(f"Scores: choice_q={avg_cq}, balance={avg_ob}, arabic={avg_ar}")
    print(f"By pool: {dict(sorted(by_pool.items()))}")
    print(f"By tier: {dict(sorted(by_tier.items()))}")
    print(f"By option count: {dict(sorted(by_opt_count.items()))}")
    print(f"Verdicts: {dict(v_counts)} | drops: {dict(drops)}")
    print(f"Live by dynamic_mode: {dyn_totals}")
    print(f"Invariants: {invariants}")


if __name__ == "__main__":
    main()
