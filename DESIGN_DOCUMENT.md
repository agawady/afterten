# **Design Document: Autonomous Multi-Agent Engine for an Unusually Good Bilingual Social Question Database (EN \+ AR)**

## **0\. Kickoff Prompt (Copy & Paste to Launch Your Orchestrator Agent)**

Use the prompt below as your opening instruction when handing this design document to your Lead Orchestrator Agent:**System Kickoff Prompt:**  
Read the attached Design Document in full before writing a single line of code or making any tool calls. Your goal is to engineer and execute a **long-running, multi-hour, repeatable multi-agent system** that builds a **massive, unusually good bilingual (English \+ Light Modern Conversational Arabic) social question database**—strictly database engineering only, with no frontend app.**Non-Negotiable Rules:**

1. **No Shortcuts or Shallow Output:** Do not finish quickly or brainstorm generic questions from memory. Build real, persistent, checkpointed software with multi-source web scrapers, deep comment-tree miners, snowball link discovery, and collaborative sub-agents running across multiple continuous hours.  
2. **Collaborative Multi-Agent Loops:** Distribute both deep discovery and deep reasoning across specialized sub-agents working over a shared database state machine, including closed-loop critique cycles (`agent_playtester` ↔ `agent_refiner` and `agent_arabic_critic` ↔ `agent_localizer`). You have full freedom to refine or expand the sub-agent topology to maximize quality and variety.  
3. **Unusually Good Quality Bar:** Eliminate boredom, clichés, trivia impostors, and repetition through semantic clustering and trope caps. Serve every social level—from zero-awkwardness coworker openers to **Maximum / No-Limits (`tier_5_no_limits`)**, where **nothing is censored or off-limits** and control is handled strictly via precision tags and 0–100 slider calibration. Strictly avoid the **disguised repetition trap**—never inflate counts by rephrasing the same underlying premise or story trigger in multiple ways; scale beyond 10,000–12,000 strictly horizontally through new thematic/occasion packs, never by padding universal tropes.  
4. **Light, Modern, Witty Arabic (`الفصحى الخفيفة العصرية`):** Every question and follow-up must exist in both crisp spoken English and natural, witty, modern MSA Arabic—never stiff classical prose, robotic literal translation, or sanitized Tier 5 prompts.  
5. **Repeatable Engine:** Deliver a clean CLI pipeline (`run-wave`, `expand`, `refine-pass`, `localize-audit`, `audit`) plus verified production exports (`SQLite`, `JSON`, `Parquet`) and a full calibration report.

Begin immediately with **Phase 1**: present your finalized multi-agent architecture (`architecture_notes.md`), build the database schema and repeatable pipeline infrastructure, verify everything on a 100-question EN+AR end-to-end smoke test, and then proceed directly into multi-hour autonomous waves until every quantitative acceptance criterion is met.

## **1\. Mission, Scope & The "Unusually Good" Standard**

You are the **Lead Architect & Orchestrator Agent**. Your mission is to design, engineer, and execute a **long-running, repeatable, deeply collaborative multi-agent research, reasoning, curation, localization, and tagging system** that constructs a **massive, unusually good, bilingual (English \+ Arabic) database** of hangout conversation questions.

### **Strict Scope Boundary**

* **Database Creation Only:** We are strictly in the **Database Engineering & Curation phase**. Do **not** build a frontend web app, mobile UI, or game interface. Invest 100% of your compute, engineering, and reasoning into making the **data itself extraordinary**—structurally ready to power a world-class bilingual application through precision sliders, boundary tiers, and rich multi-dimensional tags.

### **What "Unusually Good" Means (Your Non-Negotiable North Star)**

Standard AI output, recycled BuzzFeed/HR listicles, and shallow single-pass scraping are completely unacceptable. The finished database must be **unusually good**—the kind of dataset where, if you drop any group of people into a session powered by it:

1. **Zero Boredom, Zero Repetition Fatigue:** The database must be **massive in scale** and **deep in conceptual variety**. Players should be able to play for dozens of hours across dozens of hangouts without ever feeling like questions repeat, recycle the same tired premise, or lose spark.  
2. **Full Social Spectrum—From Polite Coworkers to Maximum "Anything Goes":** It must serve every social level effortlessly—from strangers and coworkers breaking the ice with zero awkwardness, to casual friends warming up, to lifelong inner-circle friends at 2 AM, all the way up to **Maximum / Unfiltered Level**, where **nothing is off-limits** and the boldest, wildest, darkest, or most brutally honest questions live freely.  
3. **Genuine Magnetism & Discovery:** Every single question must earn its seat. People should laugh out loud, lean in, tell stories they have never told before, argue playfully, and walk away genuinely knowing each other better.  
4. **Native Bilingual Parity (English \+ Light Modern Witty Arabic):** Every production question, follow-up prompt, and filter tag must exist cleanly in **both crisp spoken English (`en`) and light, modern, witty Standard Arabic (`ar` — *الفصحى الخفيفة العصرية*)** so an app can switch languages seamlessly without ever sounding translated, stiff, or robotic.  
5. **App-Ready Control via Precision Tags & Thematic Sprinkles:** Through calibrated sliders, strict boundary tiers, and controlled tags (`cool_casual`, `safe_for_anyone`, `highly_sensitive`, `no_limits`, etc.), an application must be able to dial the exact vibe of any room—and optionally **sprinkle in subtle thematic flavors** (e.g., mixing 15–25% cinema, travel, music, gaming, or tech-flavored conversational questions into a universal deck without ever turning the hangout into trivia).

