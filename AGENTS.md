# AGENTS.md — Master Context & Operating Guide for AfterTen

> **START HERE in any new conversation!**
> Reading this file + [QUESTION_GENERATION_AND_QUALITY_GUIDE.md](QUESTION_GENERATION_AND_QUALITY_GUIDE.md) gives you **100% of the context, product decisions, technical architecture, quality gates, and current live state** for **AfterTen (`بعد العاشرة`)**. The user should not have to re-explain anything.

---

## 1. Current Verified Live State (as of Jan 1, 2027)

| Metric | Value |
| :--- | :--- |
| **Live Production Questions** | **`11,588`** (single-row multi-mode! **4 languages: EN + Light Modern AR + Natural Dutch `nl` + CEFR A2 Dutch `nl_a2`**, 100% parity!) |
| **Global Mean Quality Score** | **`90.60 / 100`** (Post-Human-Voice Overhaul calibrated on Neon XHigh + 250 real player votes) |
| **Average Arabic Length** | **`11.34` words global** (`10.88` words in Tier 5! Down from `14.79` global / `16.65` T5; only `1` non-upvoted card `>= 19` words across entire DB!) |
| **Interactive Dynamic Cards** | **`3,196`** (`predict1` 2+: **`1,959`**, `vs2` 3+: **`589`**, `spotlight2` 3+: **`293`**, `rank3` 4+: **`355`**) |
| **Unified `choice_predict` Cards** | **`2,043`** (**ALL triple-mode** — zero duplicate rows!) |
| **Quarantined / Archived Cards** | **`7,974`** preserved cleanly (`3,087` `quarantined_silly` mirrored in `data/quarantined_silly_questions.sqlite`, `2,942` `archived_duplicate`, `1,945` `rejected`) — all inspectable in Admin Studio! |
| **Unique Root Domains / Clusters** | **`255`** domains / **`11,565`** semantic clusters |
| **Web Bundles (`docs/data/`)** | `questions.min.json` `9,993,939` B (EN+AR) + lazy `lang_nl.min.json` `4,195,899` B + lazy `lang_nl_a2.min.json` `3,843,451` B + `admin_prod_meta.min.json` `1,033,535` B + `admin_deleted.min.json` `6,797,685` B (`?v=11588-clean1` / `?v=11588-adminclean1`, `Cache-Control: no-cache`) |
| **Invariants** | `json_leaks = 0`, `broken_placeholders = 0`, `nl/nl_a2_missing = 0`, `PASS 1–8` randomization & hydration tests 100% PASS |
| **Latest Git Milestone** | **Full Human-Voice, Clarity & Anti-Repetition Overhaul (`?v=11588-clean1`)**: Forensically guided by `250` real votes; Neon XHigh tightened **`6,209`** bloated cards across all 4 languages (`0` drops), quarantined **`1,086`** AI-slop/downvoted cards, archived **`1,931`** semantic duplicates (`622` LLM-judged + `1,309` post-rewrite `>= 0.80`), hardened 8h scheduler (`<= 15` AR words, `0.74` dedupe), and rebalanced `deckEngine.js` & `competitionEngine.js` to favor crisp human cards (`<= 15` AR words). |

### Live Breakdown by Boundary Tier
| Tier | Slug | Count |
| :--- | :--- | ---: |
| **T1 · Safe for Anyone** | `tier_1_universal_safe` | **`1,703`** |
| **T2 · Casual & Candid** | `tier_2_casual_candid` | **`3,611`** |
| **T3 · Bold & Personal** | `tier_3_bold_personal` | **`3,026`** |
| **T4 · Spicy & Deep** | `tier_4_spicy_deep` | **`1,808`** |
| **T5 · No Limits (18+)** | `tier_5_no_limits` | **`1,440`** *(avg `10.88` AR words; `477` spicy adult = `33.1%`, `963` non-sexual unfiltered = `66.9%`)* |

### Live Breakdown by Primary Category
- `familiarity`: **`2,597`**
- `playful_debate`: **`2,032`**
- `deep_bond`: **`2,015`**
- `spicy_unfiltered`: **`1,593`**
- `group_dynamic`: **`1,468`**
- `intellectual`: **`1,206`**
- `icebreaker`: **`677`**

### Live Breakdown by Theme Flavor (`is_theme_sprinkle`)
- `universal`: `8,163`
- `money_lifestyle`: `449` | `work_ambition`: `428` | `psychology`: `410` | `travel`: `303` | `food`: `285` | `movies_tv`: `285` | `tech_ai`: `260` | `pop_culture`: `248` | `books_ideas`: `246` | `music`: `220` | `sports`: `181` | `gaming`: `158`

