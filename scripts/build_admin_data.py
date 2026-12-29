"""Build compact admin-only JSON data packs for the unlisted Admin Review Studio.

Outputs:
  - docs/data/admin_prod_meta.min.json : extra quality sub-scores & metadata for all live production cards
  - docs/data/admin_deleted.min.json   : all deleted/quarantined/duplicate/rejected questions with Arabic text
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import (
    ANSWER_MECHANICS,
    BOUNDARY_TIERS,
    DATA_DIR,
    PRIMARY_CATEGORIES,
    SLIDER_AXES,
    THEME_FLAVORS,
)


def _index_map(seq: tuple[str, ...]) -> dict[str, int]:
    return {item: idx for idx, item in enumerate(seq)}


def _parse_json_list(val: Any) -> list[str]:
    if not val:
        return []
    if isinstance(val, list):
        return [str(x) for x in val]
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return []
        try:
            parsed = json.loads(s)
            if isinstance(parsed, list):
                return [str(x) for x in parsed]
        except Exception:
            pass
    return []


def _int_or_none(val: Any) -> int | None:
    if val is None or val == "":
        return None
    try:
        return int(round(float(val)))
    except Exception:
        return None


def _iso_date(val: Any) -> str:
    if not val:
        return ""
    return str(val).strip()[:10]


def _derive_deleted_reason(
    status: str,
    rejection_reason: str | None,
    q_info: dict[str, Any] | None,
) -> tuple[str, str]:
    raw_rej = (rejection_reason or "").strip()
    if status == "quarantined_silly":
        if q_info:
            code = (q_info.get("quarantine_reason_code") or "quarantined_silly").strip()
            s1 = (q_info.get("stage1_reason") or "").strip()
            s2 = (q_info.get("stage2_judge_note") or "").strip()
            if s2 and s1 and s2.lower() != s1.lower():
                note = f"{s2} | Stage 1: {s1}"
            else:
                note = s2 or s1 or raw_rej
            return code, note
        return "quarantined_silly", raw_rej

    if status == "archived_duplicate":
        return "hard_cosine_dup", raw_rej

    # status == 'rejected'
    if raw_rej == "missing_twist_variant_ar":
        return "missing_twist_variant_ar", raw_rej
    if raw_rej.startswith("playtester_reject:"):
        return "playtester_reject", raw_rej[len("playtester_reject:"):].strip()
    return "rejected_other", raw_rej


def build() -> None:
    engine_db = DATA_DIR / "engine.sqlite"
    quarantine_db = DATA_DIR / "quarantined_silly_questions.sqlite"
    if not engine_db.exists():
        raise FileNotFoundError(f"Missing engine database: {engine_db}")

    out_dir = PROJECT_ROOT / "docs" / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    cat_map = _index_map(PRIMARY_CATEGORIES)
    bound_map = _index_map(BOUNDARY_TIERS)
    mech_map = _index_map(ANSWER_MECHANICS)
    thm_map = _index_map(THEME_FLAVORS)

    # Load quarantine details lookup
    q_lookup: dict[str, dict[str, Any]] = {}
    if quarantine_db.exists():
        qc = sqlite3.connect(str(quarantine_db))
        qc.row_factory = sqlite3.Row
        for r in qc.execute(
            """
            SELECT id, quarantine_reason_code, stage1_reason, stage2_judge_note, quarantined_at
            FROM quarantined_questions
            """
        ):
            q_lookup[r["id"]] = dict(r)
        qc.close()

    conn = sqlite3.connect(str(engine_db))
    conn.row_factory = sqlite3.Row

    # 1) Production extra metadata
    prod_meta: dict[str, list[Any]] = {}
    for r in conn.execute(
        """
        SELECT
            id,
            playtest_engagement_score,
            originality_score,
            translation_quality_score,
            arabic_naturalness_score,
            wave_id,
            rewrite_cycles,
            updated_at
        FROM questions
        WHERE status = 'production'
        """
    ):
        prod_meta[r["id"]] = [
            _int_or_none(r["playtest_engagement_score"]) or 0,
            _int_or_none(r["originality_score"]) or 0,
            _int_or_none(r["translation_quality_score"]) or 0,
            _int_or_none(r["arabic_naturalness_score"]) or 0,
            str(r["wave_id"] or ""),
            _int_or_none(r["rewrite_cycles"]) or 0,
            _iso_date(r["updated_at"]),
        ]

    meta_payload = {
        "version": "1.0.0",
        "count": len(prod_meta),
        "m": prod_meta,
    }
    meta_out = out_dir / "admin_prod_meta.min.json"
    meta_out.write_text(
        json.dumps(meta_payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    # 2) Deleted / quarantined / archived_duplicate / rejected rows with Arabic text
    slider_select = ", ".join(SLIDER_AXES)
    del_rows: list[list[Any]] = []
    status_counts: dict[str, int] = {}

    query = f"""
        SELECT
            id, status, text_en, text_ar, follow_up_en, follow_up_ar,
            twist_variant_en, twist_variant_ar,
            primary_category, boundary_tier, answer_mechanic, theme_flavors,
            quality_score, playtest_engagement_score, originality_score,
            translation_quality_score, arabic_naturalness_score,
            rejection_reason, updated_at,
            dynamic_mode, dynamic_text_en, dynamic_text_ar,
            choice_prompt_en, choice_prompt_ar, choice_options_en, choice_options_ar,
            {slider_select}
        FROM questions
        WHERE status IN ('quarantined_silly', 'archived_duplicate', 'rejected')
          AND text_ar IS NOT NULL
          AND TRIM(text_ar) != ''
        ORDER BY
          CASE status
            WHEN 'quarantined_silly' THEN 0
            WHEN 'archived_duplicate' THEN 1
            ELSE 2
          END,
          COALESCE(quality_score, 0) ASC,
          id ASC
    """

    for r in conn.execute(query):
        status = str(r["status"])
        status_counts[status] = status_counts.get(status, 0) + 1
        q_info = q_lookup.get(r["id"])
        reason_code, reason_note = _derive_deleted_reason(
            status, r["rejection_reason"], q_info
        )

        theme_slugs = _parse_json_list(r["theme_flavors"])
        theme_idxs = [thm_map[t] for t in theme_slugs if t in thm_map]
        if not theme_idxs:
            theme_idxs = [thm_map["universal"]]

        scores9 = [_int_or_none(r[ax]) for ax in SLIDER_AXES]
        updated = _iso_date(
            (q_info.get("quarantined_at") if q_info else None) or r["updated_at"]
        )

        del_rows.append(
            [
                r["id"],
                status,
                r["text_en"] or "",
                r["text_ar"] or "",
                r["follow_up_en"] or "",
                r["follow_up_ar"] or "",
                r["twist_variant_en"] or "",
                r["twist_variant_ar"] or "",
                cat_map.get(r["primary_category"] or "", 0),
                bound_map.get(r["boundary_tier"] or "", 1),
                mech_map.get(r["answer_mechanic"] or "story", 0),
                theme_idxs,
                _int_or_none(r["quality_score"]),
                _int_or_none(r["playtest_engagement_score"]),
                _int_or_none(r["originality_score"]),
                _int_or_none(r["translation_quality_score"]),
                _int_or_none(r["arabic_naturalness_score"]),
                reason_code,
                reason_note,
                updated,
                r["dynamic_mode"] or "",
                r["dynamic_text_en"] or "",
                r["dynamic_text_ar"] or "",
                r["choice_prompt_en"] or "",
                r["choice_prompt_ar"] or "",
                _parse_json_list(r["choice_options_en"]),
                _parse_json_list(r["choice_options_ar"]),
                scores9,
            ]
        )

    conn.close()

    del_payload = {
        "version": "1.0.0",
        "count": len(del_rows),
        "enums": {
            "c": list(PRIMARY_CATEGORIES),
            "b": list(BOUNDARY_TIERS),
            "m": list(ANSWER_MECHANICS),
            "t": list(THEME_FLAVORS),
            "s": list(SLIDER_AXES),
        },
        "q": del_rows,
    }
    del_out = out_dir / "admin_deleted.min.json"
    del_out.write_text(
        json.dumps(del_payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    print(
        f"Wrote {len(prod_meta):,} prod meta rows -> {meta_out} ({meta_out.stat().st_size:,} bytes)"
    )
    print(
        f"Wrote {len(del_rows):,} deleted rows -> {del_out} ({del_out.stat().st_size:,} bytes) | breakdown={status_counts}"
    )


if __name__ == "__main__":
    build()
