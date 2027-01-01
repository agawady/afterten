// Pure, deterministic Competition Mode ("Who Knows Who Best?") engine, scoring, and Familiarity Report analytics.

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

function shuffleWithRng(arr, rng) {
  const out = [...arr];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

export function normalizeCompKey(name) {
  const clean = String(name || "")
    .trim()
    .replace(/\s+/g, " ")
    .toLowerCase();
  if (!clean) return "";
  return encodeURIComponent(clean).replace(/%/g, "_").slice(0, 120);
}

/**
 * Generates a collision-free Firestore choiceVotes cardKey per competition round & question.
 */
export function compCardKey(questionId, roundNum = 1) {
  const qid = String(questionId || "");
  if (!qid) return "";
  const rn = Math.max(1, Number(roundNum || 1) | 0);
  return `comp_r${rn}_${qid}`;
}

/**
 * Generates fair round-robin target assignments across players for `totalCards`,
 * avoiding back-to-back repeats of the same player across cycle boundaries.
 */
export function buildFairTargets(players, totalCards, seed = 42) {
  const clean = (Array.isArray(players) ? players : []).map((p) => String(p || "").trim()).filter(Boolean);
  if (clean.length === 0 || totalCards <= 0) return [];
  const rng = mulberry32((Number(seed || 42) ^ 0x9e3779b9) >>> 0);
  const targets = [];
  while (targets.length < totalCards) {
    let cycle = shuffleWithRng(clean, rng);
    if (clean.length >= 2 && targets.length > 0 && cycle[0] === targets[targets.length - 1]) {
      const swapIdx = 1 + Math.floor(rng() * (cycle.length - 1));
      [cycle[0], cycle[swapIdx]] = [cycle[swapIdx], cycle[0]];
    }
    for (const p of cycle) {
      if (targets.length >= totalCards) break;
      targets.push(p);
    }
  }
  return targets;
}

/**
 * Counts choice_predict-eligible cards for a given setup cfg.
 */
export function countChoiceEligible(engine, cfg) {
  if (!engine || !Array.isArray(engine.questions)) return 0;
  const tiers = new Set(
    Array.isArray(cfg?.selectedTiers) && cfg.selectedTiers.length
      ? cfg.selectedTiers.map(Number)
      : [1, 2, 3]
  );
  const cats = new Set(cfg?.categories || []);
  const themes = new Set(cfg?.themes || []);
  let n = 0;
  for (const q of engine.questions) {
    if (!q.has_choice_predict) continue;
    if (!tiers.has(q.tierLevel)) continue;
    if (cats.size > 0 && !cats.has(q.primary_category)) continue;
    if (themes.size > 0 && q.is_theme_sprinkle) {
      if (!q.theme_flavors.some((t) => themes.has(t))) continue;
    }
    n++;
  }
  return n;
}

/**
 * Builds a balanced Competition Round containing 100% `choice_predict` cards
 * with fair round-robin target assignments per player.
 */
export function buildCompetitionRound({
  engine,
  cfg,
  players,
  roundsPerPlayer = 4,
  excludeIds = new Set(),
  deprioritizedIds = new Set(),
  seed = 42,
}) {
  const cleanPlayers = (Array.isArray(players) ? players : []).map((p) => String(p || "").trim()).filter(Boolean);
  const rpp = Math.max(1, Number(roundsPerPlayer || 4) | 0);
  if (!engine || cleanPlayers.length < 2) {
    return { deck: [], targets: [], totalCards: 0 };
  }

  const desiredTotal = cleanPlayers.length * rpp;
  const tiers = new Set(
    Array.isArray(cfg?.selectedTiers) && cfg.selectedTiers.length
      ? cfg.selectedTiers.map(Number)
      : [1, 2, 3]
  );
  const rel = cfg?.relationship || "casual_friends";
  const cats = new Set(cfg?.categories || []);
  const themes = new Set(cfg?.themes || []);
  const targetSliders = cfg?.sliders || [45, 45, 35, 30, 30, 42, 74, 48, 70];
  const rng = mulberry32(Number(seed || 42));

  // Strict 3-bucket priority: unseen -> seen -> disliked
  const buckets = [[], [], []];
  for (const q of engine.questions) {
    if (!q.has_choice_predict) continue;
    if (!tiers.has(q.tierLevel)) continue;
    if (cats.size > 0 && !cats.has(q.primary_category)) continue;
    if (themes.size > 0 && q.is_theme_sprinkle) {
      if (!q.theme_flavors.some((t) => themes.has(t))) continue;
    }

    let dist = 0;
    for (let i = 0; i < 9; i++) {
      dist += Math.abs(q.scores[i] - targetSliders[i]);
    }
    dist /= 9.0;
    const sliderFit = Math.max(0, 100 - dist * 1.35);
    const qualityFit = Math.max(0, q.quality_score - 80) * 0.55;
    const wCount = q.arWordCount || (q.text_ar || "").trim().split(/\s+/).filter(Boolean).length;
    const brevityFit = wCount <= 12 ? 5 : wCount <= 15 ? 2 : wCount >= 19 ? -8 : 0;
    const relBonus = q.relationship_tiers.includes(rel) ? 12 : 0;
    const fit = sliderFit + qualityFit + brevityFit + relBonus;
    const weight = Math.exp(Math.min(fit, 140) / 18.0);
    const u = Math.max(1e-9, rng());
    const sampleKey = Math.log(u) / weight;

    const bIdx = deprioritizedIds.has(q.id) ? 2 : excludeIds.has(q.id) ? 1 : 0;
    buckets[bIdx].push({ q, sampleKey });
  }

  for (const b of buckets) b.sort((a, bItem) => bItem.sampleKey - a.sampleKey);

  const picked = [];
  const usedIds = new Set();
  const usedClusters = new Set();

  const tryTake = (pool, allowClusterRepeat = false) => {
    for (const { q } of pool) {
      if (picked.length >= desiredTotal) break;
      if (usedIds.has(q.id)) continue;
      if (!allowClusterRepeat && q.concept_cluster_id && usedClusters.has(q.concept_cluster_id)) continue;
      picked.push(q);
      usedIds.add(q.id);
      if (q.concept_cluster_id) usedClusters.add(q.concept_cluster_id);
    }
  };

  for (const b of buckets) {
    if (picked.length >= desiredTotal) break;
    tryTake(b, false);
  }
  for (const b of buckets) {
    if (picked.length >= desiredTotal) break;
    tryTake(b, true);
  }

  // Shuffle order and spread categories gently
  const deck = shuffleWithRng(picked, rng);
  for (let i = 1; i < deck.length; i++) {
    if (deck[i].primary_category === deck[i - 1].primary_category) {
      for (let k = i + 1; k < Math.min(deck.length, i + 6); k++) {
        if (deck[k].primary_category !== deck[i - 1].primary_category) {
          [deck[i], deck[k]] = [deck[k], deck[i]];
          break;
        }
      }
    }
  }

  const targets = buildFairTargets(cleanPlayers, deck.length, seed);
  return { deck, targets, totalCards: deck.length };
}

/**
 * Computes full Competition scoreboard, familiarity pairs, awards, and pairwise read matrix.
 */
export function computeCompetitionStats({
  players,
  deckIds,
  targets,
  votesByCard = {},
  revealedCardKeys = [],
  roundNum = 1,
}) {
  const cleanPlayers = (Array.isArray(players) ? players : []).map((p) => String(p || "").trim()).filter(Boolean);
  const revealedSet = revealedCardKeys instanceof Set ? revealedCardKeys : new Set(revealedCardKeys || []);
  const ids = Array.isArray(deckIds) ? deckIds : [];
  const tgs = Array.isArray(targets) ? targets : [];
  const playerByKey = new Map();
  for (const p of cleanPlayers) playerByKey.set(normalizeCompKey(p), p);

  const scores = {};
  const attempts = {};
  const targetHits = {};
  const targetAttempts = {};
  const pairHits = {};
  const pairAttempts = {};

  for (const p of cleanPlayers) {
    scores[p] = 0;
    attempts[p] = 0;
    targetHits[p] = 0;
    targetAttempts[p] = 0;
    pairHits[p] = {};
    pairAttempts[p] = {};
    for (const other of cleanPlayers) {
      if (other === p) continue;
      pairHits[p][other] = 0;
      pairAttempts[p][other] = 0;
    }
  }

  let completedCards = 0;
  for (let i = 0; i < ids.length; i++) {
    const targetName = tgs[i];
    if (!targetName || !playerByKey.has(normalizeCompKey(targetName))) continue;
    const cardKey = compCardKey(ids[i], roundNum);
    const votesMap = votesByCard[cardKey] || {};
    const allVoted = cleanPlayers.length >= 2 && cleanPlayers.every((p) => Boolean(votesMap[normalizeCompKey(p)]));
    const isRevealed = revealedSet.has(cardKey) || allVoted;
    if (!isRevealed) continue;

    const targetKey = normalizeCompKey(targetName);
    const canonicalTarget = playerByKey.get(targetKey);
    const targetVote = votesMap[targetKey];
    if (!targetVote || typeof targetVote.choiceIdx !== "number") continue;

    completedCards++;
    for (const guesser of cleanPlayers) {
      if (guesser === canonicalTarget) continue;
      const gVote = votesMap[normalizeCompKey(guesser)];
      if (!gVote || typeof gVote.choiceIdx !== "number") continue;

      attempts[guesser]++;
      pairAttempts[guesser][canonicalTarget]++;
      targetAttempts[canonicalTarget]++;
      if (gVote.choiceIdx === targetVote.choiceIdx) {
        scores[guesser]++;
        pairHits[guesser][canonicalTarget]++;
        targetHits[canonicalTarget]++;
      }
    }
  }

  // Leaderboard with dense tie-aware ranks
  const leaderboard = cleanPlayers
    .map((name) => {
      const sc = scores[name];
      const att = attempts[name];
      const accuracy = att > 0 ? Math.round((sc / att) * 100) : 0;
      return { name, score: sc, attempts: att, accuracy };
    })
    .sort((a, b) => {
      if (b.score !== a.score) return b.score - a.score;
      if (b.accuracy !== a.accuracy) return b.accuracy - a.accuracy;
      return a.name.localeCompare(b.name);
    });

  let prevKey = null;
  let currentRank = 0;
  for (let i = 0; i < leaderboard.length; i++) {
    const k = `${leaderboard[i].score}:${leaderboard[i].accuracy}`;
    if (k !== prevKey) {
      currentRank = i + 1;
      prevKey = k;
    }
    leaderboard[i].rank = currentRank;
  }

  const maxScore = leaderboard.length ? leaderboard[0].score : 0;
  const champions = leaderboard.filter((r) => r.score === maxScore && completedCards > 0).map((r) => r.name);

  // Pairwise unordered mutual familiarity
  const pairs = [];
  for (let i = 0; i < cleanPlayers.length; i++) {
    for (let j = i + 1; j < cleanPlayers.length; j++) {
      const a = cleanPlayers[i];
      const b = cleanPlayers[j];
      const abH = pairHits[a][b];
      const abA = pairAttempts[a][b];
      const baH = pairHits[b][a];
      const baA = pairAttempts[b][a];
      const mutualHits = abH + baH;
      const mutualAttempts = abA + baA;
      if (mutualAttempts === 0) continue;
      const mutualPct = Math.round((mutualHits / mutualAttempts) * 100);
      pairs.push({
        a,
        b,
        mutualHits,
        mutualAttempts,
        mutualPct,
        aToB: { hits: abH, attempts: abA },
        bToA: { hits: baH, attempts: baA },
      });
    }
  }

  let mostFamiliarPair = null;
  let leastFamiliarPair = null;
  if (pairs.length > 0) {
    const byHigh = [...pairs].sort((x, y) => {
      if (y.mutualPct !== x.mutualPct) return y.mutualPct - x.mutualPct;
      if (y.mutualHits !== x.mutualHits) return y.mutualHits - x.mutualHits;
      return `${x.a}|${x.b}`.localeCompare(`${y.a}|${y.b}`);
    });
    mostFamiliarPair = byHigh[0];

    if (pairs.length >= 2) {
      const byLow = pairs
        .filter((p) => !(p.a === mostFamiliarPair.a && p.b === mostFamiliarPair.b))
        .sort((x, y) => {
          if (x.mutualPct !== y.mutualPct) return x.mutualPct - y.mutualPct;
          if (x.mutualHits !== y.mutualHits) return x.mutualHits - y.mutualHits;
          return `${x.a}|${x.b}`.localeCompare(`${y.a}|${y.b}`);
        });
      leastFamiliarPair = byLow[0] || null;
    }
  }

  // Target readability awards (Hardest to Read vs Open Book)
  const targetStats = cleanPlayers
    .filter((p) => targetAttempts[p] > 0)
    .map((name) => ({
      name,
      hits: targetHits[name],
      attempts: targetAttempts[name],
      pct: Math.round((targetHits[name] / targetAttempts[name]) * 100),
    }));

  let hardestToRead = null;
  let openBook = null;
  if (targetStats.length > 0) {
    const byEasy = [...targetStats].sort((x, y) => {
      if (y.pct !== x.pct) return y.pct - x.pct;
      if (y.hits !== x.hits) return y.hits - x.hits;
      return x.name.localeCompare(y.name);
    });
    openBook = byEasy[0];

    if (targetStats.length >= 2) {
      const byHard = targetStats
        .filter((t) => t.name !== openBook.name)
        .sort((x, y) => {
          if (x.pct !== y.pct) return x.pct - y.pct;
          if (x.hits !== y.hits) return x.hits - y.hits;
          return x.name.localeCompare(y.name);
        });
      hardestToRead = byHard[0] || null;
    }
  }

  // Pair matrix lookup
  const pairMatrix = {};
  for (const g of cleanPlayers) {
    pairMatrix[g] = {};
    for (const tg of cleanPlayers) {
      if (g === tg) {
        pairMatrix[g][tg] = null;
      } else {
        const h = pairHits[g][tg];
        const a = pairAttempts[g][tg];
        pairMatrix[g][tg] = { hits: h, attempts: a, pct: a > 0 ? Math.round((h / a) * 100) : null };
      }
    }
  }

  return {
    players: cleanPlayers,
    completedCards,
    totalCards: ids.length,
    champions,
    leaderboard,
    mostFamiliarPair,
    leastFamiliarPair,
    hardestToRead,
    openBook,
    pairMatrix,
  };
}

/**
 * Formats a shareable WhatsApp/chat summary of the Competition Report.
 */
export function formatCompetitionShareText({ stats, roomCode, lang = "en" }) {
  const isAr = lang === "ar";
  const lines = [];
  if (isAr) {
    lines.push(`🏆 نتائج مسابقة بعد العاشرة · غرفة ${roomCode}`);
    lines.push(`(${stats.completedCards} من ${stats.totalCards} بطاقة مكتملة)`);
    if (stats.champions.length === 1) {
      lines.push(`👑 بطل القعدة: ${stats.champions[0]}`);
    } else if (stats.champions.length > 1) {
      lines.push(`👑 أبطال القعدة: ${stats.champions.join(" & ")}`);
    }
    lines.push("");
    lines.push("📊 جدول النقاط:");
    for (const row of stats.leaderboard) {
      lines.push(`#${row.rank} ${row.name} — ${row.score}/${row.attempts} (${row.accuracy}%)`);
    }
    lines.push("");
    if (stats.mostFamiliarPair) {
      const p = stats.mostFamiliarPair;
      lines.push(`💞 أكتر اتنين فاهمين بعض: ${p.a} و${p.b} (${p.mutualPct}% · ${p.mutualHits}/${p.mutualAttempts})`);
    }
    if (stats.leastFamiliarPair) {
      const p = stats.leastFamiliarPair;
      lines.push(`🧊 لسه محتاجين سهرة كمان: ${p.a} و${p.b} (${p.mutualPct}% · ${p.mutualHits}/${p.mutualAttempts})`);
    }
    if (stats.openBook) {
      lines.push(`📖 كتاب مفتوح: ${stats.openBook.name} (${stats.openBook.pct}%)`);
    }
    if (stats.hardestToRead) {
      lines.push(`🎭 الصندوق الغامض: ${stats.hardestToRead.name} (${stats.hardestToRead.pct}%)`);
    }
    lines.push("");
    lines.push("العبوا معانا: https://afterten.web.app/");
  } else if (lang === "nl" || lang === "nl_a2") {
    const a2 = lang === "nl_a2";
    lines.push(a2
      ? `🏆 AfterTen Quiz Uitslag · Kamer ${roomCode}`
      : `🏆 AfterTen Uitslag · Kamer ${roomCode}`);
    lines.push(`(${stats.completedCards} van de ${stats.totalCards} kaarten gespeeld)`);
    if (stats.champions.length === 1) {
      lines.push(a2 ? `👑 Winnaar: ${stats.champions[0]}` : `👑 Winnaar van de avond: ${stats.champions[0]}`);
    } else if (stats.champions.length > 1) {
      lines.push(a2 ? `👑 Winnaars: ${stats.champions.join(" & ")}` : `👑 Gedeelde winnaars: ${stats.champions.join(" & ")}`);
    }
    lines.push("");
    lines.push(a2 ? "📊 Punten:" : "📊 Eindstand:");
    for (const row of stats.leaderboard) {
      const unit = row.score === 1 ? "punt" : "punten";
      lines.push(`#${row.rank} ${row.name} — ${row.score} ${unit} (${row.accuracy}%)`);
    }
    lines.push("");
    if (stats.mostFamiliarPair) {
      const p = stats.mostFamiliarPair;
      lines.push(`💞 Kennen elkaar het best: ${p.a} & ${p.b} (${p.mutualPct}% · ${p.mutualHits}/${p.mutualAttempts})`);
    }
    if (stats.leastFamiliarPair) {
      const p = stats.leastFamiliarPair;
      lines.push(a2
        ? `🧊 Nog even beter leren kennen: ${p.a} & ${p.b} (${p.mutualPct}% · ${p.mutualHits}/${p.mutualAttempts})`
        : `🧊 Nog een avondje nodig: ${p.a} & ${p.b} (${p.mutualPct}% · ${p.mutualHits}/${p.mutualAttempts})`);
    }
    if (stats.openBook) {
      lines.push(`📖 Open boek: ${stats.openBook.name} (${stats.openBook.pct}%)`);
    }
    if (stats.hardestToRead) {
      lines.push(a2
        ? `🎭 Moeilijk te raden: ${stats.hardestToRead.name} (${stats.hardestToRead.pct}%)`
        : `🎭 Mysterie van de avond: ${stats.hardestToRead.name} (${stats.hardestToRead.pct}%)`);
    }
    lines.push("");
    lines.push("Speel mee: https://afterten.web.app/");
  } else {
    lines.push(`🏆 AfterTen Competition Results · Room ${roomCode}`);
    lines.push(`(${stats.completedCards} of ${stats.totalCards} cards completed)`);
    if (stats.champions.length === 1) {
      lines.push(`👑 Champion: ${stats.champions[0]}`);
    } else if (stats.champions.length > 1) {
      lines.push(`👑 Co-Champions: ${stats.champions.join(" & ")}`);
    }
    lines.push("");
    lines.push("📊 Leaderboard:");
    for (const row of stats.leaderboard) {
      lines.push(`#${row.rank} ${row.name} — ${row.score}/${row.attempts} (${row.accuracy}%)`);
    }
    lines.push("");
    if (stats.mostFamiliarPair) {
      const p = stats.mostFamiliarPair;
      lines.push(`💞 Most Familiar Pair: ${p.a} & ${p.b} (${p.mutualPct}% · ${p.mutualHits}/${p.mutualAttempts})`);
    }
    if (stats.leastFamiliarPair) {
      const p = stats.leastFamiliarPair;
      lines.push(`🧊 Needs Another Hangout: ${p.a} & ${p.b} (${p.mutualPct}% · ${p.mutualHits}/${p.mutualAttempts})`);
    }
    if (stats.openBook) {
      lines.push(`📖 Open Book: ${stats.openBook.name} (${stats.openBook.pct}%)`);
    }
    if (stats.hardestToRead) {
      lines.push(`🎭 Hardest to Read: ${stats.hardestToRead.name} (${stats.hardestToRead.pct}%)`);
    }
    lines.push("");
    lines.push("Play at: https://afterten.web.app/");
  }
  return lines.join("\n");
}
