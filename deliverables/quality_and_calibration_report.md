# Quality, Calibration & Bilingual Verification Report

## 1. Executive Summary & Acceptance Gate Verification

- **Production Questions:** `9,947`
- **Raw Extracted Candidates:** `70,814` across `691` unique crawled domains
- **Production Unique Root Domains:** `273`
- **Bilingual Parity (EN + Light Modern MSA AR):** `100.0%`
- **Theme Sprinkle Split:** `29.23%` themed (`2,908`) / `70.77%` pure universal
- **Read-Aloud Conciseness (<= 28 words EN):** `100.0%`
- **Max Framing Template Share:** `4.564%` (limit <= 2.0%)
- **Min Slider Quintile Share (across all 45 quintiles):** `3.95%` (limit >= 10.0%)

### Quantitative Acceptance Gates

| Gate | Status |
| :--- | :---: |
| `production_ge_10000` | FAIL |
| `bilingual_parity_100pct` | PASS |
| `all_categories_ge_1000` | FAIL |
| `core_relationships_ge_2000` | FAIL |
| `tier5_ge_1200` | FAIL |
| `zero_boundary_leaks` | FAIL |
| `sprinkle_ratio_20_30pct` | PASS |
| `all_12_themes_ge_150` | PASS |
| `all_slider_quintiles_ge_10pct` | FAIL |
| `unique_domains_ge_250` | PASS |
| `max_template_le_2pct` | FAIL |
| `zero_cliche_leaks` | PASS |
| `concise_en_ge_90pct` | PASS |
| `completed_waves_ge_2` | PASS |

## 2. Quality Scores, Arabic Naturalness & Multi-Agent Bounce-Back Proof

- Mean `quality_score`: **86.84** (min 82)
- Mean `playtest_engagement_score`: **86.59** (min 80)
- Mean `originality_score`: **81.23** (min 75)
- Mean `translation_quality_score`: **91.76** (min 85)
- Mean `arabic_naturalness_score`: **91.05** (min 85)
- Promoted after `agent_playtester` ↔ `agent_refiner` rewrite cycle: **3,669** (36.89%)
- Promoted after `agent_arabic_critic` ↔ `agent_localizer` retranslation cycle: **2,845** (28.6%)
- Boundary-tag leaks: **24** | Cliché leaks: **0** | Arabic anti-pattern leaks: **0**

## 3. Coverage Matrices (Categories, Boundary Tiers, Relationships & 12 Theme Flavors)

### Primary Categories (Min 1,000 Each)

| Primary Category | Count |
| :--- | ---: |
| `icebreaker` | 623 |
| `familiarity` | 2,630 |
| `playful_debate` | 2,227 |
| `intellectual` | 896 |
| `deep_bond` | 1,569 |
| `spicy_unfiltered` | 1,270 |
| `group_dynamic` | 732 |

### Boundary Tiers (Min 1,200 in `tier_5_no_limits`)

| Boundary Tier | Count |
| :--- | ---: |
| `tier_1_universal_safe` | 1,295 |
| `tier_2_casual_candid` | 3,814 |
| `tier_3_bold_personal` | 2,945 |
| `tier_4_spicy_deep` | 986 |
| `tier_5_no_limits` | 907 |

### Relationship Tiers (Min 2,000 for Core Tiers)

| Relationship Tier | Compatible Questions |
| :--- | ---: |
| `strangers` | 1,285 |
| `coworkers` | 2,341 |
| `new_acquaintances` | 2,295 |
| `casual_friends` | 6,809 |
| `close_friends` | 9,423 |
| `best_friends` | 6,400 |
| `couples` | 1,248 |
| `family` | 875 |

### Thematic Flavor Sprinkles (Min 150 Each Across 12 Flavors)

| Theme Flavor | Count |
| :--- | ---: |
| `universal` | 7,039 |
| `movies_tv` | 225 |
| `travel` | 206 |
| `tech_ai` | 211 |
| `music` | 178 |
| `food` | 254 |
| `work_ambition` | 536 |
| `sports` | 152 |
| `books_ideas` | 154 |
| `gaming` | 151 |
| `psychology` | 337 |
| `money_lifestyle` | 303 |
| `pop_culture` | 275 |

