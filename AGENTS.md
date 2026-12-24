# AGENTS.md — Master Context & Operating Guide for AfterTen

> **START HERE in any new conversation!**
> Reading this file + [QUESTION_GENERATION_AND_QUALITY_GUIDE.md](QUESTION_GENERATION_AND_QUALITY_GUIDE.md) gives you **100% of the context, product decisions, technical architecture, quality gates, and current live state** for **AfterTen (`بعد العاشرة`)**. The user should not have to re-explain anything.

---

## 1. Current Verified Live State (as of Dec 24, 2026)

| Metric | Value |
| :--- | :--- |
| **Live Production Questions** | **`12,705`** (EN + Light Modern Arabic `الفصحى الخفيفة العصرية`, 100% bilingual parity) |
| **Global Mean Quality Score** | **`89.61 / 100`** (latest `13k` Pro wave avg **`94.19 / 100`**, strict `>= 92` floor) |
| **Dynamic Player-Name Cards** | **`2,062`** (`predict1` 2+: **`778`**, `vs2` 3+: **`610`**, `spotlight2` 3+: **`322`**, `rank3` 4+: **`352`**) |
| **Quarantined Silly/Off-Vibe Cards** | **`2,000`** isolated safely in local `data/quarantined_silly_questions.sqlite` (NOT live) |
| **Unique Root Domains** | **`268`** |
| **Web Bundle (`docs/data/questions.min.json`)** | `10,428,811` bytes (`?v=12705-13k`, `Cache-Control: no-cache`) |
| **Invariants** | `json_leaks = 0`, `none_leaks = 0`, `esc_quote_leaks = 0`, `broken_placeholders = 0`, `cliche_leaks = 0`, `arabic_antipattern_leaks = 0` |
| **Latest Git Milestone** | `wave_13k_familiarity_dilemmas` on `agawady/afterten` (`main`) |

### Live Breakdown by Boundary Tier
| Tier | Slug | Count |
| :--- | :--- | ---: |
| **T1 · Safe for Anyone** | `tier_1_universal_safe` | **`1,697`** |
| **T2 · Casual & Candid** | `tier_2_casual_candid` | **`3,979`** |
| **T3 · Bold & Personal** | `tier_3_bold_personal` | **`3,398`** |
| **T4 · Spicy & Deep** | `tier_4_spicy_deep` | **`1,777`** |
| **T5 · No Limits (18+)** | `tier_5_no_limits` | **`1,854`** *(diverse: adult + dark wit, moral dilemmas, money/power, ego, taboos, mortality)* |

### Live Breakdown by Primary Category
- `familiarity`: **`2,843`**
- `deep_bond`: **`2,210`**
- `playful_debate`: **`2,171`**
- `spicy_unfiltered`: **`1,861`**
- `group_dynamic`: **`1,487`**
- `intellectual`: **`1,397`**
- `icebreaker`: **`736`**

### Live Breakdown by Theme Flavor (`is_theme_sprinkle`)
- `universal`: `9,344`
- `work_ambition`: `461` | `money_lifestyle`: `432` | `psychology`: `429` | `tech_ai`: `269` | `travel`: `268` | `food`: `256` | `movies_tv`: `254` | `books_ideas`: `245` | `pop_culture`: `239` | `music`: `195` | `gaming`: `190` | `sports`: `181` *(all 12 themes now `>= 181`!)*

### Live Create-Room Preset Match Counts (Verified in Browser)
- Default `Chill Hangout` (`T1+T2+T3`, `Everyone Answers`): **`7,002 questions ready`**
- Custom `T4+T5`: **`2,350 questions ready`**

---

## 2. Live URLs, Hosting & External Accounts

- **Primary Web App (Firebase Spark `$0` Plan):** `https://afterten.web.app/`
- **Secondary Firebase Alias:** `https://afterten-app.web.app/`
- **Firebase Project:** `afterten-app` (`Cloud Firestore` in `eur3`, Production mode + Anonymous Auth)
- **GitHub Repository (Private):** `https://github.com/agawady/afterten` (`main` branch)
- **GitHub Pages Mirror:** `https://agawady.github.io/afterten/`
- **Local Workspace Root:** `C:\Users\DELL\.gemini\antigravity\scratch\question-engine`
- **Python Venv:** `.venv\Scripts\python.exe` (includes `fastembed` ONNX `BAAI/bge-small-en-v1.5`, `pyarrow`, `numpy`, `sqlite3`)
- **Google Drive Review Workspace (`agawady@gmail.com`):**
  - `My Drive/dev/AfterTen/` (`1hSUvgeUSiVZeTsVvo-xDS6bvn0bo3UlQ`)
  - `01_questions_to_review/` (`1NuG97xw_k_6Qf-154EbgO80CUp4Yc8KG`)
  - `02_chatbot_inbox/` (`1Qr8e_QCRnQu7nGyH36EUBesR810Kqkb4`)
  - `Review Batches/` (`1DYDdnOUt7wOstoLxZ5IK2fUZdTSvqQjc`)
  - `Completed Reviews/` (`1l4lAdDlSBtDuZzpEWXiF5b5hB3PzglJ_`)

