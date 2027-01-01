# Question Generation, Deduplication & Quality Gates Guide

> This is the authoritative engineering and editorial specification for generating, vetting, deduplicating, polishing, quarantining, and shipping **AfterTen (`بعد العاشرة`)** questions. Every future wave MUST follow these gates with zero shortcuts.

---

## 1. End-to-End 6-Stage Pipeline (Proven in Production)

Reference production scripts in `scripts/` (most recent gold-standard set):
- Blueprint: [`scripts/t10k_blueprint.py`](scripts/t10k_blueprint.py)
- Generation workflow (`model="pro"`): [`scripts/wf_generate_10k_elite.py`](scripts/wf_generate_10k_elite.py)
- Hygiene + Dual-Corpus ONNX dedupe: [`scripts/dedupe_and_filter_10k.py`](scripts/dedupe_and_filter_10k.py)
- Strict `>= 91/100` Pro critique gate: [`scripts/wf_critique_10k_elite.py`](scripts/wf_critique_10k_elite.py)
- Safe SQLite apply + second-pass dedupe: [`scripts/apply_10k_topup.py`](scripts/apply_10k_topup.py)
- Full-DB deep silly audit (2-stage): [`scripts/wf_silly_audit_stage1.py`](scripts/wf_silly_audit_stage1.py), [`scripts/wf_silly_audit_stage2.py`](scripts/wf_silly_audit_stage2.py), [`scripts/apply_silly_quarantine.py`](scripts/apply_silly_quarantine.py)

```text
[1] Micro-Themed Blueprint (distinct non-overlapping topics, ~40 cards/batch)
       │
       ▼
[2] Parallel Generation via run_workflow (model="pro", resumable JSON per batch)
       │
       ▼
[3] Deterministic Hygiene & Schema Gate
    • filters.py: validate_record_for_production()
    • No pointing in non-dynamic cards / exact {p1},{p2},{p3} parity in dynamic cards
    • Zero gross/gore/self-harm/slur, zero gender-locking, zero "none" leaks
    • Template opening stem cap
       │
       ▼
[4] Dual-Corpus ONNX Semantic Deduplication (BAAI/bge-small-en-v1.5, cosine < 0.74)
    • Against ALL live `status='production'` cards (11,588+)
    • Against ALL `status='quarantined_silly'` cards (3,087+)  <-- prevents recycling junk!
    • Against accepted cards inside the same batch (intra-batch)
       │
       ▼
[5] Ruthless Senior Editorial + Spoken Arabic Critique (model="pro", >= 91/100)
    • APPROVE / POLISH / REJECT (expect 15–35% ruthless rejection!)
    • Enforces 7 Anti-Silly Rules + Effortless Spoken Light MSA
       │
       ▼
[6] Backup SQLite → Second-Pass ONNX Re-Dedupe (< 0.78) → Insert → Rebuild FTS/Clusters
    → export_all_deliverables() → build_web_data.py → bump ?v= → test_deck_randomization.mjs
    → Firebase deploy → GitHub push → Live browser verification
```

---

## 2. Database Schema & Controlled Vocabularies

Single source of truth for enums: [`src/question_engine/config.py`](src/question_engine/config.py).
Single source of truth for schema: [`src/question_engine/db.py`](src/question_engine/db.py).

### Key Columns in `questions`
- **4-Language Content (100% parity required):**
  - `text_en` (MUST end with `?`, **hard gate: 5–19 crisp spoken words**, sweet spot 7–15) & `text_ar` (**hard gate: 5–15 spoken Arabic words**, sweet spot 7–13)
  - `text_nl` (natural spoken 10 PM Dutch, `je/jij`) & `text_nl_a2` (clear CEFR A2 Dutch)
  - `follow_up_*` (MUST push deeper or flip the lens — never rephrase the main card!)
  - `twist_variant_*` (playable game-night modifier)
- **Unified Multi-Mode Player-Name & Secret-Vote Extension (single row, zero duplicates!):**
  - `dynamic_mode`: `""` | `"predict1"` | `"vs2"` | `"spotlight2"` | `"rank3"`
  - `dynamic_text_en` & `dynamic_text_ar` (see Section 7)
  - `choice_prompt_en` & `choice_prompt_ar` (`{p1}`-only interactive **Guess My Choice** prompt)
  - `choice_options_en` & `choice_options_ar` (JSON array of `2–4` matched, mutually exclusive, punchy options — zero filler, zero placeholders inside options!)