## 4. Full-Range 9-Axis Slider Quintile Distribution (Min 10% Per Quintile)

| Slider Axis | 0-20 | 21-40 | 41-60 | 61-80 | 81-100 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `score_intellectual` | 45.99% | 24.94% | 15.6% | 9.51% | 3.95% |
| `score_embarrassing` | 29.27% | 26.59% | 20.56% | 15.34% | 8.24% |
| `score_emotional_depth` | 41.71% | 24.21% | 13.91% | 11.9% | 8.26% |
| `score_sensitivity` | 30.61% | 22.32% | 16.31% | 20.58% | 10.18% |
| `score_spice_unfiltered` | 41.88% | 25.73% | 13.9% | 9.03% | 9.46% |
| `score_familiarity_req` | 33.33% | 19.77% | 15.91% | 20.06% | 10.93% |
| `score_humor_playful` | 15.43% | 11.46% | 14.18% | 32.26% | 26.67% |
| `score_controversy` | 40.38% | 26.23% | 17.04% | 10.74% | 5.61% |
| `score_energy_pace` | 7.69% | 12.57% | 21.67% | 46.89% | 11.18% |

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

### Pipeline Status Funnel

- `archived_duplicate`: **1,011**
- `deduped`: **5,086**
- `needs_rewrite`: **1**
- `playtested`: **192**
- `production`: **9,947**
- `refined`: **1**
- `rejected`: **23,573**
- `tagged_and_calibrated`: **32**

## 7. 50-Session Simulated Bilingual App Stress Test (25 EN + 25 AR, 40 Questions/Deck)

- **Full 40-Question Decks Delivered:** `50/50`
- **Total Boundary Leaks:** `0`
- **Total Concept-Cluster Repeats Within Deck:** `0`
- **Total Arabic Anti-Pattern Flags:** `0`
- **Overall Stress Test Verdict:** **PASS**

