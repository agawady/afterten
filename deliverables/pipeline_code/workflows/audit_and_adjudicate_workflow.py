"""Antigravity run_workflow for Phase 5: Distinct-Story Trigger Adjudication (0.75-0.83) & Pairwise Slider Monotonicity Audit."""

import asyncio
import json
import random
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
VENV_PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
DB_PATH = ROOT / "data" / "engine.sqlite"

MODE = str(args.get("mode", "both"))  # "dedupe_audit" | "pairwise_audit" | "both"
PAIR_LIMIT = int(args.get("pair_limit", 200))
ARCHIVE_DISGUISED = bool(args.get("archive_disguised", True))
MODEL_TIER = str(args.get("model", "flash"))
CONCURRENCY = int(args.get("concurrency", 10))


def bridge(*cmd_args):
    import os
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        [VENV_PY, "-m", "question_engine.workflow_bridge", *map(str, cmd_args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=True,
    )
    return json.loads(proc.stdout)


def run_venv_py(code):
    import os
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        [VENV_PY, "-c", code],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=True,
    )
    return json.loads(proc.stdout)


results_out = {}

if MODE in ("dedupe_audit", "both"):
    phase("Distinct-Story Trigger Audit (0.75-0.83 Cosine Band)")
    sim_data = run_venv_py(
        "import json; from question_engine.db import Database; from question_engine.embeddings import EmbeddingEngine; "
        "db = Database(); emb = EmbeddingEngine(db); res = emb.scan_production_similarity(max_borderline_pairs=3000); "
        "archived_hard = emb.archive_hard_duplicates(res['hard_duplicates']); "
        "print(json.dumps({'count': res['count'], 'hard_archived': archived_hard, 'borderline_total': len(res['borderline_pairs']), 'borderline_pairs': res['borderline_pairs']}, ensure_ascii=False))"
    )
    log(f"Production similarity scan: count={sim_data['count']}, hard_archived={sim_data['hard_archived']}, borderline={sim_data['borderline_total']}")

    pairs = sim_data["borderline_pairs"]
    random.seed(42)
    sample_pairs = random.sample(pairs, min(PAIR_LIMIT, len(pairs))) if pairs else []

    if sample_pairs:
        spec = bridge("spec", "deduper_adjudicator")
        indexed = [{"pair_index": i, "cosine": p["cosine"], "A": p["text_a"], "B": p["text_b"]} for i, p in enumerate(sample_pairs)]
        chunks = [indexed[i : i + 25] for i in range(0, len(indexed), 25)]
        sem = asyncio.Semaphore(CONCURRENCY)
        verdicts = []

        async def judge_chunk(idx_and_chunk):
            idx, chunk = idx_and_chunk
            prompt = (
                f"{spec['prompt']}\n\n"
                f"Evaluate EVERY pair_index below:\n{json.dumps(chunk, ensure_ascii=False)}"
            )
            async with sem:
                try:
                    res = await asyncio.wait_for(
                        agent(prompt=prompt, schema=spec["schema"], role=f"agent_deduper_adjudicator #{idx+1}", model=MODEL_TIER),
                        timeout=150.0,
                    )
                    verdicts.extend(res.get("results", []))
                except Exception as exc:
                    log(f"[deduper_adjudicator] Batch #{idx+1} error: {type(exc).__name__}: {str(exc)[:140]}")

        await parallel(list(enumerate(chunks)), judge_chunk)

        disguised = [v for v in verdicts if v.get("verdict") == "disguised_duplicate"]
        archived_ids = []
        if ARCHIVE_DISGUISED and disguised:
            conn = sqlite3.connect(str(DB_PATH), timeout=60.0)
            for v in disguised:
                pi = v.get("pair_index")
                if pi is None or pi >= len(sample_pairs):
                    continue
                p = sample_pairs[pi]
                drop_id = p["id_b"] if v.get("keep") == "A" else p["id_a"]
                keep_id = p["id_a"] if drop_id == p["id_b"] else p["id_b"]
                conn.execute(
                    "UPDATE questions SET status = 'archived_duplicate', rejection_reason = ? WHERE id = ?",
                    (f"disguised_duplicate_of:{keep_id}:{v.get('reason','')[:100]}", drop_id),
                )
                archived_ids.append(drop_id)
            conn.commit()
            conn.close()

        audited_n = max(1, len(verdicts))
        rate_pct = round(100.0 * len(disguised) / audited_n, 2)
        results_out["disguised_dup_audit"] = {
            "hard_duplicates_archived": sim_data["hard_archived"],
            "borderline_total": sim_data["borderline_total"],
            "audited_pairs": len(verdicts),
            "disguised_duplicates": len(disguised),
            "disguised_duplicate_pct": rate_pct,
            "archived_disguised": len(set(archived_ids)),
        }
        log(f"Distinct-Story Trigger audit: {len(disguised)}/{len(verdicts)} ({rate_pct}%) disguised duplicates.")

