"""Bridge helper allowing Antigravity run_workflow scripts to fetch prompts/batches and commit stage results atomically."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from .agents.prompts import (
    ARABIC_CRITIC_SCHEMA,
    ARABIC_CRITIC_SYSTEM_PROMPT,
    CALIBRATOR_SCHEMA,
    CALIBRATOR_SYSTEM_PROMPT,
    DEDUPER_ADJUDICATOR_SCHEMA,
    DEDUPER_ADJUDICATOR_SYSTEM_PROMPT,
    LOCALIZER_SCHEMA,
    LOCALIZER_SYSTEM_PROMPT,
    PAIRWISE_AUDITOR_SCHEMA,
    PAIRWISE_AUDITOR_SYSTEM_PROMPT,
    PLAYTESTER_SCHEMA,
    PLAYTESTER_SYSTEM_PROMPT,
    REFINER_SCHEMA,
    REFINER_SYSTEM_PROMPT,
    TAGGER_SCHEMA,
    TAGGER_SYSTEM_PROMPT,
)
from .agents.runner import (
    apply_arabic_critic_results,
    apply_calibrator_results,
    apply_localizer_results,
    apply_playtester_results,
    apply_refiner_results,
    apply_tagger_results,
    fetch_stage_batch,
)
from .config import DEFAULT_DB_PATH
from .db import Database

STAGE_SPECS = {
    "refiner": {
        "statuses": ("deduped",),
        "prompt": REFINER_SYSTEM_PROMPT,
        "schema": REFINER_SCHEMA,
    },
    "refiner_rewrites": {
        "statuses": ("needs_rewrite",),
        "prompt": REFINER_SYSTEM_PROMPT,
        "schema": REFINER_SCHEMA,
    },
    "playtester": {
        "statuses": ("refined",),
        "prompt": PLAYTESTER_SYSTEM_PROMPT,
        "schema": PLAYTESTER_SCHEMA,
    },
    "tagger": {
        "statuses": ("playtested",),
        "prompt": TAGGER_SYSTEM_PROMPT,
        "schema": TAGGER_SCHEMA,
    },
    "calibrator": {
        "statuses": ("tagged", "needs_recalibration"),
        "prompt": CALIBRATOR_SYSTEM_PROMPT,
        "schema": CALIBRATOR_SCHEMA,
    },
    "localizer": {
        "statuses": ("tagged_and_calibrated",),
        "prompt": LOCALIZER_SYSTEM_PROMPT,
        "schema": LOCALIZER_SCHEMA,
    },
    "localizer_retrans": {
        "statuses": ("needs_retranslation",),
        "prompt": LOCALIZER_SYSTEM_PROMPT,
        "schema": LOCALIZER_SCHEMA,
    },
    "arabic_critic": {
        "statuses": ("localized",),
        "prompt": ARABIC_CRITIC_SYSTEM_PROMPT,
        "schema": ARABIC_CRITIC_SCHEMA,
    },
}


def build_payload(stage: str, rows: list[dict]) -> list[dict]:
    if stage in ("refiner", "refiner_rewrites"):
        return [
            {
                "id": r["id"],
                "raw_text": r["raw_text_original"],
                "current_text_en": r["text_en"],
                "original_language": r["original_language"],
                "hunter": r["discovered_by_agent"],
                "critique_history": json.loads(r["agent_critique_log"] or "[]")[-2:],
            }
            for r in rows
        ]
    if stage == "playtester":
        return [
            {
                "id": r["id"],
                "text_en": r["text_en"],
                "follow_up_en": r["follow_up_en"] or "",
                "twist_variant_en": r["twist_variant_en"] or "",
                "rewrite_cycles": r["rewrite_cycles"],
                "hunter": r["discovered_by_agent"],
            }
            for r in rows
        ]
    if stage == "tagger":
        return [
            {
                "id": r["id"],
                "text_en": r["text_en"],
                "follow_up_en": r["follow_up_en"] or "",
                "hunter": r["discovered_by_agent"],
            }
            for r in rows
        ]
    if stage == "calibrator":
        return [
            {
                "id": r["id"],
                "text_en": r["text_en"],
                "follow_up_en": r["follow_up_en"] or "",
                "boundary_tier": r["boundary_tier"],
                "primary_category": r["primary_category"],
                "vibe_tags": json.loads(r["vibe_tags"] or "[]"),
            }
            for r in rows
        ]
    if stage in ("localizer", "localizer_retrans"):
        return [
            {
                "id": r["id"],
                "text_en": r["text_en"],
                "follow_up_en": r["follow_up_en"] or "",
                "twist_variant_en": r["twist_variant_en"] or "",
                "boundary_tier": r["boundary_tier"],
                "original_language": r["original_language"],
                "raw_text_original": r["raw_text_original"] if r["original_language"] == "ar" else "",
                "critic_history": json.loads(r["agent_critique_log"] or "[]")[-2:],
            }
            for r in rows
        ]
    if stage == "arabic_critic":
        return [
            {
                "id": r["id"],
                "text_en": r["text_en"],
                "text_ar": r["text_ar"],
                "follow_up_en": r["follow_up_en"] or "",
                "follow_up_ar": r["follow_up_ar"] or "",
                "twist_variant_en": r["twist_variant_en"] or "",
                "twist_variant_ar": r["twist_variant_ar"] or "",
                "boundary_tier": r["boundary_tier"],
            }
            for r in rows
        ]
    raise ValueError(f"Unknown stage: {stage}")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    cmd = sys.argv[1]
    db = Database(DEFAULT_DB_PATH)

    if cmd == "spec":
        stage = sys.argv[2]
        if stage == "deduper_adjudicator":
            out = {"prompt": DEDUPER_ADJUDICATOR_SYSTEM_PROMPT, "schema": DEDUPER_ADJUDICATOR_SCHEMA}
        elif stage == "pairwise_auditor":
            out = {"prompt": PAIRWISE_AUDITOR_SYSTEM_PROMPT, "schema": PAIRWISE_AUDITOR_SCHEMA}
        else:
            spec = STAGE_SPECS[stage]
            out = {"prompt": spec["prompt"], "schema": spec["schema"], "statuses": list(spec["statuses"])}
        print(json.dumps(out, ensure_ascii=False))
        return

    if cmd == "fetch":
        stage = sys.argv[2]
        limit = int(sys.argv[3]) if len(sys.argv) > 3 else 200
        wave_id = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "ALL" else None
        exclude_spicy = (len(sys.argv) > 5 and sys.argv[5].lower() == "exclude_spicy")
        spec = STAGE_SPECS[stage]
        rows = fetch_stage_batch(db, spec["statuses"], limit=limit * 2 if exclude_spicy else limit, wave_id=wave_id)
        if exclude_spicy:
            rows = [
                r for r in rows
                if r.get("boundary_tier") != "tier_5_no_limits"
                and "spicy" not in (r.get("discovered_by_agent") or "").lower()
                and "tier_5" not in (r.get("agent_critique_log") or "").lower()
                and "no_limits" not in (r.get("agent_critique_log") or "").lower()
            ][:limit]
        payload = build_payload(stage, rows)
        print(json.dumps(payload, ensure_ascii=False))
        return

    if cmd == "apply":
        stage = sys.argv[2]
        in_file = Path(sys.argv[3])
        data = json.loads(in_file.read_text(encoding="utf-8"))
        results = data.get("results", data) if isinstance(data, dict) else data
        appliers = {
            "refiner": apply_refiner_results,
            "refiner_rewrites": apply_refiner_results,
            "playtester": apply_playtester_results,
            "tagger": apply_tagger_results,
            "calibrator": apply_calibrator_results,
            "localizer": apply_localizer_results,
            "localizer_retrans": apply_localizer_results,
            "arabic_critic": apply_arabic_critic_results,
        }
        stats = appliers[stage](db, results)
        print(json.dumps(stats, ensure_ascii=False))
        return

    if cmd == "promote":
        res = db.try_promote_bilingual_verified()
        print(json.dumps(res, ensure_ascii=False))
        return

    if cmd == "status":
        print(json.dumps(db.get_status_counts(), ensure_ascii=False))
        return

    raise ValueError(f"Unknown command: {cmd}")


if __name__ == "__main__":
    main()