| # | Lang | Preset | Deck | Unique Clusters | Leaks | Avg Words | Avg Quality | Sample Question |
| -: | :---: | :--- | -: | -: | -: | -: | -: | :--- |
| 1 | `en` | Office Lunch (5 Coworkers — Tier 1 Safe) | 40 | 40 | 0 | 15.2 | 87.6 | At what exact headcount does a party stop being fun and start draining your soul? |
| 2 | `en` | First-Time Strangers Mixer (Tier 1 Universal) | 40 | 40 | 0 | 14.9 | 86.6 | If an exact clone of you with a completely opposite personality existed, what would they be lik |
| 3 | `en` | Casual Friends Movie & Travel Night (Tier 2-3 + Theme Sprinkle) | 40 | 40 | 0 | 14.8 | 86.9 | Would you rather have skin that changes color with your emotions or a daily tattoo of yesterday |
| 4 | `en` | Lively Debate & Hot-Take Dinner Party (Tier 2-3) | 40 | 40 | 0 | 14.9 | 86.5 | Which unspoken social rule would you shatter instantly if there were zero consequences? |
| 5 | `en` | Intellectual Salon & Curiosity Night (Tier 1-3) | 40 | 40 | 0 | 15.2 | 87.5 | Which of your choices do you suspect has zero free will behind it? |
| 6 | `en` | Group Roast & Chaos Game Night (Tier 2-4) | 40 | 40 | 0 | 14.5 | 87.7 | Who in this circle belongs in the Hall of Fame for terrible decisions—and what goes on their pl |
| 7 | `en` | 2 AM Deep Vulnerability Circle (Tier 3-4) | 40 | 40 | 0 | 14.1 | 90.0 | Are you using humor to connect, or to deflect? |
| 8 | `en` | Couples Date Night Chemistry & Honesty (Tier 2-4) | 40 | 40 | 0 | 14.3 | 87.0 | When an on-and-off situationship finally ghosts for good, is the first hit relief or withdrawal |
| 9 | `en` | Lifelong Best Friends — Maximum Unfiltered Mode (Tier 5) | 40 | 40 | 0 | 15.0 | 87.5 | If two couples who are close friends agreed to a swap, what's the number one rule to prevent a  |
| 10 | `en` | No-Limits Late-Night Chaos & Dark Humor (Tier 4-5) | 40 | 40 | 0 | 15.1 | 87.0 | For how much cash would you sell your worn-out clothes to online fetish buyers? |
| 11 | `en` | Office Lunch (5 Coworkers — Tier 1 Safe) | 40 | 40 | 0 | 15.1 | 87.2 | If your superpower was based entirely on the specific culture of where you grew up, what would  |
| 12 | `en` | First-Time Strangers Mixer (Tier 1 Universal) | 40 | 40 | 0 | 15.7 | 86.3 | Which daily habit do you swear actually keeps you young, and which wellness trend is total snak |
| 13 | `en` | Casual Friends Movie & Travel Night (Tier 2-3 + Theme Sprinkle) | 40 | 40 | 0 | 14.8 | 86.9 | In a real emergency, do you actually step up, freeze completely, or bolt, and what crisis prove |
| 14 | `en` | Lively Debate & Hot-Take Dinner Party (Tier 2-3) | 40 | 40 | 0 | 14.8 | 87.0 | When is it genuinely justified to demand an engagement ring back after a breakup? |
| 15 | `en` | Intellectual Salon & Curiosity Night (Tier 1-3) | 40 | 40 | 0 | 14.6 | 86.5 | What does the word 'physical' actually mean when people use it to dismiss spiritual ideas? |
| 16 | `en` | Group Roast & Chaos Game Night (Tier 2-4) | 40 | 40 | 0 | 15.1 | 86.8 | What tiny habit of the person sitting directly next to you drives you insane? |
| 17 | `en` | 2 AM Deep Vulnerability Circle (Tier 3-4) | 40 | 40 | 0 | 14.4 | 89.3 | Who in your life do you still owe a real apology to that you are actively dodging? |
| 18 | `en` | Couples Date Night Chemistry & Honesty (Tier 2-4) | 40 | 40 | 0 | 15.6 | 86.0 | At what point does physical intimacy stop feeling like thrilling desire and start feeling like  |
| 19 | `en` | Lifelong Best Friends — Maximum Unfiltered Mode (Tier 5) | 40 | 40 | 0 | 15.1 | 87.0 | On a scale from normal citizen to absolute sick fuck, where do your private thoughts land? |
| 20 | `en` | No-Limits Late-Night Chaos & Dark Humor (Tier 4-5) | 40 | 40 | 0 | 14.6 | 87.7 | Who in this room is completely unfazed by sleeping with someone new every single night? |

## 8. Bilingual Sample Anchor Showcase (EN + Light Modern Conversational Arabic Side-by-Side)

### Across All 5 Boundary Tiers