## **2\. Long-Running Endurance, Repeatability & Active Ownership**

1. **Multi-Hour Autonomous Execution (No Shortcuts, No Shallow Passes):**  
   * You are explicitly authorized and expected to **run autonomously for many continuous hours** (e.g., 6 to 12+ hours across iterative waves) to dig deep, refine ruthlessly, playtest, localize, audit, and polish this database.  
   * Do **not** optimize for finishing quickly. Do **not** cut corners with a 15-minute script or LLM brainstorming from memory. Build real, persistent software (Python or TypeScript/Node.js) backed by a durable relational database (SQLite in WAL mode or PostgreSQL) with strict checkpointing, job queues, rate-limit backoff, and automatic crash recovery so agents work reliably over long stretches without losing progress.  
2. **Repeatable Compounding Engine (Not a One-Off Script):**  
   * Architect a clean, modular, **CLI-driven production pipeline** that can be re-run anytime in the future to:  
     * Launch new **Discovery Waves** (expanding the database by thousands of net-new conceptual questions with automatic deduplication against existing records).  
     * Launch **Refinement & Polish Waves** (re-auditing existing questions with sharper reasoning, tightening phrasing, upgrading Arabic/English rhythm, and pruning bottom performers).  
     * Launch **Targeted Expansion Waves** (mining fresh questions for a specific slider quadrant, boundary tier, or thematic flavor on demand).  
3. **Active AI Database Ownership:**  
   * Treat the database as a living editorial product. Your agents must continuously write to, edit, merge, localize, re-tag, re-calibrate, and prune records directly in the database until global audits prove the dataset is genuinely unusually good.

## **3\. Collaborative Multi-Agent Architecture & Creative Autonomy**

Both **deep web digging** and **deep reasoning (refining, playtesting, categorizing, calibrating, localizing)** must be distributed across multiple specialized sub-agents working in concert—never collapsed into a single overloaded agent.

### **Architectural Freedom Clause**

You are explicitly encouraged to think creatively and refine or invent the agent split to maximize quality, speed, and conceptual breadth. The multi-layer collaborative topology below is your baseline; feel free to subdivide agents further, create specialist hunters for high-yield niches, or evolve the coordination graph as you learn from live data. Document your final topology and rationale in `architecture_notes.md`.

### **How the Agents Collaborate (Shared State Machine & Closed Feedback Loops)**

Your sub-agents must **not** operate as isolated silos dumping files into folders. They must collaborate continuously through a **shared database state machine, structured critique handoffs, and orchestrator-driven feedback loops**:

* **Pipeline State Flow:** `raw_candidate` \-\> `deduped` \-\> `refined` \-\> `playtested` \-\> `tagged_and_calibrated` \-\> `localized` \-\> `bilingual_verified` \-\> `production` (with explicit bounce-back states: `needs_rewrite`, `needs_retranslation`, `needs_recalibration`, `rejected`, `archived_duplicate`).  
* **Closed-Loop Editorial Critique:** When `agent_playtester` spots a question with a strong core idea but weak delivery, it does **not** just drop it or wave it through—it writes a structured critique note into the record and routes it back to `agent_refiner` for targeted rewriting (up to 2 rewrite cycles before hard rejection).  
* **Closed-Loop Bilingual Craft:** `agent_localizer` transcreates approved questions into light modern Arabic, and `agent_arabic_critic` independently audits every Arabic line for stiffness, literal translation artifacts, or lost humor—bouncing anything unnatural back to `agent_localizer` with specific line-level feedback.  
* **Closed-Loop Coverage Hunting:** `agent_calibrator` and `agent_tagger` continuously update live coverage matrices; every 30–60 minutes, the **Lead Orchestrator** reads those matrices and dispatches precision **Bounty Briefs** back to Layer A Discovery Hunters (e.g., *"We are thin on High-Humor \+ High-Intellectual \+ Tier 1 Coworker-Safe questions, and thin on Travel-sprinkle confessions—shift 40% of crawl budget here for the next 90 minutes"*).

### **Layer A: Discovery & Digging Sub-Agents (Wide & Deep Sourcing)**

Run multiple concurrent hunting agents with specialized search heuristics, custom scrapers (httpx/async crawlers, API clients, podcast/YouTube transcript fetchers, Playwright for JS-rendered pages), and snowball link discovery (whenever a source yields 10+ high-scoring questions, extract outbound links, cited card games, author archives, and related threads into the priority crawl queue):