- **Structural Enums:**
  - `primary_category`: `icebreaker`, `familiarity`, `playful_debate`, `intellectual`, `deep_bond`, `spicy_unfiltered`, `group_dynamic` *(NEVER `icebreaker` on T4/T5)*
  - `boundary_tier`: `tier_1_universal_safe`, `tier_2_casual_candid`, `tier_3_bold_personal`, `tier_4_spicy_deep`, `tier_5_no_limits`
  - `answer_mechanic`: `story`, `confession`, `hot_take`, `hypothetical`, `prediction`, `ranking`, `perception_check`, `philosophy`
  - `theme_flavors`: `universal`, `movies_tv`, `travel`, `tech_ai`, `music`, `food`, `work_ambition`, `sports`, `books_ideas`, `gaming`, `psychology`, `money_lifestyle`, `pop_culture`
  - `is_theme_sprinkle`: **MUST match `theme_flavors`!** If `false`, `universal` MUST be present; if `true`, `universal` cannot be the sole flavor.
- **9 Continuous Mood Sliders (integers `0..100`):**
  `score_intellectual`, `score_embarrassing`, `score_emotional_depth`, `score_sensitivity`, `score_spice_unfiltered`, `score_familiarity_req`, `score_humor_playful`, `score_controversy`, `score_energy_pace`
- **Boundary Purity Invariants (enforced by `filters.py`):**
  - **T1 (`tier_1_universal_safe`):** NO `no_limits`, `spicy_adult`, `taboo`, `dark_humor`, `inner_circle_only`, `highly_sensitive`. `score_spice_unfiltered <= 25`, `score_sensitivity <= 35`.
  - **T2 (`tier_2_casual_candid`):** NO `no_limits`, `spicy_adult`, `taboo`, `dark_humor`. `score_spice_unfiltered <= 45`.
  - **T3 (`tier_3_bold_personal`):** NO `no_limits`, `coworker_friendly`, `safe_for_anyone`.
  - **T4 (`tier_4_spicy_deep`):** NO `no_limits`, `safe_for_anyone`, `coworker_friendly`, `zero_awkwardness`, `cool_casual`; NO `strangers` or `coworkers` in `relationship_tiers`.
  - **T5 (`tier_5_no_limits`):** MUST include `no_limits` in `vibe_tags` AND `score_spice_unfiltered >= 65`; NO safe tags, NO `strangers`/`coworkers`.
- **Lifecycle Status Values:**
  `production` (live in app), `quarantined_silly` (2,000 purged off-vibe cards, also mirrored in `data/quarantined_silly_questions.sqlite`), `rejected`, `archived_duplicate`.

---

## 3. Hard Quality Score Gates (New Waves)

Every newly generated card promoted into `production` MUST pass **all five** independent `model="pro"` editor scores:

| Score Axis | Minimum Bar (New Elite Waves) | Typical Survivor Avg |
| :--- | :---: | :---: |
| `quality_score` | **`>= 91`** *(legacy floor: 82)* | `93.4–94.2` |
| `playtest_engagement_score` | **`>= 89`** *(legacy floor: 80)* | `92+` |
| `originality_score` | **`>= 87`** *(legacy floor: 75)* | `89+` |
| `translation_quality_score` | **`>= 93`** *(legacy floor: 85)* | `95+` |
| `arabic_naturalness_score` | **`>= 93`** *(legacy floor: 85)* | `95+` |

*(Do NOT artificially pass cards below threshold to hit a round target number. If a batch fails the bar, reject it and generate fresher micro-themes.)*

---

## 4. The 7 Anti-Silly / Real-Hangout Rules

Before approving any card, picture **4–6 smart normal adult friends sitting in a cafe or living room at 10 PM**. Reject immediately if it triggers ANY of these 7 failure modes (all derived from our 2,000-card purge):

1. **`cringe_weird_filler`:** Forced-weird WikiHow randomness with no real story or laugh.
   - ❌ *"How would the dynamic in this room shift if we were all holding hands right now?"*
   - ❌ *"If you woke up tomorrow as a full-blown Muppet, what is your very first move?"*
2. **`reddit_meme_or_us_niche`:** AskReddit / TikTok / US-only tropes that die face-to-face.
   - ❌ *"What's the funniest 'we definitely did not grow up in the same tax bracket' moment?"*
   - ❌ *"Which absurd tipping prompt finally broke your brain?"*
   - ❌ HOA, prom, frat/sorority, DMV, US-only retail memes.
3. **`loaded_or_unrelatable`:** Narrow, accusatory, or cartoon-villain premises where ~80% of normal people say *"never happened to me."*
   - ❌ *"What's the pettiest way you've punished a friend who flaked on plans at the last second?"*
   - ❌ *"When did a tiny crumb of authority make you secretly enjoy watching someone sweat for your approval?"*
   - ✅ Reframed: *"Have you ever secretly enjoyed having a small edge or power over someone who usually looks down on you—even for a minute?"*