| Boundary Tier | English (`text_en`) | Light Modern Arabic (`text_ar`) | Scores (Q / AR-Nat) |
| :--- | :--- | :--- | :---: |
| `tier_1_universal_safe` | Would you rather have to read aloud every word you see or sing everything you say out loud? | أيهما أهون عليك: أن تقرأ بصوت عالٍ كل كلمة تقع عليها عينك، أم أن تغنّي كل كلمة تقولها؟ | 96 / 96 |
| `tier_1_universal_safe` | Which animal would be the absolute worst at keeping a secret? | أي حيوان سيكون الأسوأ على الإطلاق في حفظ الأسرار؟ | 96 / 96 |
| `tier_2_casual_candid` | Which Eid or family-feast dish starts an unspoken war at the table before anyone even sits down? | ما طبق العيد أو العزيمة العائلية الذي يشعل حرباً صامتة على السفرة قبل أن يجلس أحد؟ | 96 / 97 |
| `tier_2_casual_candid` | Do you script your sentences in advance or improvise every word? | هل ترتب جملك في رأسك مسبقاً أم ترتجل كل كلمة في لحظتها؟ | 96 / 97 |
| `tier_3_bold_personal` | Who in this room would turn a casual board game night into an absolute bloodbath? | من في هذه الجلسة سيحوّل سهرة ألعاب عادية إلى حمام دم؟ | 96 / 96 |
| `tier_3_bold_personal` | When did one tiny, insignificant detail completely blow up an elaborate lie you told? | متى فضح تفصيل تافه وصغير كذبةً محبوكة تعبت في نسجها؟ | 96 / 96 |
| `tier_4_spicy_deep` | Would you rather accidentally blurt out your ex's name or your best friend's name in bed? | هل تفضّل أن يزلّ لسانك في السرير باسم شريكك السابق، أم باسم أعز أصدقائك؟ | 96 / 97 |
| `tier_4_spicy_deep` | When did a ruthless career choice finally come back to wreck your personal life? | متى ارتدّ عليك قرار مهني قاسٍ ودمّر حياتك الشخصية؟ | 96 / 96 |
| `tier_5_no_limits` | What is your absolute biggest sexual fear? | ما أكبر مخاوفك الجنسية على الإطلاق؟ | 96 / 95 |
| `tier_5_no_limits` | During sex from behind, where do your eyes actually wander—the wall, a mirror, or total dissociation? | أثناء العلاقة من الخلف، أين تسرح عيناك فعلياً: نحو الحائط، أم المرآة، أم تنفصل عن الواقع تماماً؟ | 96 / 95 |

### Slider Calibration Ladders (~10, ~30, ~50, ~70, ~90)

#### `score_intellectual`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Which dumb impulse buy is still judging you from across your room, and what delusion sold you on it? | ما الشيء التافه الذي اشتريته باندفاع وما زال يحدّق بك بلوم من زاوية غرفتك، وبأي وهم أقنعت نفسك بشرائه؟ |
| ~30 | 30 | Have you ever sworn a childhood memory was 100% real until someone proved it never happened? | هل أقسمت يوماً أن ذكرى من طفولتك حقيقية مئة بالمئة، ثم أثبت لك أحدهم أنها لم تحدث أصلاً؟ |
| ~50 | 50 | Picture this: you get to intercept your younger self right before accepting your very first job. Do you stop them? | تخيّل أنك تعترض طريق نسختك الأصغر قبل قبول أول وظيفة في حياتك مباشرة؛ هل توقفها؟ |
| ~70 | 70 | Whose life do you secretly envy a little, even though you'd never choose it? | من الشخص الذي تحسده قليلاً على حياته في سرك، رغم أنك لن تختارها لنفسك أبداً؟ |
| ~90 | 90 | Do you think extreme altruism is genuine empathy, or secretly just ego wearing a halo? | هل تظن أن الإيثار المبالغ فيه تعاطف حقيقي، أم مجرد غرور يرتدي هالة ملاك في الخفاء؟ |

#### `score_embarrassing`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Would you rather have to read aloud every word you see or sing everything you say out loud? | أيهما أهون عليك: أن تقرأ بصوت عالٍ كل كلمة تقع عليها عينك، أم أن تغنّي كل كلمة تقولها؟ |
| ~30 | 30 | When did you enthusiastically recommend a movie, only to sit in agonizing silence as your friend hated every minute? | متى رشّحت فيلماً بحماس شديد، ثم جلست في صمت مؤلم وصديقك يكره كل دقيقة فيه؟ |
| ~50 | 50 | What's the sketchiest paycheck you've ever been offered? | ما أكثر عرض مالي مشبوه تلقّيته في حياتك؟ |
| ~70 | 70 | What is the most humiliating or ridiculous thing you have ever done for free food? | ما أكثر شيء مهين أو سخيف فعلته في حياتك من أجل وجبة مجانية؟ |
| ~90 | 90 | Would you rather accidentally text a spicy photo to your parents or butt-dial your boss during sex? | أيهما أهون عليك: أن ترسل صورة جريئة بالخطأ إلى والديك، أم تتصل بمديرك دون قصد وأنت تمارس الجنس؟ |

