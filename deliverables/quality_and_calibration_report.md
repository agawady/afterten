# Quality, Calibration & Bilingual Verification Report

## 1. Executive Summary & Acceptance Gate Verification

- **Production Questions:** `11,235`
- **Raw Extracted Candidates:** `70,814` across `691` unique crawled domains
- **Production Unique Root Domains:** `267`
- **Bilingual Parity (EN + Light Modern MSA AR):** `100.0%`
- **Theme Sprinkle Split:** `26.43%` themed (`2,969`) / `73.57%` pure universal
- **Read-Aloud Conciseness (<= 28 words EN):** `99.98%`
- **Max Framing Template Share:** `3.427%` (limit <= 2.0%)
- **Min Slider Quintile Share (across all 45 quintiles):** `5.25%` (limit >= 10.0%)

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
| `zero_cliche_leaks` | PASS |
| `concise_en_ge_90pct` | PASS |
| `completed_waves_ge_2` | PASS |

## 2. Quality Scores, Arabic Naturalness & Multi-Agent Bounce-Back Proof

- Mean `quality_score`: **89.01** (min 82)
- Mean `playtest_engagement_score`: **88.82** (min 80)
- Mean `originality_score`: **83.87** (min 75)
- Mean `translation_quality_score`: **92.89** (min 85)
- Mean `arabic_naturalness_score`: **92.48** (min 85)
- Promoted after `agent_playtester` ↔ `agent_refiner` rewrite cycle: **6,418** (57.13%)
- Promoted after `agent_arabic_critic` ↔ `agent_localizer` retranslation cycle: **2,294** (20.42%)
- Boundary-tag leaks: **15** | Cliché leaks: **0** | Arabic anti-pattern leaks: **0**

## 3. Coverage Matrices (Categories, Boundary Tiers, Relationships & 12 Theme Flavors)

### Primary Categories (Min 1,000 Each)

| Primary Category | Count |
| :--- | ---: |
| `icebreaker` | 648 |
| `familiarity` | 2,654 |
| `playful_debate` | 2,015 |
| `intellectual` | 1,135 |
| `deep_bond` | 1,952 |
| `spicy_unfiltered` | 1,630 |
| `group_dynamic` | 1,201 |

### Boundary Tiers (Min 1,200 in `tier_5_no_limits`)

| Boundary Tier | Count |
| :--- | ---: |
| `tier_1_universal_safe` | 1,417 |
| `tier_2_casual_candid` | 3,686 |
| `tier_3_bold_personal` | 3,097 |
| `tier_4_spicy_deep` | 1,471 |
| `tier_5_no_limits` | 1,564 |

### Relationship Tiers (Min 2,000 for Core Tiers)

| Relationship Tier | Compatible Questions |
| :--- | ---: |
| `strangers` | 1,391 |
| `coworkers` | 2,211 |
| `new_acquaintances` | 2,748 |
| `casual_friends` | 6,966 |
| `close_friends` | 10,645 |
| `best_friends` | 8,472 |
| `couples` | 3,464 |
| `family` | 1,150 |

### Thematic Flavor Sprinkles (Min 150 Each Across 12 Flavors)

| Theme Flavor | Count |
| :--- | ---: |
| `universal` | 8,266 |
| `movies_tv` | 241 |
| `travel` | 227 |
| `tech_ai` | 206 |
| `music` | 195 |
| `food` | 242 |
| `work_ambition` | 432 |
| `sports` | 170 |
| `books_ideas` | 202 |
| `gaming` | 170 |
| `psychology` | 354 |
| `money_lifestyle` | 349 |
| `pop_culture` | 239 |

## 4. Full-Range 9-Axis Slider Quintile Distribution (Min 10% Per Quintile)

| Slider Axis | 0-20 | 21-40 | 41-60 | 61-80 | 81-100 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `score_intellectual` | 35.28% | 24.06% | 19.48% | 15.92% | 5.25% |
| `score_embarrassing` | 24.86% | 31.19% | 23.23% | 14.59% | 6.13% |
| `score_emotional_depth` | 33.89% | 22.7% | 14.59% | 16.75% | 12.07% |
| `score_sensitivity` | 28.87% | 19.83% | 17.48% | 25.01% | 8.81% |
| `score_spice_unfiltered` | 36.64% | 24.3% | 17.26% | 12.02% | 9.77% |
| `score_familiarity_req` | 29.62% | 18.39% | 17.94% | 24.61% | 9.44% |
| `score_humor_playful` | 17.77% | 14.52% | 13.72% | 28.3% | 25.69% |
| `score_controversy` | 35.69% | 25.24% | 19.1% | 14.5% | 5.47% |
| `score_energy_pace` | 6.53% | 14.0% | 23.67% | 43.96% | 11.84% |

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

