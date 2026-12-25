# AfterTen · بعد العاشرة — Bilingual Hangout Question Database & Web App

A **$0-cost, Firebase + GitHub Pages-ready bilingual (English + Light Modern Arabic) social hangout game** backed by **12,705 curated, anti-silly-verified questions** (including **1,568 triple-mode interactive "Guess My Choice" secret-vote cards** and **2,699 dynamic player-name cards** across `predict1` 2+, `vs2`/`spotlight2` 3+, and `rank3` 4+), **9 continuous mood sliders**, **5 strict comfort/boundary tiers**, **12 interest theme sprinkles**, **zero-repeat weighted randomization**, **real-time Firestore room sync**, and **cloud + local player feedback recording** (`👍` / `👎` / `Skip`).

> **For AI Agents / New Contexts:** Read [`AGENTS.md`](AGENTS.md) and [`QUESTION_GENERATION_AND_QUALITY_GUIDE.md`](QUESTION_GENERATION_AND_QUALITY_GUIDE.md) first for the complete context, generation pipeline, quality gates, Arabic style rules, and deployment workflow.

Live Web App URLs:
- **Primary (Firebase Hosting + Cloud Firestore Sync):** **`https://afterten.web.app/`**
- **Alias:** `https://afterten-app.web.app/`
- **Mirror (GitHub Pages):** `https://agawady.github.io/afterten/`

---

## Features

- **12,705 Curated Bilingual Questions (`docs/data/questions.min.json`):** Every card includes crisp, concise spoken English (avg `16.18` words), effortless Light Modern Arabic (`الفصحى الخفيفة العصرية`, avg `14.28` words — **full `12,705`-card polish sweep updated `8,551` cards!**), plus bilingual **Follow-Up** prompts and **Twist** variants — mean quality score **`89.61/100`** (`0` cliché / Arabic calque / JSON / placeholder leaks).
- **1,568 Unified Triple-Mode **"Guess My Choice"** Cards (`choice_predict`, 2+ players):** One single question row flexibly renders as Standard, Player-Name (`predict1`/matchup), OR interactive **Secret-Vote Multiple Choice**! Everyone — including the target player — locks in a secret option via Firestore `choiceVotes`; once everyone votes (or Owner taps Reveal), all answers reveal simultaneously showing who guessed right (`choice_q = 94.97/100`, `balance = 94.61/100`, `arabic = 96.28/100`)!
- **2,699 Dynamic Player-Name Cards (`predict1`, `vs2`, `spotlight2`, `rank3`):** Automatically activate with real player names highlighted in both English & Arabic and synced live across every phone: **`predict1` (`1,415` cards, 2+ players — predict how `{name}` reacts!)**, `vs2`/`spotlight2` (3+ players), `rank3` (4+ players). Toggleable inside room setup & the Players drawer.
- **Zero-Repeat Randomization (`docs/js/deckEngine.js`):** Efraimidis-Spirakis weighted sampling without replacement + strict `unseen → seen → disliked` priority buckets + persistent `localStorage` seen-history (`afterten_seen_ids_v1`) + 32-bit `cryptoSeed()` + endless deck extension (`1.26%` cross-room overlap even without history).
- **Simple 3-Step Room Flow:**
  1. **Create Room:** Enter your name, pick one of **8 Mood Presets** (or fine-tune **9 Mood Sliders `0–100`**), mix any **Comfort Tiers (`T1`–`T5`)**, and pick play style (`Everyone Answers` default, `Hot Seat`, `Smart Mix`).
  2. **Share & Join:** Share the invite link (`?room=CODE#cfg=...`) or 6-character code. Real-time **Cloud Firestore** sync with atomic duplicate-name protection (plus WebRTC/URL-seed fallback offline).
  3. **Live Tuning:** Owner can mix tiers, toggle player-name matchups, switch play styles, or adjust the 9 mood sliders live without restarting the room.
- **Instant Language Toggle & Peek:** Switch UI between **English (LTR)** and **العربية (RTL)** anytime, or tap **🌐** on any card to peek at its translation.
- **Cloud + Local Feedback Recording (`👍 Love It` / `👎 Dislike` + reason / `⏭️ Skip`):** Saved to Cloud Firestore (`feedback/`) and browser `localStorage`, with JSON/CSV export and 1-click GitHub Issue submission.

---

## Live Counts (`12,705` Production Questions)

- **By Tier:** `T1: 1,697` · `T2: 3,979` · `T3: 3,398` · `T4: 1,777` · `T5: 1,854`
- **By Category:** `familiarity: 2,843` · `deep_bond: 2,210` · `playful_debate: 2,171` · `spicy_unfiltered: 1,861` · `group_dynamic: 1,487` · `intellectual: 1,397` · `icebreaker: 736`
- **By Dynamic Mode (`2,699` live):** `predict1 (2+): 1,415` · `vs2 (3+): 610` · `rank3 (4+): 352` · `spotlight2 (3+): 322`
- **Unified `choice_predict` Secret-Vote Cards (`1,568` triple-mode):** `T1: 331` · `T2: 316` · `T3: 281` · `T4: 333` · `T5: 307` (`2` opts: `430`, `3` opts: `760`, `4` opts: `378`)
- **By Theme (`all 12 >= 181`):** `universal: 9,344` · `work_ambition: 461` · `money_lifestyle: 432` · `psychology: 429` · `tech_ai: 269` · `travel: 268` · `food: 256` · `movies_tv: 254` · `books_ideas: 245` · `pop_culture: 239` · `music: 195` · `gaming: 190` · `sports: 181`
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