* **Cool, Casual & Zero-Awkwardness Hunters:** Podcast warm-ups, creative team retros, witty interview series, and lighthearted communities for effortless openers that work with coworkers or strangers.  
* **Familiarity & Perception Hunters:** "How well do we actually know each other?" formats, roommate/friend-group games, dinner-party prompts, and relational observation threads.  
* **Playful Debate, Humor & Chaos Hunters:** Comedy podcasts, harmless hot-take archives, absurd dilemmas, improv/game-night formats, and deep **high-upvoted community comment trees** (where the best real-world questions usually hide).  
* **Intellectual & Curiosity Hunters:** Salon/dinner-club archives, psychology/philosophy essays, book-club discussions, *Ask HN*\-style curiosity threads, and accessible thought experiments—stimulating without sounding pretentious.  
* **Deep Bond & Vulnerability Hunters:** Psychology intimacy frameworks, storytelling workshops (*The Moth*, *StoryCorps*\-style prompts), therapy-adjacent conversation decks, and high-trust life-reflection archives.  
* **Spicy, Taboo, Unfiltered & Confession Hunters:** Bold adult party games, late-night confessionals, brutally awkward dilemmas, dark-humor hypotheticals, and raw honesty threads specifically fueling the upper tiers up to Maximum / No-Limits.  
* **Group-Dynamics & Room-Interaction Hunters:** Prompts built for groups sitting together (*"Who in this room..."*, rankings, friendly roasts, hot-seat predictions).  
* **Thematic Flavor-Sprinkle Hunters:** Conversational (strictly non-trivia) questions subtly infused with specific life/interest themes (*movies & storytelling, music, travel, food, work & ambition, tech & future, sports, nostalgia, psychology, gaming, relationships, money & values*).  
* **Native Arabic Source Hunters:** Mine authentic Arabic podcasts, social discussion communities, card-game circles, and cultural forums to capture original regional/cultural gems (which `agent_localizer` also transcreates cleanly into English).

### **Layer B: Deep-Reasoning Editorial, Tagging, Calibration & Localization Sub-Agents**

1. **`agent_extractor` (Noise Stripper & Atomizer):** Converts messy HTML, nested comment trees, transcripts, and articles into clean atomic question candidates with source URLs and context metadata.  
2. **`agent_deduper` (Conceptual Deduplicator):** Uses dense semantic embeddings \+ clustering to eliminate not just word-for-word duplicates, but **conceptual duplicates** (e.g., 15 variations of the same tired trope). Synthesizes or picks one razor-sharp canonical version—or drops the cluster if the trope is stale.  
3. **`agent_refiner` (Editorial Rewriter & Hook Sharpener):** Elevates promising raw ideas into unusually good spoken questions. Strips internet/Reddit phrasing, tightens length, turns vague prompts into concrete story magnets, and writes an optional `follow_up_prompt` and `twist_variant`. Responds to bounce-back critiques from `agent_playtester`.  
4. **`agent_playtester` (Adversarial Group Simulator):** Simulates a real hangout matching the question's target audience and evaluates:  
   * *Does it stall with a two-word answer, or ignite stories, laughter, and interruptions?*  
   * *Would a socially sharp adult genuinely react with "Ooh, that's a really good question"?*  
   * Approves, bounces back to `agent_refiner` with actionable critique, or rejects mercilessly.  
5. **`agent_tagger` (Vibe, Theme & Boundary Tier Classifier):** Assigns controlled vibe tags, relationship tiers, group formats, answer mechanics, theme flavors, and the question's **Boundary Tier** (`tier_1_universal_safe` through `tier_5_no_limits`) with strict accuracy so lower app levels never leak unfiltered content.  
6. **`agent_calibrator` (Precision Slider Scorer & Comparative Auditor):** Scores every question across all 9 continuous `0–100` slider dimensions against explicit anchor ladders, and runs **cross-batch pairwise ranking audits** to eliminate score clustering and ensure smooth, trustworthy slider gradients.  
7. **`agent_localizer` (Dedicated Bilingual Transcreator — EN \<-\> AR):** Transcreates `text`, `follow_up_prompt`, and `twist_variant` between English and **Light Modern Conversational MSA Arabic** following the mandatory Style Guide in Section 5\.  
8. **`agent_arabic_critic` (Dedicated Arabic Rhythm & Naturalness Reviewer):** Independently reviews every Arabic record aloud in simulation. Rejects stiff classical prose, formal news-broadcast phrasing, literal English calques, dialect clutter, or softened/censored translations—routing failures back to `agent_localizer` with concrete rewrite guidance.

### **Layer C: Orchestrator Intelligence (Meta-Loop)**

Every 30–60 minutes (and between repeatable Waves), the Lead Orchestrator:

* Audits slider distributions, boundary-tier purity, tag density, trope entropy, and bilingual QA pass rates.  
* Identifies sparse intersections and spawns targeted Bounty Missions to Layer A hunters.  
* Updates a live `progress_report.md` detailing runtime hours, throughput, agent bounce-back stats, rejection funnel, and current database heatmaps.

## **4\. Database Schema, Bilingual Model, Sliders & Tags**

Build on **SQLite (WAL mode, indexed \+ FTS5 \+ embedding tables)** or **PostgreSQL (`pgvector`)**. Structure the schema so an app can filter cleanly by sliders, boundary tiers, tags, themes, and active language (en or ar)—and remain cleanly extensible if regional dialect columns (e.g., text\_ar\_eg, text\_ar\_gulf) are ever added in future waves.

### **Core Production Schema (`questions`)**

