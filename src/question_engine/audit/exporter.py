"""Production deliverable exporters: SQLite (with FTS5 + views), JSON, Parquet, and Calibration Report."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from ..config import BOUNDARY_TIERS, DELIVERABLES_DIR, SLIDER_AXES
from ..db import Database, SCHEMA_SQL
from ..taxonomy import TAXONOMY_ENTRIES
from .metrics import compute_full_audit
from .simulator import run_50_session_stress_test


def export_production_sqlite(db: Database, out_path: Path) -> int:
    """Build a clean, standalone, app-ready production SQLite database with FTS5 (EN+AR) and views."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()

    with db.connect() as src:
        prod_rows = [dict(r) for r in src.execute("SELECT * FROM questions WHERE status = 'production' ORDER BY quality_score DESC, id ASC").fetchall()]
        cluster_rows = [dict(r) for r in src.execute("SELECT * FROM concept_clusters WHERE production_count > 0").fetchall()]
        wave_rows = [dict(r) for r in src.execute("SELECT * FROM wave_runs ORDER BY started_at ASC").fetchall()]
        audit_rows = [dict(r) for r in src.execute("SELECT * FROM calibration_audits ORDER BY id ASC").fetchall()]

    dst = sqlite3.connect(str(out_path))
    dst.executescript(SCHEMA_SQL)

    for entry in TAXONOMY_ENTRIES:
        dst.execute(
            """
            INSERT OR REPLACE INTO tag_taxonomy (slug, tag_group, label_en, label_ar, description_en, description_ar)
            VALUES (:slug, :tag_group, :label_en, :label_ar, :description_en, :description_ar)
            """,
            entry,
        )

    cols = list(prod_rows[0].keys()) if prod_rows else []
    if prod_rows:
        col_list = ", ".join(cols)
        placeholders = ", ".join(f":{c}" for c in cols)
        dst.executemany(f"INSERT INTO questions ({col_list}) VALUES ({placeholders})", prod_rows)

        for r in prod_rows:
            qid = r["id"]
            # Normalized tags
            pairs: list[tuple[str, str]] = [(r["boundary_tier"], "boundary")]
            for col, grp in (
                ("vibe_tags", "vibe"),
                ("relationship_tiers", "relationship"),
                ("group_formats", "group_format"),
                ("theme_flavors", "theme_flavor"),
            ):
                for slug in json.loads(r[col] or "[]"):
                    pairs.append((slug, grp))
            for slug, grp in pairs:
                dst.execute(
                    "INSERT OR IGNORE INTO question_tags (question_id, tag_slug, tag_group) SELECT ?, slug, tag_group FROM tag_taxonomy WHERE slug = ?",
                    (qid, slug),
                )
            # Bilingual FTS5
            dst.execute(
                "INSERT INTO questions_fts_en (question_id, text_en, follow_up_en, twist_variant_en) VALUES (?, ?, ?, ?)",
                (qid, r["text_en"], r["follow_up_en"] or "", r["twist_variant_en"] or ""),
            )
            dst.execute(
                "INSERT INTO questions_fts_ar (question_id, text_ar, follow_up_ar, twist_variant_ar) VALUES (?, ?, ?, ?)",
                (qid, r["text_ar"], r["follow_up_ar"] or "", r["twist_variant_ar"] or ""),
            )

    for c in cluster_rows:
        dst.execute(
            "INSERT OR REPLACE INTO concept_clusters (cluster_id, canonical_label, theme_hint, production_count, created_at) VALUES (:cluster_id, :canonical_label, :theme_hint, :production_count, :created_at)",
            c,
        )
    for w in wave_rows:
        dst.execute(
            "INSERT OR REPLACE INTO wave_runs (wave_id, mode, focus, started_at, finished_at, duration_seconds, status, stats_json) VALUES (:wave_id, :mode, :focus, :started_at, :finished_at, :duration_seconds, :status, :stats_json)",
            w,
        )
    for a in audit_rows:
        dst.execute(
            "INSERT INTO calibration_audits (audit_type, wave_id, passed, summary_json, created_at) VALUES (:audit_type, :wave_id, :passed, :summary_json, :created_at)",
            a,
        )

    dst.execute("ANALYZE;")
    dst.commit()
    dst.execute("VACUUM;")
    dst.close()
    return len(prod_rows)


