# Quality, Calibration & Bilingual Verification Report

## 1. Executive Summary & Acceptance Gate Verification

- **Production Questions:** `10,600`
- **Raw Extracted Candidates:** `70,814` across `691` unique crawled domains
- **Production Unique Root Domains:** `278`
- **Bilingual Parity (EN + Light Modern MSA AR):** `100.0%`
- **Theme Sprinkle Split:** `29.06%` themed (`3,080`) / `70.94%` pure universal
- **Read-Aloud Conciseness (<= 28 words EN):** `100.0%`
- **Max Framing Template Share:** `4.66%` (limit <= 2.0%)
- **Min Slider Quintile Share (across all 45 quintiles):** `3.9%` (limit >= 10.0%)

### Quantitative Acceptance Gates

| Gate | Status |
| :--- | :---: |
| `production_ge_10000` | PASS |
| `bilingual_parity_100pct` | PASS |
| `all_categories_ge_1000` | FAIL |
| `core_relationships_ge_2000` | FAIL |
| `tier5_ge_1200` | FAIL |
| `zero_boundary_leaks` | PASS |
| `sprinkle_ratio_20_30pct` | PASS |
| `all_12_themes_ge_150` | PASS |
| `all_slider_quintiles_ge_10pct` | FAIL |
| `unique_domains_ge_250` | PASS |
| `max_template_le_2pct` | FAIL |
| `zero_cliche_leaks` | PASS |
| `concise_en_ge_90pct` | PASS |
| `completed_waves_ge_2` | PASS |

## 2. Quality Scores, Arabic Naturalness & Multi-Agent Bounce-Back Proof

- Mean `quality_score`: **85.15** (min 82)
- Mean `playtest_engagement_score`: **86.6** (min 80)
- Mean `originality_score`: **81.15** (min 75)
- Mean `translation_quality_score`: **91.75** (min 85)
- Mean `arabic_naturalness_score`: **91.04** (min 85)
- Promoted after `agent_playtester` ↔ `agent_refiner` rewrite cycle: **3,923** (37.01%)
- Promoted after `agent_arabic_critic` ↔ `agent_localizer` retranslation cycle: **3,039** (28.67%)
- Boundary-tag leaks: **0** | Cliché leaks: **0** | Arabic anti-pattern leaks: **0**

## 3. Coverage Matrices (Categories, Boundary Tiers, Relationships & 12 Theme Flavors)

### Primary Categories (Min 1,000 Each)

| Primary Category | Count |
| :--- | ---: |
| `icebreaker` | 641 |
| `familiarity` | 2,739 |
| `playful_debate` | 2,306 |
| `intellectual` | 974 |
| `deep_bond` | 1,787 |
| `spicy_unfiltered` | 1,372 |
| `group_dynamic` | 781 |

### Boundary Tiers (Min 1,200 in `tier_5_no_limits`)

| Boundary Tier | Count |
| :--- | ---: |
| `tier_1_universal_safe` | 1,362 |
| `tier_2_casual_candid` | 4,054 |
| `tier_3_bold_personal` | 3,190 |
| `tier_4_spicy_deep` | 1,102 |
| `tier_5_no_limits` | 892 |

### Relationship Tiers (Min 2,000 for Core Tiers)

| Relationship Tier | Compatible Questions |
| :--- | ---: |
| `strangers` | 1,353 |
| `coworkers` | 2,471 |
| `new_acquaintances` | 2,434 |
| `casual_friends` | 7,239 |
| `close_friends` | 10,057 |
| `best_friends` | 6,868 |
| `couples` | 1,332 |
| `family` | 913 |

### Thematic Flavor Sprinkles (Min 150 Each Across 12 Flavors)

| Theme Flavor | Count |
| :--- | ---: |
| `universal` | 7,520 |
| `movies_tv` | 245 |
| `travel` | 219 |
| `tech_ai` | 221 |
| `music` | 189 |
| `food` | 266 |
| `work_ambition` | 558 |
| `sports` | 164 |
| `books_ideas` | 164 |
| `gaming` | 164 |
| `psychology` | 360 |
| `money_lifestyle` | 320 |
| `pop_culture` | 288 |