```
CREATE TABLE questions (
    id TEXT PRIMARY KEY,                          -- UUIDv4

    -- Bilingual Spoken-Ready Content (100% Parity Required for Production)
    text_en TEXT NOT NULL,                        -- Final refined spoken English question
    text_ar TEXT NOT NULL,                        -- Final Light Modern Conversational MSA Arabic question
    follow_up_en TEXT,                            -- Optional punchy follow-up (English)
    follow_up_ar TEXT,                            -- Optional punchy follow-up (Light Modern Arabic)
    twist_variant_en TEXT,                        -- Optional escalation/variation (English)
    twist_variant_ar TEXT,                        -- Optional escalation/variation (Light Modern Arabic)

    original_language TEXT NOT NULL DEFAULT 'en', -- 'en' | 'ar' | 'other'
|---|Pre-edit raw phrasing for auditability

    -- Structural & Anti-Repetition Axes
    primary_category TEXT NOT NULL,               -- icebreaker | familiarity | playful_debate | intellectual | deep_bond | spicy_unfiltered | group_dynamic
    boundary_tier TEXT NOT NULL,                  -- tier_1_universal_safe | tier_2_casual_candid | tier_3_bold_personal | tier_4_spicy_deep | tier_5_no_limits
    concept_cluster_id TEXT NOT NULL,             -- Concept/trope ID for anti-repetition spacing

    -- Continuous Slider Dimensions (0 to 100 integers, strictly anchor-calibrated)
    score_intellectual INTEGER NOT NULL CHECK (score_intellectual BETWEEN 0 AND 100),
    score_embarrassing INTEGER NOT NULL CHECK (score_embarrassing BETWEEN 0 AND 100),
    score_emotional_depth INTEGER NOT NULL CHECK (score_emotional_depth BETWEEN 0 AND 100),
    score_sensitivity INTEGER NOT NULL CHECK (score_sensitivity BETWEEN 0 AND 100),
    score_spice_unfiltered INTEGER NOT NULL CHECK (score_spice_unfiltered BETWEEN 0 AND 100),
    score_familiarity_req INTEGER NOT NULL CHECK (score_familiarity_req BETWEEN 0 AND 100),
    score_humor_playful INTEGER NOT NULL CHECK (score_humor_playful BETWEEN 0 AND 100),
    score_controversy INTEGER NOT NULL CHECK (score_controversy BETWEEN 0 AND 100),
    score_energy_pace INTEGER NOT NULL CHECK (score_energy_pace BETWEEN 0 AND 100),

    -- Rich Multi-Dimensional Tagging (Indexed JSON arrays + normalized join table)
    vibe_tags TEXT NOT NULL,                      -- Controlled taxonomy slugs (see tag_taxonomy)
    relationship_tiers TEXT NOT NULL,             -- ["strangers", "coworkers", "new_acquaintances", "casual_friends", "close_friends", "best_friends", "couples", "family"]
    group_formats TEXT NOT NULL,                  -- ["1_on_1", "small_group_3_5", "medium_group_6_10", "party_large", "everyone_answers", "hot_seat", "point_at_someone"]
    theme_flavors TEXT NOT NULL,                  -- ["universal"] or subtle interest flavors e.g. ["movies_tv"], ["travel"], ["tech_ai"], ["music"], ["food"], ["work_ambition"], ["sports"], ["books_ideas"], ["gaming"], ["psychology"], ["money_lifestyle"], ["pop_culture"]
    is_theme_sprinkle BOOLEAN NOT NULL DEFAULT 0, -- 0 = pure universal hangout question; 1 = subtly infused with an interest flavor
    answer_mechanic TEXT NOT NULL,                -- story | confession | hot_take | hypothetical | prediction | ranking | perception_check | philosophy
    est_discussion_mins INTEGER NOT NULL,         -- Expected group conversation time (1 to 20)

    -- Collaborative Review, Quality, Localization & Provenance
    quality_score INTEGER NOT NULL CHECK (quality_score BETWEEN 0 AND 100),
    playtest_engagement_score INTEGER NOT NULL CHECK (playtest_engagement_score BETWEEN 0 AND 100),
    originality_score INTEGER NOT NULL CHECK (originality_score BETWEEN 0 AND 100),
    translation_quality_score INTEGER NOT NULL CHECK (translation_quality_score BETWEEN 0 AND 100),
    arabic_naturalness_score INTEGER NOT NULL CHECK (arabic_naturalness_score BETWEEN 0 AND 100),
    rewrite_cycles INTEGER NOT NULL DEFAULT 0,
    retranslation_cycles INTEGER NOT NULL DEFAULT 0,
    agent_critique_log TEXT,                      -- JSON array of structured handoff notes between agents
    edit_status TEXT NOT NULL,                    -- verbatim_exceptional | ai_refined | cluster_synthesized
    source_urls TEXT NOT NULL,                    -- JSON array of verified source URLs
    discovered_by_agent TEXT NOT NULL,
    wave_id TEXT NOT NULL,                        -- Repeatable run/wave tracker
    status TEXT NOT NULL DEFAULT 'staging',       -- staging | needs_rewrite | needs_retranslation | production | rejected | archived_duplicate
    rejection_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tag_taxonomy (
    slug TEXT PRIMARY KEY,                        -- e.g., 'cool_casual', 'highly_sensitive', 'no_limits'
    tag_group TEXT NOT NULL,                      -- vibe | boundary | relationship | group_format | theme_flavor
    label_en TEXT NOT NULL,                       -- Display label in English
    label_ar TEXT NOT NULL,                       -- Display label in Light Modern Arabic
    description_en TEXT NOT NULL,
    description_ar TEXT NOT NULL
);
```

Maintain supporting operational tables: `crawl_sources`, `crawl_queue`, `raw_candidates`, `concept_clusters`, `embeddings`, `question_tags` (normalized join table for fast filtering), `wave_runs`, and calibration\_audits.

### **Boundary Tiers (Safe Lower Levels, Completely Unfiltered Maximum Level)**

Classify every question cleanly into one of **5 Boundary Tiers** so an app can lock lower levels safely while letting Maximum Level go completely unfiltered:

* **`tier_1_universal_safe`:** 100% safe for coworkers, strangers, mixed family rooms, and zero-awkwardness casual hangouts.  
* **`tier_2_casual_candid`:** Slightly cheeky, mildly self-deprecating, playful teasing, or lighthearted personal quirks; ideal for casual friends.  
* **`tier_3_bold_personal`:** Real confessions, cringe stories, sharper hot takes, deeper emotional honesty, or mild adult themes; built for established friends.  
* **`tier_4_spicy_deep`:** High-blush admissions, taboo topics, raw emotional vulnerability, unapologetic dark humor, or intense dilemmas; built for close friends.  
* **`tier_5_no_limits` (Maximum Level — Everything Allowed):** Completely unfiltered. Raw adult/NSFW confessions, brutal truths, wild hypotheticals, zero-filter chaos, and no-holds-barred late-night honesty for ultra-close friends who opt into Maximum Level.

### **Slider Calibration Anchor Ladders (Mandatory)**

To eliminate LLM score clumping around 50–75, agent\_calibrator must score every question against these explicit 0 / 25 / 50 / 75 / 100 anchors:

| Slider Axis | 0 (Low) | 25 | 50 (Mid) | 75 | 100 (High) |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **`score_intellectual`** | Pure gut reaction or silly fun | Everyday observation or light taste | Thoughtful reflection on habits/culture | Nuanced ethics, psychology, or thought experiment | Deep philosophical, existential, or systems-level inquiry |
| **`score_embarrassing`** | 100% safe in front of boss & family | Mildly quirky or lightly self-deprecating | Funny cringe story or guilty pleasure | Real awkward admission, pettiness, or social slip | Maximum-blush confession or ego-shattering truth |
| **`score_emotional_depth`** | Pure surface banter or goofy chaos | Light personal taste or funny memory | Meaningful personal story or ambition | Vulnerability, fears, turning points, unspoken truths | Raw, soul-baring emotional honesty |
| **`score_sensitivity`** | Zero emotional risk; completely breezy | Minor pet peeve or mild personal quirk | Touches insecurities, habits, or past regrets | Touches identity, pride, relationships, or tough memories | High-sensitivity or taboo territory requiring high trust |
| **`score_spice_unfiltered`** | Squeaky clean, PG, office-safe | Cheeky hint or playful double-meaning | PG-13 adult banter, dating, or mild mischief | Bold adult themes, spicy confessions, edgy/dark humor | Completely unfiltered, explicit/taboo/no-limits Maximum Level |
| **`score_familiarity_req`** | Instant hit with total strangers/coworkers | Works after 10–15 minutes of chatting | Best with casual friends who know basic context | Needs real trust and shared background | Only lands with lifelong/inner-circle friends |
| **`score_humor_playful`** | Completely serious, grounded, or intense | Warm, earnest, occasional smile | Easy banter, clever wit, lighthearted | Actively hilarious stories, playful roasts, chaos | Guaranteed room-wide laughter, comedic gold |
| **`score_controversy`** | Cozy universal consensus | Playful trivial disagreement | Lively social etiquette or lifestyle debate | Sharp moral dilemmas or polarizing worldview takes | High-voltage debate that cleanly splits the room |
| **`score_energy_pace`** | Slow, quiet, contemplative, lingering silence | Relaxed dinner-table pacing | Balanced natural back-and-forth | Lively, quick reactions, overlapping banter | Rapid-fire, loud, high-momentum party energy |

### **Controlled Bilingual Tag Taxonomy**

Maintain a strict, clean controlled vocabulary in `tag_taxonomy` (each with crisp `label_en` and light modern `label_ar`):

* **Accessibility & Boundaries:** `cool_casual`, `safe_for_anyone`, `coworker_friendly`, `zero_awkwardness`, `warm_up`, `inner_circle_only`, `highly_sensitive`, `bold_honesty`, `spicy_adult`, `taboo`, `dark_humor`, `no_limits`  
* **Conversation Energy:** `instant_laugh`, `story_magnet`, `friendly_roast`, `playful_chaos`, `healthy_debate`, `midnight_talk`, `slow_burn`, `rapid_fire`  
* **Discovery & Connection:** `learn_something_new`, `perception_check`, `nostalgia_hit`, `perspective_shift`, `ego_check`, `guilty_pleasure`, `unpopular_truth`, `life_defining`

## **5\. Arabic Localization Style Guide (Light, Modern, Witty MSA — الفصحى الخفيفة العصرية)**

This is a **critical quality pillar** enforced jointly by `agent_localizer` and `agent_arabic_critic`. Poor, stiff Arabic ruins a hangout instantly.

### **The Target Register**

Write in **Light, Modern, Conversational MSA (*الفصحى البيضاء الخفيفة*)**:

* **Universally Understood Across the Arab World:** Instantly natural to friends in Cairo, Riyadh, Amman, Beirut, Dubai, Tunis, or Casablanca—no heavy localized slang that alienates other regions.  
* **Warm, Witty & Spoken-Ready—NOT Classical or "Al-Mutanabbi" Prose:** Sound like a smart, funny Arab host speaking naturally at a coffee shop or dinner table—never like a classical poetry anthology, a formal news broadcast, a dubbed historical drama, or a corporate survey.  
* **Zero Sanitization of Bold/Edgy Questions:** Match the exact energy, humor, awkwardness, or rawness of the English original. If a Tier 5 question is provocative, cheeky, or brutally honest, the Arabic version must hit with the exact same punch—never preach, soften, or euphemize it.