---

## 3. Non-Negotiable User Preferences & Operating Rules

1. **Language & Tone:** Reply to the user in clear, warm **Egyptian Arabic** (keep code/paths/commands in backticks, escape literal `$` as `\$` in prose).
2. **Quality First — Always `model="pro"`:**
   - The user explicitly forbids sacrificing quality for speed or cost. For creative question generation, editing, anti-silly audits, and Arabic polishing, **ALWAYS use `model="pro"`** inside `run_workflow` — **NEVER silently downgrade to `flash` or `flash_lite`**.
   - If `model="pro"` hits persistent quota errors, stop and tell the user before switching models.
3. **Zero Regression on Purged Silly Cards:** Follow all **7 Anti-Silly Rules** and **Light Modern Arabic Rules** in [QUESTION_GENERATION_AND_QUALITY_GUIDE.md](QUESTION_GENERATION_AND_QUALITY_GUIDE.md). Always run **dual-corpus ONNX dedupe** against BOTH live `production` AND `quarantined_silly` cards (`cosine < 0.78`).
4. **Tier 5 Is NOT Just Sex:** Keep expanding/balancing Tier 5 with non-sexual unfiltered pillars (dark humor, ruthless moral dilemmas, money/power, ego checks, social taboos, betrayal/grudges, mortality, family baggage, friendship truths, chaotic hypotheticals).
5. **Default Play Style:** `Everyone Answers` is default. Classic `point_at_someone` prompts are hidden in small groups unless `group_dynamic` is chosen OR `playerNamesMode` is active (`predict1` at `2+` players, `vs2`/`spotlight2` at `3+`, `rank3` at `4+`).
6. **Data Safety:**
   - **Always back up `data/engine.sqlite`** before any write mutation (`data/engine_backup_pre_<milestone>.sqlite`).
   - **Never commit `/data/`** (gitignored due to >300 MB SQLite size). Tracked backups of the full live dataset live in `deliverables/questions_production.parquet` and `docs/data/questions.min.json`.
   - Never delete quarantined questions permanently — keep them in `data/quarantined_silly_questions.sqlite` (and `status='quarantined_silly'` in `data/engine.sqlite`).
7. **Always Verify End-to-End Before Reporting Done:**
   1. Run `export_all_deliverables()` and `scripts/build_web_data.py`.
   2. Bump `?v=<count>-<tag>` in `docs/js/app.js` (so returning browsers bypass stale caches immediately).
   3. Run `node scripts/test_deck_randomization.mjs` (must print `ALL RANDOMIZATION & STEERING TESTS PASSED!`).
   4. Deploy Firebase Hosting (`firebase.cmd deploy --only hosting --project afterten-app`).
   5. Commit & push to `origin main`.
   6. Verify live on `https://afterten.web.app/` (`#heroBadge` matches exact count, `questions.min.json?v=...` returns `HTTP 200` + `Cache-Control: no-cache`, `0` console errors, `0` HTTP `>= 400` errors).

---

## 4. Web App Architecture (`docs/`)

