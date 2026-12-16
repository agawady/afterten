"""Shared DB state-machine claimers and appliers for Layer B agents (CLI & Workflow)."""

from __future__ import annotations

import json
import re
from typing import Any

from ..config import (
    ANSWER_MECHANICS,
    BOUNDARY_TIERS,
    GROUP_FORMATS,
    HIGH_SPICE_TAGS,
    MAX_RETRANSLATION_CYCLES,
    MAX_REWRITE_CYCLES,
    MIN_ARABIC_NATURALNESS_SCORE,
    MIN_ORIGINALITY_SCORE,
    MIN_PLAYTEST_SCORE,
    MIN_QUALITY_SCORE,
    MIN_TRANSLATION_SCORE,
    PRIMARY_CATEGORIES,
    RELATIONSHIP_TIERS,
    SAFE_ONLY_RELATIONSHIPS,
    SAFE_ONLY_TAGS,
    SLIDER_AXES,
    THEME_FLAVORS,
    UPPER_TIER_ONLY_TAGS,
    VIBE_TAGS,
)
from ..db import Database, utcnow_iso
from ..filters import (
    check_arabic_antipatterns,
    check_cliche_banlist,
    check_trivia_impostor,
    extract_framing_template,
    normalize_whitespace,
)


def _slugify_cluster(raw: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (raw or "").strip().lower()).strip("_")
    return s[:64] or "general_hangout"


def _ensure_qmark_en(text: str) -> str:
    t = normalize_whitespace(text)
    if t and not t.endswith("?"):
        t = t.rstrip(".!") + "?"
    return t


def _ensure_qmark_ar(text: str) -> str:
    t = normalize_whitespace(text)
    if t and not (t.endswith("؟") or t.endswith("?")):
        t = t.rstrip(".!") + "؟"
    elif t.endswith("?"):
        t = t[:-1] + "؟"
    return t