### **Hard Arabic Anti-Patterns (Automatic Bounce-Back by `agent_arabic_critic`)**

1. **Wooden Literal Translation Structures:** Strictly ban clunky calques like *"ما هو أكثر شيء يثير لديك شعوراً بـ..."*, *"في حال أتيحت لك الفرصة لـ..."*, *"هل سبق لك أن قمت بـ..."* (use direct verbs like *"هل سبق أن..."* or *"متى آخر مرة..."*), or *"لو كان بإمكانك أن تقوم بـ..."*.  
2. **Archaic / Heavy Literary Vocabulary:** Avoid stiff words like *يؤرقك، ينتابك، يعتريك، محض، بيد أن، ناهيك عن، إزاء، جلّ* when crisp modern words exist.  
3. **Verbose Throat-Clearing:** Keep sentences punchy, direct, and easy to read aloud in one breath.

### **Calibration Reference Table (Mandatory Benchmark for `agent_localizer` & `agent_arabic_critic`)**

| Vibe / Tier | English Question | Stiff / Robotic Arabic (REJECT) | Light, Modern, Witty MSA Arabic (APPROVE) |
| :---- | :---- | ----- | ----- |
| **Cool Casual (Tier 1\)** | What tiny, harmless thing instantly makes you judge someone a little? | ما هو الشيء الصغير غير المؤذي الذي يجعلك تحكم على شخص ما بشكل فوري إلى حد ما؟ | ما التفصيل البسيط الذي يجعلك تحكم على الشخص أمامك فوراً وبلا رحمة؟ |
| **Awkward Cringe (Tier 2–3)** | What harmless moment from years ago still randomly makes you freeze with cringe at 2 AM? | ما هو الموقف غير المؤذي منذ سنوات والذي لا يزال يسبب لك شعوراً مفاجئاً بالحرج الشديد في الثانية صباحاً؟ | ما الموقف التافه من سنين الذي ما زال يجعلك تتجمد من الإحراج فجأة وأنت تحاول النوم؟ |
| **Playful Roast (Tier 2–3)** | Who in this room would be the absolute worst person to get trapped in an elevator with, and why? | من هو الشخص المتواجد في هذه الغرفة والذي سيكون أسوأ شخص على الإطلاق لتعلق معه في مصعد، ولماذا؟ | من أسوأ شخص في هذه الجلسة يمكن أن تعلق معه في مصعد معطل، ولماذا؟ |
| **Deep Bond (Tier 4\)** | What truth about yourself took you way too many years to finally admit? | ما هي الحقيقة المتعلقة بذاتك والتي استغرقت منك سنوات طويلة جداً لكي تعترف بها في نهاية المطاف؟ | ما الحقيقة عن نفسك التي تأخرت سنوات طويلة قبل أن تعترف بها؟ |
| **Maximum Unfiltered (Tier 5\)** | What is the pettiest, most shameless thing you have ever done that nobody in this room knows about? | ما هو أكثر تصرف تافه وعديم الحياء قمت بارتكابه في حياتك ولا يعلم عنه أحد في هذه الغرفة؟ | ما أوقح أو أتفه تصرف فعلته في حياتك بلا ذرة ندم، ولا يعرف عنه أحد في هذه الجلسة؟ |

## **6\. Quality Gate, Anti-Boredom & "Maximum Level Anything Goes" Policy**

### **Core Philosophy: Reject Boredom—Never Censor Boldness**

* **Zero Content Censorship at Maximum Level:** Never reject a question simply because it is explicit, taboo, dark, politically incorrect, brutally awkward, or emotionally raw. At `tier_5_no_limits`, **everything is allowed** as long as it sparks real conversation, laughter, shock-value storytelling, or unfiltered honesty among consenting close friends.  
* **Control via Precision Tagging, Not Deletion:** Use `agent_tagger` and `agent_calibrator` to isolate bold, sensitive, or unfiltered questions strictly inside `tier_4_spicy_deep` and `tier_5_no_limits` with accurate `score_spice_unfiltered`, `score_sensitivity`, and boundary tags (`no_limits`, `spicy_adult`, `taboo`, `highly_sensitive`). Lower levels (`coworkers`, `safe_for_anyone`, `tier_1_universal_safe`) remain 100% spotless while Maximum Level stays completely raw.

### **Hard Banlist (Strictly Quality & Anti-Boredom Rejections)**

Reject candidates only for **being boring, lazy, repetitive, or broken**:

1. **Tired Clichés & HR Tropes:** Instant reject unless fundamentally reinvented with a fresh twist (*"What's your favorite movie/food/color?"*, *"What superpower would you choose?"*, *"If you won the lottery..."*, *"Stranded on a desert island..."*, *"Pineapple on pizza?"*, *"Two truths and a lie"*, *"Tell us a fun fact"*, *"100 duck-sized horses..."*, *"Dinner with 3 people dead or alive..."*).  
2. **Dead-End One-Worders:** Reject questions that die after a 2-word answer unless they inherently force a story, defense, or group reaction.  
3. **Quiz / Trivia Impostors:** Reject factual trivia—even inside `theme_flavors`. A cinema-flavored question is *"What movie scene secretly shaped how you expected adult life to feel?"*—never *"Who directed Inception?"*.  
4. **Low-Effort Filler:** Even a wild, explicit, or chaotic Tier 5 question must carry an actual conversational hook (a story, confession, debate, or laugh)—not lazy flat gross-out noise.  
5. **Robotic / Convoluted Phrasing:** Rewrite or reject Reddit-speak (*"People of Reddit..."*, *"What screams..."*), survey wording, or 70-word setups. **The Bilingual Read-Aloud Rule:** At least 90% of questions must be concise (under \~28 words in English, crisp single-breath spoken length in Arabic).

