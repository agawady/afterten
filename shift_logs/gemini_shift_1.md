# Shift Log — Gemini Shift 1 (Architecture, Discovery & Initial Layer B Waves)

**Model:** Gemini 4 Neon (Lead Orchestrator) + `flash_lite` / `flash` workflow agents
**Date:** 2026-12-15 (08:28Z – 14:00Z)
**Checkpoint State:** `CHECKPOINT_01_GEMINI_TO_CLAUDE` (`613` production EN+AR questions, `109` production domains, `44,421` raw candidates across `509` domains, `3,089` deduped ready, `0` leaks, WAL truncated & verified `ok`).

---

## 1. Everything Built & Verified

### Phase 1 — Infrastructure, Schema, Guards & Smoke Test
- Created self-contained Python 3.12 package (`question-engine`) inside `.venv` with `httpx`, `beautifulsoup4`, `lxml`, `trafilatura`, `fastembed` (`BAAI/bge-small-en-v1.5`, 384-dim ONNX), `numpy`, `scikit-learn`, `pyarrow`, `pydantic`, `typer`, `rich`, `tenacity`, `aiofiles`, `playwright`, `feedparser`.
- Built SQLite WAL state machine (`src/question_engine/db.py`) with all 10 tables, FTS5 EN+AR virtual tables, 5 pre-built app preset views, normalized `question_tags`, bilingual `tag_taxonomy` (all vibes, boundaries, relationships, group formats, and 13 theme flavors in EN + Light Modern MSA AR), and weighted-distance soft-ranking deck query with `concept_cluster_id` spacing.
- Built deterministic quality/safety guards (`src/question_engine/filters.py`): cliché banlist, trivia impostor filter, Reddit/survey-speak filter, Arabic calque & archaic-word scanner, boundary-tier purity validator, and 4-word framing-template extractor.
- Built repeatable CLI (`engine init|status|dedupe|promote|run-wave|expand|refine-pass|localize-audit|audit|export`) + Antigravity workflow bridge (`src/question_engine/workflow_bridge.py`, `workflows/layer_b_workflow.py`, `workflows/audit_and_adjudicate_workflow.py`).
- Completed end-to-end bilingual smoke test verifying real closed-loop bounce-backs (`agent_playtester` ↔ `agent_refiner` and `agent_arabic_critic` ↔ `agent_localizer`) and deterministic promotion.

### Phase 2 — 10 Multi-Source Discovery Waves (`44,421` Raw Candidates / `509` Unique Domains)
| Wave ID | Strategy | Key Yield |
| :--- | :--- | :--- |
| `smoke_test_wave_0` | Seeds + HN + SE + Podcast RSS + Snowball | 6,080 raw across 26 domains |
| `wave_1_deep_discovery` | 117 Bing RSS search queries + Arctic Shift Reddit + Snowball | +4,386 raw, 148 raw domains |
| `wave_2_deep_discovery` | 75 fresh queries + multi-page SE/HN/Reddit + 607 pages | +15,572 raw, 196 raw domains |
| `wave_3_domain_expansion` | 140 long-tail EN+AR queries + 576 pages | 268 raw domains |
| `wave_4_45k_boost` | Deep Arctic Shift Reddit pagination (44 subs × 8 historical windows) | +5,388 raw (31,804 total) |
| `wave_5_45k_400domains` | 58 listicle/Arabic queries + Reddit comment trees | 32,406 raw, 270 domains |
| `wave_6_domain_and_tier5_boost` | Tier 5 / Group / 12-Theme queries + 2020–2025 Reddit archives | 37,339 raw, 278 domains |
| `wave_7_domain_breadth` | 16 extra StackExchange communities + 28 indie queries | 39,217 raw, 295 domains |
| `wave_8_indie_domains` | 56 niche lifestyle/club/Arabic queries + 245 pages | 39,359 raw, 332 domains |
| `wave_9_global_domain_surge` | 78 multi-TLD queries (`.co.uk`, `.com.au`, `.ca`, `.org`, `.edu`, `.io`, `.net`, `.ie`, `.nz`, `.blog`) | 40,772 raw, 343 domains |
| `wave_10_podcast_domains` | Apple iTunes Podcast API (505 feeds discovered, 319 yielded across 172 publisher domains!) | **44,421 raw, 509 domains (482 strict eTLD+1)** |

### Phase 3 — Layer B Production Waves Run in Shift 1
- **Smoke + Wave 1A + Wave 1B + Wave 2A:** Promoted **613** verified EN+AR production questions across **109** unique domains (`613` distinct `concept_cluster_id`s, `0` leaks, mean quality `85.33`, mean Arabic naturalness `90.95`).
- Pre-deduped **3,089** high-signal candidates (`wave_3_bounty_pool` + `wave_2_layer_b_pool`) spanning **179 brand-new unrepresented domains**, ready immediately for Claude Shift 1.

---

## 2. Bugs Caught & Fixed During Shift 1 (So Future Shifts Never Hit Them)
1. **Windows `cp1252` Arabic Stdout Crash:** Fixed via `sys.stdout.reconfigure(encoding="utf-8")` in `workflow_bridge.py` + `PYTHONUTF8=1` in workflow subprocesses.
2. **Wedged Subagent Hanging Parallel Batch:** Added `asyncio.wait_for(..., timeout=180.0)` per batch + per-batch `try/except` isolation so one slow agent never stalls or cancels sibling batches.
3. **Quota 429 Hammering:** Added `quota_hit` circuit-breaker in `layer_b_workflow.py` so the moment any batch hits HTTP 429, remaining stages skip cleanly and SQLite retains 100% of finished batches.
4. **Bounce-Back Stage Overlap:** Split `refiner` (`deduped`) vs `refiner_rewrites` (`needs_rewrite`) and `localizer` (`tagged_and_calibrated`) vs `localizer_retrans` (`needs_retranslation`) in `workflow_bridge.py`.
5. **Raw Web FAQ/IT Noise:** Added ONNX zero-shot hangout-signal relevance filter (`>= 0.51` against 17 hangout prototypes + IT/FAQ regex) in `embeddings.py`, lifting Layer B survival yield ~4× (from ~14% to ~55%+).
6. **Reddit Direct `.json` & DDG HTML Blocking:** Switched Reddit miner to **Arctic Shift public archive API**; relied on **Bing RSS** + **Apple iTunes Podcast API** + **StackExchange API** + **HN Algolia** for reliable zero-block discovery.
7. **Arabic Critic Micro-Calibrations:** Updated `LOCALIZER_SYSTEM_PROMPT` & `ARABIC_CRITIC_SYSTEM_PROMPT` with live smoke-test anti-patterns (banning passive stiffness, `يقبع`, `كم دقيقة استغرقت`, double-emphasis, and enforcing strict `twist_variant_ar` parity).
8. **Claude Tier-5 Safety Routing:** Added `exclude_spicy: true` parameter to `workflow_bridge.py` & `layer_b_workflow.py` so Claude cleanly handles Tiers 1–4 without softening `tier_5_no_limits`.

---

## 3. Clean Handoff State for Claude Shift 1
- **SQLite integrity:** `ok` (WAL truncated, 0 background processes).
- **Ready to process immediately:** `72 needs_retranslation` + `56 playtested` + `1 needs_rewrite` + `3,089 deduped` (with `33,588` untouched `raw` candidates waiting in reserve!).
- **Required Claude Shift 1 Log:** Create `shift_logs/claude_shift_1.md` following this exact format, update `progress_report.md` after every 2 waves, and stop cleanly for Gemini Shift 2 handoff before credits run out.