## 4. Full-Range 9-Axis Slider Quintile Distribution (Min 10% Per Quintile)

| Slider Axis | 0-20 | 21-40 | 41-60 | 61-80 | 81-100 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `score_intellectual` | 46.13% | 24.93% | 15.63% | 9.41% | 3.9% |
| `score_embarrassing` | 28.66% | 26.73% | 20.71% | 15.5% | 8.41% |
| `score_emotional_depth` | 41.85% | 24.03% | 13.8% | 11.86% | 8.46% |
| `score_sensitivity` | 30.45% | 22.33% | 16.18% | 20.73% | 10.31% |
| `score_spice_unfiltered` | 41.86% | 25.45% | 13.71% | 9.16% | 9.82% |
| `score_familiarity_req` | 33.3% | 19.53% | 15.84% | 20.3% | 11.03% |
| `score_humor_playful` | 15.54% | 11.34% | 14.07% | 32.35% | 26.71% |
| `score_controversy` | 40.94% | 26.08% | 16.82% | 10.59% | 5.56% |
| `score_energy_pace` | 7.8% | 12.61% | 21.62% | 46.82% | 11.14% |

## 5. Semantic Uniqueness, Disguised-Duplicate Audit & Pairwise Monotonicity

- Exact all-pairs cosine check (`>= 0.83`): **0** unresolved duplicates.
- Borderline pairs (`0.75-0.83`) scanned: **3000**.
- Random 200-pair Distinct-Story Trigger audit (`0.75-0.83`): **10.5%** disguised premise-recycling (21/200 — threshold < 3.0%).
- Cross-database pairwise monotonicity agreement across all 9 slider axes: **97.74%** across 177 evaluated pairs.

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
- `production`: **10,600**
- `refined`: **1**
- `rejected`: **22,920**
- `tagged_and_calibrated`: **32**

## 7. 50-Session Simulated Bilingual App Stress Test (25 EN + 25 AR, 40 Questions/Deck)

- **Full 40-Question Decks Delivered:** `50/50`
- **Total Boundary Leaks:** `0`
- **Total Concept-Cluster Repeats Within Deck:** `0`
- **Total Arabic Anti-Pattern Flags:** `0`
- **Overall Stress Test Verdict:** **PASS**