### Pipeline Status Funnel

- `archived_duplicate`: **1,011**
- `deduped`: **5,086**
- `needs_rewrite`: **1**
- `playtested`: **192**
- `production`: **11,235**
- `quarantined_silly`: **2,000**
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
| 1 | `en` | Office Lunch (5 Coworkers — Tier 1 Safe) | 40 | 40 | 0 | 16.8 | 91.1 | If you could steal one small hotel luxury for your home forever, which one moves in first? |
| 2 | `en` | First-Time Strangers Mixer (Tier 1 Universal) | 40 | 40 | 0 | 17.0 | 90.0 | Leave every phone by the front door for one evening—which forgotten cozy habit bounces back fir |
| 3 | `en` | Casual Friends Movie & Travel Night (Tier 2-3 + Theme Sprinkle) | 40 | 40 | 0 | 17.2 | 91.0 | Holding a big surprise for three full weeks, who stays completely silent, who accidentally drop |
| 4 | `en` | Lively Debate & Hot-Take Dinner Party (Tier 2-3) | 40 | 40 | 0 | 15.9 | 88.2 | Which unspoken social rule would you shatter instantly if there were zero consequences? |
| 5 | `en` | Intellectual Salon & Curiosity Night (Tier 1-3) | 40 | 40 | 0 | 15.5 | 88.2 | Which of your choices do you suspect has zero free will behind it? |
| 6 | `en` | Group Roast & Chaos Game Night (Tier 2-4) | 40 | 40 | 0 | 14.8 | 88.2 | Who in this circle belongs in the Hall of Fame for terrible decisions—and what goes on their pl |
| 7 | `en` | 2 AM Deep Vulnerability Circle (Tier 3-4) | 40 | 40 | 0 | 14.9 | 90.7 | Are you using humor to connect, or to deflect? |
| 8 | `en` | Couples Date Night Chemistry & Honesty (Tier 2-4) | 40 | 40 | 0 | 16.6 | 92.0 | Who jokes about their own insecurities before anyone else gets the chance, just to keep the sti |
| 9 | `en` | Lifelong Best Friends — Maximum Unfiltered Mode (Tier 5) | 40 | 40 | 0 | 16.2 | 88.7 | If two couples who are close friends agreed to a swap, what's the number one rule to prevent a  |
| 10 | `en` | No-Limits Late-Night Chaos & Dark Humor (Tier 4-5) | 40 | 40 | 0 | 19.6 | 91.9 | Who here cracks first and checks an unlocked phone left on the table "just to turn off the alar |
| 11 | `en` | Office Lunch (5 Coworkers — Tier 1 Safe) | 40 | 40 | 0 | 17.4 | 91.1 | If you woke up ten years in the past tonight, what tiny detail would tip you off first? |
| 12 | `en` | First-Time Strangers Mixer (Tier 1 Universal) | 40 | 40 | 0 | 16.2 | 88.9 | What everyday buzzword makes your skin crawl instantly? |
| 13 | `en` | Casual Friends Movie & Travel Night (Tier 2-3 + Theme Sprinkle) | 40 | 40 | 0 | 16.4 | 89.2 | When did playing devil's advocate just to stir the pot completely blow up on you? |
| 14 | `en` | Lively Debate & Hot-Take Dinner Party (Tier 2-3) | 40 | 40 | 0 | 16.2 | 89.6 | Would you forgive someone who answers a heartfelt four-minute voice note with 'haha so true', o |
| 15 | `en` | Intellectual Salon & Curiosity Night (Tier 1-3) | 40 | 40 | 0 | 15.7 | 88.9 | What strong opinion did you completely flip on over the past year? |
| 16 | `en` | Group Roast & Chaos Game Night (Tier 2-4) | 40 | 40 | 0 | 15.8 | 88.0 | Dessert hits a peaceful table — who accidentally drops the one forbidden topic and watches ever |
| 17 | `en` | 2 AM Deep Vulnerability Circle (Tier 3-4) | 40 | 40 | 0 | 15.9 | 92.2 | In whose version of the story are you undeniably the villain—and why? |
| 18 | `en` | Couples Date Night Chemistry & Honesty (Tier 2-4) | 40 | 40 | 0 | 17.7 | 92.5 | Everyone obsesses over giving apologies—if people rated how easy it is to apologize to you, wha |
| 19 | `en` | Lifelong Best Friends — Maximum Unfiltered Mode (Tier 5) | 40 | 40 | 0 | 17.2 | 89.2 | What's a brutally honest truth someone here always disguises as "just joking" so nobody calls i |
| 20 | `en` | No-Limits Late-Night Chaos & Dark Humor (Tier 4-5) | 40 | 40 | 0 | 17.8 | 90.8 | Splitting a wildly overpriced dinner nobody wants to confront, who counts every fry silently, o |

