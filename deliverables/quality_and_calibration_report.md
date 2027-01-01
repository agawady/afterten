# Quality, Calibration & Bilingual Verification Report

## 1. Executive Summary & Acceptance Gate Verification

- **Production Questions:** `11,588`
- **Raw Extracted Candidates:** `70,814` across `691` unique crawled domains
- **Production Unique Root Domains:** `255`
- **Bilingual Parity (EN + Light Modern MSA AR):** `100.0%`
- **Theme Sprinkle Split:** `29.56%` themed (`3,425`) / `70.44%` pure universal
- **Read-Aloud Conciseness (<= 28 words EN):** `100.0%`
- **Max Framing Template Share:** `2.123%` (limit <= 2.0%)
- **Min Slider Quintile Share (across all 45 quintiles):** `4.17%` (limit >= 10.0%)

### Quantitative Acceptance Gates

| Gate | Status |
| :--- | :---: |
| `production_ge_10000` | PASS |
| `bilingual_parity_100pct` | PASS |
| `all_categories_ge_1000` | FAIL |
| `core_relationships_ge_2000` | FAIL |
| `tier5_ge_1200` | PASS |
| `zero_boundary_leaks` | FAIL |
| `sprinkle_ratio_20_30pct` | PASS |
| `all_12_themes_ge_150` | PASS |
| `all_slider_quintiles_ge_10pct` | FAIL |
| `unique_domains_ge_250` | PASS |
| `max_template_le_2pct` | FAIL |
| `zero_cliche_leaks` | FAIL |
| `concise_en_ge_90pct` | PASS |
| `completed_waves_ge_2` | PASS |

## 2. Quality Scores, Arabic Naturalness & Multi-Agent Bounce-Back Proof

- Mean `quality_score`: **90.6** (min 82)
- Mean `playtest_engagement_score`: **90.22** (min 80)
- Mean `originality_score`: **85.85** (min 75)
- Mean `translation_quality_score`: **93.7** (min 85)
- Mean `arabic_naturalness_score`: **93.76** (min 85)
- Promoted after `agent_playtester` ↔ `agent_refiner` rewrite cycle: **8,616** (74.35%)
- Promoted after `agent_arabic_critic` ↔ `agent_localizer` retranslation cycle: **1,884** (16.26%)
- Boundary-tag leaks: **12** | Cliché leaks: **1** | Arabic anti-pattern leaks: **0**

## 3. Coverage Matrices (Categories, Boundary Tiers, Relationships & 12 Theme Flavors)

### Primary Categories (Min 1,000 Each)

| Primary Category | Count |
| :--- | ---: |
| `icebreaker` | 677 |
| `familiarity` | 2,597 |
| `playful_debate` | 2,032 |
| `intellectual` | 1,206 |
| `deep_bond` | 2,015 |
| `spicy_unfiltered` | 1,593 |
| `group_dynamic` | 1,468 |

### Boundary Tiers (Min 1,200 in `tier_5_no_limits`)

| Boundary Tier | Count |
| :--- | ---: |
| `tier_1_universal_safe` | 1,703 |
| `tier_2_casual_candid` | 3,611 |
| `tier_3_bold_personal` | 3,026 |
| `tier_4_spicy_deep` | 1,808 |
| `tier_5_no_limits` | 1,440 |

### Relationship Tiers (Min 2,000 for Core Tiers)

| Relationship Tier | Compatible Questions |
| :--- | ---: |
| `strangers` | 1,560 |
| `coworkers` | 2,313 |
| `new_acquaintances` | 3,201 |
| `casual_friends` | 7,204 |
| `close_friends` | 10,975 |
| `best_friends` | 9,201 |
| `couples` | 4,509 |
| `family` | 1,436 |

### Thematic Flavor Sprinkles (Min 150 Each Across 12 Flavors)

| Theme Flavor | Count |
| :--- | ---: |
| `universal` | 8,163 |
| `movies_tv` | 285 |
| `travel` | 303 |
| `tech_ai` | 260 |
| `music` | 220 |
| `food` | 285 |
| `work_ambition` | 428 |
| `sports` | 181 |
| `books_ideas` | 246 |
| `gaming` | 158 |
| `psychology` | 410 |
| `money_lifestyle` | 449 |
| `pop_culture` | 248 |

## 4. Full-Range 9-Axis Slider Quintile Distribution (Min 10% Per Quintile)

