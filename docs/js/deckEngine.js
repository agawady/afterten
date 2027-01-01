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

function hashString32(str) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

export function pickCardPlayerNames(players, seed, cardId, count, rotationIdx = 0) {
  const clean = (Array.isArray(players) ? players : []).map((p) => String(p || "").trim()).filter(Boolean);
  if (clean.length < count || count <= 0) return [];
  const combinedSeed = (Number(seed || 42) ^ hashString32(String(cardId || "")) ^ Math.imul(rotationIdx + 1, 2654435761)) >>> 0;
  const rng = mulberry32(combinedSeed);
  const pool = [...clean];
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  return pool.slice(0, count);
}

export function dynamicRequiredCount(mode) {
  if (mode === "rank3") return 3;
  if (mode === "vs2" || mode === "spotlight2") return 2;
  if (mode === "predict1") return 1;
  return 0;
}

export function dynamicMinPlayers(mode) {
  if (mode === "rank3") return 4;
  if (mode === "vs2" || mode === "spotlight2") return 3;
  if (mode === "predict1") return 2;
  return 1;
}

/**
 * Weighted presentation-mode resolver for single-row multi-mode cards.
 * Favors the rarer interactive `choice_predict` mode so it shines in live decks!
 */
export function resolveCardRenderMode(q, cfg = {}, playerCount = 1, seed = 42, cardIdx = 0) {
  if (!q || cfg?.playerNamesMode === false || playerCount < 2) return "standard";
  const hasChoice = Boolean(q.has_choice_predict);
  const hasDyn = Boolean(q.dynamic_mode && playerCount >= q.min_players);
  if (!hasChoice && !hasDyn) return "standard";

  const combined = (Number(seed || 42) ^ hashString32(String(q.id || "")) ^ Math.imul((cardIdx | 0) + 1, 1597334677)) >>> 0;
  const roll = mulberry32(combined)();
  if (hasChoice && hasDyn) {
    if (roll < 0.78) return "choice_predict";
    if (roll < 0.96) return "dynamic";
    return "standard";
  }
  if (hasChoice) {
    return roll < 0.85 ? "choice_predict" : "standard";
  }
  return roll < 0.88 ? "dynamic" : "standard";
}

