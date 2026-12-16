# AfterTen · بعد العاشرة — Bilingual Hangout Question Database & Web App

A **$0-cost, Firebase + GitHub Pages-ready bilingual (English + Light Modern Arabic) social hangout game** backed by **10,600 curated questions**, **9 continuous mood sliders**, **5 strict comfort/boundary tiers**, **12 interest theme sprinkles**, **real-time Firestore room sync**, and **cloud + local player feedback recording** (`👍` / `👎` / `Skip`).

Live Web App URLs:
- **Primary (Firebase Hosting + Cloud Firestore Sync):** **`https://afterten-app.web.app/`**
- **Mirror (GitHub Pages):** **`https://agawady.github.io/afterten/`**

---

## Features

- **10,600 Curated Bilingual Questions (`docs/data/questions.min.json`):** Every card includes crisp spoken English, natural light modern Arabic (`الفصحى الخفيفة العصرية`), plus bilingual **Follow-Up** prompts and **Twist** variants.
- **Simple Room Flow:**
  1. **Create Room:** Enter your name, pick who is playing (`Strangers`, `Coworkers`, `Casual Friends`, `Close Friends`, `Best Friends`, `Couples`, `Family`), choose one of **8 Mood Presets** or fine-tune any of the **9 Mood Sliders (`0–100`)**, and dial your **Comfort Ceiling (`Tier 1 Safe` → `Tier 5 No Limits`)**.
  2. **Share & Join:** Copy your invite link (`?room=CODE#cfg=...`) or share just the 6-character code. Everyone joins via **Cloud Firestore real-time sync** with atomic duplicate-name protection and instant Owner-driven card updates (plus automatic WebRTC/URL-seed fallback offline).
  3. **Live Tuning in the Room:** Owner can mix comfort tiers, switch play styles (`Everyone Answers` default, `Hot Seat`, `Smart Mix`), or adjust the 9 mood sliders live without restarting the room.
- **Instant Language Toggle & Peek:** Switch the entire UI between **English (LTR)** and **العربية (RTL)** at any time, or tap **🌐** on any card to peek at its translation.
- **Cloud + Local Feedback Recording (`👍 Love It` / `👎 Dislike` + reason / `⏭️ Skip`):**
  - Stored automatically in **Cloud Firestore (`feedback/`)** and browser `localStorage` (de-prioritizing skipped/disliked cards in future decks).
  - Open **📊 Feedback** anytime to:
    - **Submit to GitHub Issues** in 1 click (`agawady/afterten/issues/new`) with structured JSON.
    - **Download JSON / CSV** and import straight into local SQLite via `scripts/import_feedback.py`.
    - *(Optional)* Point `FEEDBACK_WEBHOOK_URL` in `docs/js/config.js` to a free Google Apps Script Web App for automatic cloud logging to Google Sheets.

---

## Hosting & Deployment ($0 Cost)

### Firebase Hosting + Firestore (Primary)
```powershell
firebase deploy --only hosting,firestore:rules --project afterten-app
```

### GitHub Pages Mirror
1. Push this repository to GitHub (`main` branch).
2. In your GitHub repo, open **Settings → Pages**:
   - **Source:** `Deploy from a branch`
   - **Branch:** `main` · **Folder:** `/docs`
   - Click **Save** — your mirror updates at `https://agawady.github.io/afterten/` within ~1 minute.

---

## Importing Feedback Back Into Local SQLite

Whenever you download an `afterten-feedback-*.json` file (or copy the JSON block from a GitHub Issue):

```powershell
# Import feedback JSON into data/engine.sqlite (creates question_feedback table)
.\.venv\Scripts\python.exe scripts\import_feedback.py path\to\afterten-feedback.json

# Rebuild compact web JSON after running new question engine waves
.\.venv\Scripts\python.exe scripts\build_web_data.py
```

---

## Project Structure

- `docs/` — Self-contained GitHub Pages web app (`index.html`, `css/`, `js/`, `data/questions.min.json`, `data/taxonomy.json`).
- `src/question_engine/` — Multi-agent bilingual question discovery, editorial bounce-back, calibration, localization, and export engine.
- `workflows/` — Antigravity `run_workflow` pipelines for discovery, curation, and Phase 5 quality audits.
- `scripts/` — `build_web_data.py` and `import_feedback.py` utilities.
- `deliverables/` — Verified Parquet export, `quality_and_calibration_report.md`, `RUNBOOK.md`, and `architecture_notes.md`.