| Slider Axis | 0-20 | 21-40 | 41-60 | 61-80 | 81-100 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `score_intellectual` | 30.08% | 23.48% | 21.18% | 19.35% | 5.91% |
| `score_embarrassing` | 25.45% | 32.4% | 24.45% | 13.54% | 4.17% |
| `score_emotional_depth` | 31.43% | 21.09% | 15.09% | 18.32% | 14.07% |
| `score_sensitivity` | 30.6% | 18.91% | 16.84% | 25.55% | 8.1% |
| `score_spice_unfiltered` | 36.03% | 23.68% | 19.52% | 12.92% | 7.85% |
| `score_familiarity_req` | 27.91% | 19.21% | 18.52% | 26.49% | 7.87% |
| `score_humor_playful` | 18.54% | 15.08% | 14.02% | 26.94% | 25.42% |
| `score_controversy` | 31.33% | 25.34% | 21.14% | 16.68% | 5.51% |
| `score_energy_pace` | 5.32% | 14.18% | 24.02% | 43.56% | 12.92% |

## 5. Semantic Uniqueness, Disguised-Duplicate Audit & Pairwise Monotonicity


## 6. Wave Execution History & Rejection Funnel

| Wave ID | Mode | Focus | Status | Duration (s) |
| :--- | :--- | :--- | :--- | ---: |
| `smoke_test_wave_0` | `smoke_discovery` | `balanced_sample` | `completed` | 154.6 |
| `wave_1_deep_discovery` | `discovery` | `all_300_domains` | `completed` | 251.9 |
| `wave_2_deep_discovery` | `discovery` | `40k_candidates_350_domains` | `completed` | 532.5 |
| `wave_3_domain_expansion` | `discovery` | `400_domains_45k_candidates` | `completed` | 197.0 |
| `wave_4_45k_boost` | `discovery` | `45k_candidates_400_domains` | `completed` | 438.2 |
| `wave_5_45k_400domains` | `discovery` | `45k_candidates_400_domains` | `completed` | 179.0 |
| `wave_6_domain_and_tier5_boost` | `discovery` | `tier5_group_themes_45k` | `completed` | 443.9 |
| `wave_7_domain_breadth` | `discovery` | `350_domains_42k_raw` | `completed` | 46.3 |
| `wave_8_indie_domains` | `discovery` | `350_strict_root_domains` | `completed` | 78.3 |
| `wave_9_global_domain_surge` | `discovery` | `550_root_domains_sparse_themes` | `completed` | 71.8 |
| `wave_10_podcast_domains` | `discovery` | `200_podcast_publisher_domains` | `completed` | 317.0 |
| `claude_s1_w0_drain` | `layer_b_drain` | `drain in-flight tiers1-4 exclude_spicy` | `superseded` | 0.0 |
| `wave_11_sparse_themes_and_arabic` | `discovery` | `sparse_themes_controversy_tier5_arabic` | `completed` | 477.7 |
| `wave_12_bounty_discovery` | `discovery` | `tier5_group_controversy_sparse_themes` | `completed` | 198.9 |
| `wave_13_root_domain_headroom` | `discovery` | `650_root_domains` | `completed` | 332.0 |
| `wave_14_deep_bounty_ore` | `discovery` | `tier5_sports_music_controversy_arabic` | `completed` | 310.8 |
| `wave_15_controversy_intellectual_coworkers` | `discovery` | `controversy_intellectual_coworkers_sports` | `completed` | 189.4 |
| `wave_16_sports_t5_group_controversy` | `discovery` | `sports_t5_group_controversy` | `completed` | 484.6 |
| `wave_17_domain_and_bounty_breadth` | `discovery` | `300_prod_domains_sports_coworkers_t5` | `completed` | 103.9 |
| `wave_18_scale_to_12k_ore` | `discovery` | `12k_headroom_t5_sports_controversy_universal` | `completed` | 51.2 |
| `wave_19_icebreaker_controversy_sports` | `discovery` | `icebreaker_strangers_controversy_sports` | `completed` | 24.3 |
| `expand_group_dynamic_20261215_183403` | `expand` | `group_dynamic` | `running` | 0.0 |
| `expand_group_dynamic_20261215_183719` | `expand` | `group_dynamic` | `completed` | 174.2 |
| `wave_20_group_sports_books_controversy` | `discovery` | `group_sports_books_controversy` | `completed` | 43.5 |
| `wave_20_gap_fillers` | `discovery` | `group_dynamic_coworkers_sparse_themes_extreme_sliders` | `completed` | 170.1 |
| `wave_21_targeted_web_and_arctic` | `discovery` | `group_dynamic_coworkers_gaming_travel_music_tech_books_intellectual` | `completed` | 81.4 |
| `wave_22_home_stretch_ore` | `discovery` | `group_dynamic_t5_intellectual_controversy_coworkers_4sparse_themes` | `completed` | 68.1 |
| `wave_23_deep_vault_ore` | `discovery` | `group_dynamic_t5_intellectual_books_gaming_coworkers` | `completed` | 91.5 |
| `wave_24_deficit_lode` | `discovery` | `group_dynamic_icebreaker_strangers_t5_intellectual_gaming` | `completed` | 107.3 |
| `wave_25_home_stretch_arctic_surge` | `discovery` | `group_dynamic_icebreaker_strangers_t5_intellectual_books` | `completed` | 78.5 |
| `wave_26_mega_bounty_lode` | `discovery` | `icebreaker_strangers_group_dynamic_t5_intellectual` | `completed` | 74.2 |
| `wave_27_polite_ice_grp_t5_intel` | `discovery` | `icebreaker_strangers_group_dynamic_t5_intellectual` | `completed` | 62.2 |
| `wave_28_se_hn_targeted` | `discovery` | `icebreaker_strangers_intellectual_group_dynamic` | `completed` | 52.1 |
| `wave_29_final_deficits_lode` | `discovery` | `icebreaker_strangers_group_dynamic_t5_intellectual_only` | `completed` | 174.6 |
| `wave_30_diverse_sources_lode` | `discovery` | `icebreaker_strangers_group_dynamic_t5` | `completed` | 126.8 |
| `wave_31_pure_listicles` | `discovery` | `pure_listicles_icebreaker_strangers_group_dynamic_t5` | `completed` | 9.4 |
| `wave_t45_elite_expansion` | `elite_expansion` | `tier_4_and_non_sexual_tier_5` | `completed` | 82.0 |
| `wave_dynamic_player_names` | `dynamic_expansion` | `player_name_cards_t1_t5` | `completed` | 62.2 |
| `wave_9k_elite_topup` | `elite_topup` | `reach_9000_zero_compromise` | `completed` | 61.5 |
| `wave_9k_elite_topup_r2` | `elite_topup_r2` | `cross_9000_zero_compromise` | `completed` | 63.2 |
| `wave_10k_elite_milestone` | `elite_10k` | `reach_10000_zero_compromise` | `completed` | 81.0 |
| `wave_11k_elite_creative` | `elite_11k` | `add_1000_ultra_elite_ge92_std_and_dyn` | `completed` | 108.1 |
| `wave_13k_familiarity_dilemmas` | `elite_13k` | `predict1_familiarity_mutual_and_non_cliche_dilemmas` | `completed` | 141.5 |
| `wave_comp_choice_predict` | `comp_wave` | `have_ever_taste_social_priorities_triple_mode_choice_predict` | `running` | 0.0 |
| `auto_20261229_1150` | `auto_8h` | `locales=ar,de,en,es` | `completed` | 322.0 |
| `auto_20261229_1457` | `auto_8h` | `locales=fr,it,ja,nl` | `completed` | 323.9 |
| `auto_20261229_2257` | `auto_8h` | `locales=pt,tr,ar,de` | `completed` | 336.1 |
| `auto_20261230_0657` | `auto_8h` | `locales=en,es,fr,it` | `completed` | 342.5 |
| `auto_20261230_1457` | `auto_8h` | `locales=ja,nl,pt,tr` | `completed` | 389.3 |
| `auto_20261230_2257` | `auto_8h` | `locales=ar,de,en,es` | `completed` | 363.2 |
| `auto_20261231_0657` | `auto_8h` | `locales=fr,it,ja,nl` | `completed` | 365.7 |
| `auto_20261231_1457` | `auto_8h` | `locales=pt,tr,ar,de` | `completed` | 381.1 |