## 8. Bilingual Sample Anchor Showcase (EN + Light Modern Conversational Arabic Side-by-Side)

### Across All 5 Boundary Tiers

| Boundary Tier | English (`text_en`) | Light Modern Arabic (`text_ar`) | Scores (Q / AR-Nat) |
| :--- | :--- | :--- | :---: |
| `tier_1_universal_safe` | During a dead-silent exam, assembly, or serious speech, what tiny thing triggered the hardest suppressed laugh of your life? | في عزّ صمت امتحان أو طابور أو كلمة جادة، ما الموقف البسيط الذي سبّب لك أصعب ضحكة مكتومة في حياتك؟ | 97 / 97 |
| `tier_1_universal_safe` | What legendary homemade remedy did your family or grandparents swear could cure literally anything? | ما الوصفة المنزلية الأسطورية التي كان أهلك أو أجدادك يقسمون أنها تشفي من كل شيء حرفياً؟ | 97 / 97 |
| `tier_2_casual_candid` | How many times have actual guests touched that pricey thing you swore you were buying strictly for hosting? | كم مرة استخدم الضيوف فعلاً ذلك الشيء الثمين الذي اشتريته وأنت تحلف أنه للضيوف فقط؟ | 97 / 97 |
| `tier_2_casual_candid` | Overhearing just half a sentence, what wild plot did your brain invent before you learned the painfully boring truth? | حين سمعت نصف جملة فقط بالصدفة، ما السيناريو المجنون الذي بنيته في رأسك قبل أن تعرف الحقيقة العادية جداً؟ | 97 / 97 |
| `tier_3_bold_personal` | What's one genuine strength someone here clearly has that they still refuse to fully believe about themselves? | ما الصفة الجميلة الواضحة في أحد الحاضرين والتي يرفض هو نفسه أن يصدقها تماماً؟ | 99 / 97 |
| `tier_3_bold_personal` | Forced to improvise the same flimsy excuse together on the spot, who ruins everything with one unrequested bonus detail? | لو اضطر اثنان منا لتغطية العذر المرتجل نفسه دون تحضير، مَن يزيد الطين بلّة بتفصيلة إضافية لم يتفقا عليها؟ | 97 / 98 |
| `tier_4_spicy_deep` | What ordinary moment first showed you that a parent was genuinely scared—not calmly in control like you always assumed? | أي موقف عادي كشف لك لأول مرة أن أحد والديك كان خائفًا فعلًا، لا متماسكًا كما كنت تظن دائمًا؟ | 98 / 98 |
| `tier_4_spicy_deep` | Whose completely ordinary afternoon would you quietly relive for one hour, just to hear their laugh without rushing? | مع من تتمنى أن تعيش ظهيرة عادية جداً من جديد لساعة واحدة، فقط لتسمع ضحكته دون استعجال؟ | 97 / 98 |
| `tier_5_no_limits` | If you could keep just one ten-second voice clip of someone you love forever: their laugh, serious advice, or annoyed muttering while hunting for keys? | لو استطعت أن تحفظ للأبد مقطعاً صوتياً واحداً مدته عشر ثوانٍ لشخص تحبه: ضحكته، أم نصيحته الجادة، أم تذمّره العادي وهو يبحث عن مفاتيحه؟ | 98 / 98 |
| `tier_5_no_limits` | Which awful family story do you always tell for cheap laughs, knowing the room would freeze if you skipped the joke? | ما القصة العائلية الصعبة التي ترويها دائماً بأسلوب ساخر لإضحاك الناس، وأنت تعلم أن الجو سيتغيّر تماماً لو حكيتها بجدية؟ | 98 / 97 |

