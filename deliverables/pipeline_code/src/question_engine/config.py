"""Global configuration, enums, invariants, and calibration constants."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DELIVERABLES_DIR = PROJECT_ROOT / "deliverables"
LOGS_DIR = PROJECT_ROOT / "logs"
DEFAULT_DB_PATH = DATA_DIR / "engine.sqlite"

EMBEDDING_MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIM = 384

# Anti-repetition & promotion thresholds
COSINE_HARD_DUPLICATE_THRESHOLD = 0.83
COSINE_BORDERLINE_LOW = 0.75
MAX_TEMPLATE_SHARE = 0.02
MAX_REWRITE_CYCLES = 2
MAX_RETRANSLATION_CYCLES = 2

MIN_QUALITY_SCORE = 82
MIN_PLAYTEST_SCORE = 80
MIN_ORIGINALITY_SCORE = 75
MIN_TRANSLATION_SCORE = 85
MIN_ARABIC_NATURALNESS_SCORE = 85

# Horizontal-only scaling saturation threshold for universal questions
UNIVERSAL_SATURATION_SOFT_CAP = 10500

PRIMARY_CATEGORIES = (
    "icebreaker",
    "familiarity",
    "playful_debate",
    "intellectual",
    "deep_bond",
    "spicy_unfiltered",
    "group_dynamic",
)

BOUNDARY_TIERS = (
    "tier_1_universal_safe",
    "tier_2_casual_candid",
    "tier_3_bold_personal",
    "tier_4_spicy_deep",
    "tier_5_no_limits",
)

BOUNDARY_TIER_RANK = {tier: idx + 1 for idx, tier in enumerate(BOUNDARY_TIERS)}

SLIDER_AXES = (
    "score_intellectual",
    "score_embarrassing",
    "score_emotional_depth",
    "score_sensitivity",
    "score_spice_unfiltered",
    "score_familiarity_req",
    "score_humor_playful",
    "score_controversy",
    "score_energy_pace",
)

RELATIONSHIP_TIERS = (
    "strangers",
    "coworkers",
    "new_acquaintances",
    "casual_friends",
    "close_friends",
    "best_friends",
    "couples",
    "family",
)

GROUP_FORMATS = (
    "1_on_1",
    "small_group_3_5",
    "medium_group_6_10",
    "party_large",
    "everyone_answers",
    "hot_seat",
    "point_at_someone",
)

THEME_FLAVORS = (
    "universal",
    "movies_tv",
    "travel",
    "tech_ai",
    "music",
    "food",
    "work_ambition",
    "sports",
    "books_ideas",
    "gaming",
    "psychology",
    "money_lifestyle",
    "pop_culture",
)

NON_UNIVERSAL_THEMES = tuple(t for t in THEME_FLAVORS if t != "universal")

ANSWER_MECHANICS = (
    "story",
    "confession",
    "hot_take",
    "hypothetical",
    "prediction",
    "ranking",
    "perception_check",
    "philosophy",
)

VIBE_TAGS = (
    # Accessibility & Boundaries
    "cool_casual",
    "safe_for_anyone",
    "coworker_friendly",
    "zero_awkwardness",
    "warm_up",
    "inner_circle_only",
    "highly_sensitive",
    "bold_honesty",
    "spicy_adult",
    "taboo",
    "dark_humor",
    "no_limits",
    # Conversation Energy
    "instant_laugh",
    "story_magnet",
    "friendly_roast",
    "playful_chaos",
    "healthy_debate",
    "midnight_talk",
    "slow_burn",
    "rapid_fire",
    # Discovery & Connection
    "learn_something_new",
    "perception_check",
    "nostalgia_hit",
    "perspective_shift",
    "ego_check",
    "guilty_pleasure",
    "unpopular_truth",
    "life_defining",
)

# Boundary purity invariants
SAFE_ONLY_TAGS = frozenset({"safe_for_anyone", "coworker_friendly", "zero_awkwardness"})
HIGH_SPICE_TAGS = frozenset({"no_limits", "spicy_adult", "taboo", "dark_humor"})
UPPER_TIER_ONLY_TAGS = frozenset({"no_limits", "spicy_adult", "taboo", "inner_circle_only", "highly_sensitive"})
SAFE_ONLY_RELATIONSHIPS = frozenset({"strangers", "coworkers"})

EDIT_STATUSES = (
    "verbatim_exceptional",
    "ai_refined",
    "cluster_synthesized",
)

PIPELINE_STATUSES = (
    "deduped",
    "refined",
    "needs_rewrite",
    "playtested",
    "tagged",
    "tagged_and_calibrated",
    "needs_recalibration",
    "localized",
    "needs_retranslation",
    "bilingual_verified",
    "production",
    "rejected",
    "archived_duplicate",
)
