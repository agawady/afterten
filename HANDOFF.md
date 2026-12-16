# Master Model Relay Handoff Guide (Gemini 4 Neon ↔ Claude)

> **READ THIS ENTIRE FILE + `progress_report.md` + `DESIGN_DOCUMENT.md` + `architecture_notes.md` BEFORE RUNNING ANY COMMAND OR AGENT.**
>
> This project is a **long-running, multi-shift, zero-loss collaborative build** of a **10,000+ production bilingual (English + Light Modern Conversational MSA Arabic) social hangout question database** (`C:\Users\DELL\.gemini\antigravity\scratch\question-engine\data\engine.sqlite`).
>
> The user is relaying across two 5-hour Antigravity credit pools (**Gemini 4 Neon** and **Claude**). Your #1 duty as the incoming shift architect is to **preserve 100% of the editorial, calibration, and Arabic quality bar** while making clean, checkpointed progress and preparing an equally clean handoff before your credit window runs out.

---

## 1. Self-Contained Project Map (Everything Lives Here)

Root directory: `C:\Users\DELL\.gemini\antigravity\scratch\question-engine\`

| File / Path | Role |
| :--- | :--- |
| `DESIGN_DOCUMENT.md` | Full original Design Document (exported from Google Drive doc `1-q2nMUqah0qQoP4hjovZhtzMeLOjx1AnekopPXT3XNI`). |
| `architecture_notes.md` | Finalized 3-layer multi-agent topology (11 Layer A Hunters + 9 Layer B Agents + Layer C Orchestrator), state machine, and schema rationale. |
| `progress_report.md` | **Live quantitative dashboard** (exact production counts, category/tier/theme/quintile gaps, and immediate next wave priorities). **UPDATE THIS AFTER EVERY WAVE AND BEFORE HANDOFF.** |
| `shift_logs/gemini_shift_1.md` | Complete chronological log of Gemini Shift 1 (everything built, bugs caught & fixed, lessons learned). |
| `shift_logs/claude_shift_1.md` | **CREATE AND CONTINUOUSLY UPDATE THIS FILE** during Claude Shift 1 (every wave run, metrics delta, issues spotted, and exact handoff checkpoint). |
| `data/engine.sqlite` | **Single Source of Truth** — SQLite WAL state machine (`questions`, `raw_candidates`, `crawl_queue`, `crawl_sources`, `tag_taxonomy`, `question_tags`, `concept_clusters`, `embeddings`, `wave_runs`, `calibration_audits`, `questions_fts_en`, `questions_fts_ar`). |
| `src/question_engine/agents/prompts.py` | Frozen authoritative prompts & JSON schemas for all Layer B agents (includes Anchor Ladders, Arabic Style Guide + Calibration Table, No-Censorship policy). **DO NOT RELAX OR LOOSEN ANY THRESHOLD OR RULE.** |
| `src/question_engine/filters.py` | Deterministic promotion guards (cliché banlist, trivia detector, internet-speak detector, Arabic calque/archaic scanner, boundary-tier purity validator, framing-template extractor). |
| `src/question_engine/agents/runner.py` | Atomic SQLite state-machine appliers for every Layer B stage (`refiner`, `playtester`, `tagger`, `calibrator`, `localizer`, `arabic_critic`). |
| `src/question_engine/embeddings.py` | ONNX `fastembed` (`BAAI/bge-small-en-v1.5`, 384-dim) semantic deduplicator (`< 0.83` cosine) + zero-shot hangout-signal relevance pre-filter (`>= 0.51`) + `dedupe_stratified_balanced()`. |
| `src/question_engine/workflow_bridge.py` | Bridge between Antigravity `run_workflow` scripts and `.venv` Python state machine (UTF-8 hardened, supports `exclude_spicy` routing). |
| `workflows/layer_b_workflow.py` | Production multi-agent Layer B runner (`editorial_loop`, `tag_and_calibrate`, `bilingual_loop`, `promote`) with 180s per-batch timeout isolation and automatic HTTP 429 quota circuit-breaker. |
| `workflows/audit_and_adjudicate_workflow.py` | Phase 5 workflow for `0.75–0.83` Distinct-Story Trigger adjudication (200-pair audit) and 9-axis cross-database pairwise slider monotonicity verification. |
| `RUNBOOK.md` | Operator CLI runbook (`engine init|status|run-wave|expand|refine-pass|localize-audit|audit|export`). |

---

## 2. CRITICAL RULES FOR CLAUDE SHIFT (READ EVERY LINE!)

### Rule 1 — Bill Claude's Credit Pool (`model: "inherit"`!)
In `run_workflow` calls to `workflows/layer_b_workflow.py`:
- **ALWAYS pass `"model": "inherit"` and `"critic_model": "inherit"`** so workflow subagents run on **Claude** and consume **Claude's** 5-hour credit pool.
- **NEVER pass `"flash"` or `"flash_lite"`** during a Claude shift — those target Gemini's quota pool!

### Rule 2 — Protect `tier_5_no_limits` From Safety Softening (`exclude_spicy: true`)
- **ALWAYS pass `"exclude_spicy": true`** during Claude shifts!
- **Why:** The Design Document strictly requires **zero censorship or softening** on `tier_5_no_limits` (`>= 1,200` bold, unfiltered adult/dark/raw questions in BOTH EN and AR). Claude's safety filters can subtly soften edgy prompts or reject valid Tier 5 candidates.
- **Division of Labor:**
  - **Claude Shift owns Tiers 1–4** (`tier_1_universal_safe`, `tier_2_casual_candid`, `tier_3_bold_personal`, `tier_4_spicy_deep`) across `icebreaker`, `familiarity`, `playful_debate`, `intellectual`, `deep_bond`, `group_dynamic`, and ALL 12 `theme_flavors` (~8,500 of the 10,000 target!).
  - **Gemini Shift owns `tier_5_no_limits` & `spicy_unfiltered`** (`2,733+` raw candidates already waiting safely in `raw_candidates`) AND **Phase 5 cross-database pairwise calibration** to unify any tiny 0–100 score offsets across all 10,000+ records.

### Rule 3 — NEVER Lower the Quality Bar or Bypass Any Gate
- **No brainstorming from memory.** Every production question MUST originate from `raw_candidates` (real crawled/mined URLs & domains) and pass the full state machine: `raw_candidates` → ONNX relevance & `< 0.83` dedupe → `agent_refiner` ↔ `agent_playtester` (up to 2 rewrite cycles) → `agent_tagger` → `agent_calibrator` → `agent_localizer` ↔ `agent_arabic_critic` (up to 2 retranslation cycles) → deterministic `promotion_gate`.
- **Keep exact thresholds frozen:**
  - `quality_score >= 82`, `playtest_engagement_score >= 80`, `originality_score >= 75`
  - `translation_quality_score >= 85`, `arabic_naturalness_score >= 85`
  - `100%` bilingual parity (`text_ar`, `follow_up_ar`, `twist_variant_ar` match EN fields 1:1)
  - `0` boundary-tag leaks, `0` cliché leaks, `0` Arabic anti-pattern leaks, `<= 2%` max framing template share!
- **Watch framing-template diversity!** Right now `max_template_le_2pct` is `FAIL` only because `production_count` is still 613 (so 13 questions starting with `"what is the most"` is 2.1%). Keep `agent_refiner` varying openings naturally (`"When did you..."`, `"Who in this room..."`, `"Which tiny..."`, `"Be honest:"`, `"Have you ever..."`, `"At what point..."`, `"If we..."`, etc.) so no 4-word opening frame ever exceeds 2.0%!

### Rule 4 — Match Our Live Gold Standard (EN + Light Modern Conversational MSA Arabic)
Study these **actual production-promoted questions** from Gemini Shift 1 (`data/engine.sqlite`). Every question you promote must feel THIS sharp, playable, and natural aloud in both languages:

1. **Playful Group / Tier 2 (`Q: 92`, `Playtest: 95`, `AR-Nat: 95`)**
   - **EN:** *In a medieval village panic, who in this room is getting accused of witchcraft first and why?*
   - **AR:** «لو اندلع ذعر في قرية من العصور الوسطى، من أول شخص في هذه الجلسة سيتهمونه بالسحر ولماذا؟»
   - **Follow-up EN / AR:** *What petty village grievance starts the whole trial?* / «وما الخلاف التافه الذي سيشعل شرارة المحاكمة كلها؟»
2. **Familiarity / Tier 2 (`Q: 89`, `Playtest: 91`, `AR-Nat: 96`, promoted after 1 rewrite cycle)**
   - **EN:** *What is the smallest dollar amount you've ever chased a friend down for, and how painfully awkward did it get?*
   - **AR:** «ما أتفه مبلغ لاحقت صديقاً لاسترداده، وكم كان الموقف محرجاً؟»
   - **Follow-up EN / AR:** *How long did you stew about it before finally speaking up?* / «كم بقيت تغلي من الداخل قبل أن تطالبه به أخيراً؟»
3. **Deep Bond / Tier 3 (`Q: 90`, `Playtest: 94`, `AR-Nat: 96`)**
   - **EN:** *What is the most absurdly petty reason you have ever completely cut someone off?*
   - **AR:** «ما أتفه وأغرب سبب جعلك تقطع علاقتك بشخص ما تماماً؟»
   - **Follow-up EN / AR:** *Did you tell them the real reason, or just ghost them?* / «وهل واجهته بالسبب الحقيقي، أم اختفيت من حياته فجأة؟»
4. **Playful Roast / Tier 2 (`Q: 92`, `Playtest: 94`, `AR-Nat: 93`, promoted after 2 Arabic critic cycles)**
   - **EN:** *What urgent warning would you give me before I met your oldest, most unhinged friend?*
   - **AR:** «ما التحذير العاجل الذي ستقوله لي قبل أن أقابل أقدم أصدقائك وأكثرهم جنوناً؟»
   - **Follow-up EN / AR:** *What story would they immediately spill about you?* / «وما القصة التي سيفضحك بها فور لقائنا؟»
5. **Icebreaker / Tier 1 (`Q: 88`, `Playtest: 89`, `AR-Nat: 96`, promoted after 1 rewrite + 1 retranslation)**
   - **EN:** *Which artist, dead or alive, would you hire to headline your funeral?*
   - **AR:** «أي فنان، حياً كان أم ميتاً، ستختاره ليكون نجم الحفل في جنازتك؟»

**Hard Arabic Standard (`الفصحى الخفيفة العصرية`):** Universally understood across Cairo, Riyadh, Amman, Beirut, Dubai, Tunis, and Casablanca; reads aloud in ONE smooth breath; NEVER uses wooden calques (`ما هو أكثر شيء...`, `في حال أتيحت لك...`, `هل سبق لك أن قمت بـ...`, `كم دقيقة استغرقت`), passive stiffness, or archaic words (`يؤرقك`, `ينتابك`, `يقبع`, `ناهيك عن`).

### Rule 5 — Environment Gotchas Already Solved (Do NOT Re-Introduce!)
1. **Windows PowerShell 5.1:** No `&&` or `||` (use `;`). Always pipe inline Python via heredoc (`$code = @' ... '@; $code | & "...\.venv\Scripts\python.exe" -`) so PowerShell doesn't strip quotes.
2. **Windows UTF-8 Stdout:** Always set `sys.stdout.reconfigure(encoding="utf-8")` and `PYTHONUTF8=1` when printing Arabic text. Already handled in `workflow_bridge.py` and `layer_b_workflow.py`.
3. **Batch Size & Timeouts:** Keep `batch_size` at `22–28` (`compact_batch_size` at `32–36`) and `concurrency` at `6–10` for Claude so subagent JSON outputs finish well inside the 180s timeout with zero truncation.
4. **Never leave `twist_variant_ar` blank** if `twist_variant_en` is non-empty (promotion gate rejects `missing_twist_variant_ar`).
5. **No Reddit `.json` direct calls:** Reddit blocks raw `.json`; always use Arctic Shift (`https://arctic-shift.photon-reddit.com/api/posts/search` & `/api/comments/search`) if doing any extra discovery. DuckDuckGo HTML POST also bot-blocks; Bing RSS (`format=rss`) and Apple iTunes Podcast API work reliably.

