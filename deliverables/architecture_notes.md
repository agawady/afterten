# Architecture Notes: Autonomous Multi-Agent Bilingual Social Question Database Engine (EN + AR)

## 1. Architectural Vision & Core Principles

The **Question Engine** (`question-engine`) is a durable, resumable, checkpointed multi-agent data engineering platform built to construct and continuously expand a production-grade bilingual (English + Light Modern Conversational MSA Arabic) social hangout question database.

Core engineering invariants:
1. **Database-First Shared State Machine:** Every agent reads from and writes to a single source of truth — **SQLite in WAL mode** (`data/engine.sqlite`) with indexed operational tables, FTS5 full-text indexes for both English and Arabic, normalized join tables, and binary `float32` semantic embedding storage. No agent communicates by dumping loose text files into folders.
2. **Closed-Loop Adversarial & Craft Feedback:** Quality is never single-pass. Two mandatory closed critique loops operate directly on database states:
   - **Editorial Loop:** `agent_refiner` -> `agent_playtester` -> (`approved` | `needs_rewrite` with structured critique -> `agent_refiner`, up to 2 rewrite cycles -> hard `rejected`).
   - **Bilingual Craft Loop:** `agent_localizer` -> `agent_arabic_critic` -> (`bilingual_verified` | `needs_retranslation` with line-level rewrite guidance -> `agent_localizer`, up to 2 retranslation cycles -> hard `rejected`).
3. **Dual-Backend Execution Model (Repeatable Anywhere):**
   - **Antigravity Multi-Agent Workflow Bridge (`--backend workflow`):** Orchestrates specialized parallel/pipelined AI agents directly over SQLite claim-batches with structured JSON schemas, per-item exception isolation, and automatic checkpointing.
   - **Direct Provider Backends (`--backend gemini|openai|anthropic|ollama`):** Built into the standalone CLI so operators can run `engine run-wave`, `engine expand`, `engine refine-pass`, `engine localize-audit`, and `engine audit` on any machine with standard API credentials.
4. **Zero-Approximation Semantic Anti-Repetition & Distinct-Story Trigger Enforcement:**
   - Dense embeddings (`BAAI/bge-small-en-v1.5`, 384-dim via ONNX `fastembed`) computed for every candidate and production question.
   - Exhaustive chunked cosine similarity matrix checks guarantee **0 production pairs >= 0.83** cosine similarity.
   - Borderline pairs in the **`0.75–0.83`** band are automatically routed to `agent_deduper_adjudicator` to execute the **Distinct-Story Trigger Test** (*"Would the same person tell the same story to answer both?"*), merging disguised premise-recyclers into the sharpest phrasing.
   - Structural opening-template extraction enforces the **<= 2% framing template cap** globally.
5. **No Censorship at Maximum Level — Precision Tagging & Boundary Isolation:**
   - `tier_5_no_limits` questions are never sanitized, softened, or dropped for boldness, explicitness, or dark humor (in either EN or AR).
   - Hard deterministic invariant guards in the DB promotion gate guarantee **0% boundary-tag leakage** (`tier_4`/`tier_5` cannot carry `coworker_friendly`, `safe_for_anyone`, or `zero_awkwardness`; `tier_1`/`tier_2` cannot carry `no_limits`, `spicy_adult`, `taboo`, `dark_humor`).

---

## 2. Finalized Multi-Agent Topology

We refine and expand the baseline 3-layer topology into **11 specialized Layer A Discovery Hunters**, **9 specialized Layer B Reasoning & Craft Agents**, and **1 Layer C Meta-Orchestrator**.

```mermaid
flowchart TD
    O["Layer C: Lead Orchestrator (Coverage Heatmaps, Bounty Briefs, Calibration Meta-Loop)"]
    DB[("SQLite WAL State Machine + Embeddings + FTS5")]

    subgraph LayerA["Layer A: 11 Specialized Discovery & Snowball Hunters"]
        H1["Cool/Casual & Coworker Hunter"]
        H2["Familiarity & Perception Hunter"]
        H3["Playful Debate, Humor & Chaos Hunter"]
        H4["Intellectual, Salon & Ask-HN Hunter"]
        H5["Deep Bond & Storytelling Hunter"]
        H6["Spicy, Taboo & No-Limits Hunter"]
        H7["Group Dynamics & Room Hunter"]
        H8["Theme-Sprinkle Hunters (12 Flavors)"]
        H9["Native Arabic Community & Podcast Hunter"]
        H10["Deep Comment-Tree & API Miner (HN/Reddit/SE)"]
        H11["Snowball Outbound Link & Transcript Crawler"]
    end

    subgraph LayerB["Layer B: 9 Specialized Deep-Reasoning & Craft Agents"]
        B1["agent_extractor (Noise Stripper & Atomizer)"]
        B2["agent_deduper (Embedding Clustering + Concept Naming)"]
        B3["agent_deduper_adjudicator (0.75-0.83 Distinct-Story Trigger Judge)"]
        B4["agent_refiner (Spoken Hook Sharpener + Follow-Up + Twist)"]
        B5["agent_playtester (Adversarial Hangout Simulator)"]
        B6["agent_tagger (Boundary Tier, Taxonomy & Theme Classifier)"]
        B7["agent_calibrator (9-Axis Anchor Scorer + Pairwise Auditor)"]
        B8["agent_localizer (EN <-> Light Modern Witty MSA Transcreator)"]
        B9["agent_arabic_critic (Aloud Arabic Rhythm & Anti-Calque Reviewer)"]
    end

    O -->|"Bounty Briefs & Crawl Priority"| LayerA
    LayerA -->|"raw_pages & raw_candidates"| DB
    DB --> B1 --> B2 --> B3 --> B4
    B4 --> B5
    B5 -->|"needs_rewrite (<=2 cycles)"| B4
    B5 -->|"playtested"| B6 --> B7 --> B8 --> B9
    B9 -->|"needs_retranslation (<=2 cycles)"| B8
    B9 -->|"bilingual_verified -> Promotion Gate"| DB
    DB -->|"Live Heatmaps & Audits"| O
```