export class DeckEngine {
  constructor(payload, taxonomy) {
    this.enums = payload.enums;
    this.taxonomy = taxonomy || {};
    this.loadedLangs = new Set(["en", "ar"]);
    this.byId = new Map();
    this.questions = payload.q.map((row) => {
      const dynamic_mode = row[19] || "";
      const dynamic_text_en = row[20] || "";
      const dynamic_text_ar = row[21] || "";
      const choice_prompt_en = row[22] || "";
      const choice_prompt_ar = row[23] || "";
      const choice_options_en = Array.isArray(row[24]) ? row[24] : [];
      const choice_options_ar = Array.isArray(row[25]) ? row[25] : [];
      const has_choice_predict = Boolean(
        choice_prompt_en &&
          choice_prompt_ar &&
          choice_options_en.length >= 2 &&
          choice_options_en.length === choice_options_ar.length
      );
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
        dynamic_mode,
        dynamic_text_en,
        dynamic_text_ar,
        choice_prompt_en,
        choice_prompt_ar,
        choice_options_en,
        choice_options_ar,
        has_choice_predict,
        min_players: dynamicMinPlayers(dynamic_mode),
        arWordCount: (row[2] || "").trim().split(/\s+/).filter(Boolean).length,
      };
      this.byId.set(q.id, q);
      return q;
    });
  }

  /**
   * Hydrates a lazy-loaded language pack (`nl` or `nl_a2`) onto existing question objects in-place.
   * Pack format: `{ lang: "nl", count: N, m: { [id]: [text, fu, tw, dyn, cp, co[]] } }`
   */
  hydrateLanguagePack(lang, pack) {
    if (!lang || !pack || !pack.m || typeof pack.m !== "object") return 0;
    let hydrated = 0;
    for (const [id, tuple] of Object.entries(pack.m)) {
      const q = this.byId.get(id);
      if (!q || !Array.isArray(tuple)) continue;
      q[`text_${lang}`] = tuple[0] || "";
      q[`follow_up_${lang}`] = tuple[1] || "";
      q[`twist_variant_${lang}`] = tuple[2] || "";
      q[`dynamic_text_${lang}`] = tuple[3] || "";
      q[`choice_prompt_${lang}`] = tuple[4] || "";
      q[`choice_options_${lang}`] = Array.isArray(tuple[5]) ? tuple[5] : [];
      hydrated++;
    }
    if (hydrated > 0) this.loadedLangs.add(lang);
    return hydrated;
  }

  _isEligibleDynamic(q, cfg, playerCount) {
    const enabled = cfg.playerNamesMode !== false;
    if (!enabled) return false;
    if (q.has_choice_predict && playerCount >= 2) return true;
    if (q.dynamic_mode && playerCount >= q.min_players) return true;
    return false;
  }

  _isPointingOnly(q, cats, cfg = {}, playerCount = 1) {
    // Allow dynamic / choice_predict cards whenever enabled & enough players are present
    if (this._isEligibleDynamic(q, cfg, playerCount)) return false;
    // Turning playerNamesMode OFF always hides dynamic-only & choice-only cards
    if ((q.dynamic_mode || q.has_choice_predict) && cfg.playerNamesMode === false) return true;
    // Otherwise omit point_at_someone prompts unless group_dynamic is explicitly chosen
    if (q.dynamic_mode && playerCount < q.min_players) return true;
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

  countMatches(cfg, playerCount = 1) {
    const allowedTiers = normalizeSelectedTiers(cfg);
    const cats = new Set(cfg.categories || []);
    const themes = new Set(cfg.themes || []);
    let count = 0;

    for (const q of this.questions) {
      if (!allowedTiers.has(q.tierLevel)) continue;
      if (cats.size > 0 && !cats.has(q.primary_category)) continue;
      if (this._isPointingOnly(q, cats, cfg, playerCount)) continue;
      if (themes.size > 0) {
        const hasTheme = q.theme_flavors.some((t) => themes.has(t));
        if (!hasTheme && q.is_theme_sprinkle) continue;
      }
      count++;
    }
    return count;
  }

  buildDeck(cfg, { deckSize = 60, excludeIds = new Set(), deprioritizedIds = new Set(), playerCount = 1 } = {}) {
    const allowedTiers = normalizeSelectedTiers(cfg);
    const rel = cfg.relationship || "casual_friends";
    const cats = new Set(cfg.categories || []);
    const themes = new Set(cfg.themes || []);
    const targetSliders = cfg.sliders || [45, 45, 35, 30, 30, 42, 74, 48, 70];
    const sprinkleRatio = Math.max(0, Math.min(0.6, cfg.sprinkleRatio ?? 0.25));
    const rng = mulberry32(Number(cfg.seed || 42));
    const dynActive = cfg.playerNamesMode !== false && playerCount >= 2;

    // Three strict priority buckets (never repeat seen/disliked while fresh unseen cards exist):
    // 0: Fresh unseen (not in excludeIds, not in deprioritizedIds)
    // 1: Previously seen (in excludeIds, not in deprioritizedIds)
    // 2: Disliked/skipped last resort (in deprioritizedIds)
    const buckets = [
      { uni: [], themed: [], dyn: [], choice: [] },
      { uni: [], themed: [], dyn: [], choice: [] },
      { uni: [], themed: [], dyn: [], choice: [] },
    ];

    for (const q of this.questions) {
      if (!allowedTiers.has(q.tierLevel)) continue;
      if (cats.size > 0 && !cats.has(q.primary_category)) continue;
      if (this._isPointingOnly(q, cats, cfg, playerCount)) continue;

      if (themes.size > 0 && q.is_theme_sprinkle) {
        if (!q.theme_flavors.some((t) => themes.has(t))) continue;
      }

      let dist = 0;
      for (let i = 0; i < 9; i++) {
        dist += Math.abs(q.scores[i] - targetSliders[i]);
      }
      dist /= 9.0;

      // Smooth relevance score converted to Efraimidis-Spirakis weighted sampling key (without replacement).
      // Softer quality slope prevents AI-inflated scores from drowning out crisp human cards,
      // while brevityFit rewards punchy spoken cards (<=15 AR words) and penalizes long essays (19+).
      const sliderFit = Math.max(0, 100 - dist * 1.45);
      const qualityFit = Math.max(0, q.quality_score - 80) * 0.55;
      const brevityFit = q.arWordCount <= 12 ? 5 : q.arWordCount <= 15 ? 2 : q.arWordCount >= 19 ? -8 : 0;
      const relBonus = q.relationship_tiers.includes(rel) ? 14 : 0;
      const fit = sliderFit + qualityFit + brevityFit + relBonus;
      const weight = Math.exp(Math.min(fit, 140) / 16.0);
      const u = Math.max(1e-9, rng());
      const sampleKey = Math.log(u) / weight; // Closer to 0 wins

      const bIdx = deprioritizedIds.has(q.id) ? 2 : excludeIds.has(q.id) ? 1 : 0;
      const bucket = buckets[bIdx];
      if (dynActive && q.has_choice_predict) {
        bucket.choice.push({ q, sampleKey });
      } else if (dynActive && q.dynamic_mode && playerCount >= q.min_players) {
        bucket.dyn.push({ q, sampleKey });
      } else if (q.is_theme_sprinkle) {
        bucket.themed.push({ q, sampleKey });
      } else {
        bucket.uni.push({ q, sampleKey });
      }
    }

    for (const b of buckets) {
      b.uni.sort((a, bItem) => bItem.sampleKey - a.sampleKey);
      b.themed.sort((a, bItem) => bItem.sampleKey - a.sampleKey);
      b.dyn.sort((a, bItem) => bItem.sampleKey - a.sampleKey);
      b.choice.sort((a, bItem) => bItem.sampleKey - a.sampleKey);
    }

    const effectiveRatio = themes.size > 0 ? Math.max(sprinkleRatio, 0.45) : sprinkleRatio;
    const targetChoice = dynActive ? Math.round(deckSize * 0.18) : 0;
    const targetDyn = dynActive ? Math.round(deckSize * (playerCount >= 3 ? 0.08 : 0.07)) : 0;
    const remainingAfterInteractive = Math.max(0, deckSize - targetChoice - targetDyn);
    const targetThemed = Math.round(remainingAfterInteractive * effectiveRatio);
    const targetUni = remainingAfterInteractive - targetThemed;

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
    let choiceLeft = targetChoice;
    let dynLeft = targetDyn;
    let uniLeft = targetUni;
    let themedLeft = targetThemed;
    for (const b of buckets) {
      if (picked.length >= deckSize) break;
      if (choiceLeft > 0) {
        const beforeCh = picked.length;
        tryTake(b.choice, choiceLeft);
        choiceLeft = Math.max(0, choiceLeft - (picked.length - beforeCh));
      }
      if (dynLeft > 0) {
        const beforeDyn = picked.length;
        tryTake(b.dyn, dynLeft);
        dynLeft = Math.max(0, dynLeft - (picked.length - beforeDyn));
      }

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
      if (picked.length < deckSize) tryTake(b.choice, deckSize - picked.length);
      if (picked.length < deckSize) tryTake(b.dyn, deckSize - picked.length);
    }

    // Pass 3: if still short on tiny filters, relax cluster spacing (never repeat same ID)
    for (const b of buckets) {
      if (picked.length >= deckSize) break;
      tryTake(b.uni, deckSize - picked.length, true);
      if (picked.length < deckSize) tryTake(b.themed, deckSize - picked.length, true);
      if (picked.length < deckSize) tryTake(b.choice, deckSize - picked.length, true);
      if (picked.length < deckSize) tryTake(b.dyn, deckSize - picked.length, true);
    }

    // Full seeded Fisher-Yates shuffle across the entire deck
    for (let i = picked.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [picked[i], picked[j]] = [picked[j], picked[i]];
    }

    // Light anti-clump pass: vary category, cluster, and avoid back-to-back dynamic/choice cards
    for (let i = 1; i < picked.length; i++) {
      const prev = picked[i - 1];
      const cur = picked[i];
      const sameChoice = Boolean(prev.has_choice_predict) && Boolean(cur.has_choice_predict);
      const sameDyn = Boolean(prev.dynamic_mode) && Boolean(cur.dynamic_mode);
      if (
        sameChoice ||
        sameDyn ||
        cur.primary_category === prev.primary_category ||
        (cur.concept_cluster_id && cur.concept_cluster_id === prev.concept_cluster_id)
      ) {
        const limit = Math.min(picked.length, i + 7);
        for (let k = i + 1; k < limit; k++) {
          const cand = picked[k];
          const candSameChoice = Boolean(prev.has_choice_predict) && Boolean(cand.has_choice_predict);
          const candSameDyn = Boolean(prev.dynamic_mode) && Boolean(cand.dynamic_mode);
          if (
            !candSameChoice &&
            !candSameDyn &&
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