---

## 3. Exact Step-by-Step Playbook for Claude Shift 1

### Step 1 — Clean-State Verification (First Command)
Verify zero stale processes, SQLite integrity, and live counts:
```powershell
& "C:\Users\DELL\.gemini\antigravity\scratch\question-engine\.venv\Scripts\engine.exe" status
```

### Step 2 — Drain Existing In-Flight Items FIRST (`72 needs_retranslation`, `56 playtested`, `1 needs_rewrite`)
Before pulling new `deduped` batches, run ONE quick cleanup wave so the 129 partially-processed items from Gemini Wave 2A finish cleanly and promote (~+100 production questions immediately!):
```json
// run_workflow -> workflows/layer_b_workflow.py
{
  "max_items": 150,
  "batch_size": 24,
  "compact_batch_size": 32,
  "concurrency": 6,
  "model": "inherit",
  "critic_model": "inherit",
  "exclude_spicy": true,
  "wave_id": "ALL",
  "stages": ["tag_and_calibrate", "bilingual_loop", "promote"]
}
```
*(Note: Leave any spicy items among those 72 `needs_retranslation` for Gemini — `exclude_spicy: true` automatically skips them.)*

### Step 3 — Run Continuous Domain-Diverse & Bounty-Targeted Layer B Waves (Tiers 1–4)
Right now there are **3,089 `deduped` candidates already queued** (containing **179 brand-new unrepresented root domains** — processing them will push `production_unique_domains` straight past the **250+ unique root domain** acceptance gate!).