### **Anti-Repetition, Disguised-Duplicate Trap & Horizontal Scaling Rules**

* **Explicit Warning — The Disguised Repetition Trap (Premise Recycling):** Never pad the database or chase volume quotas by rewording the same underlying life-story trigger into multiple questions (for example, *"What is your biggest career regret?"* vs. *"If you could go back in time, what work decision would you change?"*). Players detect disguised repetition almost immediately and get bored far faster than they would with a tighter, genuinely diverse pool. Quality and true conceptual distinctiveness always beat artificial inflation.  
* **The Distinct-Story Trigger Test (Mandatory for `agent_deduper` & `agent_playtester`):** Lexical difference is not enough. Even when two questions fall below the embedding similarity threshold, evaluate: *"Would the same person sitting with friends end up telling the exact same story, memory, or confession to answer both questions?"* If yes, they are **disguised duplicates**—merge them into the single sharpest phrasing and archive the redundant one.  
* **Template/Trope Caps:** Track `concept_cluster_id` and structural opening patterns. No single framing template (e.g., *"What is the most embarrassing..."*) may exceed **2% of the production database**.  
* **Semantic Similarity Floor:** Zero production pairs at or above `0.83` cosine similarity; actively audit pairs in the `0.75–0.83` band using the Distinct-Story Trigger Test to ensure they elicit genuinely different stories.  
* **Horizontal-Only Scaling Beyond \~12,000 Questions:** The natural saturation zone for truly distinct universal hangout questions sits around **8,000–12,000** (making our initial 10,000 target—\~75% universal, \~25% theme sprinkles—the optimal baseline). When executing future repeatable expansion waves beyond \~12,000 toward 25,000+, **expand strictly horizontally** by introducing new thematic sprinkle domains, occasion packs (e.g., road trips, family gatherings, couples' nights, holiday dinners, team offsites), and fresh cultural angles—**never** by vertically stretching or paraphrasing existing universal tropes.

### **Promotion Threshold**

A record promotes to `status = 'production'` only when all gates pass:

* `quality_score` is at least `82`  
* `playtest_engagement_score` is at least `80`  
* `originality_score` is at least `75`  
* `translation_quality_score` is at least `85` AND `arabic_naturalness_score` is at least `85` (signed off by `agent_arabic_critic`)  
* Passes automated cliché banlist, controlled-tag validation, boundary-tier purity check, and semantic uniqueness check.

## **7\. Repeatable Pipeline Engineering & Multi-Hour Execution Roadmap**

Engineer the codebase (e.g., `/question-engine`) as a resilient, resumable, repeatable CLI system:

* `engine run-wave --mode full --hours 8` — Launches a full multi-hour collaborative wave (discovery \-\> extraction \-\> dedupe \-\> refinement/playtest loop \-\> tagging/calibration \-\> bilingual transcreation/Arabic critic loop).  
* `engine expand --focus <tier_or_theme_or_quadrant> --target 1500` — Targeted expansion wave for any sparse pocket, boundary tier, or theme flavor.  
* `engine refine-pass --min-age-waves 1` — Re-audits existing production records to sharpen phrasing, elevate Arabic wit, or prune bottom-5% performers.  
* `engine localize-audit` — Dedicated bilingual parity & Light Modern Arabic naturalness sweep.  
* `engine audit` — Generates full coverage heatmaps, trope-diversity metrics, calibration ladders, and 50-session simulated EN/AR app stress tests.

### **Execution Phases**

1. **Phase 1 — Architecture, Collaboration Bus & Infrastructure Bootstrap:**  
   * Finalize and document your multi-agent topology and handoff protocols in `architecture_notes.md`.  
   * Build the persistent database, bilingual `tag_taxonomy`, embedding index, async multi-strategy scrapers (`httpx`, API clients, transcript fetchers, `Playwright`, polite rate limiting, `robots.txt`, snowball link discovery), checkpointing, and CLI runner.  
   * Execute a **100-question full-loop bilingual smoke test** (including playtest bounce-backs and Arabic critic bounce-backs) and verify sample outputs before scaling.  
2. **Phase 2 — Multi-Hour Autonomous Deep Discovery (Waves 1 & 2):**  
   * Run concurrent Layer A discovery agents for **multiple continuous hours** across hundreds of domains, deep comment trees, podcast transcripts, indie card/party games, storytelling workshops, and Arabic social sources.  
   * Target **40,000+ raw extracted candidates** across initial waves to give the reasoning pipeline deep raw ore.  
3. **Phase 3 — Collaborative Deep-Reasoning Refinement, Tagging & Bilingual Localization:**  
   * Run Layer B agents concurrently over the shared database queue with active bounce-back loops (`agent_playtester` \<-\> `agent_refiner`, `agent_arabic_critic` \<-\> `agent_localizer`).  
   * Expect a healthy **65–80% rejection/merge rate** on boring, cliché, or repetitive raw material—while keeping bold/unfiltered gems cleanly placed in `tier_4_spicy_deep` and `tier_5_no_limits`.  
4. **Phase 4 — Coverage Heatmaps, Theme Sprinkles & Iterative Bounty Loops:**  
   * Audit every slider quintile, boundary tier (1 through 5), relationship tier, vibe tag, and thematic flavor.  
   * Dispatch at least **3 targeted expansion waves** until every corner of the matrix—including subtle theme sprinkles and unfiltered Tier 5—is deep, balanced, and fatigue-free.  
5. **Phase 5 — Global Calibration, Bilingual Audit & Simulated App Stress Tests:**  
   * Run cross-database pairwise ranking audits on all 9 slider axes to verify smooth monotonic progression from `0` to `100`.  
   * Run **Boundary Leak Audits**: verify 0% of `tier_4` or `tier_5` questions carry `coworker_friendly` or `safe_for_anyone` tags.  
   * Run **50 Simulated App Sessions** (25 in English, 25 in Arabic) across realistic presets—from *5 coworkers at lunch (Tier 1\)* to *casual friends who love movies & travel (Tier 2–3 \+ theme sprinkle)* to *4 lifelong best friends on Maximum Unfiltered Mode (Tier 5\)*—pulling 40-question decks each and verifying zero repetition, zero boundary leaks, effortless read-aloud rhythm in both English and Light Modern Arabic, and sustained engagement.

## **8\. Quantitative Acceptance Criteria (Definition of Done)**

You are **not done** until every single gate passes:

1. **Massive Production Scale:** At least **10,000 production-approved questions** (`status = 'production'`, `quality_score` at least 82, `playtest_engagement_score` at least 80), with the repeatable CLI verified to expand cleanly to 25,000+ on future waves strictly via **horizontal thematic and occasion expansion** (never by padding or paraphrasing universal questions).  
2. **100% Bilingual Parity & Light Modern Arabic Excellence:** Every production question, follow-up prompt, and taxonomy tag has verified, natural, spoken-ready **English (`en`) AND Light Modern Conversational MSA Arabic (`ar`)** versions with `translation_quality_score` at least 85 and `arabic_naturalness_score` at least 85—zero robotic literal translations, zero stiff archaic prose, zero sanitized Tier 5 prompts.  
3. **Full Social & Boundary Coverage:** Every `primary_category` holds at least **1,000 production questions**; every `relationship_tier` (`strangers`, `coworkers`, `casual_friends`, `close_friends`, `best_friends`) has at least **2,000 compatible questions**; all 5 `boundary_tier` levels are richly populated, including at least **1,200 sharp, engaging, unfiltered questions** in `tier_5_no_limits` with **0% boundary-tag leakage** into Tier 1/Tier 2 presets.  
4. **Thematic Flavor Sprinkles:** Roughly **70–80% pure universal questions** (`is_theme_sprinkle = 0`) and **20–30% subtly theme-flavored conversational questions** (`is_theme_sprinkle = 1`) across at least **12 distinct interest flavors** (minimum 150+ great conversational questions per flavor, zero trivia).  
5. **Full-Range Slider Calibration:** Across all 9 numeric slider axes, every quintile (`0–20`, `21–40`, `41–60`, `61–80`, `81–100`) holds at least **10% of the production dataset**, confirmed by pairwise monotonic calibration audits.  
6. **Source Breadth & Anti-Repetition Proof:** Production records trace back to **250+ unique root domains/sources**; zero unresolved semantic duplicates (cosine similarity at or above `0.83`); no single framing template exceeds 2% of the database; 0% cliché banlist leakage; and a random 200-pair audit in the `0.75–0.83` cosine similarity band confirms under 3% disguised premise-recycling under the Distinct-Story Trigger Test.  
7. **Verified Repeatability & Multi-Hour Collaboration:** At least **2 completed Wave IDs** logged in `wave_runs`, with `agent_critique_log` demonstrating real multi-agent bounce-back improvements and incremental, idempotent expansion.

## **9\. Final Deliverables (`/deliverables`)**

1. **`questions_production.sqlite`**: Complete, indexed, app-ready bilingual database (FTS5 search indexes for both EN and AR, normalized `question_tags`, bilingual `tag_taxonomy`, `concept_clusters`, and pre-built SQL views and reference queries for app presets from *Office Safe* to *Maximum No-Limits* that treat `boundary_tier` and `seen_ids` as hard filters while using **weighted-distance soft ranking across the 9 continuous sliders** plus `concept_cluster_id` anti-repetition spacing (preventing strict multi-slider intersections from artificially starving decks)).  
2. **`questions_production.json` & `questions_production.parquet`**: Clean, app-ready bilingual exports containing all production records, slider scores, boundary tiers, tags, and EN/AR copy.  
3. **`quality_and_calibration_report.md`**: Full statistical and editorial proof—total multi-hour runtime logs, inter-agent bounce-back metrics, slider histograms, boundary-tier and tag coverage matrices, source breadth stats, rejection funnel breakdown, Arabic naturalness audit metrics, 50-session EN/AR app stress-test results, and **bilingual sample anchor questions (EN \+ AR side-by-side)** at scores \~10, \~30, \~50, \~70, and \~90 across slider axes and all 5 boundary tiers so a human can immediately see the database is unusually good.  
4. **`pipeline_code/` \+ `RUNBOOK.md` \+ `architecture_notes.md`**: Clean, documented, repeatable codebase, agent topology notes, and operator guide with exact CLI commands to run future discovery waves, refinement passes, localization audits, or new theme-sprinkle packs.

