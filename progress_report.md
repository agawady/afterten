# AfterTen · Live Progress Snapshot

- **Last Updated:** 2026-12-24
- **Live Site:** `https://afterten.web.app/` (verified `HTTP 200`, `Cache-Control: no-cache`, `0` console / network errors)
- **Live Production Count:** **`11,235`** (100% EN + Light Modern Arabic parity)
- **Global Mean `quality_score`:** **`89.01 / 100`** (latest `11k` Pro wave avg **`94.23 / 100`**, strict `>= 92/100` floor)
- **Dynamic Player-Name Cards:** **`1,053`** (`vs2`, `spotlight2`, `rank3` — auto-activates at 3+/4+ players)
- **Quarantined Silly Cards (local side DB):** **`2,000`** (`data/quarantined_silly_questions.sqlite`, NOT live)
- **Unique Root Domains:** **`267`**
- **Hard Invariants:** `json_leaks=0`, `none_leaks=0`, `esc_quote_leaks=0`, `broken_placeholders=0`, `cliche_leaks=0`, `arabic_antipattern_leaks=0`

## Live Breakdown

### Boundary Tiers (all >= `1,417`)
| Tier | Count |
| :--- | ---: |
| `tier_1_universal_safe` | `1,417` |
| `tier_2_casual_candid` | `3,686` |
| `tier_3_bold_personal` | `3,097` |
| `tier_4_spicy_deep` | `1,471` |
| `tier_5_no_limits` | `1,564` |

### Primary Categories
| Category | Count |
| :--- | ---: |
| `familiarity` | `2,654` |
| `playful_debate` | `2,015` |
| `deep_bond` | `1,952` |
| `spicy_unfiltered` | `1,630` |
| `group_dynamic` | `1,201` |
| `intellectual` | `1,135` |
| `icebreaker` | `648` |

### Theme Flavors (all 12 themes >= `170`)
`universal: 8,266` · `work_ambition: 432` · `psychology: 354` · `money_lifestyle: 349` · `food: 242` · `movies_tv: 241` · `pop_culture: 239` · `travel: 227` · `tech_ai: 206` · `books_ideas: 202` · `music: 195` · `sports: 170` · `gaming: 170`

## Automated Verification Suite (`scripts/test_deck_randomization.mjs`)
- Zero intra-deck duplicates across 20 decks (`1,200` cards): **PASS**
- Avg pairwise cross-room overlap WITHOUT seen-history: **`1.56%`** (target `< 15%`): **PASS**
- 15 consecutive `Chill Hangout` rooms w/ seen-history: **`900/900` unique**: **PASS**
- 10 consecutive `T4+T5` rooms w/ seen-history: **`600/600` unique**: **PASS**
- 5-seed avg emotional depth steering: `Chill = 31.3` vs **`Deep = 55.8`**: **PASS**
- `Office Safe` purity: **`60/60` Tier 1**: **PASS**
- Dynamic auto-gating: `p1=0`, `p2=0`, `p3=13 (0 rank3)`, `p4=13`, `toggle OFF=0`: **PASS**

## Optional Next Improvements (If Requested Later)
- Expand `icebreaker` (`648`) toward `1,000+` if desired.
- Review `data/quarantined_silly_questions.sqlite` or live Firestore `feedback/` ratings from real playtests to fine-tune rankings further.
- For full agent context & quality standards, see [`AGENTS.md`](AGENTS.md) and [`QUESTION_GENERATION_AND_QUALITY_GUIDE.md`](QUESTION_GENERATION_AND_QUALITY_GUIDE.md).