### Pipeline Status Funnel

- `archived_duplicate`: **2,942**
- `deduped`: **5,086**
- `needs_rewrite`: **1**
- `playtested`: **192**
- `production`: **11,588**
- `quarantined_silly`: **3,087**
- `refined`: **1**
- `rejected`: **23,573**
- `tagged_and_calibrated`: **32**

## 7. 50-Session Simulated Bilingual App Stress Test (25 EN + 25 AR, 40 Questions/Deck)

- **Full 40-Question Decks Delivered:** `50/50`
- **Total Boundary Leaks:** `1`
- **Total Concept-Cluster Repeats Within Deck:** `0`
- **Total Arabic Anti-Pattern Flags:** `0`
- **Overall Stress Test Verdict:** **NEEDS ATTENTION**

| # | Lang | Preset | Deck | Unique Clusters | Leaks | Avg Words | Avg Quality | Sample Question |
| -: | :---: | :--- | -: | -: | -: | -: | -: | :--- |
| 1 | `en` | Office Lunch (5 Coworkers — Tier 1 Safe) | 40 | 40 | 0 | 13.8 | 90.8 | If you could steal one small hotel luxury for your home forever, which one moves in first? |
| 2 | `en` | First-Time Strangers Mixer (Tier 1 Universal) | 40 | 40 | 0 | 13.9 | 90.6 | Leave every phone by the front door for one evening—which forgotten cozy habit bounces back fir |
| 3 | `en` | Casual Friends Movie & Travel Night (Tier 2-3 + Theme Sprinkle) | 40 | 40 | 0 | 13.8 | 92.0 | During a kitchen fire, how do you rank three friends from calmest to total panic? |
| 4 | `en` | Lively Debate & Hot-Take Dinner Party (Tier 2-3) | 40 | 40 | 0 | 13.9 | 90.9 | If your brokest friend dents the group rental car, should everyone split the bill? |
| 5 | `en` | Intellectual Salon & Curiosity Night (Tier 1-3) | 40 | 40 | 0 | 13.9 | 90.1 | Which of your choices do you suspect has zero free will behind it? |
| 6 | `en` | Group Roast & Chaos Game Night (Tier 2-4) | 40 | 40 | 0 | 14.1 | 90.0 | Who in this circle belongs in the Hall of Fame for terrible decisions—and what goes on their pl |
| 7 | `en` | 2 AM Deep Vulnerability Circle (Tier 3-4) | 40 | 40 | 0 | 13.6 | 91.4 | Are you using humor to connect, or to deflect? |
| 8 | `en` | Couples Date Night Chemistry & Honesty (Tier 2-4) | 40 | 40 | 0 | 13.9 | 93.0 | How do you disguise your jealousy in the moment so nobody notices? |
| 9 | `en` | Lifelong Best Friends — Maximum Unfiltered Mode (Tier 5) | 40 | 40 | 0 | 13.5 | 93.4 | Who is the most scandalous age-gap crush you've ever had? |
| 10 | `en` | No-Limits Late-Night Chaos & Dark Humor (Tier 4-5) | 40 | 40 | 0 | 14.1 | 93.7 | Who here cracks and checks an unlocked phone "just to turn off the alarm"? |
| 11 | `en` | Office Lunch (5 Coworkers — Tier 1 Safe) | 40 | 40 | 0 | 13.8 | 91.4 | If you woke up ten years back, what tiny clue would tip you off first? |
| 12 | `en` | First-Time Strangers Mixer (Tier 1 Universal) | 40 | 40 | 0 | 13.7 | 89.8 | If you had thirty seconds to prove you aren't dreaming right now, what's the first test you'd r |
| 13 | `en` | Casual Friends Movie & Travel Night (Tier 2-3 + Theme Sprinkle) | 40 | 40 | 0 | 14.1 | 92.7 | What is the dead giveaway that someone's 'purely platonic' friend isn't actually platonic? |
| 14 | `en` | Lively Debate & Hot-Take Dinner Party (Tier 2-3) | 40 | 40 | 0 | 13.8 | 92.0 | Is leaving your phone on Do Not Disturb all day smart or selfish? |
| 15 | `en` | Intellectual Salon & Curiosity Night (Tier 1-3) | 40 | 40 | 0 | 13.2 | 89.8 | Would you rather have total peace with yourself, or freedom to start over? |
| 16 | `en` | Group Roast & Chaos Game Night (Tier 2-4) | 40 | 40 | 0 | 14.2 | 89.8 | Who in this room falls in love way too fast, and what tiny habit gives them away? |
| 17 | `en` | 2 AM Deep Vulnerability Circle (Tier 3-4) | 40 | 40 | 0 | 13.8 | 91.6 | When did you first worry you were running out of time to settle down? |
| 18 | `en` | Couples Date Night Chemistry & Honesty (Tier 2-4) | 40 | 40 | 0 | 13.9 | 92.4 | What charming trait of your partner eventually became your biggest annoyance? |
| 19 | `en` | Lifelong Best Friends — Maximum Unfiltered Mode (Tier 5) | 40 | 40 | 0 | 13.9 | 93.8 | What scandalous thing would you do tonight if nobody could ever judge you? |
| 20 | `en` | No-Limits Late-Night Chaos & Dark Humor (Tier 4-5) | 40 | 40 | 0 | 13.6 | 93.1 | How do you tell a close friend you want to sleep together without ruining things? |