4. **`boring_hr_or_flat`:** Corporate HR Zoom icebreakers, dry StackExchange etiquette advice, HackerNews coder trivia, ESL drills, flat dead-air yes/no questions.
   - ❌ *"What is the absolute most cursed, unmaintainable codebase you have ever encountered?"*
   - ❌ *"Which single emoji best represents your current chaotic era of life?"*
5. **`awkward_room_killer`:** Class/money-shaming, body-shaming, creepy, preachy, or pointlessly intrusive prompts with no warmth, wit, or real depth.
6. **`lost_in_arabic_translation`:** English puns, idioms, or metaphors that collapse into stiff, bizarre, or heavy literary Arabic.
7. **`low_effort_or_gross_shock`:** Juvenile gross-out shock bait (`rats vs bedbugs`, `jelly in shoes`, `hair made of teeth`, body fluids, gore, self-harm).

---

## 5. Effortless Spoken Light Modern Standard Arabic (`الفصحى الخفيفة العصرية`)

Arabic MUST sound like **real educated friends talking aloud across Cairo, Riyadh, Amman, Beirut, Dubai, Tunis, and Casablanca at 11 PM** — crisp, warm, natural in one breath.

- **Hard Banned Calques (`filters.py` rejects automatically):**
  `في نهاية المطاف`, `هل سبق لك أن قمت ب`, `قمت بارتكاب`, `في حال أتيحت لك الفرصة ل`, `لو كان بإمكانك أن تقوم ب`, `الشخص المتواجد في هذه الغرفة`, `بشكل فوري إلى حد ما`, `ما هو أكثر شيء يثير لديك شعور`
- **Hard Banned Archaic/Textbook Words (`filters.py` rejects automatically):**
  `يؤرقك`, `ينتابك`, `يعتريك`, `محض`, `بيد أن`, `ناهيك عن`, `إزاء`, `جلّ`, `حريّ`, `لعمري`, `غضون`, `البتة`, `برمته`, `شأنه`
- **Never Translate English Metaphors Literally (Real Before/After Fixes):**
  - ❌ `...حتى كشفت لك الحياة البنود الصغيرة المكتوبة في الهامش؟` (*"handed you the fine print"*)
    ✅ `من الشخص الذي كنت تظن أن حبه لك بلا شروط، ثم اكتشفت مع الوقت أن له شروطاً خفية؟`
  - ❌ `...فأطفأت فوراً رغبتك في تمنّي الخير له والوقوف في صفه؟` (*"switched off your urge to root for them"*)
    ✅ `ما الجملة التي قالها شخص كنت تحبه، بهدوء ودون صراخ، وجعلتك تتوقف فجأة عن تمنّي الخير له؟`
  - ❌ `...إلى زيارة متحف مهذب لا يشبهك؟` (*"visiting a polite museum"*)
    ✅ `...إلى زيارة رسمية تشعر فيها بالغربة؟`
  - ❌ `...وتركت زاوية عنيدة في عقلك ما زالت تنتظر جزءاً ثانياً؟` (*"waiting for a sequel"*)
    ✅ `أي قصة انتهت فجأة دون وداع واضح، فبقي جزء منك حتى الآن ينتظر أن تعود وتكتمل؟`
- **Hard Brevity & Anti-AI-Essay Gate (Proven by 250 Real Votes: `<= 10w` = `84.6%` UP vs `19–22w` = `80.2%` DOWN, `23+w` = `100%` DOWN):**
  - **Word Limits (enforced programmatically in `auto_cycle_dedupe.py` & `auto_cycle_apply.py`):** `text_ar` MUST be **5–15 words** (sweet spot 7–13); `text_en` MUST be **5–19 words**.
  - **Banned AI-Essay Structures (`AI_SLOP_AR_RE`):** NEVER open with sociology-essay framing (`حين ... كم من ... وكم منه`, `عندما ...`, `في عالم ...`, `بعد الثلاثين، ...`, `على مائدة ...`, `المشجعون ...`, `يتعاطف الناس ...`), NEVER use semicolons `؛`, parenthetical em-dash lists `— ... —`, colon-metaphor preambles (`...: أي ...؟`), or `>= 2` commas in a single question. One crisp breath!
- **Gender-Neutral & Inclusive:** Keep EN, AR, NL, and NL A2 gender-neutral (no `your wife/husband`, no `كيف ستشعرين`, no `هل سبق لكِ`).
- **Zero Untranslated English Leakage:** Avoid 3+ Latin words inside Arabic fields; zero escaped `\"` or literal `"none"` / `"لا يوجد"`.

---

## 6. Tier 5 Diversity Standard (Not Just Sex!)