def export_production_json_and_parquet(db: Database, json_path: Path, parquet_path: Path) -> int:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    with db.connect() as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM questions WHERE status = 'production' ORDER BY quality_score DESC, id ASC").fetchall()]

    export_records: list[dict[str, Any]] = []
    for r in rows:
        rec = {
            "id": r["id"],
            "text_en": r["text_en"],
            "text_ar": r["text_ar"],
            "follow_up_en": r["follow_up_en"],
            "follow_up_ar": r["follow_up_ar"],
            "twist_variant_en": r["twist_variant_en"],
            "twist_variant_ar": r["twist_variant_ar"],
            "dynamic_mode": r.get("dynamic_mode") or "",
            "dynamic_text_en": r.get("dynamic_text_en") or "",
            "dynamic_text_ar": r.get("dynamic_text_ar") or "",
            "choice_prompt_en": r.get("choice_prompt_en") or "",
            "choice_prompt_ar": r.get("choice_prompt_ar") or "",
            "choice_options_en": json.loads(r["choice_options_en"] or "[]") if isinstance(r.get("choice_options_en"), str) else (r.get("choice_options_en") or []),
            "choice_options_ar": json.loads(r["choice_options_ar"] or "[]") if isinstance(r.get("choice_options_ar"), str) else (r.get("choice_options_ar") or []),
            "text_nl": r.get("text_nl") or "",
            "follow_up_nl": r.get("follow_up_nl") or "",
            "twist_variant_nl": r.get("twist_variant_nl") or "",
            "dynamic_text_nl": r.get("dynamic_text_nl") or "",
            "choice_prompt_nl": r.get("choice_prompt_nl") or "",
            "choice_options_nl": json.loads(r["choice_options_nl"] or "[]") if isinstance(r.get("choice_options_nl"), str) else (r.get("choice_options_nl") or []),
            "text_nl_a2": r.get("text_nl_a2") or "",
            "follow_up_nl_a2": r.get("follow_up_nl_a2") or "",
            "twist_variant_nl_a2": r.get("twist_variant_nl_a2") or "",
            "dynamic_text_nl_a2": r.get("dynamic_text_nl_a2") or "",
            "choice_prompt_nl_a2": r.get("choice_prompt_nl_a2") or "",
            "choice_options_nl_a2": json.loads(r["choice_options_nl_a2"] or "[]") if isinstance(r.get("choice_options_nl_a2"), str) else (r.get("choice_options_nl_a2") or []),
            "original_language": r["original_language"],
            "raw_text_original": r["raw_text_original"],
            "primary_category": r["primary_category"],
            "boundary_tier": r["boundary_tier"],
            "concept_cluster_id": r["concept_cluster_id"],
            "score_intellectual": int(r["score_intellectual"]),
            "score_embarrassing": int(r["score_embarrassing"]),
            "score_emotional_depth": int(r["score_emotional_depth"]),
            "score_sensitivity": int(r["score_sensitivity"]),
            "score_spice_unfiltered": int(r["score_spice_unfiltered"]),
            "score_familiarity_req": int(r["score_familiarity_req"]),
            "score_humor_playful": int(r["score_humor_playful"]),
            "score_controversy": int(r["score_controversy"]),
            "score_energy_pace": int(r["score_energy_pace"]),
            "vibe_tags": json.loads(r["vibe_tags"] or "[]"),
            "relationship_tiers": json.loads(r["relationship_tiers"] or "[]"),
            "group_formats": json.loads(r["group_formats"] or "[]"),
            "theme_flavors": json.loads(r["theme_flavors"] or '["universal"]'),
            "is_theme_sprinkle": bool(r["is_theme_sprinkle"]),
            "answer_mechanic": r["answer_mechanic"],
            "est_discussion_mins": int(r["est_discussion_mins"]),
            "quality_score": int(r["quality_score"]),
            "playtest_engagement_score": int(r["playtest_engagement_score"]),
            "originality_score": int(r["originality_score"]),
            "translation_quality_score": int(r["translation_quality_score"]),
            "arabic_naturalness_score": int(r["arabic_naturalness_score"]),
            "rewrite_cycles": int(r["rewrite_cycles"]),
            "retranslation_cycles": int(r["retranslation_cycles"]),
            "edit_status": r["edit_status"],
            "source_urls": json.loads(r["source_urls"] or "[]"),
            "source_domain": r["source_domain"],
            "discovered_by_agent": r["discovered_by_agent"],
            "wave_id": r["wave_id"],
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        }
        export_records.append(rec)

    json_path.write_text(json.dumps(export_records, ensure_ascii=False, indent=2), encoding="utf-8")
    if export_records:
        table = pa.Table.from_pylist(export_records)
        pq.write_table(table, parquet_path, compression="snappy")
    return len(export_records)