## 8. Bilingual Sample Anchor Showcase (EN + Light Modern Conversational Arabic Side-by-Side)

### Across All 5 Boundary Tiers

| Boundary Tier | English (`text_en`) | Light Modern Arabic (`text_ar`) | Scores (Q / AR-Nat) |
| :--- | :--- | :--- | :---: |
| `tier_1_universal_safe` | Do you ever eat part of the fresh bread on the way home before anyone sees it? | هل تأكل جزءاً من الخبز الطازج في الطريق للبيت قبل أن يصل؟ | 97 / 97 |
| `tier_1_universal_safe` | What scent instantly reminds you of walking into your grandparents' or an older relative's house? | ما أول رائحة تتذكرها فور دخولك بيت جدّك أو أحد أقاربك الكبار؟ | 96 / 98 |
| `tier_2_casual_candid` | How many times have actual guests touched that pricey thing you swore you were buying strictly for hosting? | كم مرة استخدم الضيوف فعلاً ذلك الشيء الثمين الذي اشتريته وأنت تحلف أنه للضيوف فقط؟ | 97 / 97 |
| `tier_2_casual_candid` | Which everyday food makes you wonder how brave or hungry its very first taster was? | أي طعام عادي يجعلك تستغرب كيف تجرّأ أول شخص في التاريخ على تجربته؟ | 96 / 98 |
| `tier_3_bold_personal` | What's one genuine strength someone here clearly has that they still refuse to fully believe about themselves? | ما الصفة الجميلة الواضحة في أحد الحاضرين والتي يرفض هو نفسه أن يصدقها تماماً؟ | 99 / 97 |
| `tier_3_bold_personal` | What is the biggest imaginary discount you ever invented out loud to protect your peace? | ما أكبر خصم خيالي ظهر فجأة في الحديث فقط لتفادي محاضرة عن التبذير؟ | 98 / 97 |
| `tier_4_spicy_deep` | What quiet moment made you respect a close friend on a completely deeper level? | ما الموقف البسيط الذي ضاعف احترامك لصديق مقرب فجأة؟ | 97 / 97 |
| `tier_4_spicy_deep` | Who would you relive one ordinary hour with, just to hear their laugh again? | مع من تتمنى أن تعيش ساعة عادية مجدداً فقط لتسمع ضحكته؟ | 96 / 98 |
| `tier_5_no_limits` | Do you believe a parent can deeply love their children while still privately wishing they had never become a parent at all? | هل يمكن لأحد الوالدين أن يحب أبناءه بعمق، ومع ذلك يتمنى في سره لو أنه لم يُنجب أصلًا؟ | 97 / 97 |
| `tier_5_no_limits` | When did a dead-serious moment hit you with unstoppable laughter so hard you had to fake a coughing fit to survive? | متى جاءتك نوبة ضحك في موقف جدي جداً، ولم تستطع كتمها فاضطررت أن تمثّل أنك تسعل؟ | 97 / 97 |

