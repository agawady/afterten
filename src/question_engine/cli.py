"""Repeatable CLI for the Autonomous Multi-Agent Bilingual Question Database Engine."""

from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from .agents.backends import create_backend
from .agents.prompts import (
    ARABIC_CRITIC_SCHEMA,
    ARABIC_CRITIC_SYSTEM_PROMPT,
    CALIBRATOR_SCHEMA,
    CALIBRATOR_SYSTEM_PROMPT,
    LOCALIZER_SCHEMA,
    LOCALIZER_SYSTEM_PROMPT,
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
from .audit.exporter import export_all_deliverables
from .audit.metrics import compute_full_audit
from .audit.simulator import run_50_session_stress_test
from .config import DEFAULT_DB_PATH, DELIVERABLES_DIR, UNIVERSAL_SATURATION_SOFT_CAP
from .db import Database
from .embeddings import EmbeddingEngine

app = typer.Typer(help="Autonomous Multi-Agent Bilingual Social Question Database Engine (EN + AR)")
console = Console()


def _wave_id(prefix: str) -> str:
    return f"{prefix}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"


@app.command()
def init(db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db", help="Path to SQLite database")) -> None:
    """Initialize SQLite WAL schema, FTS5 tables, views, and bilingual tag_taxonomy."""
    db = Database(db_path)
    db.init_schema()
    console.print(f"[green]Initialized database schema and bilingual taxonomy at {db.db_path}[/green]")


@app.command()
def status(db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db")) -> None:
    """Display live pipeline state counts, domain breadth, and recent wave runs."""
    db = Database(db_path)
    st = db.get_status_counts()
    table = Table(title="Question Engine Live Status")
    table.add_column("Pipeline Table / Metric")
    table.add_column("Breakdown")
    table.add_row("questions", json.dumps(st["questions"]))
    table.add_row("raw_candidates", json.dumps(st["raw_candidates"]))
    table.add_row("crawl_queue", json.dumps(st["crawl_queue"]))
    table.add_row("raw_unique_domains", str(st["raw_unique_domains"]))
    table.add_row("production_unique_domains", str(st["production_unique_domains"]))
    console.print(table)


@app.command()
def dedupe(
    wave_id: str = typer.Option("wave_manual", "--wave-id"),
    limit: int = typer.Option(5000, "--limit"),
    db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db"),
) -> None:
    """Run ONNX embedding deduplication + deterministic pre-filter on raw_candidates."""
    db = Database(db_path)
    emb = EmbeddingEngine(db)
    res = emb.dedupe_raw_candidates(wave_id=wave_id, limit=limit)
    console.print(f"[cyan]Dedupe complete:[/cyan] {json.dumps(res)}")


@app.command()
def promote(db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db")) -> None:
    """Run deterministic promotion gate on all bilingual_verified records."""
    db = Database(db_path)
    res = db.try_promote_bilingual_verified()
    console.print(f"[green]Promotion gate result:[/green] {json.dumps(res)}")


async def _run_layer_b_with_backend(
    db: Database,
    backend_name: str,
    model: str | None,
    batch_size: int = 20,
    max_batches_per_stage: int = 100,
) -> dict[str, int]:
    backend = create_backend(backend_name, model)
    totals: dict[str, int] = {}

    # 1. Refiner (deduped + needs_rewrite)
    for _ in range(max_batches_per_stage):
        rows = fetch_stage_batch(db, ("deduped", "needs_rewrite"), limit=batch_size)
        if not rows:
            break
        payload = [
            {
                "id": r["id"],
                "raw_text": r["raw_text_original"],
                "current_text_en": r["text_en"],
                "original_language": r["original_language"],
                "playtester_critique": r["agent_critique_log"],
            }
            for r in rows
        ]
        out = await backend.generate_json(REFINER_SYSTEM_PROMPT, payload, REFINER_SCHEMA)
        stats = apply_refiner_results(db, out.get("results", []))
        for k, v in stats.items():
            totals[f"refiner_{k}"] = totals.get(f"refiner_{k}", 0) + v

    # 2. Playtester
    for _ in range(max_batches_per_stage):
        rows = fetch_stage_batch(db, ("refined",), limit=batch_size)
        if not rows:
            break
        payload = [
            {
                "id": r["id"],
                "text_en": r["text_en"],
                "follow_up_en": r["follow_up_en"],
                "twist_variant_en": r["twist_variant_en"],
                "rewrite_cycles": r["rewrite_cycles"],
            }
            for r in rows
        ]
        out = await backend.generate_json(PLAYTESTER_SYSTEM_PROMPT, payload, PLAYTESTER_SCHEMA)
        stats = apply_playtester_results(db, out.get("results", []))
        for k, v in stats.items():
            totals[f"playtester_{k}"] = totals.get(f"playtester_{k}", 0) + v

    # 3. Tagger
    for _ in range(max_batches_per_stage):
        rows = fetch_stage_batch(db, ("playtested",), limit=batch_size)
        if not rows:
            break
        payload = [{"id": r["id"], "text_en": r["text_en"], "follow_up_en": r["follow_up_en"]} for r in rows]
        out = await backend.generate_json(TAGGER_SYSTEM_PROMPT, payload, TAGGER_SCHEMA)
        stats = apply_tagger_results(db, out.get("results", []))
        for k, v in stats.items():
            totals[f"tagger_{k}"] = totals.get(f"tagger_{k}", 0) + v

    # 4. Calibrator
    for _ in range(max_batches_per_stage):
        rows = fetch_stage_batch(db, ("tagged", "needs_recalibration"), limit=batch_size)
        if not rows:
            break
        payload = [
            {"id": r["id"], "text_en": r["text_en"], "boundary_tier": r["boundary_tier"], "primary_category": r["primary_category"]}
            for r in rows
        ]
        out = await backend.generate_json(CALIBRATOR_SYSTEM_PROMPT, payload, CALIBRATOR_SCHEMA)
        stats = apply_calibrator_results(db, out.get("results", []))
        for k, v in stats.items():
            totals[f"calibrator_{k}"] = totals.get(f"calibrator_{k}", 0) + v

    # 5. Localizer
    for _ in range(max_batches_per_stage):
        rows = fetch_stage_batch(db, ("tagged_and_calibrated", "needs_retranslation"), limit=batch_size)
        if not rows:
            break
        payload = [
            {
                "id": r["id"],
                "text_en": r["text_en"],
                "follow_up_en": r["follow_up_en"] or "",
                "twist_variant_en": r["twist_variant_en"] or "",
                "boundary_tier": r["boundary_tier"],
                "arabic_critic_feedback": r["agent_critique_log"],
            }
            for r in rows
        ]
        out = await backend.generate_json(LOCALIZER_SYSTEM_PROMPT, payload, LOCALIZER_SCHEMA)
        stats = apply_localizer_results(db, out.get("results", []))
        for k, v in stats.items():
            totals[f"localizer_{k}"] = totals.get(f"localizer_{k}", 0) + v

    # 6. Arabic Critic
    for _ in range(max_batches_per_stage):
        rows = fetch_stage_batch(db, ("localized",), limit=batch_size)
        if not rows:
            break
        payload = [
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
        out = await backend.generate_json(ARABIC_CRITIC_SYSTEM_PROMPT, payload, ARABIC_CRITIC_SCHEMA)
        stats = apply_arabic_critic_results(db, out.get("results", []))
        for k, v in stats.items():
            totals[f"arabic_critic_{k}"] = totals.get(f"arabic_critic_{k}", 0) + v

    promo = db.try_promote_bilingual_verified()
    totals["promoted"] = promo["promoted"]
    return totals


@app.command("run-wave")
def run_wave(
    mode: str = typer.Option("full", "--mode", help="full | discovery | reasoning"),
    hours: float = typer.Option(8.0, "--hours", help="Max runtime budget in hours"),
    backend: str = typer.Option("auto", "--backend", help="auto | gemini | openai | ollama"),
    model: Optional[str] = typer.Option(None, "--model"),
    max_crawl_urls: int = typer.Option(400, "--max-crawl-urls"),
    db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db"),
) -> None:
    """Launch a repeatable multi-hour collaborative wave."""
    from .crawlers.orchestrator import run_discovery_wave

    db = Database(db_path)
    db.init_schema()
    wid = _wave_id(f"wave_{mode}")
    db.start_wave(wid, mode=mode, focus="all")
    t0 = time.time()
    stats: dict[str, object] = {}

    try:
        if mode in ("full", "discovery"):
            crawl_stats = asyncio.run(run_discovery_wave(db, wave_id=wid, max_urls=max_crawl_urls))
            stats["discovery"] = crawl_stats
            emb = EmbeddingEngine(db)
            stats["dedupe"] = emb.dedupe_raw_candidates(wave_id=wid, limit=10000)

        if mode in ("full", "reasoning"):
            deadline = t0 + (hours * 3600.0)
            cycle = 0
            while time.time() < deadline:
                cycle += 1
                b_stats = asyncio.run(_run_layer_b_with_backend(db, backend_name=backend, model=model))
                stats[f"reasoning_cycle_{cycle}"] = b_stats
                if sum(b_stats.values()) == 0:
                    break

        db.finish_wave(wid, stats, status="completed")
        console.print(f"[green]Wave {wid} completed:[/green] {json.dumps(stats, indent=2)}")
    except Exception as exc:
        stats["error"] = str(exc)
        db.finish_wave(wid, stats, status="failed")
        console.print(f"[red]Wave {wid} failed: {exc}[/red]")
        raise typer.Exit(code=1)


@app.command()
def expand(
    focus: str = typer.Option(..., "--focus", help="Target tier, theme flavor, occasion pack, or quadrant"),
    target: int = typer.Option(1500, "--target", help="Target net-new production questions"),
    backend: str = typer.Option("auto", "--backend"),
    model: Optional[str] = typer.Option(None, "--model"),
    db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db"),
) -> None:
    """Targeted horizontal expansion wave for a specific tier, theme flavor, or occasion pack."""
    from .crawlers.orchestrator import run_discovery_wave

    db = Database(db_path)
    db.init_schema()

    # Horizontal-only scaling guard beyond ~10,500 universal questions
    with db.connect() as conn:
        univ_cnt = conn.execute("SELECT COUNT(*) AS c FROM questions WHERE status = 'production' AND is_theme_sprinkle = 0").fetchone()["c"]
    if focus.lower() == "universal" and univ_cnt >= UNIVERSAL_SATURATION_SOFT_CAP:
        console.print(
            f"[yellow]Horizontal Scaling Guard: Universal pool already has {univ_cnt:,} questions (>= {UNIVERSAL_SATURATION_SOFT_CAP:,}). "
            "Expand strictly horizontally via new theme flavors or occasion packs (e.g., --focus road_trip, --focus movies_tv).[/yellow]"
        )
        raise typer.Exit(code=2)

    wid = _wave_id(f"expand_{focus}")
    db.start_wave(wid, mode="expand", focus=focus)
    crawl_stats = asyncio.run(run_discovery_wave(db, wave_id=wid, focus=focus, max_urls=250))
    emb = EmbeddingEngine(db)
    dedupe_stats = emb.dedupe_raw_candidates(wave_id=wid, limit=target * 3)
    stats = {"target": target, "discovery": crawl_stats, "dedupe": dedupe_stats}
    try:
        stats["reasoning"] = asyncio.run(_run_layer_b_with_backend(db, backend_name=backend, model=model))
    except RuntimeError as exc:
        console.print(f"[yellow]Discovery & dedupe ready; Layer B waiting for backend/workflow: {exc}[/yellow]")
    db.finish_wave(wid, stats, status="completed")
    console.print(f"[green]Expand wave {wid} complete:[/green] {json.dumps(stats, indent=2)}")


@app.command("refine-pass")
def refine_pass(
    min_age_waves: int = typer.Option(1, "--min-age-waves"),
    prune_bottom_pct: float = typer.Option(5.0, "--prune-bottom-pct"),
    db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db"),
) -> None:
    """Queue bottom-scoring older production records for sharpening or pruning."""
    db = Database(db_path)
    with db.connect() as conn:
        total = conn.execute("SELECT COUNT(*) AS c FROM questions WHERE status = 'production'").fetchone()["c"]
        n_target = max(1, int(total * (prune_bottom_pct / 100.0)))
        rows = conn.execute(
            """
            SELECT id FROM questions
            WHERE status = 'production'
            ORDER BY (quality_score + playtest_engagement_score + originality_score) ASC
            LIMIT ?
            """,
            (n_target,),
        ).fetchall()
        for r in rows:
            conn.execute(
                "UPDATE questions SET status = 'needs_rewrite', rewrite_cycles = 0 WHERE id = ?",
                (r["id"],),
            )
    console.print(f"[cyan]Queued {len(rows)} lowest-scoring production questions (min_age_waves={min_age_waves}) for refine-pass.[/cyan]")


@app.command("localize-audit")
def localize_audit(
    db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db"),
    bounce_flagged: bool = typer.Option(True, "--bounce-flagged/--no-bounce-flagged"),
) -> None:
    """Audit all production records for bilingual parity and Light Modern Arabic anti-patterns."""
    from .filters import check_arabic_antipatterns

    db = Database(db_path)
    flagged = 0
    with db.connect() as conn:
        rows = conn.execute("SELECT id, text_ar, follow_up_ar, twist_variant_ar, arabic_naturalness_score FROM questions WHERE status = 'production'").fetchall()
        for r in rows:
            issues = check_arabic_antipatterns(r["text_ar"] or "")
            if r["follow_up_ar"]:
                issues.extend(check_arabic_antipatterns(r["follow_up_ar"]))
            if issues or int(r["arabic_naturalness_score"]) < 85:
                flagged += 1
                if bounce_flagged:
                    conn.execute("UPDATE questions SET status = 'needs_retranslation', retranslation_cycles = 0 WHERE id = ?", (r["id"],))
                    db.append_critique(conn, r["id"], {"agent": "localize_audit", "issues": issues})
    console.print(f"[cyan]Localize audit scanned {len(rows):,} production rows; flagged={flagged} (bounced={bounce_flagged}).[/cyan]")


@app.command()
def audit(
    db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db"),
    run_similarity: bool = typer.Option(False, "--similarity", help="Run exact all-pairs cosine similarity scan"),
    out_json: Optional[Path] = typer.Option(None, "--out-json"),
) -> None:
    """Generate full coverage heatmaps, quintile checks, trope stats, and 50-session EN/AR stress tests."""
    db = Database(db_path)
    rep = compute_full_audit(db)
    stress = run_50_session_stress_test(db)
    result = {"audit": rep, "stress_test": {k: v for k, v in stress.items() if k != "sessions"}}
    if run_similarity:
        emb = EmbeddingEngine(db)
        sim = emb.scan_production_similarity()
        result["similarity"] = {
            "count": sim["count"],
            "hard_duplicates_ge_083": len(sim["hard_duplicates"]),
            "borderline_075_083": len(sim["borderline_pairs"]),
        }
    if out_json:
        out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    console.print(json.dumps(result, ensure_ascii=False, indent=2))


@app.command("export")
def export_cmd(
    db_path: Path = typer.Option(DEFAULT_DB_PATH, "--db"),
    out_dir: Path = typer.Option(DELIVERABLES_DIR, "--out-dir"),
) -> None:
    """Export production SQLite, JSON, Parquet, and quality_and_calibration_report.md."""
    db = Database(db_path)
    res = export_all_deliverables(db, deliverables_dir=out_dir)
    console.print(f"[green]Deliverables exported to {out_dir}:[/green] {json.dumps(res, indent=2)}")


if __name__ == "__main__":
    app()