### Rationale for Topology Refinements

1. **Splitting `agent_deduper` into `agent_deduper` (Embedding + Clustering) and `agent_deduper_adjudicator` (LLM Distinct-Story Trigger Judge):**
   - Exact cosine similarity (`>= 0.83`) and template caps are fast, deterministic mathematical operations on 384-dim embeddings.
   - Disguised premise recycling in the `0.75–0.83` cosine band requires human-like narrative reasoning (*"Will a player tell the exact same memory for both prompts?"*). Separating these keeps deterministic deduplication blazing fast while dedicating focused LLM reasoning strictly to borderline pairs.
2. **Adding Dedicated `Deep Comment-Tree & API Miner` + `Snowball Outbound Link & Transcript Crawler`:**
   - The highest-signal hangout questions rarely live in generic SEO "100 icebreakers" blog posts—they live inside nested community threads (Ask HN, Reddit AskReddit/CasualConversation/AskMen/AskWomen/TooAfraidToAsk/NoStupidQuestions/WouldYouRather/DeepThoughts, StackExchange Interpersonal/Worldbuilding, forum archives, indie card game sites, podcast transcripts, and Arabic community discussions like Reddit Arab subs, Hsoub I/O, Quora Arabic, and Arabic cultural/podcast sites).
   - Whenever any domain yields >= 5 high-scoring extracted candidates, the Snowball module automatically extracts outbound links, cited card decks, related threads, and archive pages into `crawl_queue` with elevated priority, enforcing `robots.txt` and per-domain politeness delays.
3. **Keeping `agent_tagger` and `agent_calibrator` Distinct, Plus Adding Pairwise Calibration Passes:**
   - Tagging and Boundary Tier classification require categorical precision and strict safety-isolation rules.
   - Continuous 0–100 slider calibration across 9 axes requires anchor-ladder discipline AND post-hoc cross-batch pairwise ranking comparisons so distributions span all 5 quintiles (`0–20`, `21–40`, `41–60`, `61–80`, `81–100`) smoothly without LLM 50–75 clumping.
4. **Native Arabic Bidirectional Flow:**
   - Questions discovered from native Arabic sources enter with `original_language = 'ar'`. `agent_localizer` transcreates them into crisp spoken English AND polishes the Arabic into universal Light Modern Conversational MSA (`الفصحى الخفيفة العصرية`) while preserving regional wit; `agent_arabic_critic` still audits the Arabic text for universal Arab-world clarity and spoken rhythm.

---

## 3. Shared State Machine & Transition Rules

Every record in `questions` progresses through an explicit, auditable state machine:

| State | Owner (Next Agent) | Description |
| :--- | :--- | :--- |
| `raw_candidate` (in `raw_candidates`) | `agent_extractor` / `agent_deduper` | Extracted atomic candidate with source URL, domain, hunter tag, and language. |
| `deduped` | `agent_refiner` | Passed deterministic cliché/trivia pre-filter and semantic deduplication (`< 0.83` vs existing). |
| `refined` | `agent_playtester` | Rewritten into crisp spoken English (<= 28 words target), with optional `follow_up_en`, `twist_variant_en`, and `concept_cluster_id`. |
| `needs_rewrite` | `agent_refiner` | Bounced back by `agent_playtester` with structured JSON critique (`rewrite_cycles < 2`). |
| `playtested` | `agent_tagger` | Passed adversarial hangout simulation (`quality_score >= 82`, `playtest_engagement_score >= 80`, `originality_score >= 75`). |
| `tagged` | `agent_calibrator` | Assigned `primary_category`, `boundary_tier`, `vibe_tags`, `relationship_tiers`, `group_formats`, `theme_flavors`, `is_theme_sprinkle`, `answer_mechanic`, `est_discussion_mins`. |
| `tagged_and_calibrated` | `agent_localizer` | Scored on all 9 continuous `0–100` sliders against explicit anchor ladders. |
| `needs_recalibration` | `agent_calibrator` | Flagged by cross-batch pairwise auditor or quintile check for score recalibration. |
| `localized` | `agent_arabic_critic` | Transcreated into Light Modern Conversational MSA (`text_ar`, `follow_up_ar`, `twist_variant_ar`). |
| `needs_retranslation` | `agent_localizer` | Bounced back by `agent_arabic_critic` with line-level anti-calque/rhythm feedback (`retranslation_cycles < 2`). |
| `bilingual_verified` | Promotion Gate (Deterministic + Final Embedding Guard) | Signed off by `agent_arabic_critic` (`translation_quality_score >= 85`, `arabic_naturalness_score >= 85`). |
| `production` | Live Production Pool | Passed ALL automated gates (thresholds, cliché banlist, controlled-tag validation, boundary-tier purity, `< 0.83` cosine uniqueness, `<= 2%` template cap). |
| `rejected` | Terminal | Failed quality, cliché, trivia, dead-end, or max bounce-back limit (reason logged in `rejection_reason`). |
| `archived_duplicate` | Terminal | Merged/archived as semantic duplicate or disguised premise-recycler under the Distinct-Story Trigger Test. |

