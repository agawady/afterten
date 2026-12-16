// Seeded weighted-distance soft ranking + boundary safety + cluster spacing over 10,600 compact questions.

function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export class DeckEngine {
  constructor(payload, taxonomy) {
    this.enums = payload.enums;
    this.taxonomy = taxonomy || {};
    this.questions = payload.q.map((row) => ({
      id: row[0],
      text_en: row[1],
      text_ar: row[2],
      follow_up_en: row[3],
      follow_up_ar: row[4],
      twist_variant_en: row[5],
      twist_variant_ar: row[6],
      catIdx: row[7],
      primary_category: this.enums.c[row[7]],
      boundIdx: row[8],
      boundary_tier: this.enums.b[row[8]],
      tierLevel: row[8] + 1,
      scores: row[9], // [9 ints 0..100]
      vibe_tags: row[10].map((i) => this.enums.v[i]),
      relationship_tiers: row[11].map((i) => this.enums.r[i]),
      group_formats: row[12].map((i) => this.enums.g[i]),
      theme_flavors: row[13].map((i) => this.enums.t[i]),
      answer_mechanic: this.enums.m[row[14]],
      is_theme_sprinkle: row[15] === 1,
      est_discussion_mins: row[16],
      quality_score: row[17],
      concept_cluster_id: row[18],
    }));
  }

  countMatches(cfg) {
    const maxTier = Number(cfg.maxTier || 3);
    const cats = new Set(cfg.categories || []);
    const themes = new Set(cfg.themes || []);
    let count = 0;

    for (const q of this.questions) {
      if (q.tierLevel > maxTier) continue;
      if (cats.size > 0 && !cats.has(q.primary_category)) continue;
      if (themes.size > 0) {
        const hasTheme = q.theme_flavors.some((t) => themes.has(t));
        if (!hasTheme && q.is_theme_sprinkle) continue;
      }
      count++;
    }
    return count;
  }

  /**
   * Build a curated 60-card (or custom size) seeded deck with:
   * - Hard ceiling on boundary_tier (0% leakage guarantee)
   * - 9-axis weighted L1 slider distance + quality + relationship bonus
   * - ~25% Theme Sprinkle interleaving (or focused themes when selected)
   * - Strict concept_cluster_id deduplication within the deck
   * - Soft down-ranking of previously disliked/skipped questions
   */
  buildDeck(cfg, { deckSize = 60, deprioritizedIds = new Set() } = {}) {
    const maxTier = Number(cfg.maxTier || 3);
    const rel = cfg.relationship || "casual_friends";
    const cats = new Set(cfg.categories || []);
    const themes = new Set(cfg.themes || []);
    const targetSliders = cfg.sliders || [50, 40, 40, 30, 30, 40, 70, 50, 65];
    const sprinkleRatio = Math.max(0, Math.min(0.6, cfg.sprinkleRatio ?? 0.25));
    const rng = mulberry32(Number(cfg.seed || 42));

    const scoredUniversal = [];
    const scoredThemed = [];

    for (const q of this.questions) {
      if (q.tierLevel > maxTier) continue;
      if (cats.size > 0 && !cats.has(q.primary_category)) continue;

      if (themes.size > 0 && q.is_theme_sprinkle) {
        if (!q.theme_flavors.some((t) => themes.has(t))) continue;
      }

      let dist = 0;
      for (let i = 0; i < 9; i++) {
        dist += Math.abs(q.scores[i] - targetSliders[i]);
      }
      dist /= 9.0;

      const relBonus = q.relationship_tiers.includes(rel) ? 7.5 : 0;
      const tierAffinity = q.tierLevel === maxTier ? 2.5 : 0;
      const feedbackPenalty = deprioritizedIds.has(q.id) ? 45.0 : 0;
      const jitter = (rng() - 0.5) * 8.0;

      const rankScore = dist - q.quality_score * 0.22 - relBonus - tierAffinity + feedbackPenalty + jitter;
      const item = { q, rankScore };

      if (q.is_theme_sprinkle) {
        scoredThemed.push(item);
      } else {
        scoredUniversal.push(item);
      }
    }

    scoredUniversal.sort((a, b) => a.rankScore - b.rankScore);
    scoredThemed.sort((a, b) => a.rankScore - b.rankScore);

    // If user explicitly picked specific themes, lean higher into themed cards (45%)
    const effectiveRatio = themes.size > 0 ? Math.max(sprinkleRatio, 0.45) : sprinkleRatio;
    const targetThemed = Math.round(deckSize * effectiveRatio);
    const targetUni = deckSize - targetThemed;

    const picked = [];
    const usedClusters = new Set();
    const usedIds = new Set();

    const tryTake = (pool, limit) => {
      let taken = 0;
      for (const { q } of pool) {
        if (taken >= limit || picked.length >= deckSize) break;
        if (usedIds.has(q.id)) continue;
        if (q.concept_cluster_id && usedClusters.has(q.concept_cluster_id)) continue;
        picked.push(q);
        usedIds.add(q.id);
        if (q.concept_cluster_id) usedClusters.add(q.concept_cluster_id);
        taken++;
      }
    };

    tryTake(scoredUniversal, targetUni);
    tryTake(scoredThemed, targetThemed);
    // Backfill if one bucket was smaller than target
    if (picked.length < deckSize) tryTake(scoredUniversal, deckSize);
    if (picked.length < deckSize) tryTake(scoredThemed, deckSize);

    // Deterministic gentle shuffle across bands (keeping top picks near the front)
    for (let i = picked.length - 1; i > 0; i--) {
      const windowMin = Math.max(0, i - 6);
      const j = windowMin + Math.floor(rng() * (i - windowMin + 1));
      [picked[i], picked[j]] = [picked[j], picked[i]];
    }

    return picked;
  }
}
