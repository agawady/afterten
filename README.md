# AfterTen · بعد العاشرة — Bilingual Hangout Question Database & Web App

A **$0-cost, Firebase + GitHub Pages-ready bilingual (English + Light Modern Arabic) social hangout game** backed by **11,235 curated, anti-silly-verified questions** (including **1,053 dynamic player-name matchup cards**), **9 continuous mood sliders**, **5 strict comfort/boundary tiers**, **12 interest theme sprinkles**, **zero-repeat weighted randomization**, **real-time Firestore room sync**, and **cloud + local player feedback recording** (`👍` / `👎` / `Skip`).

> **For AI Agents / New Contexts:** Read [`AGENTS.md`](AGENTS.md) and [`QUESTION_GENERATION_AND_QUALITY_GUIDE.md`](QUESTION_GENERATION_AND_QUALITY_GUIDE.md) first for the complete context, generation pipeline, quality gates, Arabic style rules, and deployment workflow.

Live Web App URLs:
- **Primary (Firebase Hosting + Cloud Firestore Sync):** **`https://afterten.web.app/`**
- **Alias:** `https://afterten-app.web.app/`
- **Mirror (GitHub Pages):** `https://agawady.github.io/afterten/`

---

## Features

- **11,235 Curated Bilingual Questions (`docs/data/questions.min.json`):** Every card includes crisp spoken English, effortless Light Modern Arabic (`الفصحى الخفيفة العصرية`), plus bilingual **Follow-Up** prompts and **Twist** variants — mean quality score **`89.01/100`** (`0` cliché / Arabic calque / JSON / placeholder leaks).
- **1,053 Dynamic Player-Name Cards (`vs2`, `spotlight2`, `rank3`):** Automatically activate when **3+ players** join a room (`4+` for `rank3`), inserting real player names highlighted in both English & Arabic and synced live across every phone (`< 3` players: automatically hidden). Toggleable inside room setup & the Players drawer.
- **Zero-Repeat Randomization (`docs/js/deckEngine.js`):** Efraimidis-Spirakis weighted sampling without replacement + strict `unseen → seen → disliked` priority buckets + persistent `localStorage` seen-history (`afterten_seen_ids_v1`) + 32-bit `cryptoSeed()` + endless deck extension (`1.48%` cross-room overlap even without history).
- **Simple 3-Step Room Flow:**
  1. **Create Room:** Enter your name, pick one of **8 Mood Presets** (or fine-tune **9 Mood Sliders `0–100`**), mix any **Comfort Tiers (`T1`–`T5`)**, and pick play style (`Everyone Answers` default, `Hot Seat`, `Smart Mix`).
  2. **Share & Join:** Share the invite link (`?room=CODE#cfg=...`) or 6-character code. Real-time **Cloud Firestore** sync with atomic duplicate-name protection (plus WebRTC/URL-seed fallback offline).
  3. **Live Tuning:** Owner can mix tiers, toggle player-name matchups, switch play styles, or adjust the 9 mood sliders live without restarting the room.
- **Instant Language Toggle & Peek:** Switch UI between **English (LTR)** and **العربية (RTL)** anytime, or tap **🌐** on any card to peek at its translation.
- **Cloud + Local Feedback Recording (`👍 Love It` / `👎 Dislike` + reason / `⏭️ Skip`):** Saved to Cloud Firestore (`feedback/`) and browser `localStorage`, with JSON/CSV export and 1-click GitHub Issue submission.

---

## Live Counts (`11,235` Production Questions)

- **By Tier:** `T1: 1,417` · `T2: 3,686` · `T3: 3,097` · `T4: 1,471` · `T5: 1,564`
- **By Category:** `familiarity: 2,654` · `playful_debate: 2,015` · `deep_bond: 1,952` · `spicy_unfiltered: 1,630` · `group_dynamic: 1,201` · `intellectual: 1,135` · `icebreaker: 648`
- **By Theme (`all 12 >= 170`):** `universal: 8,266` · `work_ambition: 432` · `psychology: 354` · `money_lifestyle: 349` · `food: 242` · `movies_tv: 241` · `pop_culture: 239` · `travel: 227` · `tech_ai: 206` · `books_ideas: 202` · `music: 195` · `sports: 170` · `gaming: 170`
- **Quarantined Side DB (local only, not live):** `2,000` silly/cringe/Reddit-only/HR-boring cards isolated in `data/quarantined_silly_questions.sqlite`.

---

## Verification, Hosting & Deployment ($0 Cost)

```powershell
# Run randomization, slider steering & dynamic auto-gating verification suite
node scripts\test_deck_randomization.mjs

# Rebuild compact web JSON from deliverables/questions_production.json
.\.venv\Scripts\python.exe scripts\build_web_data.py

# Deploy to Firebase Hosting (both afterten.web.app and afterten-app.web.app)
firebase.cmd deploy --only hosting --project afterten-app
```

---

## Project Structure

- `AGENTS.md` — Master onboarding context & operating rules for future AI sessions.
- `QUESTION_GENERATION_AND_QUALITY_GUIDE.md` — Full 6-stage generation pipeline, 7 anti-silly rules, Arabic style guide, and ship checklist.
- `docs/` — Self-contained web app (`index.html`, `css/styles.css`, `js/`, `data/questions.min.json`, `data/taxonomy.json`).
- `src/question_engine/` — Core SQLite WAL state machine, ONNX embeddings, filters, exporters, and taxonomy.
- `scripts/` — Production generation, dual-corpus ONNX dedupe, Pro critique, silly audit, dynamic expansion, build, and test scripts.
- `deliverables/` — Tracked production artifacts (`questions_production.parquet`, `quality_and_calibration_report.md`, `RUNBOOK.md`, `architecture_notes.md`). *(Large SQLite DBs in `/data/` are gitignored.)*
