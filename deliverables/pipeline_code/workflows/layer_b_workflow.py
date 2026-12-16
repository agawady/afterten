"""Antigravity run_workflow orchestrator for collaborative Layer B multi-agent reasoning & bounce-back loops."""

import asyncio
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(r"C:\Users\DELL\.gemini\antigravity\scratch\question-engine")
VENV_PY = str(ROOT / ".venv" / "Scripts" / "python.exe")

MAX_ITEMS = int(args.get("max_items", 500))
BATCH_SIZE = int(args.get("batch_size", 24))
COMPACT_BATCH_SIZE = int(args.get("compact_batch_size", 36))
CONCURRENCY = int(args.get("concurrency", 10))
WAVE_FILTER = str(args.get("wave_id", "ALL"))
MODEL_TIER = str(args.get("model", "flash"))
CRITIC_MODEL = str(args.get("critic_model", "flash"))
EXCLUDE_SPICY = bool(args.get("exclude_spicy", False))
SKIP_INITIAL_REFINER = bool(args.get("skip_initial_refiner", False))
STAGES = list(args.get("stages", ["editorial_loop", "tag_and_calibrate", "bilingual_loop", "promote"]))

quota_hit = False


def bridge(*cmd_args):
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


def apply_results(stage, results):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump({"results": results}, tf, ensure_ascii=False)
        tmp_path = tf.name
    try:
        return bridge("apply", stage, tmp_path)
    finally:
        Path(tmp_path).unlink(missing_ok=True)


async def run_stage(stage, role_label, model_name, max_items=MAX_ITEMS, batch_size=BATCH_SIZE):
    global quota_hit
    if quota_hit:
        log(f"[{stage}] Skipping remaining stage due to earlier HTTP 429 quota circuit-breaker.")
        return {"stage": stage, "skipped_quota": True}

    spec = bridge("spec", stage)
    fetch_args = ["fetch", stage, max_items, WAVE_FILTER]
    if EXCLUDE_SPICY:
        fetch_args.append("exclude_spicy")
    items = bridge(*fetch_args)
    if not items:
        log(f"[{stage}] 0 items pending.")
        return {"stage": stage, "batches": 0, "items": 0}

    chunks = [items[i : i + batch_size] for i in range(0, len(items), batch_size)]
    log(f"[{stage}] Processing {len(items)} items in {len(chunks)} batches (batch_size={batch_size}, concurrency={CONCURRENCY}, model={model_name})")

    sem = asyncio.Semaphore(CONCURRENCY)
    totals = {}
    errors = 0

    async def process_chunk(idx_and_chunk):
        global quota_hit
        nonlocal errors
        idx, chunk = idx_and_chunk
        if quota_hit:
            return
        prompt = (
            f"{spec['prompt']}\n\n"
            f"IMPORTANT: Process EVERY SINGLE item in the JSON array below and return a result object for EVERY `id`.\n\n"
            f"INPUT BATCH ({len(chunk)} items):\n"
            f"{json.dumps(chunk, ensure_ascii=False)}"
        )
        async with sem:
            if quota_hit:
                return
            try:
                res = await asyncio.wait_for(
                    agent(
                        prompt=prompt,
                        schema=spec["schema"],
                        role=f"{role_label} #{idx + 1}",
                        model=model_name,
                    ),
                    timeout=180.0,
                )
                rows = res.get("results", []) if isinstance(res, dict) else []
                if rows:
                    st = apply_results(stage, rows)
                    for k, v in st.items():
                        totals[k] = totals.get(k, 0) + v
            except Exception as exc:
                errors += 1
                msg = str(exc)
                if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                    quota_hit = True
                    log(f"[{stage}] Batch #{idx + 1} hit quota (429) — activating circuit-breaker: {msg[:180]}")
                else:
                    log(f"[{stage}] Batch #{idx + 1} error (isolated): {type(exc).__name__}: {msg[:180]}")

    await parallel(list(enumerate(chunks)), process_chunk)
    log(f"[{stage}] Completed -> {totals} (batch_errors={errors}, quota_hit={quota_hit})")
    return {"stage": stage, "items": len(items), "totals": totals, "errors": errors, "quota_hit": quota_hit}


summary = {}

if "editorial_loop" in STAGES and not quota_hit:
    phase("Editorial Loop: agent_refiner <-> agent_playtester")
    if not SKIP_INITIAL_REFINER:
        summary["refiner_p1"] = await run_stage("refiner", "agent_refiner", MODEL_TIER, batch_size=BATCH_SIZE)
    summary["playtester_p1"] = await run_stage("playtester", "agent_playtester", CRITIC_MODEL, batch_size=BATCH_SIZE)
    summary["refiner_bounce1"] = await run_stage("refiner_rewrites", "agent_refiner (rewrite #1)", MODEL_TIER, batch_size=BATCH_SIZE)
    summary["playtester_bounce1"] = await run_stage("playtester", "agent_playtester (re-check #1)", CRITIC_MODEL, batch_size=BATCH_SIZE)
    summary["refiner_bounce2"] = await run_stage("refiner_rewrites", "agent_refiner (rewrite #2)", MODEL_TIER, batch_size=BATCH_SIZE)
    summary["playtester_bounce2"] = await run_stage("playtester", "agent_playtester (re-check #2)", CRITIC_MODEL, batch_size=BATCH_SIZE)

if "tag_and_calibrate" in STAGES and not quota_hit:
    phase("Classification & Calibration: agent_tagger -> agent_calibrator")
    summary["tagger"] = await run_stage("tagger", "agent_tagger", MODEL_TIER, batch_size=BATCH_SIZE)
    summary["calibrator"] = await run_stage("calibrator", "agent_calibrator", CRITIC_MODEL, batch_size=COMPACT_BATCH_SIZE)

if "bilingual_loop" in STAGES and not quota_hit:
    phase("Bilingual Craft Loop: agent_localizer <-> agent_arabic_critic")
    summary["localizer_p1"] = await run_stage("localizer", "agent_localizer (EN->AR)", CRITIC_MODEL, batch_size=BATCH_SIZE)
    summary["arabic_critic_p1"] = await run_stage("arabic_critic", "agent_arabic_critic", CRITIC_MODEL, batch_size=BATCH_SIZE)
    summary["localizer_bounce1"] = await run_stage("localizer_retrans", "agent_localizer (retranslate #1)", CRITIC_MODEL, batch_size=BATCH_SIZE)
    summary["arabic_critic_bounce1"] = await run_stage("arabic_critic", "agent_arabic_critic (re-audit #1)", CRITIC_MODEL, batch_size=BATCH_SIZE)
    summary["localizer_bounce2"] = await run_stage("localizer_retrans", "agent_localizer (retranslate #2)", CRITIC_MODEL, batch_size=BATCH_SIZE)
    summary["arabic_critic_bounce2"] = await run_stage("arabic_critic", "agent_arabic_critic (re-audit #2)", CRITIC_MODEL, batch_size=BATCH_SIZE)

if "promote" in STAGES:
    phase("Deterministic Promotion Gate")
    summary["promotion"] = bridge("promote")
    summary["db_status"] = bridge("status")
    summary["quota_hit"] = quota_hit
    log(f"Promotion: {summary['promotion']} | Live DB Status: {summary['db_status']['questions']}")

print(json.dumps(summary, ensure_ascii=False, indent=2))
