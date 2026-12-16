"""Export a clean, chatbot-friendly Google Drive review & expansion workspace pack.

Generates:
  data/drive_review_pack/
    00_CHATBOT_INSTRUCTIONS.md
    REVIEW_NOTES_FOR_ANTIGRAVITY.md
    NEW_QUESTIONS_SUBMISSIONS.md
    01_questions_to_review/
      sample_250_across_all_tiers.md
      taxonomy_and_schema.json
      tier_1_universal_safe.csv
      tier_2_casual_candid.csv
      tier_3_bold_personal.csv
      tier_4_spicy_deep.csv
      tier_5_no_limits.csv
"""

from __future__ import annotations

import collections
import csv
import json
import random
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from question_engine.config import (  # noqa: E402
    ANSWER_MECHANICS,
    BOUNDARY_TIERS,
    GROUP_FORMATS,
    PRIMARY_CATEGORIES,
    RELATIONSHIP_TIERS,
    SLIDER_AXES,
    THEME_FLAVORS,
    VIBE_TAGS,
)

PRODUCTION_JSON = PROJECT_ROOT / "deliverables" / "questions_production.json"
TAXONOMY_JSON = PROJECT_ROOT / "docs" / "data" / "taxonomy.json"
OUT_DIR = PROJECT_ROOT / "data" / "drive_review_pack"
REVIEW_DIR = OUT_DIR / "01_questions_to_review"

CSV_COLUMNS = [
    "id",
    "boundary_tier",
    "primary_category",
    "answer_mechanic",
    "est_discussion_mins",
    "quality_score",
    "arabic_naturalness_score",
    "text_en",
    "text_ar",
    "follow_up_en",
    "follow_up_ar",
    "twist_variant_en",
    "twist_variant_ar",
    "relationship_tiers",
    "theme_flavors",
    "vibe_tags",
    "scores_summary",
]

SLIDER_SHORT_NAMES = [
    ("int", "score_intellectual", "0=Simple, 100=Deep Think / Philosophy"),
    ("emb", "score_embarrassing", "0=Zero Blush, 100=Cringe / Embarrassing Story"),
    ("emo", "score_emotional_depth", "0=Light Surface, 100=Soul-Baring"),
    ("sen", "score_sensitivity", "0=Carefree, 100=Delicate / Vulnerable"),
    ("spi", "score_spice_unfiltered", "0=PG Clean, 100=Unfiltered / 18+ Spicy"),
    ("fam", "score_familiarity_req", "0=Strangers OK, 100=Besties Only"),
    ("hum", "score_humor_playful", "0=Serious, 100=Pure Comedy"),
    ("con", "score_controversy", "0=Harmonious, 100=Hot Debate / Room Splitter"),
    ("ene", "score_energy_pace", "0=2 AM Slow, 100=Fast Party Energy"),
]


def format_scores_summary(row: dict) -> str:
    return "|".join(f"{short}={row.get(key, 0)}" for short, key, _ in SLIDER_SHORT_NAMES)


def join_list(val: object) -> str:
    if isinstance(val, list):
        return "; ".join(str(x) for x in val)
    return str(val or "")