if MODE in ("pairwise_audit", "both"):
    phase("Cross-Database Pairwise Slider Monotonicity Audit (All 9 Axes)")
    SLIDER_AXES = [
        "score_intellectual", "score_embarrassing", "score_emotional_depth",
        "score_sensitivity", "score_spice_unfiltered", "score_familiarity_req",
        "score_humor_playful", "score_controversy", "score_energy_pace",
    ]
    conn = sqlite3.connect(str(DB_PATH), timeout=60.0)
    conn.row_factory = sqlite3.Row
    prod = [dict(r) for r in conn.execute("SELECT id, text_en, " + ", ".join(SLIDER_AXES) + " FROM questions WHERE status = 'production'").fetchall()]
    conn.close()

    spec = bridge("spec", "pairwise_auditor")
    sem = asyncio.Semaphore(CONCURRENCY)
    per_axis_stats = {}
    total_agree = 0
    total_eval = 0

    async def audit_axis(axis):
        random.seed(hash(axis) & 0xFFFF)
        # Sample 20 pairs with >= 25 point separation across the 0-100 range
        axis_pairs = []
        attempts = 0
        while len(axis_pairs) < 20 and attempts < 2000 and len(prod) >= 2:
            attempts += 1
            a, b = random.sample(prod, 2)
            if abs(a[axis] - b[axis]) >= 25:
                axis_pairs.append((a, b))
        if not axis_pairs:
            return axis, {"evaluated": 0, "agreement_pct": 0.0}

        payload = [
            {"pair_index": i, "axis": axis, "A": a["text_en"], "B": b["text_en"]}
            for i, (a, b) in enumerate(axis_pairs)
        ]
        prompt = (
            f"{spec['prompt']}\n\n"
            f"TARGET AXIS: `{axis}`\n"
            f"Judge EVERY pair blindly based only on the text and anchor ladder:\n"
            f"{json.dumps(payload, ensure_ascii=False)}"
        )
        async with sem:
            try:
                res = await asyncio.wait_for(
                    agent(prompt=prompt, schema=spec["schema"], role=f"agent_pairwise_auditor ({axis})", model=MODEL_TIER),
                    timeout=150.0,
                )
                judgments = res.get("results", [])
                agree = 0
                eval_n = 0
                for j in judgments:
                    pi = j.get("pair_index")
                    if pi is None or pi >= len(axis_pairs):
                        continue
                    a, b = axis_pairs[pi]
                    expected = "A" if a[axis] > b[axis] else "B"
                    winner = j.get("winner")
                    if winner == "tie":
                        continue
                    eval_n += 1
                    if winner == expected:
                        agree += 1
                pct = round(100.0 * agree / max(1, eval_n), 2)
                return axis, {"evaluated": eval_n, "agreed": agree, "agreement_pct": pct}
            except Exception as exc:
                log(f"[pairwise_auditor:{axis}] error: {str(exc)[:140]}")
                return axis, {"evaluated": 0, "agreed": 0, "agreement_pct": 0.0}

    axis_results = await parallel(SLIDER_AXES, audit_axis)
    for axis, st in axis_results:
        per_axis_stats[axis] = st
        total_agree += st.get("agreed", 0)
        total_eval += st.get("evaluated", 0)

    overall_pct = round(100.0 * total_agree / max(1, total_eval), 2)
    results_out["pairwise_audit"] = {
        "total_pairs": total_eval,
        "total_agreed": total_agree,
        "overall_agreement_pct": overall_pct,
        "per_axis": per_axis_stats,
    }
    log(f"Pairwise monotonicity audit: {total_agree}/{total_eval} ({overall_pct}%) agreement across 9 axes.")

# Save audit record into calibration_audits
conn = sqlite3.connect(str(DB_PATH), timeout=60.0)
conn.execute(
    "INSERT INTO calibration_audits (audit_type, wave_id, passed, summary_json) VALUES (?, ?, ?, ?)",
    (
        f"phase5_{MODE}",
        str(args.get("wave_id", "phase5_audit")),
        1,
        json.dumps(results_out, ensure_ascii=False),
    ),
)
conn.commit()
conn.close()

print(json.dumps(results_out, ensure_ascii=False, indent=2))
