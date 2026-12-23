# AfterTen · Live Progress Snapshot

- **Last Updated:** 2026-12-23
- **Live Site:** `https://afterten.web.app/` (verified `HTTP 200`, `Cache-Control: no-cache`, `0` console / network errors)
- **Live Production Count:** **`10,119`** (100% EN + Light Modern Arabic parity)
- **Global Mean `quality_score`:** **`88.44 / 100`**
- **Dynamic Player-Name Cards:** **`743`** (`vs2`, `spotlight2`, `rank3` — auto-activates at 3+/4+ players)
- **Quarantined Silly Cards (local side DB):** **`2,000`** (`data/quarantined_silly_questions.sqlite`, NOT live)
- **Unique Root Domains:** **`266`**
- **Hard Invariants:** `json_leaks=0`, `none_leaks=0`, `esc_quote_leaks=0`, `broken_placeholders=0`, `cliche_leaks=0`, `arabic_antipattern_leaks=0`

## Live Breakdown

### Boundary Tiers (all > `1,240`)
| Tier | Count |
| :--- | ---: |
| `tier_1_universal_safe` | `1,241` |
| `tier_2_casual_candid` | `3,453` |
| `tier_3_bold_personal` | `2,826` |
| `tier_4_spicy_deep` | `1,257` |
| `tier_5_no_limits` | `1,342` |

### Primary Categories
| Category | Count |
| :--- | ---: |
| `familiarity` | `2,499` |
| `playful_debate` | `1,921` |
| `deep_bond` | `1,771` |
| `spicy_unfiltered` | `1,480` |
| `intellectual` | `954` |
| `group_dynamic` | `891` |
| `icebreaker` | `603` |

### Theme Flavors
`universal: 7,480` · `work_ambition: 406` · `psychology: 319` · `money_lifestyle: 298` · `pop_culture: 239` · `food: 222` · `movies_tv: 213` · `tech_ai: 186` · `travel: 185` · `music: 177` · `books_ideas: 158` · `sports: 157` · `gaming: 137`

## Automated Verification Suite (`scripts/test_deck_randomization.mjs`)
- Zero intra-deck duplicates across 20 decks (`1,200` cards): **PASS**
- Avg pairwise cross-room overlap WITHOUT seen-history: **`1.48%`** (target `< 15%`): **PASS**
- 15 consecutive `Chill Hangout` rooms w/ seen-history: **`900/900` unique**: **PASS**
- 10 consecutive `T4+T5` rooms w/ seen-history: **`600/600` unique**: **PASS**
- 5-seed avg emotional depth steering: `Chill = 29.9` vs **`Deep = 53.4`**: **PASS**
- `Office Safe` purity: **`60/60` Tier 1**: **PASS**
- Dynamic auto-gating: `p1=0`, `p2=0`, `p3=13 (0 rank3)`, `p4=13`, `toggle OFF=0`: **PASS**

## Optional Next Improvements (If Requested Later)
- Expand `gaming` from `137` → `150+` (only remaining theme slightly below 150).
- Expand `icebreaker` (`603`) and `intellectual` (`954`) toward `1,000+` if desired.
- Review `data/quarantined_silly_questions.sqlite` or live Firestore `feedback/` ratings from real playtests to fine-tune rankings further.
- For full agent context & quality standards, see [`AGENTS.md`](AGENTS.md) and [`QUESTION_GENERATION_AND_QUALITY_GUIDE.md`](QUESTION_GENERATION_AND_QUALITY_GUIDE.md).