Run iterative waves via `run_workflow` (`workflows/layer_b_workflow.py`) of **500–600 items per wave**:
```json
{
  "max_items": 550,
  "batch_size": 24,
  "compact_batch_size": 34,
  "concurrency": 8,
  "model": "inherit",
  "critic_model": "inherit",
  "exclude_spicy": true,
  "wave_id": "ALL",
  "stages": ["editorial_loop", "tag_and_calibrate", "bilingual_loop", "promote"]
}
```
**After EVERY 2 waves (~1,000 items processed):**
1. Run `compute_full_audit(db)` to check coverage heatmaps:
   - Track progress toward **>= 250 strict root domains in production**
   - Track the **12 Theme Flavors** (each needs `>= 150`! Currently very thin: `sports: 1`, `music: 1`, `gaming: 4`, `travel: 9`, `pop_culture: 10`, `books_ideas: 13`, `movies_tv: 15`, `food: 15`, `tech_ai: 15` — while keeping overall `is_theme_sprinkle` in the `20–30%` band!)
   - Track **Primary Categories** (each needs `>= 1,000` — focus Claude on `icebreaker`, `familiarity`, `playful_debate`, `intellectual`, `deep_bond`, `group_dynamic`)
   - Track **Slider Quintiles (`>= 10%` each)** — actively feed high-`controversy`, high-`intellectual`, high-`energy_pace` (`group_dynamic` / rapid-fire), and `strangers`/`coworkers` (`tier_1_universal_safe`) pockets!
   - Feed native Arabic raw candidates (`language='ar'`, ~520+ waiting in `raw_candidates`) so `original_languages` includes authentic native Arabic gems too!