### Slider Calibration Ladders (~10, ~30, ~50, ~70, ~90)

#### `score_intellectual`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What is the most aggressively strange gift you have ever unwrapped in public? | ما أغرب هدية فتحتها أمام الناس وصدمتك بشدة؟ |
| ~30 | 30 | When did a dead-serious moment hit you with unstoppable laughter so hard you had to fake a coughing fit to survive? | متى جاءتك نوبة ضحك في موقف جدي جداً، ولم تستطع كتمها فاضطررت أن تمثّل أنك تسعل؟ |
| ~50 | 50 | If you could go back to before your very first job, would you stop yourself from taking it? | لو رجعت بالزمن قبل أول وظيفة في حياتك، هل كنت ستمنع نفسك من قبولها؟ |
| ~70 | 70 | If future historians found one item from your kitchen, which would confuse them most? | لو وجد علماء المستقبل غرضاً واحداً من مطبخك، أي قطعة سيخطئون في فهمها بطريقة مضحكة؟ |
| ~90 | 90 | Do you think extreme altruism is genuine empathy, or secretly just ego wearing a halo? | هل تظن أن الإيثار الزائد تعاطف حقيقي، أم مجرد غرور يبحث عن المدح بصمت؟ |

#### `score_embarrassing`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | How many songs do you actually need to know before you're allowed to wear the band's merch? | كم أغنية يجب أن تحفظها لفرقة موسيقية قبل أن يحق لك ارتداء تيشيرت يحمل شعارها؟ |
| ~30 | 30 | When do you actually earn the right to text "I'm on my way"? | متى يحق لك فعلاً أن ترسل «أنا في الطريق»؟ |
| ~50 | 50 | What's the sketchiest paycheck you've ever been offered? | ما أكثر عرض مالي مشبوه تلقّيته في حياتك؟ |
| ~70 | 70 | What is the most humiliating or ridiculous thing you have ever done for free food? | ما أكثر شيء مهين أو سخيف فعلته في حياتك من أجل وجبة مجانية؟ |
| ~90 | 90 | What's the dumbest thing performance anxiety ever made you do right before sleeping with someone new? | ما أغبى تصرف فعلته بسبب التوتر قبل أن تنام مع شخص جديد بلحظات؟ |

