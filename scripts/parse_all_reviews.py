"""Parse and strictly validate all 106 `Batch_XXX_Review.md` files against `engine.sqlite` and `Batch_XXX.md`.

Outputs:
  data/critical_review/proposals_batches.json
  data/critical_review/gold_picks_all.json
  data/critical_review/parse_summary.json
"""

from __future__ import annotations

import collections
import json
import re
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from question_engine.config import (  # noqa: E402
    BOUNDARY_TIERS,
    DEFAULT_DB_PATH,
    PRIMARY_CATEGORIES,
    SLIDER_AXES,
)

RAW_DIR = PROJECT_ROOT / "data" / "review_batches" / "all_106_raw"
INDIV_DIR = PROJECT_ROOT / "data" / "review_batches" / "individual"
OUT_DIR = PROJECT_ROOT / "data" / "critical_review"

VALID_ACTIONS = {"EDIT", "ARABIC_FIX", "RETIER", "RECATEGORIZE", "FIX_FOLLOWUP", "TAG_POINTING", "DELETE"}
UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
CARD_NUM_RE = re.compile(r"(?:#|card\s+|Card\s+#?)(\d{1,3})\b")


def _strip_md_escapes(text: str) -> str:
    """Undo common Google Docs markdown-export escapes inside JSON code blocks."""
    out = text
    # Remove literal escaped underscores/brackets/asterisks/hashes/pipes/dashes/parens/dots that break JSON
    out = re.sub(r"\\([_\[\]*#`|>\-+()!.~])", r"\1", out)
    # Replace curly quotes only outside structural ambiguity? Actually Docs exports straight quotes usually,
    # handle smart double quotes only if json fails initially.
    return out


def _extract_json_object(raw_text: str) -> dict:
    # Normalize BOM / CRLF / smart-chip noise
    txt = raw_text.lstrip("\ufeff").replace("\r\n", "\n")

    candidates: list[str] = []
    for m in re.finditer(r"```(?:json)?\s*\n?(\{.*?\})\s*\n?```", txt, re.S | re.I):
        candidates.append(m.group(1))

    # Also try outermost brace pair as fallback
    first_b = txt.find("{")
    last_b = txt.rfind("}")
    if first_b >= 0 and last_b > first_b:
        candidates.append(txt[first_b : last_b + 1])

    last_err: Exception | None = None
    for cand in candidates:
        for variant in (
            cand,
            _strip_md_escapes(cand),
            _strip_md_escapes(cand).replace("\u201c", '"').replace("\u201d", '"'),
            _strip_md_escapes(cand).replace("\u00a0", " "),
            re.sub(r",\s*([}\]])", r"\1", _strip_md_escapes(cand).replace("\u00a0", " ")),
            re.sub(
                r'\\"',
                '"',
                re.sub(r",\s*([}\]])", r"\1", _strip_md_escapes(cand).replace("\u00a0", " ")),
            ),
        ):
            try:
                obj = json.loads(variant)
                if isinstance(obj, dict) and ("changes" in obj or "gold_picks" in obj):
                    return obj
            except Exception as e:
                last_err = e

    # Try repairing invalid backslash escapes inside JSON strings (e.g. \')
    for cand in candidates:
        cleaned = _strip_md_escapes(cand).replace("\u00a0", " ")
        cleaned = re.sub(r'\\([^"\\/bfnrtu])', r"\1", cleaned)
        cleaned = re.sub(r",\s*([}\]])", r"\1", cleaned)
        try:
            obj = json.loads(cleaned)
            if isinstance(obj, dict) and ("changes" in obj or "gold_picks" in obj):
                return obj
        except Exception as e:
            last_err = e

    raise ValueError(f"Could not parse JSON review block: {last_err}")


def _card_snapshot(row: dict) -> dict:
    return {
        "id": row["id"],
        "boundary_tier": row["boundary_tier"],
        "primary_category": row["primary_category"],
        "answer_mechanic": row.get("answer_mechanic") or "",
        "group_formats": json.loads(row.get("group_formats") or "[]"),
        "theme_flavors": json.loads(row.get("theme_flavors") or "[]"),
        "vibe_tags": json.loads(row.get("vibe_tags") or "[]"),
        "scores": {ax: int(row.get(ax) or 0) for ax in SLIDER_AXES},
        "text_en": row.get("text_en") or "",
        "text_ar": row.get("text_ar") or "",
        "follow_up_en": row.get("follow_up_en") or "",
        "follow_up_ar": row.get("follow_up_ar") or "",
        "twist_variant_en": row.get("twist_variant_en") or "",
        "twist_variant_ar": row.get("twist_variant_ar") or "",
    }


