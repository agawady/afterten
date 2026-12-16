# Majlis · مجلس — Bilingual Hangout Question Database & Web App

A **$0-cost, GitHub Pages-ready bilingual (English + Light Modern Arabic) social hangout game** backed by **10,600 curated questions**, **9 continuous mood sliders**, **5 strict comfort/boundary tiers**, **12 interest theme sprinkles**, and **built-in player feedback recording** (`👍` / `👎` / `Skip`).

Live Web App URL (once GitHub Pages is enabled):
**`https://agawady.github.io/majlis-hangout-questions/`**

---

## Features

- **10,600 Curated Bilingual Questions (`docs/data/questions.min.json`):** Every card includes crisp spoken English, natural light modern Arabic (`الفصحى الخفيفة العصرية`), plus bilingual **Follow-Up** prompts and **Twist** variants.
- **Simple Room Flow:**
  1. **Create Room:** Enter your name, pick who is playing (`Strangers`, `Coworkers`, `Casual Friends`, `Close Friends`, `Best Friends`, `Couples`, `Family`), choose one of **8 Mood Presets** or fine-tune any of the **9 Mood Sliders (`0–100`)**, and dial your **Comfort Ceiling (`Tier 1 Safe` → `Tier 5 No Limits`)**.
  2. **Share & Join:** Copy your invite link (`?room=CODE#cfg=...`) or 6-character code. Everyone can join from their phone (via free WebRTC PeerJS sync + deterministic URL seed) or pass one phone around in **Pass-and-Play** mode.
  3. **Live Tuning in the Room:** Adjust the 9 mood sliders or comfort level at any time during the hangout without restarting the room.
- **Instant Language Toggle & Peek:** Switch the entire UI between **English (LTR)** and **العربية (RTL)** at any time, or tap **🌐** on any card to peek at its translation.
- **Zero-Cost Feedback Recording (`👍 Love It` / `👎 Dislike` + reason / `⏭️ Skip`):**
  - Stored instantly in browser `localStorage` (and automatically de-prioritizes skipped/disliked cards in future decks).
  - Open **📊 Feedback** anytime to:
    - **Submit to GitHub Issues** in 1 click (`agawady/majlis-hangout-questions/issues/new`) with structured JSON.
    - **Download JSON / CSV** and import straight into local SQLite via `scripts/import_feedback.py`.
    - *(Optional)* Point `FEEDBACK_WEBHOOK_URL` in `docs/js/config.js` to a free Google Apps Script Web App for automatic cloud logging to Google Sheets.

---

## GitHub Pages Setup (2 Clicks, $0 Cost)

1. Push this repository to GitHub (`main` branch).
2. In your GitHub repo, open **Settings → Pages**:
   - **Source:** `Deploy from a branch`
   - **Branch:** `main` · **Folder:** `/docs`
   - Click **Save** — your site goes live at `https://agawady.github.io/majlis-hangout-questions/` within ~1 minute.

---

## Importing Feedback Back Into Local SQLite

Whenever you download a `majlis-feedback-*.json` file (or copy the JSON block from a GitHub Issue):

```powershell
# Import feedback JSON into data/engine.sqlite (creates question_feedback table)
.\.venv\Scripts\python.exe scripts\import_feedback.py path\to\majlis-feedback.json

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