| File | Responsibility |
| :--- | :--- |
| `docs/index.html` | 3-step room setup, multi-select `T1`–`T5`, `Player-Name Matchups` toggle, live room card stage, Players drawer, Mood Sliders drawer, Feedback modal, Tier 5 confirmation modal. |
| `docs/css/styles.css` | Dark glassmorphic UI, RTL/LTR bilingual styling, tier accent colors, `.player-name-pill` highlights. |
| `docs/js/config.js` | `BOUNDARY_META`, `SLIDER_META`, `PLAY_STYLES`, `PRESETS`, `CATEGORY_LABELS`, `RELATIONSHIP_LABELS`, `THEME_LABELS`, `MECHANIC_LABELS`, `DISLIKE_REASONS`, full EN/AR `I18N`. |
| `docs/js/deckEngine.js` | **Efraimidis-Spirakis weighted random sampling without replacement** (high-fit cards stay strongly favored without locking into deterministic top-60), **3 strict buckets** (unseen → seen → disliked), **full Fisher-Yates shuffle**, **anti-clump spacing** (varies category, cluster, and avoids back-to-back dynamic cards), **dynamic player-count auto-gating** (`<3`: 0 dynamic, `3`: `vs2`/`spotlight2`, `4+`: adds `rank3`), deterministic `pickCardPlayerNames()`. |
| `docs/js/roomSync.js` | **Firebase Cloud Firestore** real-time room sync (`ownerUid`, `ownerName`, atomic duplicate-name transactions, `activeCardNames` synced across all phones, `cfg.playerNamesMode` persisted) + PeerJS WebRTC / URL-hash seed fallback. |
| `docs/js/firebaseConfig.js` & `firebaseClient.js` | Firebase Spark `$0` project config (`afterten-app`) + Anonymous Auth + Arabic/English player key normalization. |
| `docs/js/feedbackStore.js` | Records `👍`/`👎` (+ reason)/`⏭️` to Cloud Firestore `feedback/` AND browser `localStorage`; supports JSON/CSV export and 1-click GitHub Issue submission. |
| `docs/js/app.js` | Full app state, persistent `afterten_seen_ids_v1` (`localStorage`, up to `10,000` IDs), 32-bit `cryptoSeed()`, endless deck auto-append (+40 unseen cards near end of deck), automatic `recalibrateLiveDeck()` when room crosses 3 or 4 players, **XSS-safe DOM rendering** of `{p1}`/`{p2}`/`{p3}` via `createTextNode` + `<span class="player-name-pill">`. |

---

## 5. Complete Chronological Milestone History

1. **Initial Multi-Agent Crawl & Pipeline:** Built 11 Layer A Hunters + 9 Layer B Agents + SQLite WAL state machine (`10,600` initial bilingual cards).
2. **AfterTen Web App + Firebase Spark Hosting:** Built bilingual SPA, deployed to `https://afterten.web.app/` (`afterten-app`), added multi-tier mixing, `Everyone Answers` default, Cloud Firestore real-time sync, atomic unique player names, solo invite card, Tier 5 modal.
3. **106 Batch Quality Audit:** Reviewed all `106` batches (`Batch 1–96` external chatbot + `Batch 97–106` Pro), critically audited `3,560` proposals with `Pro` (rescued `444` good cards from DELETE, fixed `866` errors, blocked `291` bad proposals, stripped `245` stray `point_at_someone` tags) → `9,947` clean cards.
4. **Tier 4 & Non-Sexual Tier 5 Expansion (`+532`):** Generated `756` raw (`Pro`) → ONNX dedupe (`663`) → 14 `Pro` critics (`556`) → re-dedupe (`532`: `+353` non-sexual T5, `+179` T4) → `10,479`. Dropped T5 `spicy_adult` ratio from `92.3%` to `66.4%`. Added cache-busting `?v=` + `no-cache` JSON headers.
5. **Pass 2 Natural Arabic & Relatability Polish (`463` edits):** User flagged stiff English-calque Arabic & cartoon-villain T5 prompts. Polished `463/532` cards (`Pro`) into effortless spoken Arabic and grounded premises (`0` drops).
6. **Full Deep Silly Sweep (`-2,000` quarantined):** User spotted 3 cringey/Reddit-only/WikiHow cards (`pettiest way you punished a friend`, `same tax bracket`, `all holding hands right now`). Scanned ALL `10,479` cards with **84 `Pro` Scouts** (`2,029` flagged = `19.36%`) → **23 `Pro` Confirmation Judges** (`2,000` confirmed, `28` rescued; **all 3/3 user anchors caught!**). Moved to local `data/quarantined_silly_questions.sqlite` → `8,479` ultra-clean live cards (`avg_q` jumped!).
7. **Randomization Overhaul (Zero Repeats):** Replaced deterministic top-60 sort + 6-card shuffle with **Efraimidis-Spirakis weighted sampling + strict unseen/seen/disliked buckets + `afterten_seen_ids_v1` persistence + `cryptoSeed()` + endless deck**. Cross-room overlap without history dropped from ~80%+ to **`1.48%`**.
8. **Dynamic Player-Name Cards (`489` launched):** Converted `307` existing pointing cards + generated/vetted `182` brand-new (`avg_q = 94.15`) across T1–T5 (`vs2`, `spotlight2`, `rank3`). Added `dynamic_mode`/`dynamic_text_en`/`dynamic_text_ar` columns to SQLite + auto-gating at 3+/4+ players + Firestore `activeCardNames` sync + XSS-safe pill rendering → `8,661`.
9. **Elite Top-Up to 9,000 (`+344`):** Two strict `>= 91/100` `Pro` rounds (`704` raw → `183` rejected = `34.3%`) with **dual-corpus ONNX dedupe** (vs live + quarantined) → `9,005` (`avg_q = 87.82`, `543` dynamic).
10. **Elite Milestone to 10,000+ (`+1,114`):** `48` micro-themed `Pro` batches (`1,920` raw) → dual-corpus ONNX dedupe (`1,547`) → `31` `Pro` Editors (`376` rejected = `24.3%`!) → re-dedupe (`+1,114`, `new_avg_q = 93.43`) → **`10,119` live (`avg_q = 88.44`, `743` dynamic, all 5 tiers > `1,240`)**!
11. **Elite Creative Wave to 11,235 (`+1,116`, strict `>= 92/100`):** `50` micro-themed `Pro` batches (`2,000` raw: `1,520` std + `480` dyn, incl. 1 classy adult-bold batch `t5_dyn_adult_bold`) → dual-corpus ONNX dedupe (`1,640`: blocked `283` live + `12` quarantined + `17` intra) → `33` `Pro` Editors (`27` APPROVE, `1,146` POLISH, **`467` REJECT = `28.5%`**) → second-pass dedupe (`+1,116`: `806` std + `310` dyn, `new_avg_q = 94.23`) → **`11,235` live (`avg_q = 89.01`, `1,053` dynamic, all 5 tiers `>= 1,417`, all 12 themes `>= 170`)**!
12. **Wave 13k — Player-Familiarity (`predict1` 2+) & Non-Cliché Philosophical/Internet Dilemmas (`+1,470`, strict `>= 92/100`):** Added first-class **`predict1`** single-player mode (`2+` players auto-gating!) + `75` micro-themed `Pro` batches (`3,000` raw: `1,200` `predict1` familiarity + `400` mutual `multi` + `1,000` non-cliché philosophical/internet dilemmas + `400` `predict1` dilemma hybrids) → dual-corpus ONNX dedupe (`2,388`: blocked `324` live + `15` quarantined + `172` intra) → `48` `Pro` Editors (`18` APPROVE, `1,532` POLISH, **`838` REJECT = `35.1%`**) → second-pass dedupe (`+1,470`: `605` `predict1_fam` + `173` `phil_pred1` + `231` `mutual_fam` + `461` `phil_std`, `new_avg_q = 94.19`) → **`12,705` live (`avg_q = 89.61`, `2,062` dynamic [`778` `predict1`], all 5 tiers `>= 1,697`, all 12 themes `>= 181`)**!