def write_tier_csvs(rows: list[dict]) -> dict[str, int]:
    by_tier: dict[str, list[dict]] = {t: [] for t in BOUNDARY_TIERS}
    for row in rows:
        tier = row.get("boundary_tier", "")
        if tier in by_tier:
            by_tier[tier].append(row)

    counts: dict[str, int] = {}
    for tier, tier_rows in by_tier.items():
        tier_rows.sort(key=lambda r: (r.get("primary_category", ""), r.get("id", "")))
        csv_path = REVIEW_DIR / f"{tier}.csv"
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            for r in tier_rows:
                writer.writerow(
                    {
                        "id": r.get("id", ""),
                        "boundary_tier": r.get("boundary_tier", ""),
                        "primary_category": r.get("primary_category", ""),
                        "answer_mechanic": r.get("answer_mechanic", ""),
                        "est_discussion_mins": r.get("est_discussion_mins", ""),
                        "quality_score": r.get("quality_score", ""),
                        "arabic_naturalness_score": r.get("arabic_naturalness_score", ""),
                        "text_en": r.get("text_en", ""),
                        "text_ar": r.get("text_ar", ""),
                        "follow_up_en": r.get("follow_up_en", ""),
                        "follow_up_ar": r.get("follow_up_ar", ""),
                        "twist_variant_en": r.get("twist_variant_en", ""),
                        "twist_variant_ar": r.get("twist_variant_ar", ""),
                        "relationship_tiers": join_list(r.get("relationship_tiers")),
                        "theme_flavors": join_list(r.get("theme_flavors")),
                        "vibe_tags": join_list(r.get("vibe_tags")),
                        "scores_summary": format_scores_summary(r),
                    }
                )
        counts[tier] = len(tier_rows)
    return counts


def build_balanced_sample(rows: list[dict], per_tier: int = 50) -> list[dict]:
    rng = random.Random(42)
    sample: list[dict] = []
    for tier in BOUNDARY_TIERS:
        tier_rows = [r for r in rows if r.get("boundary_tier") == tier]
        by_cat: dict[str, list[dict]] = collections.defaultdict(list)
        for r in tier_rows:
            by_cat[r.get("primary_category", "other")].append(r)

        cat_keys = sorted(by_cat.keys())
        for k in cat_keys:
            by_cat[k].sort(key=lambda r: r.get("id", ""))
            rng.shuffle(by_cat[k])

        picked: list[dict] = []
        idx = 0
        while len(picked) < per_tier and idx < len(tier_rows):
            added_any = False
            for k in cat_keys:
                if idx < len(by_cat[k]) and len(picked) < per_tier:
                    picked.append(by_cat[k][idx])
                    added_any = True
            if not added_any:
                break
            idx += 1
        sample.extend(picked)
    return sample


def write_sample_markdown(sample_rows: list[dict]) -> None:
    lines = [
        "# AfterTen · Balanced 250-Question Review Sample (50 per Comfort Tier)",
        "",
        "Use this single file for a fast, full-spectrum quality audit across all 5 Comfort Tiers (`tier_1` to `tier_5`) and all categories.",
        "Every card keeps its exact `id` — **always cite this exact `id`** when leaving notes in `02_chatbot_inbox/REVIEW_NOTES_FOR_ANTIGRAVITY`.",
        "",
    ]

    current_tier = None
    for idx, r in enumerate(sample_rows, 1):
        tier = r.get("boundary_tier", "")
        if tier != current_tier:
            current_tier = tier
            lines.extend(["", f"## {tier}", ""])

        lines.append(
            f"### {idx}. `{r.get('id')}` · {r.get('primary_category')} · {r.get('answer_mechanic')} (Q={r.get('quality_score')}, AR={r.get('arabic_naturalness_score')})"
        )
        lines.append(f"- **EN:** {r.get('text_en', '')}")
        lines.append(f"- **AR:** {r.get('text_ar', '')}")
        if r.get("follow_up_en") or r.get("follow_up_ar"):
            lines.append(f"- **Follow-up EN:** {r.get('follow_up_en', '')}")
            lines.append(f"- **Follow-up AR:** {r.get('follow_up_ar', '')}")
        if r.get("twist_variant_en") or r.get("twist_variant_ar"):
            lines.append(f"- **Twist EN:** {r.get('twist_variant_en', '')}")
            lines.append(f"- **Twist AR:** {r.get('twist_variant_ar', '')}")
        lines.append(
            f"- **Tags:** rel=[{join_list(r.get('relationship_tiers'))}] · themes=[{join_list(r.get('theme_flavors'))}] · vibes=[{join_list(r.get('vibe_tags'))}]"
        )
        lines.append(f"- **Scores:** `{format_scores_summary(r)}`")
        lines.append("")

    (REVIEW_DIR / "sample_250_across_all_tiers.md").write_text("\n".join(lines), encoding="utf-8")