---

## 4. Database Schema & Indexing Strategy

Operational and production tables live in `data/engine.sqlite` (WAL mode, `synchronous=NORMAL`, `foreign_keys=ON`):

1. **`questions`**: Full schema per Section 4 of the Design Document (`id`, bilingual `text`/`follow_up`/`twist_variant`, `original_language`, `raw_text_original`, `primary_category`, `boundary_tier`, `concept_cluster_id`, all 9 `score_*` sliders, JSON tag columns + `is_theme_sprinkle`, `answer_mechanic`, `est_discussion_mins`, quality/playtest/originality/translation/arabic scores, `rewrite_cycles`, `retranslation_cycles`, `agent_critique_log`, `edit_status`, `source_urls`, `discovered_by_agent`, `wave_id`, `status`, `rejection_reason`, `framing_template`, timestamps).
2. **`tag_taxonomy`**: Controlled bilingual vocabulary (`slug`, `tag_group`, `label_en`, `label_ar`, `description_en`, `description_ar`).
3. **`question_tags`**: Normalized join table (`question_id`, `tag_slug`, `tag_group`) indexed on `(tag_slug, question_id)` for sub-millisecond app filtering.
4. **`crawl_sources`**: Domain-level crawl registry (`domain`, `hunter_type`, `urls_crawled`, `candidates_extracted`, `production_yield`, `last_crawled_at`, `robots_allowed`).
5. **`crawl_queue`**: Resumable URL queue (`url`, `domain`, `hunter_type`, `focus_hint`, `priority`, `depth`, `discovered_from_url`, `status`, `http_status`, `attempts`, `wave_id`, `error_message`).
6. **`raw_candidates`**: Atomic extracted candidates (`id`, `raw_text`, `language`, `source_url`, `domain`, `hunter_type`, `focus_hint`, `context_snippet`, `wave_id`, `status`, `question_id`, `created_at`).
7. **`concept_clusters`**: Canonical trope/premise clusters (`cluster_id`, `canonical_label`, `theme_hint`, `production_count`, `created_at`).
8. **`embeddings`**: Binary `float32` L2-normalized vectors (`entity_type`, `entity_id`, `model_name`, `dim`, `vector_blob`, `created_at`) for fast vectorized cosine similarity.
9. **`wave_runs`**: Audit log of repeatable CLI waves (`wave_id`, `mode`, `focus`, `started_at`, `finished_at`, `duration_seconds`, `status`, `stats_json`).
10. **`calibration_audits`**: Pairwise slider monotonicity, quintile distribution, boundary-leak, disguised-duplicate, and 50-session app stress-test audit records.
11. **FTS5 Virtual Tables**: `questions_fts_en` and `questions_fts_ar` (with `unicode61` tokenizer) synchronized on production promotion/export.
12. **App-Ready Production Views**: Pre-built SQL views for common app presets (`v_preset_office_safe`, `v_preset_casual_friends`, `v_preset_deep_midnight`, `v_preset_theme_sprinkles`, `v_preset_maximum_no_limits`) plus parameterized weighted-distance soft-ranking reference queries with `concept_cluster_id` spacing.

---

## 5. Horizontal Scaling & Repeatability Design

- **Idempotency:** Every crawl URL is normalized and unique-indexed; every candidate is content-hashed and semantically checked against the entire existing embedding index before entering refinement.
- **Horizontal-Only Expansion Beyond ~12,000:** The CLI enforces a soft universal saturation guard when `is_theme_sprinkle = 0` exceeds 10,000, prompting/routing `engine expand` strictly toward new thematic sprinkle domains, occasion packs (`road_trip`, `family_gathering`, `couples_night`, `holiday_dinner`, `team_offsite`, `first_date`, `college_reunion`, etc.), and cultural angles rather than paraphrasing existing universal tropes.
- **Resumability & Crash Recovery:** Every batch claim sets a lease timestamp; crashed or interrupted workers automatically release stale claims on restart, and `wave_runs` records incremental progress after every stage.