---

## 6. Windows PowerShell 5.1 Command Cheat Sheet

> **Important Shell Gotchas:**
> - PowerShell 5.1 has NO `&&` or `||` — chain with `;` and check `$LASTEXITCODE`.
> - Never pass double quotes inside `python -c '...'` — use `@' ... '@ | & ".\.venv\Scripts\python.exe" -` or a `.py` file.
> - Always use `firebase.cmd` / `npm.cmd` (`.ps1` blocked by execution policy).

```powershell
# Activate directory
Set-Location "C:\Users\DELL\.gemini\antigravity\scratch\question-engine"

# Export SQLite -> deliverables (sqlite/json/parquet + calibration report)
@'
import sys, json
sys.path.insert(0, "src")
from question_engine.db import Database
from question_engine.config import DEFAULT_DB_PATH
from question_engine.audit.exporter import export_all_deliverables
print(json.dumps(export_all_deliverables(Database(DEFAULT_DB_PATH)), default=str))
'@ | & ".\.venv\Scripts\python.exe" -

# Rebuild compact web JSON (docs/data/questions.min.json + taxonomy.json)
& ".\.venv\Scripts\python.exe" scripts\build_web_data.py

# Run randomization + slider steering + dynamic auto-gating test suite
$env:PATH = "C:\Program Files\nodejs;$env:APPDATA\npm;$env:PATH"
node scripts\test_deck_randomization.mjs

# Deploy live to Firebase Hosting (both afterten.web.app and afterten-app.web.app)
$env:PATH = "C:\Program Files\nodejs;$env:APPDATA\npm;$env:PATH"
firebase.cmd deploy --only hosting --project afterten-app
```

### Cloning Fresh on a New Machine (Rebuilding Local `data/engine.sqlite`)
Because `/data/` is gitignored, if `data/engine.sqlite` is missing on a fresh clone, the complete `10,119`-question dataset is always preserved in GitHub inside **`deliverables/questions_production.parquet`** and **`docs/data/questions.min.json`**. Initialize schema via `Database(DEFAULT_DB_PATH).init_schema()`, load `deliverables/questions_production.parquet` with `pyarrow.parquet.read_table`, insert rows into `questions` (`status='production'`), compute embeddings via `EmbeddingEngine.ensure_question_embeddings(('production',))`, and call `db.rebuild_all_fts_and_clusters()`.