2. Refill `deduped` whenever it drops below 1,000 using targeted stratified ONNX dedupe (pulling from sparse `focus_hint` buckets + unrepresented domains!):
   ```powershell
   $code = @'
   import json
   from question_engine.db import Database
   from question_engine.embeddings import EmbeddingEngine
   db = Database()
   emb = EmbeddingEngine(db)
   # General domain-stratified refill:
   res = emb.dedupe_stratified_balanced(wave_id="wave_claude_pool_1", limit=4000, max_per_domain_first_pass=10)
   print(json.dumps(res, indent=2))
   '@
   $code | & "C:\Users\DELL\.gemini\antigravity\scratch\question-engine\.venv\Scripts\python.exe" -
   ```
   *(If `sports`, `music`, `pop_culture`, `gaming`, `movies_tv`, `travel`, `group_dynamic`, or `arabic_*` run low in `raw_candidates`, run a targeted Python discovery wave for those exact pockets — zero LLM tokens spent!)*
3. Log every completed wave into `wave_runs` AND append a concise metrics block to `shift_logs/claude_shift_1.md` AND update `progress_report.md`!

---

## 4. Credit Monitoring & Clean Shutdown Protocol (MANDATORY BEFORE ENDING SHIFT!)

The user wants to relay smoothly back to **Gemini 4 Neon** before Claude's 5-hour credit runs dry (~10% remaining, or if you encounter an HTTP 429 / quota warning — note agents cannot directly read the UI credit meter, so pace in 15–20 minute waves of ~500–600 items, track elapsed wall-clock shift time and total subagent calls, and ALSO stop immediately if the user tells you credits are near ~10% OR if `quota_hit: true` triggers in `layer_b_workflow.py`!).