def fetch_stage_batch(db: Database, statuses: tuple[str, ...], limit: int = 25, wave_id: str | None = None) -> list[dict[str, Any]]:
    placeholders = ",".join("?" for _ in statuses)
    sql = f"SELECT * FROM questions WHERE status IN ({placeholders})"
    params: list[Any] = list(statuses)
    if wave_id:
        sql += " AND wave_id = ?"
        params.append(wave_id)
    sql += " ORDER BY updated_at ASC LIMIT ?"
    params.append(limit)
    with db.connect() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def apply_refiner_results(db: Database, results: list[dict[str, Any]]) -> dict[str, int]:
    kept = 0
    rejected = 0
    with db.connect() as conn:
        for item in results:
            qid = item.get("id")
            if not qid:
                continue
            row = conn.execute("SELECT status, rewrite_cycles FROM questions WHERE id = ?", (qid,)).fetchone()
            if not row:
                continue
            is_rewrite = row["status"] == "needs_rewrite"
            if item.get("action") == "reject":
                reason = normalize_whitespace(item.get("rejection_reason") or "refiner_rejected")
                conn.execute(
                    "UPDATE questions SET status = 'rejected', rejection_reason = ?, updated_at = ? WHERE id = ?",
                    (reason, utcnow_iso(), qid),
                )
                db.append_critique(conn, qid, {"agent": "agent_refiner", "action": "reject", "reason": reason})
                rejected += 1
                continue

            text_en = _ensure_qmark_en(item.get("text_en") or "")
            if len(text_en) < 12 or check_cliche_banlist(text_en) or check_trivia_impostor(text_en):
                reason = check_cliche_banlist(text_en) or ("trivia_impostor" if check_trivia_impostor(text_en) else "too_short")
                conn.execute(
                    "UPDATE questions SET status = 'rejected', rejection_reason = ?, updated_at = ? WHERE id = ?",
                    (reason, utcnow_iso(), qid),
                )
                db.append_critique(conn, qid, {"agent": "agent_refiner", "action": "auto_reject", "reason": reason})
                rejected += 1
                continue

            follow_up_en = _ensure_qmark_en(item.get("follow_up_en") or "") if (item.get("follow_up_en") or "").strip() else ""
            twist_en = normalize_whitespace(item.get("twist_variant_en") or "")
            cluster_id = _slugify_cluster(item.get("concept_cluster_id") or "general_hangout")
            edit_status = item.get("edit_status") if item.get("edit_status") in ("verbatim_exceptional", "ai_refined", "cluster_synthesized") else "ai_refined"
            tpl = extract_framing_template(text_en)
            new_cycles = int(row["rewrite_cycles"]) + (1 if is_rewrite else 0)

            conn.execute(
                """
                UPDATE questions
                SET text_en = ?, follow_up_en = ?, twist_variant_en = ?,
                    concept_cluster_id = ?, edit_status = ?, framing_template = ?,
                    rewrite_cycles = ?, status = 'refined', updated_at = ?
                WHERE id = ?
                """,
                (text_en, follow_up_en or None, twist_en or None, cluster_id, edit_status, tpl, new_cycles, utcnow_iso(), qid),
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO concept_clusters (cluster_id, canonical_label)
                VALUES (?, ?)
                """,
                (cluster_id, cluster_id.replace("_", " ").title()),
            )
            db.append_critique(
                conn,
                qid,
                {"agent": "agent_refiner", "action": "rewrote" if is_rewrite else "refined", "cycle": new_cycles},
            )
            kept += 1
    return {"refined": kept, "rejected": rejected}


def apply_playtester_results(db: Database, results: list[dict[str, Any]]) -> dict[str, int]:
    approved = 0
    bounced = 0
    rejected = 0
    with db.connect() as conn:
        for item in results:
            qid = item.get("id")
            if not qid:
                continue
            row = conn.execute("SELECT rewrite_cycles FROM questions WHERE id = ?", (qid,)).fetchone()
            if not row:
                continue
            q_score = max(0, min(100, int(item.get("quality_score", 0))))
            p_score = max(0, min(100, int(item.get("playtest_engagement_score", 0))))
            o_score = max(0, min(100, int(item.get("originality_score", 0))))
            decision = item.get("decision", "reject")
            critique = normalize_whitespace(item.get("critique") or "")
            cycles = int(row["rewrite_cycles"])

            if (
                decision == "approve"
                and q_score >= MIN_QUALITY_SCORE
                and p_score >= MIN_PLAYTEST_SCORE
                and o_score >= MIN_ORIGINALITY_SCORE
            ):
                conn.execute(
                    """
                    UPDATE questions
                    SET quality_score = ?, playtest_engagement_score = ?, originality_score = ?,
                        status = 'playtested', updated_at = ?
                    WHERE id = ?
                    """,
                    (q_score, p_score, o_score, utcnow_iso(), qid),
                )
                db.append_critique(
                    conn,
                    qid,
                    {"agent": "agent_playtester", "decision": "approve", "scores": [q_score, p_score, o_score], "note": critique},
                )
                approved += 1
            elif decision == "needs_rewrite" and cycles < MAX_REWRITE_CYCLES:
                conn.execute(
                    """
                    UPDATE questions
                    SET quality_score = ?, playtest_engagement_score = ?, originality_score = ?,
                        status = 'needs_rewrite', updated_at = ?
                    WHERE id = ?
                    """,
                    (q_score, p_score, o_score, utcnow_iso(), qid),
                )
                db.append_critique(
                    conn,
                    qid,
                    {"agent": "agent_playtester", "decision": "needs_rewrite", "scores": [q_score, p_score, o_score], "critique": critique},
                )
                bounced += 1
            else:
                reason = f"playtester_reject:{critique[:160]}" if critique else "playtester_below_threshold"
                conn.execute(
                    """
                    UPDATE questions
                    SET quality_score = ?, playtest_engagement_score = ?, originality_score = ?,
                        status = 'rejected', rejection_reason = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (q_score, p_score, o_score, reason, utcnow_iso(), qid),
                )
                db.append_critique(
                    conn,
                    qid,
                    {"agent": "agent_playtester", "decision": "reject", "scores": [q_score, p_score, o_score], "critique": critique},
                )
                rejected += 1
    return {"approved": approved, "needs_rewrite": bounced, "rejected": rejected}


def _sanitize_tags_for_boundary(
    tier: str,
    vibe_tags: list[str],
    rel_tiers: list[str],
) -> tuple[list[str], list[str]]:
    """Enforce zero boundary-tag leakage deterministically after agent_tagger."""
    vibes = [t for t in dict.fromkeys(vibe_tags) if t in VIBE_TAGS]
    rels = [r for r in dict.fromkeys(rel_tiers) if r in RELATIONSHIP_TIERS]

    if tier in ("tier_4_spicy_deep", "tier_5_no_limits"):
        vibes = [t for t in vibes if t not in SAFE_ONLY_TAGS and t != "cool_casual"]
        rels = [r for r in rels if r not in SAFE_ONLY_RELATIONSHIPS]
        if tier == "tier_5_no_limits" and "no_limits" not in vibes:
            vibes.insert(0, "no_limits")
        if not rels:
            rels = ["close_friends", "best_friends"]
    elif tier == "tier_1_universal_safe":
        vibes = [t for t in vibes if t not in UPPER_TIER_ONLY_TAGS and t != "dark_humor"]
        if not vibes:
            vibes = ["cool_casual", "safe_for_anyone"]
        if not rels:
            rels = ["strangers", "coworkers", "casual_friends"]
    elif tier == "tier_2_casual_candid":
        vibes = [t for t in vibes if t not in HIGH_SPICE_TAGS]
        if not vibes:
            vibes = ["warm_up", "story_magnet"]
        if not rels:
            rels = ["casual_friends", "close_friends"]
    elif tier == "tier_3_bold_personal":
        vibes = [t for t in vibes if t not in ("no_limits", "coworker_friendly", "safe_for_anyone")]
        if not vibes:
            vibes = ["bold_honesty", "story_magnet"]
        if not rels:
            rels = ["casual_friends", "close_friends", "best_friends"]

    return vibes[:4] or ["story_magnet"], rels[:5]