def _sample_anchor_for_score(conn: sqlite3.Connection, axis: str, target: int) -> dict[str, Any] | None:
    row = conn.execute(
        f"""
        SELECT text_en, text_ar, {axis} AS val, boundary_tier, quality_score, arabic_naturalness_score
        FROM questions
        WHERE status = 'production'
        ORDER BY ABS({axis} - ?) ASC, quality_score DESC
        LIMIT 1
        """,
        (target,),
    ).fetchone()
    return dict(row) if row else None


def generate_calibration_report(
    db: Database,
    out_path: Path,
    similarity_audit: dict[str, Any] | None = None,
    pairwise_audit: dict[str, Any] | None = None,
    disguised_dup_audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate the comprehensive quality_and_calibration_report.md deliverable."""
    audit = compute_full_audit(db)
    stress = run_50_session_stress_test(db, deck_size=40)

    lines: list[str] = [
        "# Quality, Calibration & Bilingual Verification Report",
        "",
        "## 1. Executive Summary & Acceptance Gate Verification",
        "",
        f"- **Production Questions:** `{audit.get('production_count', 0):,}`",
        f"- **Raw Extracted Candidates:** `{audit.get('raw_candidates_total', 0):,}` across `{audit.get('raw_unique_domains', 0)}` unique crawled domains",
        f"- **Production Unique Root Domains:** `{audit.get('production_unique_domains', 0)}`",
        f"- **Bilingual Parity (EN + Light Modern MSA AR):** `{audit.get('bilingual_parity_pct', 0)}%`",
        f"- **Theme Sprinkle Split:** `{audit.get('sprinkle_pct', 0)}%` themed (`{audit.get('sprinkle_count', 0):,}`) / `{round(100 - audit.get('sprinkle_pct', 0), 2)}%` pure universal",
        f"- **Read-Aloud Conciseness (<= 28 words EN):** `{audit.get('concise_en_pct', 0)}%`",
        f"- **Max Framing Template Share:** `{audit.get('max_template_share_pct', 0)}%` (limit <= 2.0%)",
        f"- **Min Slider Quintile Share (across all 45 quintiles):** `{audit.get('min_quintile_pct', 0)}%` (limit >= 10.0%)",
        "",
        "### Quantitative Acceptance Gates",
        "",
        "| Gate | Status |",
        "| :--- | :---: |",
    ]
    for gate_name, passed in (audit.get("acceptance_gates") or {}).items():
        lines.append(f"| `{gate_name}` | {'PASS' if passed else 'FAIL'} |")

    avgs = audit.get("averages") or {}
    bb = audit.get("bounce_back_stats") or {}
    leaks = audit.get("integrity_leaks") or {}
    lines.extend([
        "",
        "## 2. Quality Scores, Arabic Naturalness & Multi-Agent Bounce-Back Proof",
        "",
        f"- Mean `quality_score`: **{avgs.get('quality_score', 0)}** (min 82)",
        f"- Mean `playtest_engagement_score`: **{avgs.get('playtest_engagement_score', 0)}** (min 80)",
        f"- Mean `originality_score`: **{avgs.get('originality_score', 0)}** (min 75)",
        f"- Mean `translation_quality_score`: **{avgs.get('translation_quality_score', 0)}** (min 85)",
        f"- Mean `arabic_naturalness_score`: **{avgs.get('arabic_naturalness_score', 0)}** (min 85)",
        f"- Promoted after `agent_playtester` ↔ `agent_refiner` rewrite cycle: **{bb.get('rewritten_then_promoted', 0):,}** ({bb.get('rewritten_pct', 0)}%)",
        f"- Promoted after `agent_arabic_critic` ↔ `agent_localizer` retranslation cycle: **{bb.get('retranslated_then_promoted', 0):,}** ({bb.get('retranslated_pct', 0)}%)",
        f"- Boundary-tag leaks: **{leaks.get('boundary_leaks', 0)}** | Cliché leaks: **{leaks.get('cliche_leaks', 0)}** | Arabic anti-pattern leaks: **{leaks.get('arabic_antipattern_leaks', 0)}**",
        "",
        "## 3. Coverage Matrices (Categories, Boundary Tiers, Relationships & 12 Theme Flavors)",
        "",
        "### Primary Categories (Min 1,000 Each)",
        "",
        "| Primary Category | Count |",
        "| :--- | ---: |",
    ])
    for k, v in (audit.get("primary_categories") or {}).items():
        lines.append(f"| `{k}` | {v:,} |")

    lines.extend([
        "",
        "### Boundary Tiers (Min 1,200 in `tier_5_no_limits`)",
        "",
        "| Boundary Tier | Count |",
        "| :--- | ---: |",
    ])
    for k, v in (audit.get("boundary_tiers") or {}).items():
        lines.append(f"| `{k}` | {v:,} |")

    lines.extend([
        "",
        "### Relationship Tiers (Min 2,000 for Core Tiers)",
        "",
        "| Relationship Tier | Compatible Questions |",
        "| :--- | ---: |",
    ])
    for k, v in (audit.get("relationship_tiers") or {}).items():
        lines.append(f"| `{k}` | {v:,} |")

    lines.extend([
        "",
        "### Thematic Flavor Sprinkles (Min 150 Each Across 12 Flavors)",
        "",
        "| Theme Flavor | Count |",
        "| :--- | ---: |",
    ])
    for k, v in (audit.get("theme_flavors") or {}).items():
        lines.append(f"| `{k}` | {v:,} |")

    lines.extend([
        "",
        "## 4. Full-Range 9-Axis Slider Quintile Distribution (Min 10% Per Quintile)",
        "",
        "| Slider Axis | 0-20 | 21-40 | 41-60 | 61-80 | 81-100 |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for axis, pcts in (audit.get("slider_quintiles_pct") or {}).items():
        lines.append(f"| `{axis}` | {pcts[0]}% | {pcts[1]}% | {pcts[2]}% | {pcts[3]}% | {pcts[4]}% |")

    lines.extend([
        "",
        "## 5. Semantic Uniqueness, Disguised-Duplicate Audit & Pairwise Monotonicity",
        "",
    ])
    if similarity_audit:
        lines.append(f"- Exact all-pairs cosine check (`>= 0.83`): **{len(similarity_audit.get('hard_duplicates', []))}** unresolved duplicates.")
        lines.append(f"- Borderline pairs (`0.75-0.83`) scanned: **{len(similarity_audit.get('borderline_pairs', []))}**.")
    if disguised_dup_audit:
        lines.append(
            f"- Random 200-pair Distinct-Story Trigger audit (`0.75-0.83`): "
            f"**{disguised_dup_audit.get('disguised_duplicate_pct', 0)}%** disguised premise-recycling "
            f"({disguised_dup_audit.get('disguised_duplicates', 0)}/{disguised_dup_audit.get('audited_pairs', 0)} — threshold < 3.0%)."
        )
    if pairwise_audit:
        lines.append(
            f"- Cross-database pairwise monotonicity agreement across all 9 slider axes: "
            f"**{pairwise_audit.get('overall_agreement_pct', 0)}%** across {pairwise_audit.get('total_pairs', 0)} evaluated pairs."
        )

    lines.extend([
        "",
        "## 6. Wave Execution History & Rejection Funnel",
        "",
        "| Wave ID | Mode | Focus | Status | Duration (s) |",
        "| :--- | :--- | :--- | :--- | ---: |",
    ])
    for w in audit.get("waves") or []:
        lines.append(f"| `{w['wave_id']}` | `{w['mode']}` | `{w['focus']}` | `{w['status']}` | {w.get('duration_seconds', 0):.1f} |")

    lines.extend([
        "",
        "### Pipeline Status Funnel",
        "",
    ])
    for st, cnt in (audit.get("status_counts") or {}).items():
        lines.append(f"- `{st}`: **{cnt:,}**")

    lines.extend([
        "",
        "## 7. 50-Session Simulated Bilingual App Stress Test (25 EN + 25 AR, 40 Questions/Deck)",
        "",
        f"- **Full 40-Question Decks Delivered:** `{stress['full_40q_decks']}/50`",
        f"- **Total Boundary Leaks:** `{stress['total_boundary_leaks']}`",
        f"- **Total Concept-Cluster Repeats Within Deck:** `{stress['total_cluster_duplicates']}`",
        f"- **Total Arabic Anti-Pattern Flags:** `{stress['total_ar_issues']}`",
        f"- **Overall Stress Test Verdict:** **{'PASS' if stress['passed'] else 'NEEDS ATTENTION'}**",
        "",
        "| # | Lang | Preset | Deck | Unique Clusters | Leaks | Avg Words | Avg Quality | Sample Question |",
        "| -: | :---: | :--- | -: | -: | -: | -: | -: | :--- |",
    ])
    for s in stress["sessions"][:20]:
        sample = s["sample_question"].replace("|", "/").replace("\n", " ")[:95]
        lines.append(
            f"| {s['session_num']} | `{s['language']}` | {s['preset']} | {s['deck_size']} | {s['unique_clusters']} | {s['boundary_leaks']} | {s['avg_word_count']} | {s['avg_quality_score']} | {sample} |"
        )

    # Bilingual Anchor Showcase across boundary tiers & slider levels (~10, ~30, ~50, ~70, ~90)
    lines.extend([
        "",
        "## 8. Bilingual Sample Anchor Showcase (EN + Light Modern Conversational Arabic Side-by-Side)",
        "",
        "### Across All 5 Boundary Tiers",
        "",
        "| Boundary Tier | English (`text_en`) | Light Modern Arabic (`text_ar`) | Scores (Q / AR-Nat) |",
        "| :--- | :--- | :--- | :---: |",
    ])
    with db.connect() as conn:
        for tier in BOUNDARY_TIERS:
            samples = conn.execute(
                """
                SELECT text_en, text_ar, quality_score, arabic_naturalness_score
                FROM questions
                WHERE status = 'production' AND boundary_tier = ?
                ORDER BY quality_score DESC, arabic_naturalness_score DESC
                LIMIT 2
                """,
                (tier,),
            ).fetchall()
            for r in samples:
                en = r["text_en"].replace("|", "/")
                ar = r["text_ar"].replace("|", "/")
                lines.append(f"| `{tier}` | {en} | {ar} | {r['quality_score']} / {r['arabic_naturalness_score']} |")

        lines.extend([
            "",
            "### Slider Calibration Ladders (~10, ~30, ~50, ~70, ~90)",
            "",
        ])
        for axis in SLIDER_AXES:
            lines.extend([
                f"#### `{axis}`",
                "",
                "| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |",
                "| ---: | ---: | :--- | :--- |",
            ])
            for target in (10, 30, 50, 70, 90):
                row = _sample_anchor_for_score(conn, axis, target)
                if row:
                    en = row["text_en"].replace("|", "/")
                    ar = row["text_ar"].replace("|", "/")
                    lines.append(f"| ~{target} | {row['val']} | {en} | {ar} |")
            lines.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return {"audit": audit, "stress_test": stress}


def export_all_deliverables(
    db: Database,
    deliverables_dir: Path = DELIVERABLES_DIR,
    similarity_audit: dict[str, Any] | None = None,
    pairwise_audit: dict[str, Any] | None = None,
    disguised_dup_audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    deliverables_dir.mkdir(parents=True, exist_ok=True)
    db.rebuild_all_fts_and_clusters()
    sqlite_count = export_production_sqlite(db, deliverables_dir / "questions_production.sqlite")
    json_count = export_production_json_and_parquet(
        db,
        deliverables_dir / "questions_production.json",
        deliverables_dir / "questions_production.parquet",
    )
    rep = generate_calibration_report(
        db,
        deliverables_dir / "quality_and_calibration_report.md",
        similarity_audit=similarity_audit,
        pairwise_audit=pairwise_audit,
        disguised_dup_audit=disguised_dup_audit,
    )
    return {
        "sqlite_count": sqlite_count,
        "json_parquet_count": json_count,
        "all_gates_passed": rep["audit"].get("all_gates_passed", False),
        "stress_passed": rep["stress_test"].get("passed", False),
    }
