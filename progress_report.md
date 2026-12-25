# AfterTen · Live Progress Snapshot

- **Last Updated:** 2026-12-25
- **Live Site:** `https://afterten.web.app/` (verified `HTTP 200`, `Cache-Control: no-cache`, `0` console / network errors)
- **Live Production Count:** **`12,705`** (single-row multi-mode, 100% EN + Light Modern Arabic parity)
- **Global Mean `quality_score`:** **`89.61 / 100`** (latest `choice_predict` Pro double-check: **`94.97`** quality / **`94.61`** balance / **`96.28`** Arabic)
- **Dynamic Player-Name Cards:** **`2,699`** (`predict1` 2+: `1,415` · `vs2` 3+: `610` · `spotlight2` 3+: `322` · `rank3` 4+: `352`)
- **Unified `choice_predict` Secret-Vote Cards:** **`1,568`** (**ALL triple-mode**, `0` duplicate rows! `T1: 331` · `T2: 316` · `T3: 281` · `T4: 333` · `T5: 307`)
- **Quarantined Silly Cards (local side DB):** **`2,000`** (`data/quarantined_silly_questions.sqlite`, NOT live)
- **Unique Root Domains:** **`268`**
- **Hard Invariants:** `json_leaks=0`, `none_leaks=0`, `esc_quote_leaks=0`, `broken_placeholders=0`, `broken_choice_cards=0`, `cliche_leaks=0`, `arabic_antipattern_leaks=0`

## Live Breakdown

### Boundary Tiers (all >= `1,697`)
| Tier | Count |
| :--- | ---: |
| `tier_1_universal_safe` | `1,697` |
| `tier_2_casual_candid` | `3,979` |
| `tier_3_bold_personal` | `3,398` |
| `tier_4_spicy_deep` | `1,777` |
| `tier_5_no_limits` | `1,854` |

### Primary Categories
| Category | Count |
| :--- | ---: |
| `familiarity` | `2,843` |
| `deep_bond` | `2,210` |
| `playful_debate` | `2,171` |
| `spicy_unfiltered` | `1,861` |
| `group_dynamic` | `1,487` |
| `intellectual` | `1,397` |
| `icebreaker` | `736` |

### Theme Flavors (all 12 themes >= `181`)
`universal: 9,344` · `work_ambition: 461` · `money_lifestyle: 432` · `psychology: 429` · `tech_ai: 269` · `travel: 268` · `food: 256` · `movies_tv: 254` · `books_ideas: 245` · `pop_culture: 239` · `music: 195` · `gaming: 190` · `sports: 181`

## Automated Verification Suite (`scripts/test_deck_randomization.mjs`)
- Zero intra-deck duplicates across 20 decks (`1,200` cards): **PASS**
- Avg pairwise cross-room overlap WITHOUT seen-history: **`1.26%`** (target `< 15%`): **PASS**
- 15 consecutive `Chill Hangout` rooms w/ seen-history: **`900/900` unique**: **PASS**
- 10 consecutive `T4+T5` rooms w/ seen-history: **`600/600` unique**: **PASS**
- 5-seed avg emotional depth steering: `Chill = 32.4` vs **`Deep = 56.8`**: **PASS**
- `Office Safe` purity: **`60/60` Tier 1**: **PASS**
- Dynamic auto-gating: `p1=0`, `p2=18 interactive (8 predict1)`, `p3=23 (0 rank3)`, `p4=21`, `toggle OFF=0`: **PASS**
- `choice_predict` invariants & weighted mode selection: **`1,568` live (`1,568` triple-mode), `p2=13/60`, `p3=13/60`, `choiceWeight=71.5%`**: **PASS**

## Optional Next Improvements (If Requested Later)
- Expand `icebreaker` (`736`) toward `1,000+` if desired.
- Clean up `15` legacy boundary tag leaks from early `wave_2`–`wave_25` pools.
- Review `data/quarantined_silly_questions.sqlite` or live Firestore `feedback/` ratings from real playtests to fine-tune rankings further.
- For full agent context & quality standards, see [`AGENTS.md`](AGENTS.md) and [`QUESTION_GENERATION_AND_QUALITY_GUIDE.md`](QUESTION_GENERATION_AND_QUALITY_GUIDE.md).