### Live Admin & Unlisted Surfaces
- **Unlisted Admin Review Studio:** `https://afterten.web.app/admin-8k4p.html` (`noindex, nofollow`, `docs/robots.txt`, 0 links from `index.html`, live + deleted tabs, Firestore `admin_reviews` + player feedback badges).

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
3. **Zero Regression on Purged Silly Cards & Hard Human-Voice Brevity Rules:** Follow all **7 Anti-Silly Rules**, **Hard Brevity & Anti-Essay Rules (`5–15` AR words, `5–19` EN words, ZERO `حين... كم من... وكم منه` / `؛` / `— ... —` / colon-metaphor essays)**, and **Light Modern Arabic Rules** in [QUESTION_GENERATION_AND_QUALITY_GUIDE.md](QUESTION_GENERATION_AND_QUALITY_GUIDE.md). Always run **dual-corpus ONNX dedupe** against BOTH live `production` AND `quarantined_silly` cards (**`cosine < 0.74`**!).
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
| `docs/js/competitionEngine.js` | Pure deterministic Competition Mode engine (`buildCompetitionRound`, `buildFairTargets`, `compCardKey`, `computeCompetitionStats`, `formatCompetitionShareText`). |
| `docs/js/deckEngine.js` | **Efraimidis-Spirakis weighted random sampling without replacement**, **3 strict buckets** (`unseen` → `seen` → `disliked`), 4 sub-pools (`choice`, `dyn`, `themed`, `uni`), weighted **`resolveCardRenderMode()`** (favors `choice_predict` at ~78% on triple-mode cards), **anti-clump spacing**, dynamic auto-gating (`<2`: none, `2`: `predict1`/`choice_predict`, `3`: adds `vs2`/`spotlight2`, `4+`: adds `rank3`). |
| `docs/js/roomSync.js` | **Firebase Cloud Firestore** real-time room sync (`ownerUid`, atomic unique names, `activeCardNames`, `activeRenderMode`, `choiceRevealedCardKey`, **`choiceVotes` secret-voting listener + `submitChoiceVote()`**) + PeerJS WebRTC fallback. |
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
12. **Wave 13k — Player-Familiarity (`predict1` 2+) & Non-Cliché Philosophical/Internet Dilemmas (`+1,470`, strict `>= 92/100`):** Added first-class **`predict1`** single-player mode (`2+` players auto-gating!) + `75` micro-themed `Pro` batches (`3,000` raw) → dual-corpus ONNX dedupe (`2,388`) → `48` `Pro` Editors (`838` REJECT = `35.1%`) → second-pass dedupe (`+1,470`, `new_avg_q = 94.19`) → **`12,705` live (`avg_q = 89.61`, `2,062` dynamic [`778` `predict1`])**!
13. **Unified Multi-Mode **"Guess My Choice" (`choice_predict`)** Enrichment (`1,568` triple-mode rows, `0` duplicates!):** Migrated 4 columns (`choice_prompt_en/ar`, `choice_options_en/ar`) on `questions` + added Firestore `rooms/{code}/choiceVotes` secret-voting & simultaneous auto-reveal UI + weighted `resolveCardRenderMode()` (tuned in `720243c` to ~`14.3%` `choice_predict` + `10.8%` `dynamic` = **`25.2%`** combined interactive).
14. **Full-Corpus 12,705-Card Natural Arabic & Anti-Overdetail Polish Sweep (`8,551` rewritten in-place!):** Audited ALL `12,705` live cards across `128` chunks (`11` waves × `12` `model="pro"` Editors). Applied **`8,551` validated rewrites** (`7,379` `stiff_arabic`, `971` `both`, `201` `over_detailed`; `6,486` `text_ar`, `3,900` `follow_up_ar`, `2,603` `twist_variant_ar`, `1,360` `dynamic_text_ar`, `1,218` `text_en`, `588` `choice_prompt_ar`, `416` `dynamic_text_en`, `136` `choice_prompt_en`, `33` `choice_options_en/ar`). Avg length dropped EN `16.75 → 16.18` / AR `15.12 → 14.28`. `0` cards flagged unsalvageable (`quarantined_overdetailed=0`, side-DB pipeline ready in `scripts/apply_polish_sweep.py`). Re-embedded `1,218` changed `text_en` vectors + rebuilt FTS/clusters!
15. **Competition Mode (`🏆 Who Knows Who Best?`) + `+574` New Triple-Mode Quiz Cards (`13,279` live!):** Generated `900` raw (`30` `Pro` batches across `have_ever`, `taste_habits`, `social_truths`, `life_priorities`) → dual-corpus ONNX dedupe (`660`) → `19` `Pro` Critics (`APPROVE=4, POLISH=591, REJECT=65`) → second-pass dedupe (`+574`, **`95.00/100` quality / `94.74` balance / `96.09` Arabic**; `choice_predict`: `1,568 → 2,142`; total live: **`13,279`**, `avg_q = 89.85`). Built opt-in 3+ player Competition Mode (`competitionEngine.js`, Lobby, fair round-robin targeting, live `🏆 Scores` drawer, End-of-Round Familiarity Report w/ Champion, Leaderboard, Most/Least Familiar Pair, Open Book, Mystery Box, Pairwise Matrix, WhatsApp summary share, Replay Round, Switch to Hangout).
16. **4-Language Support (`EN` + `AR` + `Nederlands` + `Nederlands A2`) (`13,279 / 13,279` = `100.0%`):** Translated ALL `13,279` live cards into BOTH natural spoken Dutch (`nl`) AND clear CEFR A2 Dutch (`nl_a2`) via `266` parallel `model="pro"` batches + `7`-card repair pass (`0` missing, `0` placeholder leaks). Stratified `160`-card Native Dutch Director & NT2 A2 Examiner spot-audit (`nl_naturalness = 86.28`, `fidelity = 87.30`, `nl_a2_clarity = 83.12`; `118` targeted polishes applied). Migrated 12 Dutch columns in SQLite (`data/engine_backup_pre_dutch.sqlite` saved), built lazy-loaded `docs/data/lang_nl.min.json` (`5.09 MB`) & `docs/data/lang_nl_a2.min.json` (`4.60 MB`), Dutch vibe tags in `taxonomy.json`, full 4-language UI & `I18N.nl` / `I18N.nl_a2`, and sleek topbar 4-language dropdown selector (`v13279-nl1`).
17. **Unlisted Admin Review Studio (`docs/admin-8k4p.html`) & 8-Hour Autonomous Curator (`afterten-8h-curator`):** Built unlisted Admin Question Studio (`noindex`, `docs/robots.txt`, live + deleted/archived/rejected tabs, 0–10/0–100 score filters, Firestore `admin_reviews` + live player feedback badges) and 8-hour scheduled curation automation generating fresh 4-language cards, polishing weak cards, deploying, pushing, and updating daily Drive reports (`AfterTen Report YYYY-MM-DD`).
18. **Full Human-Voice, Brevity & Anti-Repetition Overhaul (`14,605 → 11,588`, `?v=11588-clean1`):** Forensic audit of `250` real votes (`65` UP, `172` DOWN, `13` SKIP) proved length drove upvote rate (`<= 10` AR words = `84.6%` UP vs `19–22` = `80.2%` DOWN and `23+` = `100%` DOWN) and `deckEngine.js` `(quality_score - 80) * 1.1` gave bloated AI-essay waves `2.8×` weight over crisp legacy cards. Executed full Neon XHigh (`model="inherit"`) overhaul: (0) Hardened all 6 8h-scheduler scripts (`5–15` AR / `5–19` EN words, `AI_SLOP_AR_RE` regex ban, `0.74` ONNX dedupe); (1) Triaged all `171` unique pure-downvoted cards (`140` quarantined, `31` sharpened) and protected/boosted `64` upvoted gold anchors to `>= 94`; (2) Audited `1,423` tight semantic duplicate clusters (`622` LLM-confirmed duplicates archived); (3) Audited `100%` of remaining Tier 5 (`1,879` cards) + `5,433` bloated T1–T4 cards (`6,209` sharpened across all 4 languages with `0` drops, `1,086` total quarantined + mirrored to side SQLite DB); (4) Re-embedded all `6,209` rewritten cards + ran post-rewrite hard dedupe (`>= 0.80`, catching `1,309` newly-exposed twins = **`1,931` total duplicates archived**); (5) Rebalanced `deckEngine.js` & `competitionEngine.js` (`qualityFit * 0.55` + `brevityFit` bonus for `<= 15` AR words / penalty for `19+`). Global avg length plunged `14.79 → 11.34` AR words; Tier 5 plunged `16.65 → 10.88` AR words (`1,440` crisp T5 survivors)!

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