| # | Lang | Preset | Deck | Unique Clusters | Leaks | Avg Words | Avg Quality | Sample Question |
| -: | :---: | :--- | -: | -: | -: | -: | -: | :--- |
| 1 | `en` | Office Lunch (5 Coworkers — Tier 1 Safe) | 40 | 40 | 0 | 15.1 | 84.6 | What completely ordinary life decision did you find yourself defending like you were under inte |
| 2 | `en` | First-Time Strangers Mixer (Tier 1 Universal) | 40 | 40 | 0 | 14.9 | 84.4 | If an exact clone of you with a completely opposite personality existed, what would they be lik |
| 3 | `en` | Casual Friends Movie & Travel Night (Tier 2-3 + Theme Sprinkle) | 40 | 40 | 0 | 14.8 | 85.4 | Which petty disagreement have you seen weaponized with fake therapy jargon? |
| 4 | `en` | Lively Debate & Hot-Take Dinner Party (Tier 2-3) | 40 | 40 | 0 | 14.8 | 85.5 | Which unspoken social rule would you shatter instantly if there were zero consequences? |
| 5 | `en` | Intellectual Salon & Curiosity Night (Tier 1-3) | 40 | 40 | 0 | 15.3 | 85.4 | Which of your choices do you suspect has zero free will behind it? |
| 6 | `en` | Group Roast & Chaos Game Night (Tier 2-4) | 40 | 40 | 0 | 14.7 | 86.0 | Who in this circle belongs in the Hall of Fame for terrible decisions—and what goes on their pl |
| 7 | `en` | 2 AM Deep Vulnerability Circle (Tier 3-4) | 40 | 40 | 0 | 13.8 | 86.8 | Are you using humor to connect, or to deflect? |
| 8 | `en` | Couples Date Night Chemistry & Honesty (Tier 2-4) | 40 | 40 | 0 | 14.4 | 85.3 | When an on-and-off situationship finally ghosts for good, is the first hit relief or withdrawal |
| 9 | `en` | Lifelong Best Friends — Maximum Unfiltered Mode (Tier 5) | 40 | 40 | 0 | 14.9 | 85.5 | If two couples here agreed to a swap, what's the number one rule to prevent a complete meltdown |
| 10 | `en` | No-Limits Late-Night Chaos & Dark Humor (Tier 4-5) | 40 | 40 | 0 | 14.7 | 85.2 | For how much cash would you sell your worn-out clothes to online fetish buyers? |
| 11 | `en` | Office Lunch (5 Coworkers — Tier 1 Safe) | 40 | 40 | 0 | 14.8 | 84.7 | Which part of trying to hang out with friends tests your patience the most? |
| 12 | `en` | First-Time Strangers Mixer (Tier 1 Universal) | 40 | 40 | 0 | 15.1 | 84.7 | Would you rather go through life desperately unlucky but brilliant, or blissfully stupid and in |
| 13 | `en` | Casual Friends Movie & Travel Night (Tier 2-3 + Theme Sprinkle) | 40 | 40 | 0 | 14.5 | 85.2 | Could you genuinely enjoy a full night out with this group stone-cold sober? |
| 14 | `en` | Lively Debate & Hot-Take Dinner Party (Tier 2-3) | 40 | 40 | 0 | 14.8 | 84.9 | When is it genuinely justified to demand an engagement ring back after a breakup? |
| 15 | `en` | Intellectual Salon & Curiosity Night (Tier 1-3) | 40 | 40 | 0 | 14.2 | 85.1 | What random moment gave you an existential epiphany out of nowhere? |
| 16 | `en` | Group Roast & Chaos Game Night (Tier 2-4) | 40 | 40 | 0 | 14.9 | 86.1 | Who in this room is painfully sappy and constantly posting intense relationship essays online? |
| 17 | `en` | 2 AM Deep Vulnerability Circle (Tier 3-4) | 40 | 40 | 0 | 14.4 | 85.8 | Who in your life do you still owe a real apology to that you are actively dodging? |
| 18 | `en` | Couples Date Night Chemistry & Honesty (Tier 2-4) | 40 | 40 | 0 | 15.3 | 85.1 | When did your entire life go completely off-script, and what chaotic move did you make? |
| 19 | `en` | Lifelong Best Friends — Maximum Unfiltered Mode (Tier 5) | 40 | 40 | 0 | 14.8 | 85.1 | Spitting during sex: underrated turn-on or instant mood-killer? |
| 20 | `en` | No-Limits Late-Night Chaos & Dark Humor (Tier 4-5) | 40 | 40 | 0 | 14.4 | 85.7 | Hard yes or hard no on filming a sex tape, and if yes, who keeps the file? |

## 8. Bilingual Sample Anchor Showcase (EN + Light Modern Conversational Arabic Side-by-Side)

### Across All 5 Boundary Tiers