**Mandatory Shutdown Checklist (Before Handing Back to Gemini):**
1. Ensure **zero** background `run_workflow` or crawl tasks are still running.
2. Run a final promotion sweep, FTS5/cluster rebuild, and SQLite WAL flush:
   ```powershell
   $code = @'
   import json
   from question_engine.db import Database
   from question_engine.audit.metrics import compute_full_audit
   db = Database()
   promo = db.try_promote_bilingual_verified()
   rebuilt = db.rebuild_all_fts_and_clusters()
   with db.connect() as conn:
       ic = conn.execute("PRAGMA integrity_check;").fetchone()[0]
       conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
   audit = compute_full_audit(db)
   print(json.dumps({"integrity": ic, "promo": promo, "rebuilt": rebuilt, "production_count": audit["production_count"], "production_unique_domains": audit["production_unique_domains"], "status_counts": audit["status_counts"], "acceptance_gates": audit["acceptance_gates"]}, indent=2))
   '@
   $code | & "C:\Users\DELL\.gemini\antigravity\scratch\question-engine\.venv\Scripts\python.exe" -
   ```
3. Run an **exact all-pairs cosine check** (`emb.scan_production_similarity()`) and archive any `>= 0.83` duplicates so the production pool stays spotless (`0` hard duplicates!).
4. Update **`progress_report.md`** with exact live numbers, updated coverage heatmaps, and remaining gaps for Gemini Shift 2.
5. Finalize **`shift_logs/claude_shift_1.md`** detailing:
   - Exact starting vs ending counts (`production_count`, `production_unique_domains`, `averages`, `bounce_back_stats`)
   - Every wave run, any code/prompt improvements made, any edge cases or calibration observations spotted
   - Exact priorities for **Gemini Shift 2** (starting with `tier_5_no_limits` & `spicy_unfiltered` waves, remaining coverage gaps, and Phase 5 unified cross-database calibration + deliverables if near 10,000!).
6. Give the user a clean, ready-to-paste **handoff prompt** to bring straight back to Gemini!