#### `score_emotional_depth`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Do you ever eat part of the fresh bread on the way home before anyone sees it? | هل تأكل جزءاً من الخبز الطازج في الطريق للبيت قبل أن يصل؟ |
| ~30 | 30 | Confess your signature move for looking deeply productive while your brain is completely offline? | اعتراف سريع: ما الحركة المعتمدة لإظهار أقصى درجات الإنتاجية بينما الذهن في إجازة كاملة؟ |
| ~50 | 50 | What's the absolute biggest trainwreck relationship you've ever had to watch a friend endure? | ما أسوأ علاقة كارثية شاهدت صديقاً لك يتعذب فيها ويصبر عليها؟ |
| ~70 | 70 | Be honest: do you actually enjoy spending time with your parents? | بصراحة: هل تستمتع فعلاً بقضاء الوقت مع والديك؟ |
| ~90 | 90 | What do you actually need from the people around you right now? | ما الذي تحتاجه فعلاً من الناس حولك في هذه الفترة؟ |

#### `score_sensitivity`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Which ridiculous free favor do people shamelessly expect just because of your job? | ما الخدمة المجانية السخيفة التي يطلبها الناس منك بلا خجل بسبب وظيفتك فقط؟ |
| ~30 | 30 | Confess your signature move for looking deeply productive while your brain is completely offline? | اعتراف سريع: ما الحركة المعتمدة لإظهار أقصى درجات الإنتاجية بينما الذهن في إجازة كاملة؟ |
| ~50 | 50 | What kind of compliment makes someone change the subject immediately because they still can't quite believe it? | أي نوع من المديح يجعل الشخص يغيّر الموضوع فوراً لأنه يصعب تصديقه فعلاً؟ |
| ~70 | 70 | Would you sacrifice your house deposit to bail out a family member's debts? | هل تضحي بمقدم بيتك لتنقذ فرداً من عائلتك من ديونه؟ |
| ~90 | 90 | How do you explain a personal crisis that your culture completely dismisses? | كيف تشرح أزمة شخصية لا يعترف بها مجتمعنا ولا يأخذها بجدية؟ |

#### `score_spice_unfiltered`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Live next door to your family, or far away with free first-class flights to visit? | هل تفضّل السكن بجوار أهلك، أم بعيداً برحلات درجة أولى مجانية لزيارتهم؟ |
| ~30 | 30 | Which family member would leak your biggest secret before you even pulled out of the driveway? | من في عائلتك سيفشي أكبر سر لك قبل أن تخرج من باب البيت حتى؟ |
| ~50 | 50 | When did you last ghost your best friends for a new relationship? | متى اختفيت تماماً عن أعز أصدقائك بسبب علاقة جديدة؟ |
| ~70 | 70 | How would you go about seducing an exact clone of yourself? | كيف ستغوي نسخة مطابقة تماماً من نفسك؟ |
| ~90 | 90 | What wild thing would you try with a stranger but never ask a partner? | ما الشيء الجريء الذي تجرّبه مع غريب ولا تطلبه من شريكك؟ |