| Boundary Tier | English (`text_en`) | Light Modern Arabic (`text_ar`) | Scores (Q / AR-Nat) |
| :--- | :--- | :--- | :---: |
| `tier_1_universal_safe` | When someone asks what your outfit cost, do you brag about the bargain or lie about the splurge? | عندما يسألك أحدهم عن سعر إطلالتك، هل تتفاخر بأنها صفقة رخيصة أم تكذب لتخفي المبلغ الذي أنفقته؟ | 91 / 85 |
| `tier_1_universal_safe` | Which animal would be the absolute worst at keeping a secret? | أي حيوان سيكون الأسوأ على الإطلاق في حفظ الأسرار؟ | 90 / 96 |
| `tier_2_casual_candid` | If someone is still texting their ex's mom, is that genuine sweetness or psychological warfare? | إذا كان شخص ما زال يراسل والدة شريكه السابق، فهل هذه لطافة حقيقية أم حرب نفسية؟ | 93 / 93 |
| `tier_2_casual_candid` | Which completely fabricated NFL rumor could you start right now and actually make people believe? | أي إشاعة مفبركة تماماً في دوري كرة القدم الأمريكية يمكنك إطلاقها الآن وسيصدقها الناس فعلاً؟ | 93 / 91 |
| `tier_3_bold_personal` | How much of loving someone is just agreeing to be constantly inconvenienced? | إلى أي حد يعني حبك لشخص أن ترضى بأن يزعجك باستمرار؟ | 94 / 92 |
| `tier_3_bold_personal` | Whose exact footsteps down the hall could you pick out of a hundred strangers? | صوت خطوات مَن يمكنك تمييزه بدقة في الممر من بين مئة غريب؟ | 93 / 92 |
| `tier_4_spicy_deep` | Where is your current life plan quietly at war with what you actually desire? | أين تخوض خطتك الحالية لحياتك حرباً صامتة ضد ما تريده فعلاً؟ | 93 / 89 |
| `tier_4_spicy_deep` | What instant red flag made you put your clothes back on mid-hookup? | ما التصرف المنفّر المفاجئ الذي جعلك ترتدي ملابسك وتنسحب في منتصف العلاقة؟ | 92 / 90 |
| `tier_5_no_limits` | What on earth are you supposed to do with your hands during oral sex? | ماذا يفترض بك أن تفعل بيديك أصلاً أثناء الجنس الفموي؟ | 92 / 93 |
| `tier_5_no_limits` | When does a regular party officially cross the line into becoming an orgy? | متى تتجاوز الحفلة العادية الخط الأحمر وتتحول رسمياً إلى حفلة جنس جماعي؟ | 92 / 92 |

### Slider Calibration Ladders (~10, ~30, ~50, ~70, ~90)

#### `score_intellectual`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Which famous person do you suspect would be aggressively underwhelming in bed? | من المشهور الذي تشك أن أداءه في السرير مخيب للآمال لأقصى حد؟ |
| ~30 | 30 | Looking back, what was the exact catalyst that completely blew up your old friend group? | لو رجعت بذاكرتك للوراء، ما الموقف بالضبط الذي نسف مجموعة أصدقائك القديمة من أساسها؟ |
| ~50 | 50 | How would you react if your partner casually called their best friend their soulmate whom they chose not to date? | كيف ستتصرف لو وصف شريكك صديقه المقرّب ببساطة بأنه «توأم روحه» الذي اختار ألا يواعده؟ |
| ~70 | 70 | Whose life do you secretly envy a little, even though you'd never choose it? | من الشخص الذي تحسده قليلاً على حياته في سرك، رغم أنك لن تختارها لنفسك أبداً؟ |
| ~90 | 90 | Which deeply held belief of yours could a clever person dismantle in five minutes? | أي قناعة راسخة لديك يستطيع شخص ذكي أن ينسفها في خمس دقائق؟ |

#### `score_embarrassing`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What is the modern male equivalent of a local witch living in the woods? | ما النسخة الرجالية العصرية من الساحرة التي تعيش وحيدة في الغابة؟ |
| ~30 | 30 | Do people who settle down early actually miss out, or are the rest of us just coping? | هل من يرتبطون مبكراً يفوتهم الكثير حقاً، أم أن البقية يبررون لأنفسهم فقط؟ |
| ~50 | 50 | What's the sketchiest paycheck you've ever been offered? | ما أكثر عرض مالي مشبوه تلقّيته في حياتك؟ |
| ~70 | 70 | Have you ever kissed someone whose technique was truly baffling? | هل قبّلت يوماً شخصاً كان أسلوبه في التقبيل محيّراً لدرجة الصدمة؟ |
| ~90 | 90 | Would you rather accidentally blurt out your ex's name or your best friend's name in bed? | هل تفضّل أن يزلّ لسانك في السرير باسم شريكك السابق، أم باسم أعز أصدقائك؟ |