### Slider Calibration Ladders (~10, ~30, ~50, ~70, ~90)

#### `score_intellectual`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Which dumb impulse buy is still judging you from across your room, and what delusion sold you on it? | ما الشيء التافه الذي اشتريته باندفاع وما زال يحدّق بك بلوم من زاوية غرفتك، وبأي وهم أقنعت نفسك بشرائه؟ |
| ~30 | 30 | When did a dead-serious moment hit you with unstoppable laughter so hard you had to fake a coughing fit to survive? | متى باغتتك نوبة ضحك يستحيل كتمها في لحظة شديدة الجدية، حتى اضطررت لافتعال سعال طارئ لتنجو من الموقف؟ |
| ~50 | 50 | Years from now, when relatives clear out your place, which completely innocent object will be hardest to explain away? | بعد عمر طويل، حين يفرّغ أقاربك أغراض بيتك، ما الغرض البريء تماماً الذي سيحتاج أطول تبرير حتى لا يسيئوا الظن بك؟ |
| ~70 | 70 | Freeze your finances, status, and career right where they stand today for the rest of your life—instant relief, quiet panic, or grief? | لو تجمّد وضعك المالي ومكانتك ومسارك المهني اليوم مدى الحياة، هل ستشعر بارتياح فوري أم بقلق صامت أم بحزن؟ |
| ~90 | 90 | Once nobody left alive remembers the sound of your laugh, does vanishing completely from human memory frighten you—or oddly set you free? | حين لا يبقى حيٌّ واحد يتذكّر صوت ضحكتك، هل يخيفك أن تختفي تمامًا من ذاكرة البشر أم يمنحك ذلك حرية غريبة؟ |

#### `score_embarrassing`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Would you rather have to read aloud every word you see or sing everything you say out loud? | أيهما أهون عليك: أن تقرأ بصوت عالٍ كل كلمة تقع عليها عينك، أم أن تغنّي كل كلمة تقولها؟ |
| ~30 | 30 | During a dead-silent exam, assembly, or serious speech, what tiny thing triggered the hardest suppressed laugh of your life? | في عزّ صمت امتحان أو طابور أو كلمة جادة، ما الموقف البسيط الذي سبّب لك أصعب ضحكة مكتومة في حياتك؟ |
| ~50 | 50 | Which awful family story do you always tell for cheap laughs, knowing the room would freeze if you skipped the joke? | ما القصة العائلية الصعبة التي ترويها دائماً بأسلوب ساخر لإضحاك الناس، وأنت تعلم أن الجو سيتغيّر تماماً لو حكيتها بجدية؟ |
| ~70 | 70 | What is the most humiliating or ridiculous thing you have ever done for free food? | ما أكثر شيء مهين أو سخيف فعلته في حياتك من أجل وجبة مجانية؟ |
| ~90 | 90 | Would you rather accidentally text a spicy photo to your parents or butt-dial your boss during sex? | أيهما أهون عليك: أن ترسل صورة جريئة بالخطأ إلى والديك، أم تتصل بمديرك دون قصد وأنت تمارس الجنس؟ |

#### `score_emotional_depth`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | When you carry fresh warm bread home in a paper bag, how do you justify the mysteriously missing crispy corner? | عندما تعود إلى البيت بكيس خبز طازج ودافئ، كيف تبرّر اختفاء طرفه المقرمش قبل أن تفتح الباب؟ |
| ~30 | 30 | If you could bottle one absurdly specific smell from childhood to open on rough days, what's inside the jar? | لو استطعت حفظ رائحة واحدة محددة جداً من طفولتك في زجاجة تفتحها في الأيام الصعبة، فماذا تضع فيها؟ |
| ~50 | 50 | Have you ever secretly enjoyed having a small edge or power over someone who usually looks down on you—even for a minute? | هل شعرت يوماً بنشوة خفية عندما امتلكت أفضلية أو سلطة صغيرة على شخص يتعالى عليك عادةً، ولو لدقيقة؟ |
| ~70 | 70 | Be honest: do you actually enjoy spending time with your parents? | بصراحة: هل تستمتع فعلاً بقضاء الوقت مع والديك؟ |
| ~90 | 90 | Looking squarely at your own history, in whose memory are you probably the unfair villain—and do they have a solid case? | حين تراجع مواقفك السابقة بصراحة، في ذاكرة مَن قد تكون أنت الطرف الظالم، وهل معه حق فعلاً؟ |

