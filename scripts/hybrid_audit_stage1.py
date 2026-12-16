"""Hybrid Audit Stage 1: Full-corpus deterministic sweep + Stage 2 suspect extraction.

Scans all `status = 'production'` rows in `data/engine.sqlite`:
  1. Generates `data/hybrid_audit/stage1_deterministic_patches.json`:
     - Normalizes literal `"none"`, `"n/a"`, `"لا يوجد"`, etc. to empty string `""`.
     - Adds `"point_at_someone"` and strips `"1_on_1"` from `group_formats` whenever
       any prompt/follow-up/twist asks "who in this room" / "point at" / "من في هذه الجلسة".
  2. Extracts every suspicious card across 100% of the corpus into balanced batches
     of ~65 cards in `data/hybrid_audit/suspects_batches.json` for Stage 2 AI audit.
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "engine.sqlite"
BACKUP_PATH = PROJECT_ROOT / "data" / "engine_backup_pre_hybrid.sqlite"
SAMPLE_MD = PROJECT_ROOT / "data" / "drive_review_pack" / "01_questions_to_review" / "sample_250_across_all_tiers.md"
OUT_DIR = PROJECT_ROOT / "data" / "hybrid_audit"

TEXT_FIELDS = (
    "text_en",
    "text_ar",
    "follow_up_en",
    "follow_up_ar",
    "twist_variant_en",
    "twist_variant_ar",
)
OPTIONAL_FIELDS = ("follow_up_en", "follow_up_ar", "twist_variant_en", "twist_variant_ar")
NONE_LITERALS = {"none", "n/a", "na", "null", "nil", "لا يوجد", "لا شيء", "لايوجد", "none.", "n/a."}

SEX_RE = re.compile(
    r"\b(sex|sexual|orgasm|kink|fetish|hook up|one[- ]night stand|threesome|porn|nude|naked|"
    r"virginity|foreplay|bedroom|erotic|make out|sleep with|sleeping with|body count|fetishes|"
    r"bdsm|stripper|masturbat\w*|cum|anus|genital|penis|vagina|boobs|breasts|dick|cock|pussy|"
    r"horny|aroused|turn[- ]on|turned on)\b",
    re.I,
)
GROSS_RE = re.compile(
    r"\b(sulfuric acid|unwashed anus|vomit|puke|poop|feces|urine|pee|booger|snot|"
    r"salivate.*blood|dead body|corpse|maggot|sewage|toilet bowl|"
    r"lick.*(floor|shoe|toilet|bowling|armpit|foot|anus)|eat.*(bug|poop|vomit)|smell.*(fart|armpit))\b",
    re.I,
)
POINTING_RE = re.compile(
    r"(who in this room|who here|who at this table|point at|point to the person|"
    r"من في هذه الجلسة|من في هذه الغرفة|يشير إليك بإصبعه)",
    re.I,
)
WESTERN_RE = re.compile(
    r"\b(Woodstock|Times Square|Thanksgiving|Dick Cheney|Aubrey Plaza|Super Bowl|Halloween|"
    r"prom night|fraternity|sorority|4th of July|NFL|MLB|NHL|Walmart|Target|Costco|"
    r"Taco Bell|Chili'?s|Applebee'?s|SNL|Oprah|Churchill|Bible)\b",
    re.I,
)
STOP_WORDS = {
    "the", "a", "an", "to", "of", "in", "is", "it", "you", "your", "that", "this",
    "for", "on", "with", "or", "and", "do", "did", "have", "has", "would", "what",
    "if", "ever", "most", "be", "are", "was", "were", "about", "when", "how", "why",
    "who", "which",
}

KNOWN_SAMPLE_NUMS = [
    1, 25, 40, 51, 52, 69, 74, 77, 81, 82, 99, 106, 110, 132, 153, 157,
    170, 176, 189, 197, 203, 218, 223, 232, 239, 240, 241, 242, 250,
]


def content_tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", (text or "").lower()) if len(w) > 2 and w not in STOP_WORDS}


def load_known_sample_ids() -> dict[str, int]:
    if not SAMPLE_MD.exists():
        return {}
    raw = SAMPLE_MD.read_text(encoding="utf-8")
    by_num = {int(m.group(1)): m.group(2) for m in re.finditer(r"^### (\d+)\. `([^`]+)`", raw, re.M)}
    return {by_num[n]: n for n in KNOWN_SAMPLE_NUMS if n in by_num}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not BACKUP_PATH.exists():
        shutil.copy2(DB_PATH, BACKUP_PATH)
        print(f"Created DB backup: {BACKUP_PATH}")
    else:
        print(f"Using existing DB backup: {BACKUP_PATH}")

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = [
        dict(r)
        for r in conn.execute("SELECT * FROM questions WHERE status = 'production' ORDER BY boundary_tier, id").fetchall()
    ]
    conn.close()

    known_sample_ids = load_known_sample_ids()
    det_patches: dict[str, dict] = {}
    suspects: list[dict] = []
    reason_counts: Counter[str] = Counter()

    for r in rows:
        qid = r["id"]
        tier = r["boundary_tier"]
        cat = r["primary_category"]
        gf = json.loads(r.get("group_formats") or "[]")
        spi = int(r.get("score_spice_unfiltered") or 0)
        emo = int(r.get("score_emotional_depth") or 0)
        intel = int(r.get("score_intellectual") or 0)
        sen = int(r.get("score_sensitivity") or 0)

        # 1. Deterministic literal placeholder cleanup ("none", "لا يوجد", etc.)
        det_update: dict[str, object] = {}
        for f in OPTIONAL_FIELDS:
            val = str(r.get(f) or "").strip()
            if val.lower() in NONE_LITERALS:
                det_update[f] = ""

        # 2. Deterministic pointing / room-voting group_formats enforcement
        main_txt = f"{r.get('text_en') or ''} {r.get('text_ar') or ''}"
        opt_txt = " ".join(str(r.get(f) or "") for f in OPTIONAL_FIELDS)
        full_txt = f"{main_txt} {opt_txt}"

        has_pointing_full = bool(POINTING_RE.search(full_txt))
        has_pointing_main = bool(POINTING_RE.search(main_txt))
        has_pointing_opt = bool(POINTING_RE.search(opt_txt))

        if has_pointing_full:
            new_gf = [g for g in gf if g != "1_on_1"]
            if "point_at_someone" not in new_gf:
                new_gf.append("point_at_someone")
            if new_gf != gf:
                det_update["group_formats"] = new_gf

        if det_update:
            det_patches[qid] = det_update

        # 3. Suspect extraction for Stage 2 semantic AI pass
        reasons: list[str] = []

        for f in TEXT_FIELDS:
            v = str(r.get(f) or "")
            if any(tok in v for tok in ("{", "}", "action:", '""', "],", "[{")):
                reasons.append("json_artifact")
                break

        main_and_fu = f"{r.get('text_en') or ''} {r.get('follow_up_en') or ''}"
        if tier in ("tier_1_universal_safe", "tier_2_casual_candid", "tier_3_bold_personal"):
            if (
                SEX_RE.search(main_and_fu)
                or (tier == "tier_1_universal_safe" and spi >= 35)
                or (tier == "tier_2_casual_candid" and spi >= 50)
                or (tier == "tier_3_bold_personal" and spi >= 68)
            ):
                reasons.append("tier123_sexual_or_high_spi")
        elif tier == "tier_4_spicy_deep":
            if spi >= 82 or (SEX_RE.search(main_and_fu) and spi >= 70):
                reasons.append("tier4_high_spi")
        elif tier == "tier_5_no_limits":
            if (
                GROSS_RE.search(main_and_fu)
                or (spi >= 85 and (r.get("text_en") or "").lower().startswith("would you rather"))
                or (spi < 60 and sen < 60)
            ):
                reasons.append("tier5_gross_or_mild")

        if (
            (cat == "intellectual" and intel < 35)
            or (cat == "deep_bond" and emo < 35)
            or (cat == "spicy_unfiltered" and spi < 40)
        ):
            reasons.append("cat_slider_mismatch")

        a = content_tokens(r.get("text_en") or "")
        b = content_tokens(r.get("follow_up_en") or "")
        if a and b and (len(a & b) / min(len(a), len(b))) >= 0.55:
            reasons.append("followup_overlap")

        if WESTERN_RE.search(r.get("text_en") or ""):
            reasons.append("western_ref")

        if has_pointing_opt and not has_pointing_main:
            reasons.append("pointing_followup_only")

        if qid in known_sample_ids:
            reasons.append(f"known_sample_{known_sample_ids[qid]}")

        if reasons:
            for rsn in reasons:
                key = "known_sample_fixes" if rsn.startswith("known_sample_") else rsn
                reason_counts[key] += 1
            suspects.append(
                {
                    "id": qid,
                    "reasons": reasons,
                    "boundary_tier": tier,
                    "primary_category": cat,
                    "answer_mechanic": r.get("answer_mechanic"),
                    "scores": {
                        "int": intel,
                        "emo": emo,
                        "sen": sen,
                        "spi": spi,
                        "hum": int(r.get("score_humor_playful") or 0),
                    },
                    "text_en": r.get("text_en") or "",
                    "text_ar": r.get("text_ar") or "",
                    "follow_up_en": det_update.get("follow_up_en", r.get("follow_up_en") or ""),
                    "follow_up_ar": det_update.get("follow_up_ar", r.get("follow_up_ar") or ""),
                    "twist_variant_en": det_update.get("twist_variant_en", r.get("twist_variant_en") or ""),
                    "twist_variant_ar": det_update.get("twist_variant_ar", r.get("twist_variant_ar") or ""),
                }
            )

    batch_size = 65
    batches = [suspects[i : i + batch_size] for i in range(0, len(suspects), batch_size)]

    (OUT_DIR / "stage1_deterministic_patches.json").write_text(
        json.dumps(det_patches, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / "suspects_batches.json").write_text(
        json.dumps({"total_suspects": len(suspects), "batch_count": len(batches), "batches": batches}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Scanned {len(rows):,} production rows.")
    print(f"Stage 1 deterministic patches: {len(det_patches)} cards")
    print(f"Stage 2 suspects: {len(suspects)} cards in {len(batches)} batches (size ~{batch_size})")
    print("Suspect reasons:", dict(reason_counts))


if __name__ == "__main__":
    main()
