# Operator Runbook: Autonomous Multi-Agent Bilingual Question Database Engine

## 1. Environment Setup

```powershell
cd C:\Users\DELL\.gemini\antigravity\scratch\question-engine
.\.venv\Scripts\Activate.ps1
engine init
engine status
```

## 2. Core Repeatable CLI Commands

### Initialize or Inspect State
```powershell
engine init
engine status
```

### Run a Full Multi-Hour Collaborative Discovery + Reasoning Wave
```powershell
# Standalone API mode (set GEMINI_API_KEY, OPENAI_API_KEY, or OLLAMA_HOST)
engine run-wave --mode full --hours 8 --backend gemini

# Discovery + ONNX semantic deduplication only (e.g., before Antigravity workflow orchestration)
engine run-wave --mode discovery --max-crawl-urls 600
```

### Horizontal Targeted Expansion (New Theme Flavors / Occasion Packs / Sparse Tiers)
```powershell
engine expand --focus tier_5_no_limits --target 1500
engine expand --focus movies_tv --target 400
engine expand --focus road_trip_occasion --target 500
```
> **Horizontal-Only Scaling Guard:** Once the pure universal pool (`is_theme_sprinkle = 0`) crosses 10,500 questions, `engine expand --focus universal` is blocked by default to prevent disguised premise-recycling. Always scale beyond 10,000–12,000 strictly horizontally through new thematic flavors, occasion packs (`road_trip`, `holiday_dinner`, `couples_night`, `team_offsite`, `family_reunion`), or cultural perspectives.

### Refinement & Polish Pass (Re-Auditing Older Waves)
```powershell
engine refine-pass --min-age-waves 1 --prune-bottom-pct 5.0
```

### Dedicated Bilingual Parity & Light Modern Arabic Sweep
```powershell
engine localize-audit --bounce-flagged
```

### Full Coverage, Quintile, Similarity & 50-Session Bilingual Stress Test
```powershell
engine audit --similarity --out-json logs/latest_audit.json
```

### Build Production Deliverables (`/deliverables`)
```powershell
engine export --out-dir deliverables
```

## 3. Reference App Query Pattern (Weighted-Distance Soft Ranking + Cluster Spacing)

Never intersect 9 strict slider ranges simultaneously (which starves decks). Instead, apply hard filters on `status = 'production'`, `boundary_tier`, and `seen_ids`, and rank candidates by weighted Manhattan distance across target sliders with `concept_cluster_id` anti-repetition spacing:

```sql
SELECT q.*,
       (
         1.0 * ABS(q.score_intellectual - :target_intellectual) +
         1.0 * ABS(q.score_embarrassing - :target_embarrassing) +
         1.2 * ABS(q.score_emotional_depth - :target_emotional_depth) +
         1.0 * ABS(q.score_sensitivity - :target_sensitivity) +
         1.5 * ABS(q.score_spice_unfiltered - :target_spice_unfiltered) +
         1.0 * ABS(q.score_familiarity_req - :target_familiarity_req) +
         1.0 * ABS(q.score_humor_playful - :target_humor_playful) +
         1.0 * ABS(q.score_controversy - :target_controversy) +
         1.0 * ABS(q.score_energy_pace - :target_energy_pace)
       ) - (0.15 * q.quality_score) - (0.10 * q.playtest_engagement_score) AS rank_cost
FROM questions q
WHERE q.status = 'production'
  AND q.boundary_tier IN ('tier_1_universal_safe', 'tier_2_casual_candid')
ORDER BY rank_cost ASC, q.quality_score DESC
LIMIT 500;
```
Then iterate in application code, skipping any `id` in `seen_ids` and skipping any `concept_cluster_id` already drawn in the current session deck, mixing ~75–85% universal (`is_theme_sprinkle = 0`) and ~15–25% preferred theme sprinkles (`is_theme_sprinkle = 1`).