#### `score_sensitivity`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Which ridiculous free favor do people shamelessly expect just because of your job? | ما الخدمة المجانية السخيفة التي يتوقعها الناس منك بلا خجل لمجرد وظيفتك؟ |
| ~30 | 30 | Would you rather die having sampled every experience on earth or having achieved absolute mastery in just one craft? | هل تفضل أن تموت وقد جربت كل شيء في هذه الدنيا، أم وقد أتقنت حرفة واحدة فقط حدّ الكمال؟ |
| ~50 | 50 | When a well-meaning guest starts cleaning your messy house unasked, do you feel grateful or violated? | عندما يبدأ ضيف حسن النية بتنظيف بيتك الفوضوي دون أن تطلب منه، هل تشعر بالامتنان أم بانتهاك الخصوصية؟ |
| ~70 | 70 | Have you ever secretly enjoyed having a small edge or power over someone who usually looks down on you—even for a minute? | هل شعرت يوماً بنشوة خفية عندما امتلكت أفضلية أو سلطة صغيرة على شخص يتعالى عليك عادةً، ولو لدقيقة؟ |
| ~90 | 90 | Which awful family story do you always tell for cheap laughs, knowing the room would freeze if you skipped the joke? | ما القصة العائلية الصعبة التي ترويها دائماً بأسلوب ساخر لإضحاك الناس، وأنت تعلم أن الجو سيتغيّر تماماً لو حكيتها بجدية؟ |

#### `score_spice_unfiltered`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Would you rather live right next door to your family or get free first-class flights to visit them? | هل تفضل أن تسكن في البيت المجاور لعائلتك، أم تحصل على رحلات درجة أولى مجانية لزيارتهم؟ |
| ~30 | 30 | Which family member would leak your biggest secret before you even pulled out of the driveway? | من في عائلتك سيفشي أكبر أسرارك قبل أن تغادر سيارتك باب البيت حتى؟ |
| ~50 | 50 | Should everyone just assume that telling a partnered friend a secret means telling their partner too? | هل يجب أن نفترض تلقائياً أن أي سر نحكيه لصديق مرتبط سيصل حتماً إلى شريك حياته؟ |
| ~70 | 70 | Picture strangers repainting your childhood home fifty years from now—which small mark of your family's life would hurt most to paint over? | تخيّل غرباء يطلون جدران بيت طفولتك بعد خمسين سنة؛ أي أثر صغير لحياة عائلتك يؤلمك أكثر أن يختفي تحت الطلاء؟ |
| ~90 | 90 | What essential truth about who you really are will you let your parents die never knowing, because explaining costs too much? | ما الحقيقة الجوهرية عن شخصيتك الحقيقية التي ستترك والديك يرحلان دون معرفتها، لأن شرحها سيكلفك الكثير؟ |

#### `score_familiarity_req`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What is the pettiest or most ruthless betrayal you have ever pulled off in a game with friends? | ما أتفه أو أقسى خيانة نفّذتها يوماً في لعبة مع أصدقائك؟ |
| ~30 | 30 | Who in this room replies to a group chat fastest — and who takes three business days? | من بيننا الأسرع في الرد على رسائل المجموعة — ومن يختفي لأيام ثم يظهر فجأة؟ |
| ~50 | 50 | Would you sacrifice your house deposit to bail out a family member's debts? | هل تضحي بمقدم بيتك لتنقذ فرداً من عائلتك من ديونه؟ |
| ~70 | 70 | Why does reinventing yourself so often get labeled selfish by the exact people who benefited from you staying predictable? | لماذا يصفك بالأنانية تحديداً الأشخاص الذين كانوا يستفيدون من بقائك كما اعتادوا عليك؟ |
| ~90 | 90 | Be honest: do your parents actually respect the life you have built? | بصراحة: هل يحترم والداك فعلاً الحياة التي بنيتها لنفسك؟ |

