"""Export all production AfterTen cards into:
  - 106 individual ~100-card files (`data/review_batches/individual/Batch_001.md` .. `Batch_106.md`)
  - 1 ZIP archive (`data/review_batches/ALL_106_BATCHES.zip`)
  - 11 merged 10-batch Pack files (`data/review_batches/Pack_01_Batches_001_to_010.md` .. `Pack_11_Batches_101_to_106.md`)
  - `data/review_batches/00_INSTRUCTIONS.md`
  - `data/review_batches/01_BATCH_INDEX.md`
"""

from __future__ import annotations

import json
import sqlite3
import sys
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from question_engine.config import (  # noqa: E402
    ANSWER_MECHANICS,
    BOUNDARY_TIERS,
    DEFAULT_DB_PATH,
    PRIMARY_CATEGORIES,
    RELATIONSHIP_TIERS,
    THEME_FLAVORS,
    VIBE_TAGS,
)

OUT_DIR = PROJECT_ROOT / "data" / "review_batches"
INDIVIDUAL_DIR = OUT_DIR / "individual"
ZIP_PATH = OUT_DIR / "ALL_106_BATCHES.zip"
BATCH_SIZE = 100
PACK_SIZE = 10
TIER_ORDER = {t: i for i, t in enumerate(BOUNDARY_TIERS)}


def _fmt_scores(r: dict) -> str:
    keys = (
        ("int", "score_intellectual"),
        ("emb", "score_embarrassing"),
        ("emo", "score_emotional_depth"),
        ("sen", "score_sensitivity"),
        ("spi", "score_spice_unfiltered"),
        ("fam", "score_familiarity_req"),
        ("hum", "score_humor_playful"),
        ("con", "score_controversy"),
        ("ene", "score_energy_pace"),
    )
    return "|".join(f"{short}={r.get(col, 50)}" for short, col in keys)


def _fmt_list(raw: object) -> str:
    if isinstance(raw, str):
        try:
            vals = json.loads(raw or "[]")
        except json.JSONDecodeError:
            vals = [raw]
    elif isinstance(raw, list):
        vals = raw
    else:
        vals = []
    return ", ".join(str(x) for x in vals) if vals else "-"