#### `score_emotional_depth`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | What on earth are you supposed to do with your hands during oral sex? | ماذا يفترض بك أن تفعل بيديك أصلاً أثناء الجنس الفموي؟ |
| ~30 | 30 | At what price tag do you quietly RSVP no to a close friend's destination wedding? | عند أي مبلغ تعتذر بهدوء عن حضور حفل زفاف صديق مقرب خارج البلاد؟ |
| ~50 | 50 | Picture yourself on trial for your life—which school of philosophy do you want the judge practicing? | تخيل نفسك في محاكمة مصيرية تتعلق بحياتك، أي مدرسة فلسفية تتمنى أن يتبعها القاضي؟ |
| ~70 | 70 | What do adult children actually owe the parents who raised them? | ما الذي يدين به الأبناء البالغون فعلاً للوالدين اللذين ربياهم؟ |
| ~90 | 90 | What part of ceasing to exist sounds terrifying—and what part quietly sounds like a relief? | ما الذي يرعبك في فكرة الزوال من الوجود، وما الجزء الذي يبدو لك فيها مريحاً في سرك؟ |

#### `score_sensitivity`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Which minor, everyday discourtesy absolutely deserves a trial by combat? | ما قلة الذوق اليومية البسيطة التي تستحق أن نحلها بمبارزة حتى الموت؟ |
| ~30 | 30 | Who in this room always has to turn a casual disagreement into a formal symposium? | من في هذه الجلسة يحوّل دائماً أي خلاف عابر إلى ندوة علمية رسمية؟ |
| ~50 | 50 | If someone demanded to trade lives with you, what's your immediate warning label? | لو أصر أحدهم على تبادل حياته معك، ما التحذير الفوري الذي ستضعه له؟ |
| ~70 | 70 | Whose life story are you definitely cast as the villain in? | في قصة حياة من تلعب دور الشرير بلا منازع؟ |
| ~90 | 90 | Is needing nobody the ultimate form of freedom, or just a socially acceptable way to be lonely? | هل عدم حاجتك لأحد هو قمة الحرية، أم مجرد طريقة مقبولة اجتماعياً لتعيش الوحدة؟ |

#### `score_spice_unfiltered`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | At what minute past the reservation time is it morally acceptable to order appetizers without the late person? | بعد كم دقيقة من موعد الحجز يصبح مقبولاً أخلاقياً طلب المقبلات دون انتظار المتأخر؟ |
| ~30 | 30 | Who in this room is one minor workplace humiliation away from rage-quitting and launching a food truck? | من في هذه الجلسة يكفيه موقف مهين بسيط في العمل ليستقيل في لحظة غضب ويفتح عربة طعام؟ |
| ~50 | 50 | What counts as an ex close enough to require a warning before a group hangout? | متى يكون الحبيب السابق قريباً منكم لدرجة تستوجب تحذيراً مسبقاً قبل أي جمعة أصدقاء؟ |
| ~70 | 70 | How would you go about seducing an exact clone of yourself? | كيف ستغوي نسخة مطابقة تماماً من نفسك؟ |
| ~90 | 90 | What wild experiment would you happily try with a stranger that you would never dare propose to a long-term partner? | ما التجربة المجنونة التي تتحمس لخوضها مع شخص غريب ولا تجرؤ أبداً على اقتراحها على شريك حياتك؟ |

#### `score_familiarity_req`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Spite, panic, ambition, or caffeine—what is actually keeping you going right now? | العناد، الذعر، الطموح، أم الكافيين—ما الذي يبقيك صامداً في الحياة حالياً؟ |
| ~30 | 30 | In a medieval village panic, who in this room is getting accused of witchcraft first and why? | لو اندلع ذعر في قرية من العصور الوسطى، من أول شخص في هذه الجلسة سيتهمونه بالسحر ولماذا؟ |
| ~50 | 50 | What bizarre thing was your dad secretly hoarding or hiding in the basement? | ما الشيء الغريب الذي كان والدك يكدّسه أو يخبئه بالسر في المخزن أو القبو؟ |
| ~70 | 70 | Whose life do you secretly envy a little, even though you'd never choose it? | من الشخص الذي تحسده قليلاً على حياته في سرك، رغم أنك لن تختارها لنفسك أبداً؟ |
| ~90 | 90 | When did you last lock eyes with an SO's parents while thinking about what you did to their child? | متى آخر مرة تلاقت عيناك بوالدي شريكك وأنت تتذكر ما فعلته بابنهما؟ |

