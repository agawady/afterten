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
    // Omit point_at_someone prompts for smaller groups unless group_dynamic is explicitly chosen
    if (cats.has("group_dynamic")) return false;
    return q.group_formats.includes("point_at_someone");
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

  buildDeck(cfg, { deckSize = 60, excludeIds = new Set(), deprioritizedIds = new Set() } = {}) {
    const allowedTiers = normalizeSelectedTiers(cfg);
    const rel = cfg.relationship || "casual_friends";
    const cats = new Set(cfg.categories || []);
    const themes = new Set(cfg.themes || []);
    const targetSliders = cfg.sliders || [45, 45, 35, 30, 30, 42, 74, 48, 70];
    const sprinkleRatio = Math.max(0, Math.min(0.6, cfg.sprinkleRatio ?? 0.25));
    const rng = mulberry32(Number(cfg.seed || 42));

    // Three strict priority buckets (never repeat seen/disliked while fresh unseen cards exist):
    // 0: Fresh unseen (not in excludeIds, not in deprioritizedIds)
    // 1: Previously seen (in excludeIds, not in deprioritizedIds)
    // 2: Disliked/skipped last resort (in deprioritizedIds)
    const buckets = [
      { uni: [], themed: [] },
      { uni: [], themed: [] },
      { uni: [], themed: [] },
    ];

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

      // Smooth relevance score converted to Efraimidis-Spirakis weighted sampling key (without replacement).
      // High-fit cards stay strongly favored without locking every room into the same deterministic top-60.
      const sliderFit = Math.max(0, 100 - dist * 1.45);
      const qualityFit = Math.max(0, q.quality_score - 80) * 1.1;
      const relBonus = q.relationship_tiers.includes(rel) ? 14 : 0;
      const fit = sliderFit + qualityFit + relBonus;
      const weight = Math.exp(Math.min(fit, 140) / 16.0);
      const u = Math.max(1e-9, rng());
      const sampleKey = Math.log(u) / weight; // Closer to 0 wins

      const bIdx = deprioritizedIds.has(q.id) ? 2 : excludeIds.has(q.id) ? 1 : 0;
      const bucket = buckets[bIdx];
      if (q.is_theme_sprinkle) bucket.themed.push({ q, sampleKey });
      else bucket.uni.push({ q, sampleKey });
    }

    for (const b of buckets) {
      b.uni.sort((a, bItem) => bItem.sampleKey - a.sampleKey);
      b.themed.sort((a, bItem) => bItem.sampleKey - a.sampleKey);
    }

    const effectiveRatio = themes.size > 0 ? Math.max(sprinkleRatio, 0.45) : sprinkleRatio;
    const targetThemed = Math.round(deckSize * effectiveRatio);
    const targetUni = deckSize - targetThemed;

    const picked = [];
    const usedClusters = new Set();
    const usedIds = new Set();

    const tryTake = (pool, limit, allowClusterRepeat = false) => {
      let taken = 0;
      for (const { q } of pool) {
        if (taken >= limit || picked.length >= deckSize) break;
        if (usedIds.has(q.id)) continue;
        if (!allowClusterRepeat && q.concept_cluster_id && usedClusters.has(q.concept_cluster_id)) continue;
        picked.push(q);
        usedIds.add(q.id);
        if (q.concept_cluster_id) usedClusters.add(q.concept_cluster_id);
        taken++;
      }
    };

    // Pass 1: fill strictly from fresh unseen bucket first, then seen, then disliked
    let uniLeft = targetUni;
    let themedLeft = targetThemed;
    for (const b of buckets) {
      if (picked.length >= deckSize) break;
      const beforeUni = picked.length;
      tryTake(b.uni, uniLeft);
      uniLeft = Math.max(0, uniLeft - (picked.length - beforeUni));

      const beforeTh = picked.length;
      tryTake(b.themed, themedLeft);
      themedLeft = Math.max(0, themedLeft - (picked.length - beforeTh));
    }

    // Pass 2: backfill remaining slots from any bucket (respecting strict unseen -> seen -> disliked order)
    for (const b of buckets) {
      if (picked.length >= deckSize) break;
      tryTake(b.uni, deckSize - picked.length);
      if (picked.length < deckSize) tryTake(b.themed, deckSize - picked.length);
    }

    // Pass 3: if still short on tiny filters, relax cluster spacing (never repeat same ID)
    for (const b of buckets) {
      if (picked.length >= deckSize) break;
      tryTake(b.uni, deckSize - picked.length, true);
      if (picked.length < deckSize) tryTake(b.themed, deckSize - picked.length, true);
    }

    // Full seeded Fisher-Yates shuffle across the entire deck
    for (let i = picked.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [picked[i], picked[j]] = [picked[j], picked[i]];
    }

    // Light anti-clump pass so consecutive cards vary category & concept cluster
    for (let i = 1; i < picked.length; i++) {
      const prev = picked[i - 1];
      const cur = picked[i];
      if (
        cur.primary_category === prev.primary_category ||
        (cur.concept_cluster_id && cur.concept_cluster_id === prev.concept_cluster_id)
      ) {
        const limit = Math.min(picked.length, i + 6);
        for (let k = i + 1; k < limit; k++) {
          const cand = picked[k];
          if (
            cand.primary_category !== prev.primary_category &&
            (!cand.concept_cluster_id || cand.concept_cluster_id !== prev.concept_cluster_id)
          ) {
            [picked[i], picked[k]] = [picked[k], picked[i]];
            break;
          }
        }
      }
    }

    return picked;
  }
}