#### `score_humor_playful`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Picture strangers repainting your childhood home fifty years from now—which small mark of your family's life would hurt most to paint over? | تخيّل غرباء يطلون جدران بيت طفولتك بعد خمسين سنة؛ أي أثر صغير لحياة عائلتك يؤلمك أكثر أن يختفي تحت الطلاء؟ |
| ~30 | 30 | Filmed charity often feels performative, yet it inspires far more giving — so does bragging that feeds people beat quiet modesty that hides? | العمل الخيري المصوّر يبدو أحيانًا استعراضًا، لكنه يدفع كثيرين للمساعدة؛ فهل التباهي الذي يطعم محتاجًا أفضل من الكتمان الذي لا يُلهم أحدًا؟ |
| ~50 | 50 | Disguising real softness as dry logic, who shows deep care through practical advice to avoid sounding sentimental? | من يغلّف مشاعره الدافئة بعبارات عملية أو منطقية، كي يهتم بمن يحب دون أن يبدو عاطفياً أكثر من اللازم؟ |
| ~70 | 70 | Trust three people here with an explosive secret—who's the vault, who's in the middle, and who hints at it over dinner? | لو ائتمنتم ثلاثة على سر خطير، من أكثرهم أماناً، ومن سيلمّح إليه بالخطأ وسط عشاء عادي؟ |
| ~90 | 90 | Decoy food tins broke kids' hearts everywhere: which cookie tin or fridge tub betrayed you hardest growing up? | كل بيت كان فيه علبة مخادعة مثل علبة البسكويت المليئة بالإبر والخيوط: أي علبة كسرت قلبك الجائع أكثر من غيرها؟ |

#### `score_controversy`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Have you ever sworn a childhood memory was 100% real until someone proved it never happened? | هل أقسمت يوماً أن ذكرى من طفولتك حقيقية مئة بالمئة، ثم أثبت لك أحدهم أنها لم تحدث أصلاً؟ |
| ~30 | 30 | Would you rather have to read aloud every word you see or sing everything you say out loud? | أيهما أهون عليك: أن تقرأ بصوت عالٍ كل كلمة تقع عليها عينك، أم أن تغنّي كل كلمة تقولها؟ |
| ~50 | 50 | Which daily habit do you swear actually keeps you young, and which wellness trend is total snake oil? | ما العادة اليومية التي تحلف أنها تحافظ على شبابك فعلاً، وما موضة الصحة التي تراها مجرد وهم واحتيال؟ |
| ~70 | 70 | Whose version of a past fallout paints you as the undisputed villain, and where are they uncomfortably right? | في حكاية خلاف قديم، من الشخص الذي يراك الشرير فيها، وفي أي نقطة تحديداً معه حق يزعجك الاعتراف به؟ |
| ~90 | 90 | Is it actually immoral to slip a bribe that moves someone you love up a broken medical list ahead of a poorer stranger? | هل من غير الأخلاقي فعلاً أن تدفع رشوة لتقديم شخص تحبه في قائمة انتظار طبية فاسدة على حساب غريب أفقر؟ |

#### `score_energy_pace`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What part of being human makes you doubt we are really just meat and brain chemistry? | ما الشيء في طبيعتنا البشرية الذي يجعلك تشك أننا مجرد لحم وكيمياء دماغ؟ |
| ~30 | 30 | What quiet moment made you respect a close friend on a completely deeper level? | ما الموقف البسيط الذي ضاعف احترامك لصديق مقرب فجأة؟ |
| ~50 | 50 | Have you ever secretly enjoyed having a small edge or power over someone who usually looks down on you—even for a minute? | هل شعرت يوماً بنشوة خفية عندما امتلكت أفضلية أو سلطة صغيرة على شخص يتعالى عليك عادةً، ولو لدقيقة؟ |
| ~70 | 70 | What is something surprisingly minor that instantly makes you feel ridiculously fancy and sophisticated? | ما التفصيل البسيط الذي يشعرك فوراً وكأنك شخص راقٍ ومترف لدرجة تضحك؟ |
| ~90 | 90 | Give three people here 24 hours of zero consequences—who goes wildest and who still stops at red lights at 3 AM? | لو اختفت العواقب ٢٤ ساعة فقط، من يشعل أكبر فوضى ومن يبقى واقفاً عند الإشارة الحمراء الساعة الثالثة فجراً؟ |