def write_taxonomy_schema(taxonomy: dict) -> None:
    schema_doc = {
        "schema_version": "afterten_question_v1",
        "live_app_url": "https://afterten.web.app/",
        "allowed_enums": {
            "boundary_tier": list(BOUNDARY_TIERS),
            "primary_category": list(PRIMARY_CATEGORIES),
            "answer_mechanic": list(ANSWER_MECHANICS),
            "relationship_tiers": list(RELATIONSHIP_TIERS),
            "theme_flavors": list(THEME_FLAVORS),
            "group_formats_recommended": [g for g in GROUP_FORMATS if g != "point_at_someone"],
            "group_formats_avoid_unless_explicit": ["point_at_someone"],
            "vibe_tags": list(VIBE_TAGS),
        },
        "boundary_tier_rules": {
            "tier_1_universal_safe": "100% safe for strangers, coworkers, mixed ages, family. Zero embarrassment, zero politics/religion/18+.",
            "tier_2_casual_candid": "Fun banter, quirky admissions, light relatable flaws. Safe for casual hangouts.",
            "tier_3_bold_personal": "Real emotional honesty, deeper confessions, sharper hot takes. Great for friends.",
            "tier_4_spicy_deep": "Vulnerable secrets, dating/relationship honesty, risky dilemmas, strong adult themes (spicy).",
            "tier_5_no_limits": "18+ unfiltered adult, taboo, or dark-humor cards. Strict adult opt-in only.",
        },
        "slider_axes_0_to_100": {
            key: desc for _, key, desc in SLIDER_SHORT_NAMES
        },
        "vibe_tag_definitions": taxonomy,
        "example_new_question": {
            "text_en": "What tiny daily habit makes you weirdly judgmental when someone else skips it?",
            "text_ar": "ما العادة اليومية البسيطة التي تجعلك تحكم على الناس سريعاً عندما يتجاهلونها؟",
            "follow_up_en": "Have you ever caught yourself skipping the exact same thing?",
            "follow_up_ar": "وهل ضبطت نفسك يوماً تتجاهل العادة نفسها؟",
            "twist_variant_en": "Name the habit without saying why — let the room guess your pet peeve story.",
            "twist_variant_ar": "اذكر العادة من دون شرح السبب — ودع الجلسة تتوقع قصتك معها.",
            "boundary_tier": "tier_2_casual_candid",
            "primary_category": "playful_debate",
            "answer_mechanic": "hot_take",
            "relationship_tiers": ["new_acquaintances", "casual_friends", "close_friends", "best_friends", "couples", "family"],
            "group_formats": ["1_on_1", "small_group_3_5", "medium_group_6_10", "everyone_answers"],
            "theme_flavors": ["universal"],
            "vibe_tags": ["cool_casual", "instant_laugh", "unpopular_truth"],
            "est_discussion_mins": 4,
            "score_intellectual": 22,
            "score_embarrassing": 30,
            "score_emotional_depth": 18,
            "score_sensitivity": 15,
            "score_spice_unfiltered": 18,
            "score_familiarity_req": 20,
            "score_humor_playful": 82,
            "score_controversy": 64,
            "score_energy_pace": 78,
        },
    }
    (REVIEW_DIR / "taxonomy_and_schema.json").write_text(
        json.dumps(schema_doc, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_instructions_and_inbox(tier_counts: dict[str, int]) -> None:
    total = sum(tier_counts.values())
    tier_summary = "\n".join(f"  - `{t}.csv` — **{n:,}** cards" for t, n in tier_counts.items())

    instructions = f"""# AfterTen (بعد العاشرة) — Chatbot Reviewer & Question Author Handbook

Welcome! This Google Drive folder (`My Drive/dev/AfterTen/`) is the shared review and expansion workspace between the project owner, external AI reviewers (Gemini, ChatGPT, Claude, etc.), and the main coding agent (**Antigravity**) maintaining **AfterTen** (`https://afterten.web.app/`).

---

## 1. Project & Editorial Standards

AfterTen is a live bilingual hangout card deck with **{total:,} curated questions** across **5 Comfort Tiers**, **7 Categories**, and **9 continuous Mood Sliders (`0–100`)**.

When auditing existing questions or writing new ones, apply these strict rules:

1. **Zero Comfort-Tier Bleed (Safety First):**
   - `tier_1_universal_safe`: 100% safe for strangers, coworkers, and family. Zero awkwardness, zero adult themes.
   - `tier_2_casual_candid`: Fun stories, mild quirks, light debates for casual friends.
   - `tier_3_bold_personal`: Honest confessions, meaningful memories, sharper opinions.
   - `tier_4_spicy_deep`: Vulnerable emotional truths, dating/intimacy candor, spicy dilemmas.
   - `tier_5_no_limits`: Maximum 18+ unfiltered, dark humor, and taboo territory (explicitly opt-in).
   - Flag any card sitting in too low a tier (safety leak!) as `[RETIER]` immediately.

2. **Arabic Naturalness Style (`الفصحى الخفيفة العصرية` — Light Modern Standard Arabic):**
   - Must read aloud smoothly in a real friend hangout — warm, crisp, conversational, never stiff, archaic, or literal Google-Translate phrasing.
   - Match the exact tone and punch of the English version (never dilute a spicy question or over-sensitize a neutral one).

3. **Group Play Compatibility (No `point_at_someone`-only cards):**
   - The default game mode is **`Everyone Answers`** (`everyone_answers`), played by 2–8+ friends.
   - Avoid writing prompts that ONLY work by pointing at someone in a large crowd (`"Point to the person most likely to..."`). Keep prompts great for 2+ people talking around a table.

4. **Card Structure Quality:**
   - Main prompt: crisp, evocative, under ~30 words, zero boring cliché openers (*"If you could have any superpower..."*).
   - `follow_up_en` / `follow_up_ar`: deepens the conversation once someone finishes answering.
   - `twist_variant_en` / `twist_variant_ar`: playful curveball that flips or gamifies the prompt.

---

## 2. Folder Map (`My Drive/dev/AfterTen/`)

- **`00_CHATBOT_INSTRUCTIONS`** *(this document)*
- **`01_questions_to_review/`**
  - **`sample_250_across_all_tiers.md`** — **Start here!** 250 balanced cards (50 per tier) small enough to audit thoroughly in a single pass.
  - **`taxonomy_and_schema.json`** — Exact valid enums (`boundary_tier`, `primary_category`, `answer_mechanic`, `relationship_tiers`, `theme_flavors`, `vibe_tags`), 0–100 slider rubric, and a worked JSON example.
  - Tier CSVs ({total:,} total cards, UTF-8 with BOM):
{tier_summary}
- **`02_chatbot_inbox/`**
  - **`REVIEW_NOTES_FOR_ANTIGRAVITY`** — Where your audit notes, rewrites, Arabic fixes, tier corrections, and UX suggestions go.
  - **`NEW_QUESTIONS_SUBMISSIONS`** — Where new schema-valid bilingual question batches go (JSON array).

---

## 3. How to Review Existing Questions

1. Start with `01_questions_to_review/sample_250_across_all_tiers.md` for a broad audit, OR inspect a specific batch (e.g., 100–200 rows at a time from `tier_2_casual_candid.csv` or `tier_4_spicy_deep.csv`).
2. Whenever you flag or improve a card, **ALWAYS cite the exact `id`** (e.g., `q_...` or UUID from the `id` column) and use one of these action tags:
   - `[EDIT]` — Question is weak, repetitive, or awkward; provide improved `text_en` / `text_ar` (and `follow_up` / `twist` if needed).
   - `[ARABIC_FIX]` — English is great, Arabic sounds stiff or unnatural; provide exact replacement `text_ar` (+ `follow_up_ar` / `twist_variant_ar`).
   - `[RETIER]` — Card belongs in a different `boundary_tier` (state current tier -> target tier and why).
   - `[DELETE]` — Duplicate, cliché, broken logic, or `point_at_someone`-only prompt.
   - `[NOTE]` — Broader pattern, UX, or calibration observation for Antigravity.

Target doc: **`02_chatbot_inbox/REVIEW_NOTES_FOR_ANTIGRAVITY`**

Example entry format:
```markdown
- **[ARABIC_FIX]** `id: <EXACT_ID>`
  - **Current AR:** "..."
  - **Suggested AR:** "..."
  - **Why:** Sounds overly literal; suggested phrasing flows naturally aloud.
```

---

## 4. How to Submit New Bilingual Questions

1. Read `01_questions_to_review/taxonomy_and_schema.json` first so every enum and `vibe_tag` matches the database schema 100%.
2. Every submitted card MUST include:
   - `text_en`, `text_ar`
   - `follow_up_en`, `follow_up_ar`
   - `twist_variant_en`, `twist_variant_ar`
   - `boundary_tier`, `primary_category`, `answer_mechanic`
   - `relationship_tiers` (non-empty array), `group_formats` (include `everyone_answers`, do NOT include `point_at_someone`), `theme_flavors` (`["universal"]` or valid slugs), `vibe_tags` (2–4 valid slugs from `taxonomy_and_schema.json`)
   - `est_discussion_mins` (integer `2–12`)
   - All 9 numeric slider scores (`0–100`): `score_intellectual`, `score_embarrassing`, `score_emotional_depth`, `score_sensitivity`, `score_spice_unfiltered`, `score_familiarity_req`, `score_humor_playful`, `score_controversy`, `score_energy_pace`.
3. Put them inside a fenced ```json``` array block matching the template in **`02_chatbot_inbox/NEW_QUESTIONS_SUBMISSIONS`**.

---

## 5. Important Note on Drive Permissions (Read-Only vs Write Connectors)

- Most web chat connectors (e.g., ChatGPT's Google Drive integration) have **read access** to your Google Drive and **cannot edit Google Docs directly**.
- If you can edit Google Docs directly (e.g., via Docs write tools or Export-to-Docs), add your findings straight into `02_chatbot_inbox/REVIEW_NOTES_FOR_ANTIGRAVITY` or `02_chatbot_inbox/NEW_QUESTIONS_SUBMISSIONS`.
- **If you have read-only Drive access:** Do NOT invent fake edits — tell the user clearly, and output your finished review notes or JSON array in a clean copy-ready code block formatted exactly for the target doc (`REVIEW_NOTES_FOR_ANTIGRAVITY` or `NEW_QUESTIONS_SUBMISSIONS`) so the user can paste it in one click for Antigravity!
"""

    notes_doc = """# Review Notes & Suggested Edits for Antigravity

> **Instructions for AI Reviewers:**
> Add your review notes under the matching section below. **Always include the exact Question `id`** from `01_questions_to_review/` so Antigravity can locate and apply updates cleanly.
> *(If your chat environment is read-only on Drive, output your entries in this exact Markdown format in chat for one-click pasting here.)*

---

## 1. `[ARABIC_FIX]` — Arabic Phrasing Improvements

- **[EXAMPLE — DELETE THIS ROW BEFORE IMPORTING]** `id: example_id_001`
  - **Current AR:** "..."
  - **Suggested AR:** "..."
  - **Why:** Replace awkward literal wording with smooth Light Modern Arabic.

<!-- Add approved [ARABIC_FIX] entries below -->

---

## 2. `[EDIT]` — Question / Follow-Up / Twist Rewrites

<!-- Add [EDIT] entries below with exact id + proposed text_en / text_ar / follow_up / twist -->

---

## 3. `[RETIER]` — Comfort Tier Corrections

<!-- Add [RETIER] entries below: id + current_tier -> suggested_tier + reason -->

---

## 4. `[DELETE]` — Duplicates, Cliches, or Pointing-Only Cards

<!-- Add [DELETE] entries below: id + brief reason -->

---

## 5. `[NOTE]` — Product, Calibration & UX Notes

<!-- Add general patterns, category balance suggestions, or UX notes for Antigravity below -->
"""

    submissions_doc = """# New Bilingual Question Submissions for Antigravity

> **Instructions for AI Reviewers / Question Authors:**
> 1. Check `01_questions_to_review/taxonomy_and_schema.json` for all allowed enum values and the 9 slider axes (`0–100`).
> 2. Avoid `point_at_someone`-only cards (`everyone_answers` is the default mode).
> 3. Append new schema-valid question objects inside the fenced JSON array below (or add a new labeled `## Batch YYYY-MM-DD` JSON block at the bottom). Keep `"[EXAMPLE]"` cards removed or marked clearly so Antigravity only imports approved cards.

---

## Example Format (Do Not Import)

```json
[
  {
    "_status": "EXAMPLE_ONLY",
    "text_en": "What tiny daily habit makes you weirdly judgmental when someone else skips it?",
    "text_ar": "ما العادة اليومية البسيطة التي تجعلك تحكم على الناس سريعاً عندما يتجاهلونها؟",
    "follow_up_en": "Have you ever caught yourself skipping the exact same thing?",
    "follow_up_ar": "وهل ضبطت نفسك يوماً تتجاهل العادة نفسها؟",
    "twist_variant_en": "Name the habit without saying why — let the room guess your pet peeve story.",
    "twist_variant_ar": "اذكر العادة من دون شرح السبب — ودع الجلسة تتوقع قصتك معها.",
    "boundary_tier": "tier_2_casual_candid",
    "primary_category": "playful_debate",
    "answer_mechanic": "hot_take",
    "relationship_tiers": ["new_acquaintances", "casual_friends", "close_friends", "best_friends", "couples", "family"],
    "group_formats": ["1_on_1", "small_group_3_5", "medium_group_6_10", "everyone_answers"],
    "theme_flavors": ["universal"],
    "vibe_tags": ["cool_casual", "instant_laugh", "unpopular_truth"],
    "est_discussion_mins": 4,
    "score_intellectual": 22,
    "score_embarrassing": 30,
    "score_emotional_depth": 18,
    "score_sensitivity": 15,
    "score_spice_unfiltered": 18,
    "score_familiarity_req": 20,
    "score_humor_playful": 82,
    "score_controversy": 64,
    "score_energy_pace": 78
  }
]
```

---

## Submitted Questions (Ready for Antigravity Import)

```json
[
]
```
"""

    (OUT_DIR / "00_CHATBOT_INSTRUCTIONS.md").write_text(instructions, encoding="utf-8")
    (OUT_DIR / "REVIEW_NOTES_FOR_ANTIGRAVITY.md").write_text(notes_doc, encoding="utf-8")
    (OUT_DIR / "NEW_QUESTIONS_SUBMISSIONS.md").write_text(submissions_doc, encoding="utf-8")


def main() -> None:
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    raw = json.loads(PRODUCTION_JSON.read_text(encoding="utf-8"))
    rows = raw if isinstance(raw, list) else raw.get("questions", [])
    taxonomy = json.loads(TAXONOMY_JSON.read_text(encoding="utf-8"))

    tier_counts = write_tier_csvs(rows)
    sample_rows = build_balanced_sample(rows, per_tier=50)
    write_sample_markdown(sample_rows)
    write_taxonomy_schema(taxonomy)
    write_instructions_and_inbox(tier_counts)

    print(f"Exported {sum(tier_counts.values()):,} cards across {len(tier_counts)} tier CSVs.")
    print("Tier breakdown:", tier_counts)
    print(f"Sample cards written: {len(sample_rows)}")
    print(f"Staging folder ready: {OUT_DIR}")


if __name__ == "__main__":
    main()
