# Shift Log — Claude Shift 1 (Tiers 1–4 Layer B Production Waves)

**Model:** Claude Opus 5.5 (Lead Orchestrator) + `inherit` (Claude) workflow agents for both `model` and `critic_model`
**Shift start:** 2026-12-15 16:02 CET
**Routing:** `exclude_spicy: true` on every wave (Tier 5 / `spicy_unfiltered` reserved for Gemini Shift 2)
**Quality bar:** Unchanged — no prompt, threshold or deterministic guard touched.

---

## 0. Starting State (verified 16:05 CET)

| Metric | Value |
| :--- | ---: |
| `PRAGMA integrity_check` | ok |
| Production | 613 |
| Production unique domains | 109 |
| Status counts | deduped 3,089 · playtested 56 · needs_retranslation 72 · needs_rewrite 1 · rejected 1,807 |
| raw_candidates | raw 31,971 · promoted 5,638 · rejected 6,235 · duplicate 577 |
| Means (Q / Play / Orig / Trans / AR-Nat) | 85.33 / 86.69 / 80.89 / 91.52 / 90.95 |
| Bounce-back (rewritten→promoted / retranslated→promoted) | 221 (36.05%) / 151 (24.63%) |
| Gates passing | parity, 0 boundary leaks, sprinkle ratio, 0 cliché leaks, concise EN, waves ≥ 2 |

---

## 1. Wave Log

