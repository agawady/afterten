"""Create the 18-batch topic blueprint for the elite Tier 4 & non-sexual Tier 5 bilingual expansion."""

from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PROJECT_ROOT / "data" / "t45_expansion"
OUT_PATH = OUT_DIR / "blueprint.json"

BATCHES: list[dict] = [
    # --- TIER 5: 12 NON-SEXUAL UNFILTERED BATCHES (42 cards each = 504 raw) ---
    {
        "batch_id": "t5_dark_humor",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Dark Humor & Gallows Wit",
        "primary_categories": ["spicy_unfiltered", "playful_debate"],
        "required_vibe_tags": ["no_limits", "dark_humor"],
        "suggested_vibe_tags": ["instant_laugh", "playful_chaos", "bold_honesty", "unpopular_truth", "friendly_roast"],
        "default_themes": ["universal"],
        "allow_sprinkles": [],
        "spice_range": [70, 92],
        "emotional_range": [5, 35],
        "brief": (
            "Razor-sharp, witty, darkly absurd gallows humor about mortality, funerals, eulogies, awful timing, "
            "family chaos, weddings gone wrong, aging, existential absurdity, and unflattering human hypocrisy. "
            "Think comedian-at-2AM cleverness that gets a guilty burst of laughter immediately. "
            "STRICTLY ZERO gore, mutilation, feces, vomit, body fluids, sexual violence, suicide encouragement, or slurs. "
            "Strictly NON-SEXUAL."
        ),
    },
    {
        "batch_id": "t5_moral_dilemmas",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Ruthless Moral Dilemmas & Impossible Trade-Offs",
        "primary_categories": ["spicy_unfiltered", "intellectual", "playful_debate"],
        "required_vibe_tags": ["no_limits", "taboo"],
        "suggested_vibe_tags": ["healthy_debate", "perspective_shift", "bold_honesty", "unpopular_truth", "highly_sensitive"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["books_ideas", "psychology"],
        "spice_range": [68, 92],
        "emotional_range": [35, 78],
        "brief": (
            "High-stakes, uncomfortable ethical collisions with real psychological teeth: loyalty vs self-preservation, "
            "silent complicity, covering up for someone you love, justice vs mercy, whistleblowing vs destroying lives, "
            "sacrificing one truth to protect many people, harsh triage scenarios. NO textbook clichés like the basic trolley problem. "
            "Strictly NON-SEXUAL and ZERO gore/torture shock bait."
        ),
    },
    {
        "batch_id": "t5_money_power",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Money, Greed, Power & Price of Integrity",
        "primary_categories": ["spicy_unfiltered", "playful_debate", "deep_bond"],
        "required_vibe_tags": ["no_limits", "bold_honesty"],
        "suggested_vibe_tags": ["unpopular_truth", "ego_check", "taboo", "healthy_debate", "guilty_pleasure"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["money_lifestyle", "work_ambition"],
        "spice_range": [68, 90],
        "emotional_range": [20, 65],
        "brief": (
            "Brutally honest confessions about money, greed, class envy, power dynamics, selling out, exact financial "
            "thresholds for bending your morals, quietly resenting wealthier friends, financial secrecy, ruthless career moves, "
            "inheritance drama, and how wealth actually changes character. Include ~12 sprinkle cards tagged with "
            "money_lifestyle or work_ambition (is_theme_sprinkle=true). Strictly NON-SEXUAL."
        ),
    },
    {
        "batch_id": "t5_brutal_ego",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Brutal Honesty & Ego-Shattering Self-Confessions",
        "primary_categories": ["spicy_unfiltered", "deep_bond", "familiarity"],
        "required_vibe_tags": ["no_limits", "ego_check"],
        "suggested_vibe_tags": ["bold_honesty", "inner_circle_only", "unpopular_truth", "midnight_talk", "perception_check"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["psychology"],
        "spice_range": [70, 94],
        "emotional_range": [45, 85],
        "brief": (
            "Raw, unvarnished self-awareness that strips away polite masks: ugly personality traits you conceal, "
            "secret schadenfreude, quiet superiority complexes, moments YOU were clearly the villain in someone's story, "
            "attention-seeking habits, double standards you still enforce, and insecurities disguised as high standards. "
            "Strictly NON-SEXUAL."
        ),
    },
    {
        "batch_id": "t5_social_taboos",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Social & Cultural Taboos / Unspoken Truths",
        "primary_categories": ["spicy_unfiltered", "playful_debate", "intellectual"],
        "required_vibe_tags": ["no_limits", "taboo"],
        "suggested_vibe_tags": ["unpopular_truth", "bold_honesty", "healthy_debate", "perspective_shift"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["psychology", "books_ideas"],
        "spice_range": [68, 92],
        "emotional_range": [25, 70],
        "brief": (
            "Unspoken truths society pressures everyone to pretend to feel: polite lies around grief, marriage, parenthood, "
            "charity, patriotism, aging, loyalty, forgiveness, trauma bragging, and forced optimism. Culturally universal "
            "and sharp enough to spark a heated 2 AM room debate without being hateful or preachy. Strictly NON-SEXUAL."
        ),
    },
    {
        "batch_id": "t5_betrayal_grudges",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Betrayal, Grudges, Revenge & Secret Resentment",
        "primary_categories": ["spicy_unfiltered", "deep_bond"],
        "required_vibe_tags": ["no_limits", "bold_honesty"],
        "suggested_vibe_tags": ["inner_circle_only", "story_magnet", "highly_sensitive", "midnight_talk", "ego_check"],
        "default_themes": ["universal"],
        "allow_sprinkles": [],
        "spice_range": [70, 94],
        "emotional_range": [40, 88],
        "brief": (
            "Story-rich, brutally candid questions about betrayal, grudges you refuse to drop, petty revenge you're "
            "secretly proud of (harmless/psychological, not criminal violence), burning bridges with zero regret, "
            "silently hoping someone gets humbled by karma, and the exact moment someone became dead to you. "
            "Strictly NON-SEXUAL."
        ),
    },
    {
        "batch_id": "t5_buried_secrets",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Double Lives, Deception & Buried Secrets",
        "primary_categories": ["spicy_unfiltered", "deep_bond", "familiarity"],
        "required_vibe_tags": ["no_limits", "inner_circle_only"],
        "suggested_vibe_tags": ["highly_sensitive", "bold_honesty", "story_magnet", "midnight_talk", "guilty_pleasure"],
        "default_themes": ["universal"],
        "allow_sprinkles": [],
        "spice_range": [72, 96],
        "emotional_range": [35, 82],
        "brief": (
            "High-tension confessions about deception and hidden selves: the biggest lie you completely got away with, "
            "what would wreck your reputation if your private chats/notes leaked, secret self-sabotage, compartments of your "
            "life nobody knows intersect, or a truth you plan to take to the grave. Strictly NON-SEXUAL."
        ),
    },
    {
        "batch_id": "t5_mortality_dread",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Existential Dread, Death, Regret & Dark Philosophy",
        "primary_categories": ["spicy_unfiltered", "deep_bond", "intellectual"],
        "required_vibe_tags": ["no_limits", "midnight_talk"],
        "suggested_vibe_tags": ["life_defining", "highly_sensitive", "perspective_shift", "slow_burn", "bold_honesty"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["books_ideas"],
        "spice_range": [68, 90],
        "emotional_range": [68, 98],
        "brief": (
            "Unfiltered, hauntingly honest midnight philosophy about mortality, fear of wasting your one life, watching "
            "people age, being forgotten, irreversible mistakes, whether you truly like who you're becoming, erasing a "
            "painful memory, and confronting existential loneliness without sugarcoating. Strictly NON-SEXUAL and zero suicide ideation/encouragement."
        ),
    },
    {
        "batch_id": "t5_family_baggage",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Family Dysfunction & Inherited Baggage",
        "primary_categories": ["spicy_unfiltered", "deep_bond"],
        "required_vibe_tags": ["no_limits", "highly_sensitive"],
        "suggested_vibe_tags": ["inner_circle_only", "midnight_talk", "bold_honesty", "life_defining", "taboo"],
        "default_themes": ["universal"],
        "allow_sprinkles": [],
        "spice_range": [70, 94],
        "emotional_range": [62, 96],
        "brief": (
            "Unfiltered truths people rarely admit out loud about family: sibling favoritism, conditional love, "
            "emotional manipulation disguised as concern, resentment toward parents you still love, toxic traits you caught "
            "yourself inheriting, unspoken family secrets, and the difference between loving someone and actually liking them. "
            "Strictly NON-SEXUAL."
        ),
    },
    {
        "batch_id": "t5_friendship_truths",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Friendship Breakups, Outgrowing People & Toxic Loyalty",
        "primary_categories": ["spicy_unfiltered", "deep_bond", "group_dynamic"],
        "required_vibe_tags": ["no_limits", "bold_honesty"],
        "suggested_vibe_tags": ["unpopular_truth", "inner_circle_only", "ego_check", "story_magnet", "midnight_talk"],
        "default_themes": ["universal"],
        "allow_sprinkles": [],
        "spice_range": [68, 90],
        "emotional_range": [45, 86],
        "brief": (
            "Sharp, raw honesty about friendship politics: quietly wishing a friendship would fade out, realizing you were "
            "only kept around as a backup or audience, competitive envy inside friend groups, staying silent when a friend "
            "is clearly the problem, and the harsh reasons you stopped rooting for someone you once loved. "
            "NEVER phrase as 'who in this room'. Strictly NON-SEXUAL."
        ),
    },
    {
        "batch_id": "t5_chaotic_hypotheticals",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Chaotic Unfiltered Hypotheticals",
        "primary_categories": ["spicy_unfiltered", "playful_debate", "group_dynamic"],
        "required_vibe_tags": ["no_limits", "playful_chaos"],
        "suggested_vibe_tags": ["bold_honesty", "instant_laugh", "dark_humor", "taboo", "healthy_debate"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["tech_ai"],
        "spice_range": [68, 94],
        "emotional_range": [10, 50],
        "brief": (
            "Wild, hilarious, psychologically revealing hypotheticals with zero politeness filters: 24 hours where every "
            "lie you ever told gets texted to the person it affected, a truth-serum dinner, deleting one social norm overnight, "
            "selling memories for cash, exposing your browser/deleted drafts/voice notes, trading ethics for an unfair superpower. "
            "Smart chaos, ZERO gore/gross-out, strictly NON-SEXUAL, NEVER 'point at someone'."
        ),
    },
    {
        "batch_id": "t5_status_envy_hypocrisy",
        "boundary_tier": "tier_5_no_limits",
        "target_count": 42,
        "non_sexual": True,
        "title": "Status, Envy, Manipulation & Modern Hypocrisy",
        "primary_categories": ["spicy_unfiltered", "intellectual", "playful_debate"],
        "required_vibe_tags": ["no_limits", "unpopular_truth"],
        "suggested_vibe_tags": ["ego_check", "taboo", "bold_honesty", "perspective_shift", "healthy_debate"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["psychology", "tech_ai", "pop_culture"],
        "spice_range": [68, 92],
        "emotional_range": [25, 70],
        "brief": (
            "Cutting observations and brutal self-checks about social climbing, performative empathy, clout-chasing, "
            "weaponized therapy-speak, subtle manipulation tactics people actually use every day, judging strangers on "
            "status markers, and hypocrisy in modern social media culture. Include ~10 sprinkles (psychology/tech_ai/pop_culture). "
            "Strictly NON-SEXUAL."
        ),
    },
    # --- TIER 4: 6 SPICY-DEEP & EMOTIONALLY VULNERABLE BATCHES (42 cards each = 252 raw) ---
    {
        "batch_id": "t4_2am_vulnerability",
        "boundary_tier": "tier_4_spicy_deep",
        "target_count": 42,
        "non_sexual": True,
        "title": "2 AM Soul-Baring Vulnerability & Quiet Heartbreak",
        "primary_categories": ["deep_bond", "spicy_unfiltered"],
        "required_vibe_tags": ["midnight_talk", "inner_circle_only"],
        "suggested_vibe_tags": ["bold_honesty", "life_defining", "slow_burn", "highly_sensitive", "story_magnet"],
        "default_themes": ["universal"],
        "allow_sprinkles": [],
        "spice_range": [40, 68],
        "emotional_range": [75, 98],
        "brief": (
            "Unforgettable 2 AM heart-to-heart questions that open people up immediately without feeling like a therapy worksheet: "
            "silent heartbreaks nobody noticed, the moment innocence or naive trust died, grief you still negotiate with, "
            "unspoken apologies you wish you could receive, and what people never realize costs you real emotional energy."
        ),
    },
    {
        "batch_id": "t4_modern_love_scars",
        "boundary_tier": "tier_4_spicy_deep",
        "target_count": 42,
        "non_sexual": False,
        "title": "Complex Relationships, Attachment & Unspoken Dealbreakers",
        "primary_categories": ["deep_bond", "spicy_unfiltered"],
        "required_vibe_tags": ["bold_honesty", "midnight_talk"],
        "suggested_vibe_tags": ["inner_circle_only", "story_magnet", "perception_check", "ego_check", "life_defining"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["psychology"],
        "spice_range": [48, 76],
        "emotional_range": [62, 94],
        "brief": (
            "Mature, emotionally piercing relationship truths: emotional cheating vs physical lines, staying too long out of "
            "comfort, loving someone you quietly outgrew, patterns you keep repeating with the wrong people, settling vs "
            "unrealistic standards, and the exact moment admiration turned into quiet resentment. Classy emotional heat, NOT crude sex."
        ),
    },
    {
        "batch_id": "t4_identity_reinvention",
        "boundary_tier": "tier_4_spicy_deep",
        "target_count": 42,
        "non_sexual": True,
        "title": "Identity, Imposter Syndrome & Reinvention",
        "primary_categories": ["deep_bond", "familiarity", "intellectual"],
        "required_vibe_tags": ["perspective_shift", "bold_honesty"],
        "suggested_vibe_tags": ["ego_check", "midnight_talk", "inner_circle_only", "life_defining", "slow_burn"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["psychology"],
        "spice_range": [40, 66],
        "emotional_range": [62, 92],
        "brief": (
            "Sharp questions about who you really are underneath performance: versions of yourself you had to outgrow or "
            "kill off, secret insecurities behind your most confident trait, performing for people whose approval you don't "
            "even respect, fearing you've peaked, and deciding whether you're living your life or someone else's script."
        ),
    },
    {
        "batch_id": "t4_ambition_risk_failure",
        "boundary_tier": "tier_4_spicy_deep",
        "target_count": 42,
        "non_sexual": True,
        "title": "Ambition, Failure, Regret & High-Stakes Choices",
        "primary_categories": ["deep_bond", "spicy_unfiltered", "playful_debate"],
        "required_vibe_tags": ["bold_honesty", "life_defining"],
        "suggested_vibe_tags": ["story_magnet", "perspective_shift", "ego_check", "midnight_talk", "unpopular_truth"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["work_ambition", "money_lifestyle"],
        "spice_range": [42, 70],
        "emotional_range": [52, 88],
        "brief": (
            "High-stakes candid conversations about ambition and cost: the road not taken that still haunts you, "
            "gambles that humbled you hard, burning a bridge that changed everything, realizing a dream wasn't worth the price, "
            "and balancing hunger for more with actually feeling enough. Include ~12 sprinkles (work_ambition/money_lifestyle)."
        ),
    },
    {
        "batch_id": "t4_shadow_psychology",
        "boundary_tier": "tier_4_spicy_deep",
        "target_count": 42,
        "non_sexual": True,
        "title": "Psychology, Manipulation & Human Nature",
        "primary_categories": ["intellectual", "deep_bond", "spicy_unfiltered"],
        "required_vibe_tags": ["bold_honesty", "perception_check"],
        "suggested_vibe_tags": ["ego_check", "learn_something_new", "perspective_shift", "inner_circle_only", "midnight_talk"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["psychology"],
        "spice_range": [44, 72],
        "emotional_range": [55, 88],
        "brief": (
            "Fascinating, slightly uncomfortable psychological honesty: red flags you intentionally ignored because you wanted "
            "the illusion, defense mechanisms that push away the exact people you want, subtle ways people accidentally "
            "manipulate others, blind spots others see before you do, and triggers that always expose your unhealed side. "
            "Include ~12 psychology sprinkles."
        ),
    },
    {
        "batch_id": "t4_high_heat_debates",
        "boundary_tier": "tier_4_spicy_deep",
        "target_count": 42,
        "non_sexual": True,
        "title": "High-Heat Intellectual & Ethical Room-Splitters",
        "primary_categories": ["playful_debate", "intellectual", "spicy_unfiltered"],
        "required_vibe_tags": ["healthy_debate", "bold_honesty"],
        "suggested_vibe_tags": ["unpopular_truth", "perspective_shift", "learn_something_new", "playful_chaos", "midnight_talk"],
        "default_themes": ["universal"],
        "allow_sprinkles": ["tech_ai", "books_ideas", "money_lifestyle"],
        "spice_range": [45, 74],
        "emotional_range": [30, 72],
        "brief": (
            "Provocative, razor-sharp debates that split a table of smart friends 50/50 within seconds: controversial life "
            "philosophies, AI/privacy/power trade-offs, meritocracy vs luck, cancel culture vs accountability, radical honesty "
            "vs comforting illusions, parenting/education taboos. Include ~12 sprinkles (tech_ai/books_ideas/money_lifestyle)."
        ),
    },
]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps({"batches": BATCHES}, ensure_ascii=False, indent=2), encoding="utf-8")
    t5 = sum(b["target_count"] for b in BATCHES if b["boundary_tier"] == "tier_5_no_limits")
    t4 = sum(b["target_count"] for b in BATCHES if b["boundary_tier"] == "tier_4_spicy_deep")
    print(f"Wrote {len(BATCHES)} batches -> {OUT_PATH}")
    print(f"Target raw candidates: total={t4 + t5} (tier_5_non_sex={t5}, tier_4={t4})")


if __name__ == "__main__":
    main()
