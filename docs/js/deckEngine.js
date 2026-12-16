// Seeded weighted-distance soft ranking + multi-tier filtering + cluster spacing + play style resolution.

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

export function normalizeSelectedTiers(cfg) {
  if (Array.isArray(cfg?.selectedTiers) && cfg.selectedTiers.length > 0) {
    return new Set(cfg.selectedTiers.map((n) => Number(n)).filter((n) => n >= 1 && n <= 5));
  }
  const maxT = Number(cfg?.maxTier || 3);
  const set = new Set();
  for (let i = 1; i <= maxT; i++) set.add(i);
  return set;
}

export class DeckEngine {
  constructor(payload, taxonomy) {
    this.enums = payload.enums;
    this.taxonomy = taxonomy || {};
    this.byId = new Map();
    this.questions = payload.q.map((row) => {
      const q = {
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
      };
      this.byId.set(q.id, q);
      return q;
    });
  }

  _isPointingOnly(q, cats) {
    // User omitted "pointing finger" style for smaller groups unless group_dynamic is explicitly chosen
    if (cats.has("group_dynamic")) return false;
    return (
      q.group_formats.includes("point_at_someone") &&
      !q.group_formats.includes("everyone_answers") &&
      !q.group_formats.includes("1_on_1")
    );
  }

  resolveCardPlayStyle(q, roomPlayStyle = "everyone_answers") {
    if (roomPlayStyle === "hot_seat") return "hot_seat";
    if (roomPlayStyle === "smart_mix") {
      if (
        q.group_formats.includes("hot_seat") ||
        q.answer_mechanic === "confession" ||
        q.primary_category === "deep_bond"
      ) {
        return "hot_seat";
      }
      return "everyone";
    }
    return "everyone";
  }

  countMatches(cfg) {
    const allowedTiers = normalizeSelectedTiers(cfg);
    const cats = new Set(cfg.categories || []);
    const themes = new Set(cfg.themes || []);
    let count = 0;

    for (const q of this.questions) {
      if (!allowedTiers.has(q.tierLevel)) continue;
      if (cats.size > 0 && !cats.has(q.primary_category)) continue;
      if (this._isPointingOnly(q, cats)) continue;
      if (themes.size > 0) {
        const hasTheme = q.theme_flavors.some((t) => themes.has(t));
        if (!hasTheme && q.is_theme_sprinkle) continue;
      }
      count++;
    }
    return count;
  }

  buildDeck(cfg, { deckSize = 60, deprioritizedIds = new Set() } = {}) {
    const allowedTiers = normalizeSelectedTiers(cfg);
    const highestTier = Math.max(...allowedTiers, 1);
    const rel = cfg.relationship || "casual_friends";
    const cats = new Set(cfg.categories || []);
    const themes = new Set(cfg.themes || []);
    const targetSliders = cfg.sliders || [45, 45, 35, 30, 30, 42, 74, 48, 70];
    const sprinkleRatio = Math.max(0, Math.min(0.6, cfg.sprinkleRatio ?? 0.25));
    const rng = mulberry32(Number(cfg.seed || 42));

    const scoredUniversal = [];
    const scoredThemed = [];

    for (const q of this.questions) {
      if (!allowedTiers.has(q.tierLevel)) continue;
      if (cats.size > 0 && !cats.has(q.primary_category)) continue;
      if (this._isPointingOnly(q, cats)) continue;

      if (themes.size > 0 && q.is_theme_sprinkle) {
        if (!q.theme_flavors.some((t) => themes.has(t))) continue;
      }

      let dist = 0;
      for (let i = 0; i < 9; i++) {
        dist += Math.abs(q.scores[i] - targetSliders[i]);
      }
      dist /= 9.0;

      const relBonus = q.relationship_tiers.includes(rel) ? 7.5 : 0;
      const tierAffinity = q.tierLevel === highestTier ? 2.5 : 0;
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
    if (picked.length < deckSize) tryTake(scoredUniversal, deckSize);
    if (picked.length < deckSize) tryTake(scoredThemed, deckSize);

    for (let i = picked.length - 1; i > 0; i--) {
      const windowMin = Math.max(0, i - 6);
      const j = windowMin + Math.floor(rng() * (i - windowMin + 1));
      [picked[i], picked[j]] = [picked[j], picked[i]];
    }

    return picked;
  }
}