`tier_5_no_limits` means **unfiltered, high-heat adult honesty** — NOT exclusively bedroom questions. Keep balancing Tier 5 across these **12 non-sexual pillars** alongside classy adult cards:
1. Dark humor & gallows wit *(zero gore)*
2. Ruthless moral dilemmas & impossible trade-offs
3. Money, greed, power & the price of integrity
4. Brutal honesty & ego-checks *(relatable, not cartoon-villainy)*
5. Social & cultural taboos / unspoken polite lies
6. Betrayal, grudges & secret resentment
7. Double lives, deception & buried secrets
8. Existential dread, aging, mortality & regret *(zero suicide ideation)*
9. Family dysfunction & inherited baggage
10. Friendship breakups & outgrowing people
11. Chaotic unfiltered hypotheticals *(truth serum, lawless 24h, phone leaks)*
12. Status, envy & modern hypocrisy

---

## 7. Dynamic Player-Name Card Specification (`predict1`, `vs2`, `spotlight2`, `rank3`)

When `playerNamesMode` is ON (default ON) and the room has enough players, `deckEngine.js` automatically mixes ~20% dynamic cards at **2 players** (`predict1` only) and ~25% at **3+ players** (spaced apart — never back-to-back!). Turning `playerNamesMode` OFF hides ALL dynamic cards across every category.

| `dynamic_mode` | Min Players | Required Placeholders (EXACT lowercase) | Arabic Typography |
| :--- | :---: | :--- | :--- |
| `predict1` | **2** | `{p1}` ONLY in BOTH EN & AR (**NO `{p2}`, NO `{p3}`**) | Keep gender-neutral so any name (`حسن`, `سارة`) fits |
| `vs2` | **3** | `{p1}` and `{p2}` in BOTH EN & AR (NO `{p3}`) | Write `و{p2}` with NO space after `و` |
| `spotlight2` | **3** | `{p1}` and `{p2}` in BOTH EN & AR (NO `{p3}`) | Keep gender-neutral so any name fits |
| `rank3` | **4** | `{p1}`, `{p2}`, `{p3}` in BOTH EN & AR | Write `و{p2} و{p3}` with NO space after `و` |
| `choice_predict` *(unified column set)* | **2** | `{p1}` ONLY in `choice_prompt_en/ar`; `2–4` matched options in `choice_options_en/ar` with ZERO placeholders & ZERO lazy filler | Keep gender-neutral; secret-voted via Firestore `rooms/{code}/choiceVotes` with simultaneous auto-reveal |

- **Weighted Runtime Mode Selection (`resolveCardRenderMode()`):** On triple-mode cards (`choice_predict` + `dynamic` + `standard`), `deckEngine.js` weights `choice_predict` at **`72%`**, `dynamic` at **`22%`**, and `standard` at **`6%`** so interactive cards stay lively and visible without duplicating database rows!

- **Standalone Fallbacks Required:** `text_en`, `text_ar`, `follow_up_en/ar`, and `twist_variant_en/ar` MUST contain **ZERO** `{p1}`/`{p2}`/`{p3}` placeholders.
- **UI Safety:** Always render player names via `document.createTextNode` + `<span class="player-name-pill">` (NEVER `innerHTML`).
- **Sync:** Host generates `activeCardNames` deterministically via `pickCardPlayerNames()`, writes it to Firestore, and every guest renders those exact names in real time.

---

## 8. Ship Checklist (After Any Question Wave or Audit)

1. Back up `data/engine.sqlite` → `data/engine_backup_pre_<tag>.sqlite`.
2. Insert/update rows cleanly, save ONNX embeddings (`EmbeddingEngine.save_embeddings`), run `db.rebuild_all_fts_and_clusters()`.
3. Assert invariants: `json_leaks=0`, `none_leaks=0`, `esc_quote_leaks=0`, `broken_placeholders=0`, `cliche_leaks=0`, `arabic_antipattern_leaks=0`.
4. Run `export_all_deliverables(Database(DEFAULT_DB_PATH))` and `& ".\.venv\Scripts\python.exe" scripts\build_web_data.py`.
5. Bump `?v=<count>-<tag>` in `docs/js/app.js` for `questions.min.json` and `taxonomy.json`.
6. Run `node scripts\test_deck_randomization.mjs` — confirm ALL 5 test groups pass.
7. Deploy: `firebase.cmd deploy --only hosting --project afterten-app`.
8. Commit & push (`src/`, `scripts/`, `docs/`, `deliverables/`, `*.md` — keep `/data/` untracked!) to `origin main`.
9. Verify live on `https://afterten.web.app/`: `#heroBadge` exact count, `HTTP 200` + `Cache-Control: no-cache`, `0` console errors, `0` HTTP `>= 400` errors.