#### `score_emotional_depth`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Which ridiculous free favor do people shamelessly expect just because of your job? | ما الخدمة المجانية السخيفة التي يتوقعها الناس منك بلا خجل لمجرد وظيفتك؟ |
| ~30 | 30 | How did you over-optimize a fun hobby with strict quotas until it felt like a second job? | كيف حوّلت هواية ممتعة إلى وظيفة ثانية من كثرة القوانين والأهداف الصارمة؟ |
| ~50 | 50 | What's the absolute biggest trainwreck relationship you've ever had to watch a friend endure? | ما أسوأ علاقة كارثية شاهدت صديقاً لك يتعذب فيها ويصبر عليها؟ |
| ~70 | 70 | Be honest: do you actually enjoy spending time with your parents? | بصراحة: هل تستمتع فعلاً بقضاء الوقت مع والديك؟ |
| ~90 | 90 | What do you actually need from the people around you right now? | ما الذي تحتاجه فعلاً من الناس حولك في هذه الفترة؟ |

#### `score_sensitivity`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Which ridiculous free favor do people shamelessly expect just because of your job? | ما الخدمة المجانية السخيفة التي يتوقعها الناس منك بلا خجل لمجرد وظيفتك؟ |
| ~30 | 30 | Would you rather die having sampled every experience on earth or having achieved absolute mastery in just one craft? | هل تفضل أن تموت وقد جربت كل شيء في هذه الدنيا، أم وقد أتقنت حرفة واحدة فقط حدّ الكمال؟ |
| ~50 | 50 | When a well-meaning guest starts cleaning your messy house unasked, do you feel grateful or violated? | عندما يبدأ ضيف حسن النية بتنظيف بيتك الفوضوي دون أن تطلب منه، هل تشعر بالامتنان أم بانتهاك الخصوصية؟ |
| ~70 | 70 | Would you sacrifice your house deposit to bail out a family member's debts? | هل تضحي بمقدم بيتك لتنقذ فرداً من عائلتك من ديونه؟ |
| ~90 | 90 | How do you explain a personal crisis that your culture completely dismisses? | كيف تشرح أزمة شخصية تتجاهلها ثقافتنا وتستخف بها تماماً؟ |

#### `score_spice_unfiltered`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Would you rather live right next door to your family or get free first-class flights to visit them? | هل تفضل أن تسكن في البيت المجاور لعائلتك، أم تحصل على رحلات درجة أولى مجانية لزيارتهم؟ |
| ~30 | 30 | Which family member would leak your biggest secret before you even pulled out of the driveway? | من في عائلتك سيفشي أكبر أسرارك قبل أن تغادر سيارتك باب البيت حتى؟ |
| ~50 | 50 | When did you last completely ghost your best friends because a new relationship took over your life? | متى كانت آخر مرة اختفيت فيها تماماً عن أعز أصدقائك لأن علاقة جديدة سيطرت على حياتك؟ |
| ~70 | 70 | How would you go about seducing an exact clone of yourself? | كيف ستغوي نسخة مطابقة تماماً من نفسك؟ |
| ~90 | 90 | What's the worst time your parents caught you watching porn—or came horrifyingly close? | ما أسوأ مرة ضبطك فيها أهلك وأنت تشاهد أفلاماً إباحية، أو كادوا يمسكونك بفارق ثانية؟ |

#### `score_familiarity_req`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What is the pettiest or most ruthless betrayal you have ever pulled off in a game with friends? | ما أتفه أو أقسى خيانة نفّذتها يوماً في لعبة مع أصدقائك؟ |
| ~30 | 30 | How do you actually future-proof a close friendship as life gets busier? | كيف تحمي صداقة قريبة من الفتور مع زيادة مشاغل الحياة؟ |
| ~50 | 50 | Would you sacrifice your house deposit to bail out a family member's debts? | هل تضحي بمقدم بيتك لتنقذ فرداً من عائلتك من ديونه؟ |
| ~70 | 70 | When did your dynamic with your parents stop being parent-and-kid and turn into two flawed adults? | متى تحوّلت علاقتك بوالديك من علاقة أهل وطفل إلى علاقة بين كبار لكل واحد عيوبه؟ |
| ~90 | 90 | Be honest: do your parents actually respect the life you have built? | بصراحة: هل يحترم والداك فعلاً الحياة التي بنيتها لنفسك؟ |