#### `score_familiarity_req`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What is the pettiest or most ruthless betrayal you have ever pulled off in a game with friends? | ما أتفه أو أقسى خيانة نفّذتها يوماً في لعبة مع أصدقائك؟ |
| ~30 | 30 | Who arrives early, and who texts "on my way!" while still getting dressed? | من يصل مبكراً، ومن يرسل «أنا في الطريق» وهو لم يجهز بعد؟ |
| ~50 | 50 | Would you sacrifice your house deposit to bail out a family member's debts? | هل تضحي بمقدم بيتك لتنقذ فرداً من عائلتك من ديونه؟ |
| ~70 | 70 | Do you believe a parent can deeply love their children while still privately wishing they had never become a parent at all? | هل يمكن لأحد الوالدين أن يحب أبناءه بعمق، ومع ذلك يتمنى في سره لو أنه لم يُنجب أصلًا؟ |
| ~90 | 90 | Be honest: do your parents actually respect the life you have built? | بصراحة: هل يحترم والداك فعلاً الحياة التي بنيتها لنفسك؟ |

#### `score_humor_playful`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What truth about life or the universe do you genuinely hope science never proves? | ما الحقيقة عن الحياة أو الكون التي تتمنى من قلبك ألا يثبتها العلم أبداً؟ |
| ~30 | 30 | What piece of advice sounded completely useless at first, but turned out to be gold? | ما النصيحة التي بدت لك كلاماً فارغاً في البداية ثم اتضح أنها من ذهب؟ |
| ~50 | 50 | What last-minute invitation gets an instant yes, even in your pajamas? | ما الدعوة المفاجئة التي توافق عليها حتى لو لبست بيجامتك؟ |
| ~70 | 70 | What song did you despise on first listen that somehow wormed its way into your regular rotation? | ما الأغنية التي لم تطقها من أول مرة ثم صارت فجأة من أغانيك اليومية؟ |
| ~90 | 90 | What completely ridiculous conspiracy theory could you start tomorrow and actually get people to believe? | ما نظرية المؤامرة السخيفة التي يمكنك إطلاقها غداً وتقنع الناس بتصديقها فعلاً؟ |

#### `score_controversy`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What book left you staring at the ceiling for hours after finishing it? | ما الكتاب الذي تركك تحدق في السقف لساعات بعد أن أنهيته؟ |
| ~30 | 30 | What is a terrible song that is only saved by one elite thirty-second bridge? | ما الأغنية السيئة التي لا ينقذها إلا مقطع عبقري مدته ثلاثون ثانية فقط؟ |
| ~50 | 50 | In every group plan, who pitches it, who hypes it, and who bails last minute? | في كل طلعة، من يقترحها، من يحمّسنا، ومن يعتذر آخر لحظة؟ |
| ~70 | 70 | What totally normal hobby gets instantly ruined by its most insufferable fans? | ما الهواية العادية التي يفسدها فوراً جمهورها المزعج والمتصنع؟ |
| ~90 | 90 | Would you take a miracle medical cure knowing it was developed through deeply unethical human experiments? | هل تأخذ علاجاً خارقاً وأنت تعرف أنهم طوّروه بتجارب بشرية غير أخلاقية؟ |

#### `score_energy_pace`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What part of being human makes you doubt we are really just meat and brain chemistry? | ما الشيء فينا كبشر الذي يجعلك تشعر أننا أكثر من مجرد جسد وتفاعلات في الدماغ؟ |
| ~30 | 30 | What quiet moment made you respect a close friend on a completely deeper level? | ما الموقف البسيط الذي ضاعف احترامك لصديق مقرب فجأة؟ |
| ~50 | 50 | What burning question would you ask the person who lived in your house before you moved in? | ما أول سؤال تتمنى لو تسأله للشخص الذي سكن بيتك قبلك؟ |
| ~70 | 70 | Be honest about the drafts folder: what fiery message or resignation note almost broke loose? | جولة صريحة داخل المسودات: ما أقسى رسالة عمل أو استقالة وصلت لحافة الإرسال ثم توقفت؟ |
| ~90 | 90 | If we had to play werewolf right now, who at this table is getting voted out first? | لو لعبنا لعبة «المستذئب» الآن، من أول شخص على هذه الطاولة سنصوّت لإخراجه؟ |