def load_ordered_production_rows() -> list[dict]:
    conn = sqlite3.connect(str(DEFAULT_DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute("SELECT * FROM questions WHERE status = 'production'").fetchall()]
    conn.close()

    rows.sort(
        key=lambda r: (
            TIER_ORDER.get(r.get("boundary_tier") or "", 99),
            r.get("primary_category") or "",
            -(int(r.get("quality_score") or 0)),
            r.get("id") or "",
        )
    )
    return rows


def render_batch_block(idx: int, num_batches: int, batch_rows: list[dict], pack_name: str) -> str:
    tiers = list(dict.fromkeys(r.get("boundary_tier", "") for r in batch_rows))
    cats = list(dict.fromkeys(r.get("primary_category", "") for r in batch_rows))
    lines = [
        f"# === START BATCH {idx} OF {num_batches} ===",
        "",
        f"- **Pack File:** `{pack_name}`",
        f"- **Cards in Batch:** {len(batch_rows)}",
        f"- **Tiers:** {', '.join(tiers)}",
        f"- **Categories:** {', '.join(cats)}",
        f"- **Required Output Name:** `Batch {idx} Review` (audit ALL {len(batch_rows)} cards against `00_INSTRUCTIONS` -> 9 Quality Gates -> then STOP and wait for user's `yes` before Batch {idx + 1})",
        "",
        "---",
        "",
    ]

    for pos, r in enumerate(batch_rows, 1):
        lines.append(
            f"## {pos}. `{r['id']}` | `{r.get('boundary_tier')}` | `{r.get('primary_category')}` | `{r.get('answer_mechanic')}` | {r.get('est_discussion_mins', 5)}m | Q={r.get('quality_score', 85)}, AR={r.get('arabic_naturalness_score', 85)}"
        )
        lines.append(f"- **EN:** {r.get('text_en') or ''}")
        lines.append(f"- **AR:** {r.get('text_ar') or ''}")
        lines.append(f"- **Follow-up EN:** {r.get('follow_up_en') or ''}")
        lines.append(f"- **Follow-up AR:** {r.get('follow_up_ar') or ''}")
        lines.append(f"- **Twist EN:** {r.get('twist_variant_en') or ''}")
        lines.append(f"- **Twist AR:** {r.get('twist_variant_ar') or ''}")
        lines.append(
            f"- **Metadata:** rel=[{_fmt_list(r.get('relationship_tiers'))}] | fmt=[{_fmt_list(r.get('group_formats'))}] | theme=[{_fmt_list(r.get('theme_flavors'))}] | vibe=[{_fmt_list(r.get('vibe_tags'))}]"
        )
        lines.append(f"- **Scores:** `{_fmt_scores(r)}`")
        lines.append("")

    lines.append(f"<!-- END BATCH {idx} -->")
    lines.append("")
    return "\n".join(lines)


def build_instructions(total_cards: int, num_batches: int, num_packs: int) -> str:
    return f"""# AfterTen (بعد العاشرة) — Deep Batch Review Instructions (`00_INSTRUCTIONS`)

Welcome! You are acting as the **Senior Bilingual Editorial & Safety Reviewer** for **AfterTen · بعد العاشرة** (`https://afterten.web.app/`), auditing a live social hangout database of **{total_cards:,} bilingual (English + Light Modern Arabic) cards** organized into **{num_batches} batches** of ~100 cards each.

Assume **deep-thinking mode**: do NOT skim. Inspect **every single card** inside the current batch against **all 9 Quality Gates** below, flag weak/misplaced/redundant cards, polish stiff Arabic/English, and pick the best standout cards.

---

## Folder Layout (`My Drive/dev/AfterTen/Review Batches/`)

- **`00_INSTRUCTIONS`** *(this document)*
- **`01_BATCH_INDEX`** *(exact lookup table mapping Batch 1 … Batch {num_batches} to its `Pack_XX_...md` file, tiers, and categories)*
- **`Pack_01_Batches_001_to_010.md` … `Pack_{num_packs:02d}_Batches_101_to_{num_batches:03d}.md`** *({num_packs} clean Markdown pack files; each contains 10 cleanly bracketed 100-card batches separated by `# === START BATCH X OF {num_batches} ===` … `<!-- END BATCH X -->`)*
- **`ALL_106_BATCHES.zip`** *(optional ZIP archive containing the {num_batches} individual `Batch_XXX.md` files for ChatGPT Code Interpreter if downloaded)*
- **`Completed Reviews/`** *(subfolder where finished `Batch <N> Review` outputs belong)*

---

## Allowed Schema Enums (Strict — Never Invent New Slugs)

- **`boundary_tier`:** `{", ".join(BOUNDARY_TIERS)}`
- **`primary_category`:** `{", ".join(PRIMARY_CATEGORIES)}`
- **`answer_mechanic`:** `{", ".join(ANSWER_MECHANICS)}`
- **`relationship_tiers`:** `{", ".join(RELATIONSHIP_TIERS)}`
- **`theme_flavors`:** `{", ".join(THEME_FLAVORS)}`
- **`vibe_tags`:** `{", ".join(VIBE_TAGS)}`

---

## The 9 Dream-Level Quality Gates (Check Every Card!)

1. **Conversational Hook & Originality (Kill Boring Clichés):**
   - Does this spark genuine laughter, stories, or lively debate around a table?
   - Flag generic trivia, dull job-interview questions, cliché filler (*"if you could have any superpower"*), or low-effort gross-out shock bait with no story hook (`DELETE`).
2. **Strict Comfort-Tier Safety (Zero Tier Bleed!):**
   - `tier_1_universal_safe`: 100% safe for strangers, coworkers, mixed ages, and family. Zero embarrassment, zero politics/religion/adult content.
   - `tier_2_casual_candid`: Fun banter, mild quirks, relatable stories. Still clean for casual friends.
   - `tier_3_bold_personal`: Deeper confessions, real vulnerability, hotter debates — NO explicit sexual/pornographic scenes.
   - `tier_4_spicy_deep`: Intimate candor, messy dating truths, bold dilemmas. Should NOT turn into mild small-talk (`spi <= 25` -> downgrade) OR hardcore explicit acts (`spi >= 82` -> push to Tier 5).
   - `tier_5_no_limits`: 18+ unfiltered, taboo, dark humor, brutal honesty. Downgrade misplaced mild cards!
3. **Arabic Naturalness (`الفصحى الخفيفة العصرية` — Light Modern Standard Arabic):**
   - Must read smoothly aloud in a warm late-night hangout — natural flow, vivid verbs, zero stiff academic phrasing, zero broken literal translations or awkward English syntax (`ARABIC_FIX`).
   - Also catch literal idioms (e.g., *"how much did the fish grow"* -> `"كم كبر حجم السمكة"` makes zero sense in Arabic!).
4. **EN ↔ AR Meaning Parity & Cultural Localization:**
   - Ensure the Arabic carries the **same wit, intensity, and subtext** as the English (never water down a spicy Tier 4/5 card, and never make a playful English line sound gloomy in Arabic).
   - Flag ultra-niche US/Western trivia (obscure US politicians, hyper-specific American chains/holidays) and propose crisp universal or culturally smooth Arabized rewrites (`EDIT` / `ARABIC_FIX`).
5. **Follow-Up & Twist Quality + Pronoun Consistency:**
   - `follow_up` MUST add a new angle (not repeat the main question word-for-word or in slightly rephrased form!).
   - Verify perspective/pronouns match the main prompt (catch role reversals like asking if *you* hinted to tag along, then asking *"how did you shake them loose?"*).
   - `twist_variant` should flip or gamify the prompt cleanly; clear broken or flat ones (`""`).
6. **Small-Group Compatibility (`Everyone Answers` Default — No Hidden Pointing!):**
   - Cards work by default in **2–8 player** groups (`everyone_answers`).
   - Catch ANY card whose `text`, `follow_up`, or `twist` requires *"Who in this room / point at someone / من في هذه الجلسة / من في هذه الغرفة"* and is NOT yet handled: either rewrite the `follow_up`/`twist` cleanly so 2 players can enjoy it (`FIX_FOLLOWUP`), OR tag it `TAG_POINTING` if the main premise inherently needs crowd pointing.
7. **Category, Mechanic & 9-Slider Calibration Sanity:**
   - Verify `primary_category` fits (e.g., an embarrassing bedroom/workplace anecdote shouldn't sit in `intellectual` or `deep_bond`; clean work-coding humor shouldn't sit in `spicy_unfiltered`).
   - Catch grossly wrong 9-axis `scores` (0–100) if e.g. a hilarious comedy prompt has `hum=15` or an explicit prompt has `spi=20`.
8. **Intra-Batch & Disguised Duplicate Detection:**
   - Because batches are grouped by Tier + Category, you will see similar premises side by side. Flag redundant disguised duplicates asking the exact same core premise (`DELETE` the weaker one, keeping the sharper version).
9. **`gold_picks` Curation (Best of the Batch):**
   - Pick the **Top 10–15 standout `10/10` cards** in the batch (most memorable, hilarious, or unforgettable EN + AR execution) and list their exact UUIDs in `gold_picks` so Antigravity can feature them first in `Gold Verified` mode!

---

## Mandatory Output Format (`Batch <N> Review`)

For each batch, produce an output titled **`Batch <N> Review`** (e.g. `Batch 1 Review`) containing:
1. A short executive summary (card count audited, overall Arabic/English/Safety verdict for that batch, major patterns noticed).
2. A **single valid fenced ```json``` block** ready for Antigravity's automated importer, matching this exact schema:

```json
{{
  "batch_number": 1,
  "pack_file": "Pack_01_Batches_001_to_010.md",
  "cards_reviewed": 100,
  "batch_score_out_of_10": 8.7,
  "gold_picks": [
    "<EXACT_UUID_1>",
    "<EXACT_UUID_2>"
  ],
  "changes": [
    {{
      "id": "<EXACT_UUID>",
      "action": "ARABIC_FIX",
      "severity": "medium",
      "reason": "Brief, concrete explanation citing which quality gate triggered.",
      "text_en": "Only include changed fields; if fixing EN or AR, always include its paired EN/AR translation too.",
      "text_ar": "...",
      "follow_up_en": "...",
      "follow_up_ar": "...",
      "twist_variant_en": "...",
      "twist_variant_ar": "...",
      "boundary_tier": "Only if RETIER",
      "primary_category": "Only if RECATEGORIZE",
      "score_updates": {{"score_spice_unfiltered": 75}}
    }}
  ],
  "notes_for_antigravity": [
    "Optional systemic pattern or suggestion noticed in this batch."
  ]
}}
```

### Strict `action` Values
Use ONLY: `"EDIT"`, `"ARABIC_FIX"`, `"RETIER"`, `"RECATEGORIZE"`, `"FIX_FOLLOWUP"`, `"TAG_POINTING"`, `"DELETE"`.
*(Do NOT include unchanged cards in `"changes"` — only include cards needing an action, and ALWAYS cite each card's exact UUID `id`.)*

---

## Strict Interactive Batch-by-Batch Workflow (CRITICAL!)

Follow this exact loop unless the user explicitly tells you otherwise:

1. **Locate the current batch in its `Pack_XX_...md` file** using `01_BATCH_INDEX` (e.g., `Batch 1` lives between `# === START BATCH 1 OF {num_batches} ===` and `<!-- END BATCH 1 -->` inside `Pack_01_Batches_001_to_010.md`).
2. **Read & audit ONLY that single 100-card batch completely** against all 9 Quality Gates — do NOT jump ahead into `Batch <N+1>` inside the same Pack file!
3. **Deliver `Batch <N> Review`:**
   - **If you have Google Drive / Docs write access:** Create/save a file or Google Doc named **`Batch <N> Review`** (e.g. `Batch 1 Review`) inside **`Review Batches/Completed Reviews/`**.
   - **If your Drive connector is read-only:** Output the full **`Batch <N> Review`** cleanly in chat inside a copy-ready code block / downloadable file so the user can save it cleanly or hand it straight to Antigravity.
4. **STOP IMMEDIATELY after finishing `Batch <N> Review`** and ask the user:
   > **"✅ `Batch <N> Review` is done! Say `yes` when you want me to proceed to `Batch <N+1>`."**
5. **Wait for the user's explicit `"yes"`** before reading and processing `Batch <N+1>`!
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    INDIVIDUAL_DIR.mkdir(parents=True, exist_ok=True)

    for pattern in ("Batch_*.md", "Pack_*.md"):
        for old in OUT_DIR.glob(pattern):
            old.unlink()
    for old in INDIVIDUAL_DIR.glob("Batch_*.md"):
        old.unlink()
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()

    rows = load_ordered_production_rows()
    total = len(rows)
    batches = [rows[i : i + BATCH_SIZE] for i in range(0, total, BATCH_SIZE)]
    num_batches = len(batches)
    num_packs = (num_batches + PACK_SIZE - 1) // PACK_SIZE

    index_lines = [
        f"# AfterTen · Review Batches Index ({total:,} Cards · {num_batches} Batches in {num_packs} Pack Files)",
        "",
        "Cards are ordered cleanly by **Boundary Tier -> Category -> Quality Score**. Each `Pack_XX_...md` file holds up to 10 clearly bracketed 100-card batches (`# === START BATCH X OF 106 ===` .. `<!-- END BATCH X -->`). Audit strictly **ONE batch at a time**.",
        "",
        "| Batch | Pack File | Cards | Tiers Covered | Categories Covered | Output Name |",
        "| :--- | :--- | :---: | :--- | :--- | :--- |",
    ]

    # Build individual batches + merged Pack files
    pack_blocks: dict[str, list[str]] = {}
    pack_order: list[str] = []

    for idx, batch_rows in enumerate(batches, 1):
        pack_idx = (idx - 1) // PACK_SIZE + 1
        start_b = (pack_idx - 1) * PACK_SIZE + 1
        end_b = min(num_batches, pack_idx * PACK_SIZE)
        pack_name = f"Pack_{pack_idx:02d}_Batches_{start_b:03d}_to_{end_b:03d}.md"

        tiers = list(dict.fromkeys(r.get("boundary_tier", "") for r in batch_rows))
        cats = list(dict.fromkeys(r.get("primary_category", "") for r in batch_rows))
        tiers_short = ", ".join(t.replace("tier_", "T").split("_")[0] for t in tiers)
        cats_short = ", ".join(cats)

        index_lines.append(
            f"| {idx} | `{pack_name}` | {len(batch_rows)} | {tiers_short} | {cats_short} | `Batch {idx} Review` |"
        )

        block_text = render_batch_block(idx, num_batches, batch_rows, pack_name)
        (INDIVIDUAL_DIR / f"Batch_{idx:03d}.md").write_text(block_text, encoding="utf-8")

        if pack_name not in pack_blocks:
            pack_blocks[pack_name] = [
                f"# AfterTen · {pack_name.replace('.md', '').replace('_', ' ')}",
                "",
                "Contains **100-card batches** clearly delimited by `# === START BATCH X OF 106 ===` and `<!-- END BATCH X -->`.",
                "Follow `00_INSTRUCTIONS`: audit **ONE batch at a time**, deliver `Batch X Review`, then stop and wait for `yes` before starting the next batch.",
                "",
            ]
            pack_order.append(pack_name)
        pack_blocks[pack_name].append(block_text)

    for pack_name in pack_order:
        (OUT_DIR / pack_name).write_text("\n".join(pack_blocks[pack_name]), encoding="utf-8")

    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(INDIVIDUAL_DIR.glob("Batch_*.md")):
            zf.write(p, arcname=p.name)

    (OUT_DIR / "01_BATCH_INDEX.md").write_text("\n".join(index_lines), encoding="utf-8")
    (OUT_DIR / "00_INSTRUCTIONS.md").write_text(build_instructions(total, num_batches, num_packs), encoding="utf-8")

    written_ids = [r["id"] for b in batches for r in b]
    assert len(written_ids) == total and len(set(written_ids)) == total
    print(
        f"Generated {num_packs} Pack_*.md files + {num_batches} zipped Batch_*.md ({ZIP_PATH.stat().st_size:,} bytes) covering {total:,} unique cards in {OUT_DIR}"
    )


if __name__ == "__main__":
    main()
