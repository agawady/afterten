"""Build compact web JSON assets (`docs/data/questions.min.json` and `docs/data/taxonomy.json`) from production JSON."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import (
    ANSWER_MECHANICS,
    BOUNDARY_TIERS,
    DELIVERABLES_DIR,
    GROUP_FORMATS,
    PRIMARY_CATEGORIES,
    RELATIONSHIP_TIERS,
    SLIDER_AXES,
    THEME_FLAVORS,
    VIBE_TAGS,
)
from question_engine.taxonomy import TAXONOMY_ENTRIES


def _index_map(seq: tuple[str, ...]) -> dict[str, int]:
    return {item: idx for idx, item in enumerate(seq)}


def build() -> None:
    src_path = DELIVERABLES_DIR / "questions_production.json"
    if not src_path.exists():
        raise FileNotFoundError(f"Missing production JSON export: {src_path}")

    rows = json.loads(src_path.read_text(encoding="utf-8"))
    out_dir = PROJECT_ROOT / "docs" / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    cat_map = _index_map(PRIMARY_CATEGORIES)
    bound_map = _index_map(BOUNDARY_TIERS)
    vibe_map = _index_map(VIBE_TAGS)
    rel_map = _index_map(RELATIONSHIP_TIERS)
    grp_map = _index_map(GROUP_FORMATS)
    thm_map = _index_map(THEME_FLAVORS)
    mech_map = _index_map(ANSWER_MECHANICS)

    compact_rows: list[list] = []
    for r in rows:
        scores = [int(r.get(ax, 50)) for ax in SLIDER_AXES]
        vibes = [vibe_map[v] for v in (r.get("vibe_tags") or []) if v in vibe_map]
        rels = [rel_map[x] for x in (r.get("relationship_tiers") or []) if x in rel_map]
        grps = [grp_map[g] for g in (r.get("group_formats") or []) if g in grp_map]
        thms = [thm_map[t] for t in (r.get("theme_flavors") or []) if t in thm_map]
        if not thms:
            thms = [thm_map["universal"]]

        compact_rows.append(
            [
                r["id"],
                r["text_en"],
                r["text_ar"],
                r.get("follow_up_en") or "",
                r.get("follow_up_ar") or "",
                r.get("twist_variant_en") or "",
                r.get("twist_variant_ar") or "",
                cat_map.get(r["primary_category"], 0),
                bound_map.get(r["boundary_tier"], 1),
                scores,
                vibes,
                rels,
                grps,
                thms,
                mech_map.get(r.get("answer_mechanic") or "story", 0),
                1 if r.get("is_theme_sprinkle") else 0,
                int(r.get("est_discussion_mins") or 5),
                int(r.get("quality_score") or 85),
                r.get("concept_cluster_id") or "",
                r.get("dynamic_mode") or "",
                r.get("dynamic_text_en") or "",
                r.get("dynamic_text_ar") or "",
                r.get("choice_prompt_en") or "",
                r.get("choice_prompt_ar") or "",
                r.get("choice_options_en") or [],
                r.get("choice_options_ar") or [],
            ]
        )

    payload = {
        "version": "1.0.0",
        "count": len(compact_rows),
        "enums": {
            "c": list(PRIMARY_CATEGORIES),
            "b": list(BOUNDARY_TIERS),
            "v": list(VIBE_TAGS),
            "r": list(RELATIONSHIP_TIERS),
            "g": list(GROUP_FORMATS),
            "t": list(THEME_FLAVORS),
            "m": list(ANSWER_MECHANICS),
            "s": list(SLIDER_AXES),
        },
        "q": compact_rows,
    }

    q_out = out_dir / "questions.min.json"
    q_out.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # Build bilingual taxonomy lookup keyed by slug
    tax_by_slug = {entry["slug"]: entry for entry in TAXONOMY_ENTRIES}
    t_out = out_dir / "taxonomy.json"
    t_out.write_text(json.dumps(tax_by_slug, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote {len(compact_rows):,} questions -> {q_out} ({q_out.stat().st_size:,} bytes)")
    print(f"Wrote {len(tax_by_slug)} taxonomy entries -> {t_out} ({t_out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build()
