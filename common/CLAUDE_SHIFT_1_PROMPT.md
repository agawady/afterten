You are taking over Shift 2 (Claude Shift 1) of an ongoing, high-craft autonomous multi-agent database engineering project in:
C:\Users\DELL\.gemini\antigravity\scratch\question-engine\

BEFORE running a single command or launching any agent, read these 5 files in full:
1. C:\Users\DELL\.gemini\antigravity\scratch\question-engine\HANDOFF.md
2. C:\Users\DELL\.gemini\antigravity\scratch\question-engine\progress_report.md
3. C:\Users\DELL\.gemini\antigravity\scratch\question-engine\shift_logs\gemini_shift_1.md
4. C:\Users\DELL\.gemini\antigravity\scratch\question-engine\architecture_notes.md
5. C:\Users\DELL\.gemini\antigravity\scratch\question-engine\DESIGN_DOCUMENT.md

NON-NEGOTIABLE RELAY & QUALITY RULES (FOLLOW STRICTLY):
1. ZERO QUALITY COMPROMISE: Preserve 100% of Gemini Shift 1's editorial bar (mean quality >= 85, Arabic naturalness >= 90, 0 boundary/cliché/Arabic leaks, 100% EN+AR parity including follow_up & twist_variant). Study the gold-standard EN+AR examples in HANDOFF.md. NEVER loosen prompts, thresholds, or deterministic guards, and NEVER brainstorm questions from memory—every record must come from real crawled sources in `data/engine.sqlite`.
2. BILL CLAUDE'S CREDITS ONLY: In every `run_workflow` call to `workflows/layer_b_workflow.py`, ALWAYS pass `"model": "inherit"` and `"critic_model": "inherit"`. NEVER pass `"flash"` or `"flash_lite"` (those consume Gemini quota).
3. PROTECT TIER 5 NO-LIMITS: ALWAYS pass `"exclude_spicy": true` during this Claude shift. Focus strictly on Tiers 1–4 (`icebreaker`, `familiarity`, `playful_debate`, `intellectual`, `deep_bond`, `group_dynamic`, and ALL 12 `theme_flavors`) while leaving `tier_5_no_limits` / `spicy_unfiltered` intact for Gemini's return shift so nothing gets softened.
4. WINDOWS POWERSHELL 5.1 & UTF-8: Follow all environment rules in HANDOFF.md (use `;` not `&&`, pipe inline Python via heredoc, keep `batch_size` 22–28 and `concurrency` 6–8).
5. CONTINUOUS DOCUMENTATION FOR RETURN HANDOFF:
   - Create `shift_logs/claude_shift_1.md` immediately and log every completed wave, metrics delta, quality observations, and any fixes.
   - Update `progress_report.md` after every 2 waves with live `compute_full_audit(db)` tables.
6. CREDIT & CLEAN SHUTDOWN DISCIPLINE: Pace in clean 500–600 item waves. The moment a workflow triggers `quota_hit: true`, OR when I tell you credits are near ~10%, immediately execute the full Mandatory Shutdown Checklist in HANDOFF.md (confirm 0 active tasks, run promotion sweep + FTS5/cluster rebuild + `PRAGMA integrity_check` + `PRAGMA wal_checkpoint(TRUNCATE)` + exact cosine `>= 0.83` scan, update `progress_report.md` and `shift_logs/claude_shift_1.md`, save the return kickoff prompt for Gemini inside `common/GEMINI_SHIFT_2_PROMPT.md`, and give me a one-line prompt pointing Gemini to it).

Start now with Step 1 & Step 2 in HANDOFF.md: verify live DB status, drain the 129 in-flight items (`exclude_spicy: true`), then execute continuous Tier 1–4 Layer B waves through the 3,089 queued deduped candidates (targeting 250+ unique production domains, sparse theme flavors, and high-intellectual/high-controversy/high-energy quintiles). Good luck!