#### `score_humor_playful`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | How much of loving someone is just agreeing to be constantly inconvenienced? | إلى أي حد يعني حبك لشخص أن ترضى بأن يزعجك باستمرار؟ |
| ~30 | 30 | Which unhealthy coping habit do you defend the hardest? | ما أكثر عادة غير صحية تهرب إليها من الضغوط وتدافع عنها بشراسة؟ |
| ~50 | 50 | Would you rather have every photo of you slightly blurry or every video of you completely silent? | هل تفضل أن تكون كل صورك مهزوزة قليلاً أم كل فيديوهاتك صامتة تماماً؟ |
| ~70 | 70 | When someone picks you up for a date, is honking from the curb a cardinal sin or totally fine? | عندما يمر شخص ليأخذك في موعد، هل استخدام منبه السيارة من أمام الباب خطيئة لا تُغتفر أم أمر عادي تماماً؟ |
| ~90 | 90 | Which minor, everyday discourtesy absolutely deserves a trial by combat? | ما قلة الذوق اليومية البسيطة التي تستحق أن نحلها بمبارزة حتى الموت؟ |

#### `score_controversy`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Where is your current life plan quietly at war with what you actually desire? | أين تخوض خطتك الحالية لحياتك حرباً صامتة ضد ما تريده فعلاً؟ |
| ~30 | 30 | If we had to play werewolf right now, who at this table is getting voted out first? | لو لعبنا لعبة «المستذئب» الآن، من أول شخص على هذه الطاولة سنصوّت لإخراجه؟ |
| ~50 | 50 | Would you rather have skin that changes color with your emotions or a daily tattoo of yesterday's actions? | هل تفضل جلداً يتغير لونه حسب مشاعرك، أم وشماً يظهر كل صباح ويفضح أفعال أمسك؟ |
| ~70 | 70 | Which early belief or dogma did you have to violently unlearn as an adult? | ما القناعة أو المسلمة القديمة التي اضطررت لاقتلاعها من عقلك بقسوة عندما كبرت؟ |
| ~90 | 90 | Be honest: do open relationships actually work, or is it just a slow-motion breakup simulator? | بصراحة: هل تنجح العلاقات المفتوحة فعلاً، أم أنها مجرد انفصال بالتصوير البطيء؟ |

#### `score_energy_pace`

| Target | Actual | English (`text_en`) | Light Modern Arabic (`text_ar`) |
| ---: | ---: | :--- | :--- |
| ~10 | 10 | Who in your life quietly kept you afloat during your absolute lowest year? | من الشخص الذي أبقاك متماسكاً بصمت خلال أسوأ سنة في حياتك؟ |
| ~30 | 30 | What's the one question about me you've always wondered but figured was none of your business? | ما السؤال الوحيد عني الذي طالما دار في بالك، لكنك قلت إنه ليس من شأنك؟ |
| ~50 | 50 | What's the dumbest \"be a man\" rule you actually bought into growing up? | ما أغبى قاعدة عن «كن رجلاً» صدّقتها فعلاً وأنت تكبر؟ |
| ~70 | 70 | What's the worst meal you've ever cooked and still shamelessly tried to serve to someone else? | ما أسوأ وجبة طبختها في حياتك وقدّمتها لغيرك بكل جرأة وبدون ذرة خجل؟ |
| ~90 | 90 | In a medieval village panic, who in this room is getting accused of witchcraft first and why? | لو اندلع ذعر في قرية من العصور الوسطى، من أول شخص في هذه الجلسة سيتهمونه بالسحر ولماذا؟ |