def _short_snapshot(row: dict) -> dict:
    return {
        "id": row["id"],
        "boundary_tier": row["boundary_tier"],
        "primary_category": row["primary_category"],
        "text_en": row.get("text_en") or "",
        "text_ar": row.get("text_ar") or "",
        "follow_up_en": row.get("follow_up_en") or "",
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(DEFAULT_DB_PATH))
    conn.row_factory = sqlite3.Row
    prod_rows = {
        r["id"]: dict(r)
        for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()
    }
    conn.close()

    proposals: list[dict] = []
    seen_proposal_ids: dict[str, int] = {}
    gold_picks_all: set[str] = set()
    notes_by_batch: dict[int, list[str]] = {}

    parse_errors: list[dict] = []
    dropped_hallucinated_changes = 0
    dropped_hallucinated_gold = 0
    dropped_missing_in_prod = 0
    dropped_duplicate_proposals = 0
    invalid_action_count = 0
    action_counts: collections.Counter[str] = collections.Counter()
    source_counts: collections.Counter[str] = collections.Counter()
    batch_stats: list[dict] = []

    for b in range(1, 107):
        raw_path = RAW_DIR / f"Batch_{b:03d}_Review.md"
        indiv_path = INDIV_DIR / f"Batch_{b:03d}.md"
        if not raw_path.exists():
            parse_errors.append({"batch": b, "error": f"Missing file {raw_path.name}"})
            continue

        indiv_txt = indiv_path.read_text(encoding="utf-8")
        batch_num_to_id: dict[int, str] = {}
        batch_id_set: set[str] = set()
        for m in re.finditer(r"^## (\d+)\. `([^`]+)`", indiv_txt, re.M):
            pos = int(m.group(1))
            qid = m.group(2)
            batch_num_to_id[pos] = qid
            batch_id_set.add(qid)

        try:
            raw_bytes = raw_path.read_bytes()
            raw_txt = raw_bytes.decode("utf-16") if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")) else raw_bytes.decode("utf-8", errors="replace")
            obj = _extract_json_object(raw_txt)
        except Exception as exc:
            parse_errors.append({"batch": b, "error": str(exc)})
            continue

        source = "chatbot_1_96" if b <= 96 else "pro_97_106"
        golds = obj.get("gold_picks") or []
        valid_golds = 0
        for g in golds:
            if not isinstance(g, str):
                continue
            g = g.strip()
            if g in prod_rows and g in batch_id_set:
                gold_picks_all.add(g)
                valid_golds += 1
            else:
                dropped_hallucinated_gold += 1

        notes = obj.get("notes_for_antigravity") or []
        if isinstance(notes, list) and notes:
            notes_by_batch[b] = [str(n) for n in notes]

        changes = obj.get("changes") or []
        valid_changes_in_batch = 0
        for chg in changes:
            if not isinstance(chg, dict):
                continue
            qid = str(chg.get("id") or "").strip()
            if not qid or qid not in batch_id_set:
                if qid in prod_rows:
                    # Accept valid production UUID even if cited from adjacent batch? Track carefully
                    pass
                else:
                    dropped_hallucinated_changes += 1
                    continue
            if qid not in prod_rows:
                dropped_missing_in_prod += 1
                continue

            action = str(chg.get("action") or "").strip().upper()
            if action not in VALID_ACTIONS:
                invalid_action_count += 1
                continue

            if qid in seen_proposal_ids:
                dropped_duplicate_proposals += 1
                continue
            seen_proposal_ids[qid] = b

            proposed_fields = {
                k: v
                for k, v in chg.items()
                if k not in ("id", "action", "severity", "reason") and v is not None
            }
            reason = str(chg.get("reason") or "")

            rec = {
                "batch_number": b,
                "source": source,
                "id": qid,
                "action": action,
                "severity": str(chg.get("severity") or "medium"),
                "reason": reason,
                "proposed_fields": proposed_fields,
                "original": _card_snapshot(prod_rows[qid]),
            }

            # Attach duplicate target card when DELETE references another UUID or #num
            if action == "DELETE":
                dup_targets: list[dict] = []
                seen_dt: set[str] = {qid}
                for um in UUID_RE.findall(reason):
                    u_lo = um.lower()
                    if u_lo in prod_rows and u_lo not in seen_dt:
                        dup_targets.append(_short_snapshot(prod_rows[u_lo]))
                        seen_dt.add(u_lo)
                for nm in CARD_NUM_RE.findall(reason):
                    n_int = int(nm)
                    target_id = batch_num_to_id.get(n_int)
                    if target_id and target_id in prod_rows and target_id not in seen_dt:
                        dup_targets.append(_short_snapshot(prod_rows[target_id]))
                        seen_dt.add(target_id)
                if dup_targets:
                    rec["duplicate_targets"] = dup_targets[:3]

            proposals.append(rec)
            action_counts[action] += 1
            source_counts[source] += 1
            valid_changes_in_batch += 1

        batch_stats.append(
            {
                "batch": b,
                "source": source,
                "score": obj.get("batch_score_out_of_10"),
                "valid_changes": valid_changes_in_batch,
                "valid_gold_picks": valid_golds,
            }
        )

    # Sort proposals so DELETEs & high-severity come neatly grouped, or keep batch order with chunk size 50
    chunk_size = 45
    batches = [proposals[i : i + chunk_size] for i in range(0, len(proposals), chunk_size)]

    summary = {
        "total_batches_found": 106 - len(parse_errors),
        "parse_errors": parse_errors,
        "total_valid_proposals": len(proposals),
        "proposal_batches_count": len(batches),
        "chunk_size": chunk_size,
        "source_counts": dict(source_counts),
        "action_counts": dict(sorted(action_counts.items())),
        "gold_picks_unique": len(gold_picks_all),
        "dropped_hallucinated_changes": dropped_hallucinated_changes,
        "dropped_hallucinated_gold": dropped_hallucinated_gold,
        "dropped_missing_in_prod": dropped_missing_in_prod,
        "dropped_duplicate_proposals": dropped_duplicate_proposals,
        "invalid_action_count": invalid_action_count,
        "batches_with_notes": len(notes_by_batch),
    }

    (OUT_DIR / "proposals_batches.json").write_text(
        json.dumps({"total": len(proposals), "batch_count": len(batches), "batches": batches}, ensure_ascii=False),
        encoding="utf-8",
    )
    (OUT_DIR / "gold_picks_all.json").write_text(
        json.dumps(sorted(gold_picks_all), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (OUT_DIR / "notes_by_batch.json").write_text(
        json.dumps(notes_by_batch, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (OUT_DIR / "parse_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("=== PARSE & VALIDATION SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if parse_errors:
        print(f"WARNING: {len(parse_errors)} batch(es) failed to parse!")


if __name__ == "__main__":
    main()
