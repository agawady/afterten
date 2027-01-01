"""Step 1 of the 8-hour AfterTen auto-cycle: inspect DB deficits, select rotating multilingual web-search queries, build a 12-batch micro-blueprint (~460 raw -> ~300 elite survivors), and select the next 120 lowest-scoring / weakest-Arabic live cards to polish."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo

    AMS_TZ = ZoneInfo("Europe/Amsterdam")
except Exception:
    AMS_TZ = timezone(timedelta(hours=1))

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from question_engine.config import (
    BOUNDARY_TIERS,
    DEFAULT_DB_PATH,
    LOGS_DIR,
    NON_UNIVERSAL_THEMES,
    PRIMARY_CATEGORIES,
)
from question_engine.db import Database

AUTO_ROOT = PROJECT_ROOT / "data" / "auto_cycles"
LEDGER_PATH = LOGS_DIR / "scheduler_ledger.jsonl"

# 10-language global web-search pool (non-cliché hangout, dilemma, psychology & late-night conversation queries)
LOCALE_QUERY_POOL: list[dict[str, object]] = [
    {
        "locale": "es",
        "language": "Spanish",
        "queries": [
            "preguntas profundas incomodas amigos sobremesa dilemas morales",
            "preguntas filosoficas originales conversacion noche adultos sin cliches",
        ],
    },
    {
        "locale": "fr",
        "language": "French",
        "queries": [
            "questions profondes soiree amis dilemmes ethiques originaux",
            "questions insolites psychologie relations table tard le soir",
        ],
    },
    {
        "locale": "de",
        "language": "German",
        "queries": [
            "tiefgruendige fragen freunde abend moralische dilemmata ohne klischees",
            "unbequeme ehrliche fragen erwachsene gespraechsstoff psychologie",
        ],
    },
    {
        "locale": "nl",
        "language": "Dutch",
        "queries": [
            "diepe vragen vriendenavond eerlijke dilemmavragen geen standaard vragen",
            "scherpe vragen elkaar beter leren kennen psychologie humor",
        ],
    },
    {
        "locale": "ja",
        "language": "Japanese",
        "queries": [
            "大人 深い質問 友達 盛り上がる 価値観 ジレンマ",
            "哲学的な質問 日常 心理 飲み会 ネタ 定番以外",
        ],
    },
    {
        "locale": "tr",
        "language": "Turkish",
        "queries": [
            "arkadaslarla derin sorular gece sohbeti ahlaki ikilemler klisesiz",
            "cesur durust sorular iliski psikoloji masa sohbeti",
        ],
    },
    {
        "locale": "pt",
        "language": "Portuguese",
        "queries": [
            "perguntas profundas amigos madrugada dilemas morais originais",
            "perguntas polemicas engracadas psicologia roda de amigos",
        ],
    },
    {
        "locale": "it",
        "language": "Italian",
        "queries": [
            "domande profonde amici cena dilemmi morali originali non banali",
            "domande scomode psicologia humor nero conversazione notturna",
        ],
    },
    {
        "locale": "ar",
        "language": "Arabic",
        "queries": [
            "أسئلة عميقة ومحرجة للأصدقاء في السهرة غير تقليدية معضلات",
            "أسئلة نفسية وفلسفية ذكية للنقاش الليلي بدون كليشيهات",
        ],
    },
    {
        "locale": "en",
        "language": "English",
        "queries": [
            "underrated late night conversation questions adults moral dilemmas not askreddit cliches",
            "sharp psychology friendship truth questions dinner party original",
        ],
    },
]

# Diverse non-sexual Tier 5 pillars (rotate naturally across runs)
T5_NON_SEXUAL_BRIEFS = [
    ("dark_humor_mortality", "Sharp dark humor & honest aging/mortality reflections (zero gore, zero self-harm) — wry truths smart adults laugh at nervously."),
    ("moral_dilemmas_power", "Ruthless real-world moral dilemmas involving money, status, integrity, and quiet compromises normal adults face."),
    ("betrayal_grudges", "Unfiltered honesty about secret resentment, quiet grudges, outgrowing close friends, and moments loyalty cracked."),
    ("ego_double_lives", "Brutal relatable ego-checks, polite lies everyone agrees to tell, envy, and modern hypocrisy in friendships or careers."),
    ("family_baggage_taboos", "Heavy but grounded family dynamics, inherited habits, unspoken rules, and cultural taboos smart friends rarely admit out loud."),
    ("chaotic_truth_hypotheticals", "High-stakes unfiltered hypotheticals (truth serum, unlocked phone for 5 minutes, erased memory, zero consequences for one hour)."),
]

# Creative briefs per category
CATEGORY_BRIEFS: dict[str, list[str]] = {
    "icebreaker": [
        "Fresh, instant-laugh everyday quirks, micro-rituals, and harmless contradictions everyone immediately recognizes — zero HR Zoom energy.",
        "Specific sensory memories, weird household rules, or tiny guilty pleasures that trigger hilarious rapid-fire stories in 5 seconds.",
    ],
    "familiarity": [
        "Warm observant questions about how friends actually handle stress, money, hosting, texting, apologies, and silent habits.",
        "Questions that reveal someone's hidden manual: what instantly wins them over, drains them, or makes them quietly switch off.",
    ],
    "playful_debate": [
        "Genuine 50/50 room-splitting social etiquette, modern life, taste, and everyday philosophy debates with zero US-only memes.",
        "Contrarian hot takes about work, travel, food, friendship, tech, or ambition that spark passionate funny arguments.",
    ],
    "intellectual": [
        "Zero-jargon, vivid thought experiments and human-nature paradoxes translated into 10 PM hangout talk (no textbook names).",
        "Second-order consequences of technology, memory, fairness, perception, and society grounded in personal choices.",
    ],
    "deep_bond": [
        "Tender, brave questions about love, forgiveness, identity shifts, quiet loneliness, pride, and being truly seen.",
        "Reflections on turning points, unspoken gratitude, fears of wasting time, and what people hide behind competence.",
    ],
    "spicy_unfiltered": [
        "High-heat honest adult confessions around ambition, envy, resentment, attraction dynamics, white lies, and taboo truths.",
        "Sharp unfiltered questions smart adults only admit after midnight — grounded, relatable, never juvenile or gross.",
    ],
    "group_dynamic": [
        "Interactive table-energy questions celebrating friendship chemistry, predictable habits, unspoken roles, and friendly roasts.",
        "Playful predictions and affectionate call-outs where everyone knows someone will immediately laugh and nod.",
    ],
}

TIER_PARAMS: dict[str, dict[str, object]] = {
    "tier_1_universal_safe": {
        "req_vibes": ["safe_for_anyone"],
        "spice_range": [0, 22],
        "sens_range": [0, 28],
        "depth_range": [10, 58],
    },
    "tier_2_casual_candid": {
        "req_vibes": ["story_magnet"],
        "spice_range": [12, 42],
        "sens_range": [10, 50],
        "depth_range": [20, 68],
    },
    "tier_3_bold_personal": {
        "req_vibes": ["bold_honesty"],
        "spice_range": [32, 62],
        "sens_range": [35, 72],
        "depth_range": [40, 86],
    },
    "tier_4_spicy_deep": {
        "req_vibes": ["inner_circle_only", "bold_honesty"],
        "spice_range": [48, 76],
        "sens_range": [55, 88],
        "depth_range": [58, 95],
    },
    "tier_5_no_limits": {
        "req_vibes": ["no_limits", "bold_honesty"],
        "spice_range": [68, 95],
        "sens_range": [65, 95],
        "depth_range": [55, 95],
    },
}


def load_ledger() -> tuple[set[str], list[str]]:
    audited: set[str] = set()
    recent_locales: list[str] = []
    if not LEDGER_PATH.exists():
        return audited, recent_locales
    for line in LEDGER_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except Exception:
            continue
        for qid in rec.get("audited_ids", []) or []:
            audited.add(str(qid))
        for loc in rec.get("search_locales", []) or []:
            recent_locales.append(str(loc))
    return audited, recent_locales


def pick_search_locales(recent_locales: list[str], count: int = 4) -> tuple[list[str], list[dict[str, str]]]:
    # Pick the least-recently-used locales so we rotate smoothly across all 10 languages
    last_seen: dict[str, int] = {str(x["locale"]): -1 for x in LOCALE_QUERY_POOL}
    for idx, loc in enumerate(recent_locales):
        if loc in last_seen:
            last_seen[loc] = idx
    ordered = sorted(LOCALE_QUERY_POOL, key=lambda x: (last_seen[str(x["locale"])], str(x["locale"])))
    chosen = ordered[:count]
    chosen_codes = [str(x["locale"]) for x in chosen]
    queries: list[dict[str, str]] = []
    for entry in chosen:
        for q in entry["queries"]:  # type: ignore[index]
            queries.append(
                {
                    "locale": str(entry["locale"]),
                    "language": str(entry["language"]),
                    "query": str(q),
                }
            )
    return chosen_codes, queries


def build_blueprint(
    tier_counts: dict[str, int],
    cat_counts: dict[str, int],
    theme_counts: dict[str, int],
    target_new: int,
    run_id: str,
) -> tuple[list[dict[str, object]], int]:
    # Scale batch count dynamically (2 batches for mini test ~20 new, 12 batches for full ~300 new)
    raw_total = max(20, int(round(target_new * 1.55)))
    n_batches = max(2, min(12, math.ceil(raw_total / 38)))
    base_per_batch = max(10, raw_total // n_batches)

    # Sort underrepresented tiers/cats/themes first (favor diversity)
    tiers_sorted = sorted(BOUNDARY_TIERS, key=lambda t: tier_counts.get(t, 0))
    cats_sorted = sorted(PRIMARY_CATEGORIES, key=lambda c: cat_counts.get(c, 0))
    themes_sorted = sorted(NON_UNIVERSAL_THEMES, key=lambda th: theme_counts.get(th, 0))

    # Balanced tier mix across 12 batches (always keeps T1-T5 fed, incl. 2 non-sexual T5 batches)
    batch_tiers = [
        tiers_sorted[0], "tier_1_universal_safe",
        "tier_2_casual_candid", "tier_3_bold_personal",
        "tier_4_spicy_deep", "tier_5_no_limits",
        "tier_5_no_limits", tiers_sorted[1],
        "tier_3_bold_personal", "tier_4_spicy_deep",
        "tier_2_casual_candid", tiers_sorted[2],
    ]

    # Card mode mix across batches: ~67% standard, ~17% dynamic, ~17% choice_predict
    # For mini 2-batch test: 1 standard + 1 choice_predict
    batch_modes = (
        [("standard", "none"), ("choice_predict", "predict1")]
        if n_batches == 2
        else [
            ("standard", "none"), ("standard", "none"),
            ("choice_predict", "predict1"), ("dynamic", "predict1"),
            ("standard", "none"), ("standard", "none"),
            ("standard", "none"), ("choice_predict", "predict1"),
            ("dynamic", "multi"), ("standard", "none"),
            ("standard", "none"), ("standard", "none"),
        ]
    )

    seed_offset = int(run_id[-4:]) if run_id[-4:].isdigit() else 0
    batches: list[dict[str, object]] = []

    for i in range(n_batches):
        tier = batch_tiers[i]
        mode_kind, dyn_kind = batch_modes[i]

        # Pick category (avoid icebreaker on T4/T5)
        cat = cats_sorted[(i + seed_offset) % len(cats_sorted)]
        if tier in ("tier_4_spicy_deep", "tier_5_no_limits") and cat == "icebreaker":
            cat = "spicy_unfiltered" if i % 2 == 0 else "deep_bond"
        if tier == "tier_5_no_limits" and cat not in ("spicy_unfiltered", "deep_bond", "playful_debate", "intellectual", "group_dynamic", "familiarity"):
            cat = "spicy_unfiltered"

        # Half of batches are theme sprinkles focused on smallest themes; half universal
        is_sprinkle = (i % 2 == 1)
        if is_sprinkle:
            t1 = themes_sorted[(i + seed_offset) % len(themes_sorted)]
            t2 = themes_sorted[(i + seed_offset + 3) % len(themes_sorted)]
            theme_opts = [t1] if t1 == t2 else [t1, t2]
        else:
            theme_opts = ["universal"]

        tp = TIER_PARAMS[tier]
        allow_spicy_adult = False
        if tier == "tier_5_no_limits":
            if i == 5:
                # One balanced witty, relatable 18+ bold adult batch (zero gross/extreme/orgy)
                allow_spicy_adult = True
                pillar = "spicy_adult_relatable"
                brief = (
                    "Classy, witty, direct 18+ adult attraction/bedroom/dating-honesty questions that normal adults laugh at and answer eagerly "
                    "(e.g. cuddling vs escaping after, sexting hype vs reality, overrated bedroom trends, secret turn-ons). "
                    "ZERO gross-out, ZERO orgies/dirty socks/gore, STRICTLY 7-14 words!"
                )
            else:
                pillar, brief = T5_NON_SEXUAL_BRIEFS[(i + seed_offset) % len(T5_NON_SEXUAL_BRIEFS)]
        else:
            cat_brief_list = CATEGORY_BRIEFS.get(cat, CATEGORY_BRIEFS["familiarity"])
            pillar = f"{cat}_{mode_kind}"
            brief = cat_brief_list[(i + seed_offset) % len(cat_brief_list)]

        if cat == "intellectual":
            pillar = f"phil_{pillar}"

        batches.append(
            {
                "batch_id": f"auto_{run_id}_b{i + 1:02d}",
                "target_count": base_per_batch + (1 if i < (raw_total - base_per_batch * n_batches) else 0),
                "boundary_tier": tier,
                "primary_category": cat,
                "mode_kind": mode_kind,
                "dyn_kind": dyn_kind,
                "is_sprinkle": is_sprinkle,
                "theme_options": theme_opts,
                "pillar": pillar,
                "brief": brief,
                "req_vibes": (["no_limits", "spicy_adult"] if allow_spicy_adult else tp["req_vibes"]),
                "spice_range": tp["spice_range"],
                "sens_range": tp["sens_range"],
                "depth_range": tp["depth_range"],
                "non_sexual_target": tier == "tier_5_no_limits" and not allow_spicy_adult,
                "allow_spicy_adult": allow_spicy_adult,
            }
        )

    return batches, sum(int(b["target_count"]) for b in batches)


def _safe_json_list(val: object) -> list[str]:
    if not val:
        return []
    if isinstance(val, list):
        return [str(x) for x in val]
    try:
        parsed = json.loads(str(val))
        return [str(x) for x in parsed] if isinstance(parsed, list) else []
    except Exception:
        return []


def select_polish_targets(
    db: Database,
    already_audited: set[str],
    polish_count: int,
) -> tuple[list[dict[str, object]], bool]:
    cols = """
        id, text_en, text_ar, text_nl, text_nl_a2,
        follow_up_en, follow_up_ar, follow_up_nl, follow_up_nl_a2,
        twist_variant_en, twist_variant_ar, twist_variant_nl, twist_variant_nl_a2,
        dynamic_mode, dynamic_text_en, dynamic_text_ar, dynamic_text_nl, dynamic_text_nl_a2,
        choice_prompt_en, choice_prompt_ar, choice_prompt_nl, choice_prompt_nl_a2,
        choice_options_en, choice_options_ar, choice_options_nl, choice_options_nl_a2,
        primary_category, boundary_tier, answer_mechanic, vibe_tags, relationship_tiers,
        theme_flavors, is_theme_sprinkle,
        quality_score, playtest_engagement_score, originality_score,
        translation_quality_score, arabic_naturalness_score, rewrite_cycles,
        score_spice_unfiltered, score_sensitivity, score_emotional_depth
    """
    with db.connect() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                f"""
                SELECT {cols}
                FROM questions
                WHERE status = 'production'
                ORDER BY
                    quality_score ASC,
                    arabic_naturalness_score ASC,
                    originality_score ASC,
                    rewrite_cycles ASC,
                    id ASC
                """
            ).fetchall()
        ]

    candidates = [r for r in rows if r["id"] not in already_audited]
    reset_cycle = False
    if len(candidates) < polish_count:
        candidates = rows
        reset_cycle = True

    picked = candidates[:polish_count]
    for r in picked:
        for list_col in (
            "vibe_tags",
            "relationship_tiers",
            "theme_flavors",
            "choice_options_en",
            "choice_options_ar",
            "choice_options_nl",
            "choice_options_nl_a2",
        ):
            r[list_col] = _safe_json_list(r.get(list_col))
        r["is_theme_sprinkle"] = bool(r.get("is_theme_sprinkle"))

    return picked, reset_cycle


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--polish-count", type=int, default=120)
    parser.add_argument("--target-new", type=int, default=300)
    parser.add_argument("--run-id", type=str, default="")
    args = parser.parse_args()

    run_id = args.run_id.strip() or datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
    report_date = datetime.now(AMS_TZ).strftime("%Y-%m-%d")
    db = Database(DEFAULT_DB_PATH)

    with db.connect() as conn:
        live_total = conn.execute("SELECT COUNT(*) FROM questions WHERE status='production'").fetchone()[0]
        avg_q = conn.execute("SELECT ROUND(AVG(quality_score), 2) FROM questions WHERE status='production'").fetchone()[0]
        tier_counts = {
            r["boundary_tier"]: r["c"]
            for r in conn.execute("SELECT boundary_tier, COUNT(*) c FROM questions WHERE status='production' GROUP BY boundary_tier").fetchall()
        }
        cat_counts = {
            r["primary_category"]: r["c"]
            for r in conn.execute("SELECT primary_category, COUNT(*) c FROM questions WHERE status='production' GROUP BY primary_category").fetchall()
        }
        theme_counts: Counter[str] = Counter()
        for r in conn.execute("SELECT theme_flavors FROM questions WHERE status='production'").fetchall():
            for th in _safe_json_list(r["theme_flavors"]):
                if th != "universal":
                    theme_counts[th] += 1

    already_audited, recent_locales = load_ledger()
    search_locales, search_queries = pick_search_locales(recent_locales, count=4)
    batches, raw_target = build_blueprint(tier_counts, cat_counts, dict(theme_counts), args.target_new, run_id)
    polish_targets, reset_cycle = select_polish_targets(db, already_audited, args.polish_count)

    plan = {
        "run_id": run_id,
        "report_date": report_date,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "live_total_before": live_total,
        "avg_quality_before": avg_q,
        "target_new": args.target_new,
        "raw_target": raw_target,
        "polish_count": len(polish_targets),
        "audited_reset_cycle": reset_cycle,
        "search_locales": search_locales,
        "search_queries": search_queries,
        "tier_counts_before": tier_counts,
        "cat_counts_before": cat_counts,
        "theme_counts_before": dict(sorted(theme_counts.items(), key=lambda x: x[1])),
        "batches": batches,
    }

    if not args.dry_run:
        run_dir = AUTO_ROOT / run_id
        (run_dir / "raw").mkdir(parents=True, exist_ok=True)
        (run_dir / "critique").mkdir(parents=True, exist_ok=True)
        (run_dir / "polish").mkdir(parents=True, exist_ok=True)
        (run_dir / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        (run_dir / "polish_targets.json").write_text(
            json.dumps({"run_id": run_id, "count": len(polish_targets), "cards": polish_targets}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    summary = {
        "run_id": run_id,
        "report_date": report_date,
        "dry_run": args.dry_run,
        "live_total_before": live_total,
        "avg_quality_before": avg_q,
        "batches_count": len(batches),
        "raw_target": raw_target,
        "polish_targets_count": len(polish_targets),
        "audited_reset_cycle": reset_cycle,
        "lowest_polish_score": polish_targets[0]["quality_score"] if polish_targets else None,
        "highest_polish_score": polish_targets[-1]["quality_score"] if polish_targets else None,
        "search_locales": search_locales,
        "search_queries": search_queries,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