#### `score_humor_playful`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | When things get ugly, who do you trust more—someone driven by personal empathy, or someone driven by strict rules and accountability? | حين تسوء الأمور جداً، بمن تثق أكثر: بشخص يحكمه التعاطف، أم بشخص تحكمه القوانين الصارمة والمحاسبة؟ |
| ~30 | 30 | What piece of advice sounded completely useless at first, but turned out to be gold? | ما النصيحة التي بدت لك كلاماً فارغاً في البداية ثم اتضح أنها من ذهب؟ |
| ~50 | 50 | How much money have you blown on luxury perfumes just to smell memorable? | كم أهدرت من المال على العطور الفاخرة فقط لتكون رائحتك لا تُنسى؟ |
| ~70 | 70 | When did you enthusiastically recommend a movie, only to sit in agonizing silence as your friend hated every minute? | متى رشّحت فيلماً بحماس شديد، ثم جلست في صمت مؤلم وصديقك يكره كل دقيقة فيه؟ |
| ~90 | 90 | What completely ridiculous conspiracy theory could you start tomorrow and actually get people to believe? | ما نظرية المؤامرة السخيفة التي يمكنك إطلاقها غداً وتقنع الناس بتصديقها فعلاً؟ |

#### `score_controversy`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Have you ever sworn a childhood memory was 100% real until someone proved it never happened? | هل أقسمت يوماً أن ذكرى من طفولتك حقيقية مئة بالمئة، ثم أثبت لك أحدهم أنها لم تحدث أصلاً؟ |
| ~30 | 30 | Would you rather have to read aloud every word you see or sing everything you say out loud? | أيهما أهون عليك: أن تقرأ بصوت عالٍ كل كلمة تقع عليها عينك، أم أن تغنّي كل كلمة تقولها؟ |
| ~50 | 50 | Which daily habit do you swear actually keeps you young, and which wellness trend is total snake oil? | ما العادة اليومية التي تحلف أنها تحافظ على شبابك فعلاً، وما موضة الصحة التي تراها مجرد وهم واحتيال؟ |
| ~70 | 70 | What totally normal hobby gets instantly ruined by its most insufferable fans? | ما الهواية الطبيعية تماماً التي يفسدها فوراً جمهورها الأكثر إزعاجاً وتصنعاً؟ |
| ~90 | 90 | Would you surrender your DNA to a database if it caught a violent criminal? | هل تسلّم حمضك النووي لقاعدة بيانات إذا كان ذلك سيوقع بمجرم عنيف؟ |

#### `score_energy_pace`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What part of being human makes you doubt we are really just meat and brain chemistry? | ما الشيء في طبيعتنا البشرية الذي يجعلك تشك أننا مجرد لحم وكيمياء دماغ؟ |
| ~30 | 30 | What casual throwaway comment from someone accidentally changed your entire life path? | ما التعليق العابر الذي قاله لك شخص دون قصد، وغيّر مسار حياتك بالكامل؟ |
| ~50 | 50 | What burning question would you ask the person who lived in your house before you moved in? | ما السؤال الملحّ الذي تود طرحه على الشخص الذي سكن بيتك قبلك؟ |
| ~70 | 70 | What is something surprisingly minor that instantly makes you feel ridiculously fancy and sophisticated? | ما التفصيل البسيط الذي يشعرك فوراً وكأنك شخص راقٍ ومترف لدرجة تضحك؟ |
| ~90 | 90 | If we had to play werewolf right now, who at this table is getting voted out first? | لو لعبنا لعبة «المستذئب» الآن، من أول شخص على هذه الطاولة سنصوّت لإخراجه؟ |