def apply_tagger_results(db: Database, results: list[dict[str, Any]]) -> dict[str, int]:
    tagged = 0
    with db.connect() as conn:
        for item in results:
            qid = item.get("id")
            if not qid:
                continue
            cat = item.get("primary_category") if item.get("primary_category") in PRIMARY_CATEGORIES else "icebreaker"
            tier = item.get("boundary_tier") if item.get("boundary_tier") in BOUNDARY_TIERS else "tier_2_casual_candid"
            vibes, rels = _sanitize_tags_for_boundary(
                tier,
                item.get("vibe_tags") or [],
                item.get("relationship_tiers") or [],
            )
            gformats = [g for g in dict.fromkeys(item.get("group_formats") or []) if g in GROUP_FORMATS] or ["small_group_3_5", "everyone_answers"]
            tflavors = [t for t in dict.fromkeys(item.get("theme_flavors") or []) if t in THEME_FLAVORS] or ["universal"]
            is_sprinkle = bool(item.get("is_theme_sprinkle"))
            if is_sprinkle:
                tflavors = [t for t in tflavors if t != "universal"]
                if not tflavors:
                    tflavors = ["universal"]
                    is_sprinkle = False
            else:
                tflavors = ["universal"]
            mech = item.get("answer_mechanic") if item.get("answer_mechanic") in ANSWER_MECHANICS else "story"
            mins = max(1, min(20, int(item.get("est_discussion_mins", 5))))

            conn.execute(
                """
                UPDATE questions
                SET primary_category = ?, boundary_tier = ?,
                    vibe_tags = ?, relationship_tiers = ?, group_formats = ?,
                    theme_flavors = ?, is_theme_sprinkle = ?,
                    answer_mechanic = ?, est_discussion_mins = ?,
                    status = 'tagged', updated_at = ?
                WHERE id = ?
                """,
                (
                    cat,
                    tier,
                    json.dumps(vibes),
                    json.dumps(rels),
                    json.dumps(gformats),
                    json.dumps(tflavors),
                    1 if is_sprinkle else 0,
                    mech,
                    mins,
                    utcnow_iso(),
                    qid,
                ),
            )
            db.append_critique(conn, qid, {"agent": "agent_tagger", "action": "tagged", "tier": tier, "category": cat})
            tagged += 1
    return {"tagged": tagged}


def apply_calibrator_results(db: Database, results: list[dict[str, Any]]) -> dict[str, int]:
    calibrated = 0
    with db.connect() as conn:
        for item in results:
            qid = item.get("id")
            if not qid:
                continue
            row = conn.execute("SELECT boundary_tier, status FROM questions WHERE id = ?", (qid,)).fetchone()
            if not row:
                continue
            tier = row["boundary_tier"]
            scores = {axis: max(0, min(100, int(item.get(axis, 50)))) for axis in SLIDER_AXES}

            # Enforce strict numeric coherence with boundary tier
            if tier == "tier_1_universal_safe":
                scores["score_spice_unfiltered"] = min(scores["score_spice_unfiltered"], 20)
                scores["score_sensitivity"] = min(scores["score_sensitivity"], 30)
            elif tier == "tier_2_casual_candid":
                scores["score_spice_unfiltered"] = min(scores["score_spice_unfiltered"], 42)
            elif tier == "tier_5_no_limits":
                scores["score_spice_unfiltered"] = max(scores["score_spice_unfiltered"], 72)

            next_status = "production" if row["status"] == "needs_recalibration" else "tagged_and_calibrated"
            set_clause = ", ".join(f"{axis} = ?" for axis in SLIDER_AXES)
            conn.execute(
                f"UPDATE questions SET {set_clause}, status = ?, updated_at = ? WHERE id = ?",
                [*[scores[a] for a in SLIDER_AXES], next_status, utcnow_iso(), qid],
            )
            db.append_critique(conn, qid, {"agent": "agent_calibrator", "action": "calibrated"})
            calibrated += 1
    return {"calibrated": calibrated}


