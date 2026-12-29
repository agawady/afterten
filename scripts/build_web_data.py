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

    # Build lazy-loaded Dutch (nl & nl_a2) language packs keyed by question ID
    for lang_key in ("nl", "nl_a2"):
        lang_map: dict[str, list] = {}
        for r in rows:
            txt = r.get(f"text_{lang_key}") or ""
            if not txt:
                continue
            lang_map[r["id"]] = [
                txt,
                r.get(f"follow_up_{lang_key}") or "",
                r.get(f"twist_variant_{lang_key}") or "",
                r.get(f"dynamic_text_{lang_key}") or "",
                r.get(f"choice_prompt_{lang_key}") or "",
                r.get(f"choice_options_{lang_key}") or [],
            ]
        if lang_map:
            l_out = out_dir / f"lang_{lang_key}.min.json"
            l_payload = {"lang": lang_key, "count": len(lang_map), "m": lang_map}
            l_out.write_text(json.dumps(l_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            print(f"Wrote {len(lang_map):,} {lang_key} translations -> {l_out} ({l_out.stat().st_size:,} bytes)")

    # Build multilingual taxonomy lookup keyed by slug (adds label_nl & label_nl_a2 for vibe tags)
    VIBE_NL = {
        "cool_casual": ("Relaxt & losjes", "Gewoon & gezellig"),
        "safe_for_anyone": ("Veilig voor iedereen", "Voor iedereen"),
        "coworker_friendly": ("Collega-proof", "Voor collega's"),
        "zero_awkwardness": ("Geen ongemak", "Niet ongemakkelijk"),
        "warm_up": ("Opwarmer", "Startvraag"),
        "inner_circle_only": ("Alleen close groep", "Alleen goede vrienden"),
        "highly_sensitive": ("Gevoelig & diep", "Heel gevoelig"),
        "bold_honesty": ("Scherp & eerlijk", "Heel eerlijk"),
        "taboo": ("Taboe", "Spannend onderwerp"),
        "dark_humor": ("Zwarte humor", "Harde humor"),
        "no_limits": ("Zonder grenzen", "Geen grenzen"),
        "instant_laugh": ("Direct lachen", "Heel grappig"),
        "story_magnet": ("Verhalenmagneet", "Goed verhaal"),
        "friendly_roast": ("Milde roast", "Lief plagen"),
        "playful_chaos": ("Leuke chaos", "Lekker druk"),
        "healthy_debate": ("Leuke discussie", "Discussie"),
        "midnight_talk": ("Laat in de nacht", "Laat op de avond"),
        "slow_burn": ("Rustig opbouwen", "Rustig nadenken"),
        "rapid_fire": ("Snelvuur", "Snel kiezen"),
        "learn_something_new": ("Iets nieuws leren", "Nieuws ontdekken"),
        "perception_check": ("Hoe zien we elkaar?", "Wat denk jij?"),
        "nostalgia_hit": ("Nostalgie", "Vroeger"),
        "perspective_shift": ("Andere blik", "Nieuw idee"),
        "ego_check": ("Egocheck", "Eerlijk over jezelf"),
        "guilty_pleasure": ("Guilty pleasure", "Stiekem leuk"),
        "unpopular_truth": ("Onpopulaire waarheid", "Sterke mening"),
        "life_defining": ("Levensbepalend", "Belangrijk moment"),
        "spicy_adult": ("Pittig 18+", "Spannend 18+"),
    }
    tax_by_slug = {}
    for entry in TAXONOMY_ENTRIES:
        e = dict(entry)
        slug = e["slug"]
        if slug in VIBE_NL:
            e["label_nl"], e["label_nl_a2"] = VIBE_NL[slug]
        else:
            e.setdefault("label_nl", e["label_en"])
            e.setdefault("label_nl_a2", e["label_en"])
        tax_by_slug[slug] = e
    t_out = out_dir / "taxonomy.json"
    t_out.write_text(json.dumps(tax_by_slug, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote {len(compact_rows):,} questions -> {q_out} ({q_out.stat().st_size:,} bytes)")
    print(f"Wrote {len(tax_by_slug)} taxonomy entries -> {t_out} ({t_out.stat().st_size:,} bytes)")

    try:
        import build_admin_data  # type: ignore

        build_admin_data.build()
    except Exception as exc:
        print(f"Skipped admin data pack rebuild: {exc}")


if __name__ == "__main__":
    build()