def apply_localizer_results(db: Database, results: list[dict[str, Any]]) -> dict[str, int]:
    localized = 0
    with db.connect() as conn:
        for item in results:
            qid = item.get("id")
            if not qid:
                continue
            row = conn.execute(
                "SELECT status, retranslation_cycles, follow_up_en, twist_variant_en FROM questions WHERE id = ?",
                (qid,),
            ).fetchone()
            if not row:
                continue
            is_retrans = row["status"] == "needs_retranslation"
            text_ar = _ensure_qmark_ar(item.get("text_ar") or "")
            fu_ar = _ensure_qmark_ar(item.get("follow_up_ar") or "") if (row["follow_up_en"] or "").strip() else None
            tw_ar = normalize_whitespace(item.get("twist_variant_ar") or "") if (row["twist_variant_en"] or "").strip() else None
            cycles = int(row["retranslation_cycles"]) + (1 if is_retrans else 0)

            conn.execute(
                """
                UPDATE questions
                SET text_ar = ?, follow_up_ar = ?, twist_variant_ar = ?,
                    retranslation_cycles = ?, status = 'localized', updated_at = ?
                WHERE id = ?
                """,
                (text_ar, fu_ar, tw_ar, cycles, utcnow_iso(), qid),
            )
            db.append_critique(
                conn,
                qid,
                {"agent": "agent_localizer", "action": "retranslated" if is_retrans else "localized", "cycle": cycles},
            )
            localized += 1
    return {"localized": localized}


def apply_arabic_critic_results(db: Database, results: list[dict[str, Any]]) -> dict[str, int]:
    verified = 0
    bounced = 0
    rejected = 0
    with db.connect() as conn:
        for item in results:
            qid = item.get("id")
            if not qid:
                continue
            row = conn.execute(
                "SELECT text_ar, follow_up_ar, retranslation_cycles FROM questions WHERE id = ?",
                (qid,),
            ).fetchone()
            if not row:
                continue
            t_score = max(0, min(100, int(item.get("translation_quality_score", 0))))
            n_score = max(0, min(100, int(item.get("arabic_naturalness_score", 0))))
            decision = item.get("decision", "needs_retranslation")
            feedback = normalize_whitespace(item.get("feedback") or "")
            cycles = int(row["retranslation_cycles"])

            # Deterministic Arabic anti-pattern check enforces zero calque/archaic leakage
            auto_issues = check_arabic_antipatterns(row["text_ar"] or "")
            if row["follow_up_ar"]:
                auto_issues.extend(check_arabic_antipatterns(row["follow_up_ar"]))

            if (
                decision == "approve"
                and not auto_issues
                and t_score >= MIN_TRANSLATION_SCORE
                and n_score >= MIN_ARABIC_NATURALNESS_SCORE
            ):
                conn.execute(
                    """
                    UPDATE questions
                    SET translation_quality_score = ?, arabic_naturalness_score = ?,
                        status = 'bilingual_verified', updated_at = ?
                    WHERE id = ?
                    """,
                    (t_score, n_score, utcnow_iso(), qid),
                )
                db.append_critique(
                    conn,
                    qid,
                    {"agent": "agent_arabic_critic", "decision": "approve", "scores": [t_score, n_score], "note": feedback},
                )
                verified += 1
            elif cycles < MAX_RETRANSLATION_CYCLES:
                full_fb = feedback
                if auto_issues:
                    full_fb = f"{feedback} [Auto anti-pattern flags: {', '.join(auto_issues)}]".strip()
                conn.execute(
                    """
                    UPDATE questions
                    SET translation_quality_score = ?, arabic_naturalness_score = ?,
                        status = 'needs_retranslation', updated_at = ?
                    WHERE id = ?
                    """,
                    (t_score, n_score, utcnow_iso(), qid),
                )
                db.append_critique(
                    conn,
                    qid,
                    {"agent": "agent_arabic_critic", "decision": "needs_retranslation", "scores": [t_score, n_score], "feedback": full_fb},
                )
                bounced += 1
            else:
                reason = f"arabic_critic_max_cycles:{feedback[:140]}"
                conn.execute(
                    """
                    UPDATE questions
                    SET translation_quality_score = ?, arabic_naturalness_score = ?,
                        status = 'rejected', rejection_reason = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (t_score, n_score, reason, utcnow_iso(), qid),
                )
                db.append_critique(
                    conn,
                    qid,
                    {"agent": "agent_arabic_critic", "decision": "reject", "scores": [t_score, n_score], "feedback": feedback},
                )
                rejected += 1
    return {"bilingual_verified": verified, "needs_retranslation": bounced, "rejected": rejected}
