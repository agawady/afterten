// Quantitative verification of AfterTen randomization & zero-repeat guarantees against the real 8,479-question dataset.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { DeckEngine, resolveCardRenderMode } from "../docs/js/deckEngine.js";
import {
  buildCompetitionRound,
  buildFairTargets,
  compCardKey,
  computeCompetitionStats,
  countChoiceEligible,
  formatCompetitionShareText,
  normalizeCompKey,
} from "../docs/js/competitionEngine.js";
import { PRESETS } from "../docs/js/config.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");

const payload = JSON.parse(fs.readFileSync(path.join(root, "docs/data/questions.min.json"), "utf8"));
const taxonomy = JSON.parse(fs.readFileSync(path.join(root, "docs/data/taxonomy.json"), "utf8"));
const engine = new DeckEngine(payload, taxonomy);

console.log(`Loaded ${engine.questions.length} live questions.`);

// 1. Zero intra-deck duplicates across 20 decks (all presets)
let totalChecked = 0;
for (let i = 0; i < 20; i++) {
  const preset = PRESETS[i % PRESETS.length];
  const cfg = { ...preset, selectedTiers: [...preset.selectedTiers], sliders: [...preset.sliders], seed: 10000 + i * 7919 };
  const deck = engine.buildDeck(cfg, { deckSize: 60 });
  const ids = new Set(deck.map((q) => q.id));
  assert.equal(ids.size, deck.length, `Duplicate ID inside deck #${i}`);
  totalChecked += deck.length;
}
console.log(`PASS 1: Zero intra-deck duplicates across 20 decks (${totalChecked} cards).`);

// 2. High cross-room diversity WITHOUT seen-history (10 independent Chill Hangout rooms)
const chill = PRESETS.find((p) => p.id === "chill_hangout");
const noHistDecks = [];
for (let i = 0; i < 10; i++) {
  const cfg = { ...chill, selectedTiers: [...chill.selectedTiers], sliders: [...chill.sliders], seed: 424242 + i * 104729 };
  noHistDecks.push(new Set(engine.buildDeck(cfg, { deckSize: 60 }).map((q) => q.id)));
}
let pairSum = 0;
let pairCount = 0;
for (let i = 0; i < noHistDecks.length; i++) {
  for (let j = i + 1; j < noHistDecks.length; j++) {
    let overlap = 0;
    for (const id of noHistDecks[i]) if (noHistDecks[j].has(id)) overlap++;
    pairSum += overlap / 60;
    pairCount++;
  }
}
const avgOverlapPct = (pairSum / pairCount) * 100;
console.log(`PASS 2 check: Avg pairwise overlap WITHOUT seen-history = ${avgOverlapPct.toFixed(2)}% (target < 15%).`);
assert.ok(avgOverlapPct < 15.0, `Expected overlap < 15%, got ${avgOverlapPct.toFixed(2)}%`);

// 3. ZERO repeats across 15 consecutive Chill Hangout rooms (900 cards) WITH seen-history
const seenChill = new Set();
let chillDrawn = 0;
for (let i = 0; i < 15; i++) {
  const cfg = { ...chill, selectedTiers: [...chill.selectedTiers], sliders: [...chill.sliders], seed: 999 + i * 31337 };
  const deck = engine.buildDeck(cfg, { deckSize: 60, excludeIds: seenChill });
  for (const q of deck) {
    assert.ok(!seenChill.has(q.id), `Chill Hangout repeated card ${q.id} in room ${i + 1}`);
    seenChill.add(q.id);
    chillDrawn++;
  }
}
assert.equal(seenChill.size, chillDrawn);
console.log(`PASS 3a: ${seenChill.size}/${chillDrawn} unique cards across 15 consecutive Chill Hangout rooms (0 repeats!).`);

// 3b. ZERO repeats across 10 consecutive T4+T5 rooms (600 cards) WITH seen-history
const seenT45 = new Set();
let t45Drawn = 0;
for (let i = 0; i < 10; i++) {
  const cfg = { selectedTiers: [4, 5], relationship: "close_friends", sliders: [50, 50, 65, 65, 80, 70, 45, 60, 55], seed: 777 + i * 65537 };
  const deck = engine.buildDeck(cfg, { deckSize: 60, excludeIds: seenT45 });
  for (const q of deck) {
    assert.ok(!seenT45.has(q.id), `T4+T5 repeated card ${q.id} in room ${i + 1}`);
    seenT45.add(q.id);
    t45Drawn++;
  }
}
assert.equal(seenT45.size, t45Drawn);
console.log(`PASS 3b: ${seenT45.size}/${t45Drawn} unique cards across 10 consecutive T4+T5 rooms (0 repeats!).`);

// 4. Slider steering & Office Safe purity (averaged over 5 seeds to eliminate single-seed noise)
const deep = PRESETS.find((p) => p.id === "deep_midnight") || PRESETS.find((p) => p.sliders[2] >= 65);
const avgDepth = (d) => d.reduce((s, q) => s + q.scores[2], 0) / d.length;
let chillSum = 0;
let deepSum = 0;
for (let s = 0; s < 5; s++) {
  const seed = 12345 + s * 7919;
  chillSum += avgDepth(engine.buildDeck({ ...chill, selectedTiers: [...chill.selectedTiers], sliders: [...chill.sliders], seed }, { deckSize: 60 }));
  deepSum += avgDepth(engine.buildDeck({ ...deep, selectedTiers: [...deep.selectedTiers], sliders: [...deep.sliders], seed }, { deckSize: 60 }));
}
const chillDepth = chillSum / 5;
const deepDepth = deepSum / 5;
console.log(`PASS 4a check (5-seed avg): Emotional depth Chill=${chillDepth.toFixed(1)} vs Deep=${deepDepth.toFixed(1)}`);
assert.ok(deepDepth > chillDepth + 15, "Deep preset should steer emotional depth noticeably higher than Chill Hangout");

const officeDeck = engine.buildDeck({ selectedTiers: [1], relationship: "coworkers", sliders: [45, 10, 15, 10, 5, 10, 75, 25, 65], seed: 555 }, { deckSize: 60 });
assert.ok(officeDeck.every((q) => q.tierLevel === 1), "Office Safe deck leaked non-Tier-1 card!");
console.log(`PASS 4b: Office Safe purity 100% Tier 1 (${officeDeck.length}/60).`);

// 5. Dynamic player-name auto-gating tests (predict1/choice_predict at 2+, vs2/spotlight2 at 3+, rank3 at 4+)
const d1 = engine.buildDeck({ ...chill, playerNamesMode: true, seed: 101 }, { deckSize: 60, playerCount: 1 });
assert.equal(d1.filter((q) => resolveCardRenderMode(q, { playerNamesMode: true }, 1, 101, 0) !== "standard").length, 0, "playerCount=1 must render 0 interactive cards");

const d2 = engine.buildDeck({ ...chill, playerNamesMode: true, seed: 101 }, { deckSize: 60, playerCount: 2 });
const d2Interactive = d2.filter((q, i) => resolveCardRenderMode(q, { playerNamesMode: true }, 2, 101, i) !== "standard");
const d2DynOnly = d2.filter((q, i) => resolveCardRenderMode(q, { playerNamesMode: true }, 2, 101, i) === "dynamic");
assert.ok(d2Interactive.length >= 10, `Expected >=10 interactive cards at 2 players, got ${d2Interactive.length}`);
assert.ok(
  d2DynOnly.every((q) => q.dynamic_mode === "predict1"),
  `Expected 100% predict1 for dynamic-mode cards at 2 players, found: ${[...new Set(d2DynOnly.map((q) => q.dynamic_mode))].join(", ")}`
);

const d3 = engine.buildDeck({ ...chill, playerNamesMode: true, seed: 101 }, { deckSize: 60, playerCount: 3 });
const d3Dyn = d3.filter((q, i) => resolveCardRenderMode(q, { playerNamesMode: true }, 3, 101, i) !== "standard");
const d3Rank3 = d3.filter((q, i) => resolveCardRenderMode(q, { playerNamesMode: true }, 3, 101, i) === "dynamic" && q.dynamic_mode === "rank3");
assert.ok(d3Dyn.length >= 10, `Expected >=10 interactive cards at 3 players, got ${d3Dyn.length}`);
assert.equal(d3Rank3.length, 0, "rank3 must NOT render in dynamic mode at 3 players");

const d4 = engine.buildDeck({ ...chill, playerNamesMode: true, seed: 101 }, { deckSize: 60, playerCount: 4 });
const d4Dyn = d4.filter((q, i) => resolveCardRenderMode(q, { playerNamesMode: true }, 4, 101, i) !== "standard");
assert.ok(d4Dyn.length >= 10, `Expected >=10 interactive cards at 4 players, got ${d4Dyn.length}`);

const dOff = engine.buildDeck({ ...chill, playerNamesMode: false, seed: 101 }, { deckSize: 60, playerCount: 5 });
assert.equal(dOff.filter((q, i) => resolveCardRenderMode(q, { playerNamesMode: false }, 5, 101, i) !== "standard").length, 0, "playerNamesMode=false must render 0 interactive cards");

console.log(`PASS 5: Dynamic auto-gating OK (p1=0, p2=${d2Interactive.length} interactive/${d2DynOnly.length} predict1, p3=${d3Dyn.length} w/0 rank3, p4=${d4Dyn.length}, off=0).`);

// 6. Unified Guess-My-Choice (choice_predict) invariants, deck visibility & weighted mode selection
const choiceCards = engine.questions.filter((q) => q.has_choice_predict);
assert.ok(choiceCards.length >= 600, `Expected >=600 choice_predict cards, got ${choiceCards.length}`);
const tiersWithChoice = new Set(choiceCards.map((q) => q.tierLevel));
assert.equal(tiersWithChoice.size, 5, "Expected choice_predict cards across all 5 tiers");
for (const q of choiceCards) {
  assert.ok(q.choice_prompt_en.includes("{p1}") && !q.choice_prompt_en.includes("{p2}") && !q.choice_prompt_en.includes("{p3}"), `Bad choice_prompt_en on ${q.id}`);
  assert.ok(q.choice_prompt_ar.includes("{p1}") && !q.choice_prompt_ar.includes("{p2}") && !q.choice_prompt_ar.includes("{p3}"), `Bad choice_prompt_ar on ${q.id}`);
  assert.ok(q.choice_options_en.length >= 2 && q.choice_options_en.length <= 4, `Bad EN option count on ${q.id}`);
  assert.equal(q.choice_options_en.length, q.choice_options_ar.length, `Mismatched EN/AR option count on ${q.id}`);
}
const p2ChoiceDeck = engine.buildDeck({ ...chill, playerNamesMode: true, seed: 202 }, { deckSize: 60, playerCount: 2 });
const p3ChoiceDeck = engine.buildDeck({ ...chill, playerNamesMode: true, seed: 202 }, { deckSize: 60, playerCount: 3 });
const p2ChoiceCount = p2ChoiceDeck.filter((q) => q.has_choice_predict).length;
const p3ChoiceCount = p3ChoiceDeck.filter((q) => q.has_choice_predict).length;
assert.ok(p2ChoiceCount >= 8, `Expected >=8 choice_predict cards at 2 players, got ${p2ChoiceCount}`);
assert.ok(p3ChoiceCount >= 8, `Expected >=8 choice_predict cards at 3 players, got ${p3ChoiceCount}`);

// Weighted render-mode resolver check on multi-mode cards
const multiModeCards = choiceCards.filter((q) => q.dynamic_mode);
assert.ok(multiModeCards.length >= 200, `Expected >=200 triple-mode cards, got ${multiModeCards.length}`);
assert.equal(resolveCardRenderMode(multiModeCards[0], { playerNamesMode: true }, 1, 123, 0), "standard");
assert.equal(resolveCardRenderMode(multiModeCards[0], { playerNamesMode: false }, 4, 123, 0), "standard");
let choiceWins = 0;
const sampleN = Math.min(200, multiModeCards.length);
for (let i = 0; i < sampleN; i++) {
  if (resolveCardRenderMode(multiModeCards[i], { playerNamesMode: true }, 3, 555 + i * 97, i) === "choice_predict") {
    choiceWins++;
  }
}
const choicePct = (choiceWins / sampleN) * 100;
assert.ok(choicePct > 60, `Expected >60% choice_predict selection on triple-mode cards, got ${choicePct.toFixed(1)}%`);

// 10-seed average rendered share check at playerCount = 3 (~14–15% choice, <=15% dynamic, ~25% combined)
let sumCh = 0;
let sumDyn = 0;
let sumTot = 0;
for (let s = 0; s < 10; s++) {
  const seed = 9001 + s * 7919;
  const deck = engine.buildDeck({ ...chill, playerNamesMode: true, seed }, { deckSize: 60, playerCount: 3 });
  for (let i = 0; i < deck.length; i++) {
    const mode = resolveCardRenderMode(deck[i], { playerNamesMode: true }, 3, seed, i);
    if (mode === "choice_predict") sumCh++;
    else if (mode === "dynamic") sumDyn++;
    sumTot++;
  }
}
const avgChoiceShare = (sumCh / sumTot) * 100;
const avgDynShare = (sumDyn / sumTot) * 100;
const avgCombinedShare = avgChoiceShare + avgDynShare;
const avgStdShare = 100 - avgCombinedShare;
console.log(
  `PASS 6b (10-seed avg @3p): Standard=${avgStdShare.toFixed(1)}% | Dynamic=${avgDynShare.toFixed(1)}% | ChoicePredict=${avgChoiceShare.toFixed(1)}% | Combined=${avgCombinedShare.toFixed(1)}%`
);
assert.ok(avgChoiceShare >= 11 && avgChoiceShare <= 17, `choice_predict share out of range: ${avgChoiceShare.toFixed(1)}%`);
assert.ok(avgDynShare <= 15, `dynamic share exceeded 15%: ${avgDynShare.toFixed(1)}%`);
assert.ok(avgCombinedShare <= 26.5, `combined interactive share exceeded 26.5%: ${avgCombinedShare.toFixed(1)}%`);

console.log(`PASS 6: choice_predict OK (${choiceCards.length} live, ${multiModeCards.length} triple-mode, p2=${p2ChoiceCount}/60, p3=${p3ChoiceCount}/60, choiceWeight=${choicePct.toFixed(1)}%).`);

// 7. Competition Mode Engine, Fair Targets, Scoring, Ties & Familiarity Report
const compPlayers = ["Ahmed", "Sara", "Youssef"];
const compCfg = { ...chill, selectedTiers: [1, 2, 3, 4], sliders: [...chill.sliders] };
assert.ok(countChoiceEligible(engine, compCfg) >= 800, "Expected >=800 eligible choice_predict cards for T1-T4");

for (const nPlayers of [3, 4, 5]) {
  const plist = Array.from({ length: nPlayers }, (_, idx) => `P${idx + 1}`);
  const rpp = 4;
  const round = buildCompetitionRound({ engine, cfg: compCfg, players: plist, roundsPerPlayer: rpp, seed: 100 + nPlayers });
  assert.equal(round.deck.length, nPlayers * rpp, `Expected ${nPlayers * rpp} cards for ${nPlayers}p`);
  assert.equal(round.targets.length, round.deck.length);
  assert.ok(round.deck.every((q) => q.has_choice_predict), "Every competition card must have choice_predict");
  assert.equal(new Set(round.deck.map((q) => q.id)).size, round.deck.length, "Competition round must have 0 duplicate IDs");
  // Exact fair balance per player
  const tCounts = {};
  for (const tg of round.targets) tCounts[tg] = (tCounts[tg] || 0) + 1;
  for (const p of plist) assert.equal(tCounts[p], rpp, `Player ${p} should be target exactly ${rpp} times`);
  // No back-to-back repeats
  for (let i = 1; i < round.targets.length; i++) {
    assert.notEqual(round.targets[i], round.targets[i - 1], `Back-to-back target repeat at index ${i}`);
  }
}

// Simulated 3p x 3r = 9-card scoring check
const simRound = buildCompetitionRound({ engine, cfg: compCfg, players: compPlayers, roundsPerPlayer: 3, seed: 777 });
const simIds = simRound.deck.map((q) => q.id);
const simVotes = {};
const simRevealed = [];
// Deterministic pattern:
// - Ahmed ALWAYS reads Sara right, misses Youssef
// - Sara ALWAYS reads Ahmed right, misses Youssef
// - Youssef misses BOTH Ahmed & Sara
// Result: Ahmed=3, Sara=3 (tie!), Youssef=0; MostFamiliar = Ahmed&Sara (100%); OpenBook = Sara or Ahmed; Hardest = Youssef (0%)
for (let i = 0; i < simIds.length; i++) {
  const ck = compCardKey(simIds[i], 1);
  const tg = simRound.targets[i];
  simVotes[ck] = {};
  simRevealed.push(ck);
  const truth = 0;
  for (const p of compPlayers) {
    let pick = truth;
    if (p !== tg) {
      if (p === "Ahmed" && tg === "Sara") pick = truth;
      else if (p === "Sara" && tg === "Ahmed") pick = truth;
      else pick = 1;
    }
    simVotes[ck][normalizeCompKey(p)] = { playerName: p, playerKey: normalizeCompKey(p), choiceIdx: pick };
  }
}
const simStats = computeCompetitionStats({
  players: compPlayers,
  deckIds: simIds,
  targets: simRound.targets,
  votesByCard: simVotes,
  revealedCardKeys: simRevealed,
  roundNum: 1,
});
assert.equal(simStats.completedCards, 9);
assert.equal(simStats.champions.length, 2, "Expected co-champions Ahmed & Sara");
assert.equal(simStats.leaderboard[0].score, 3);
assert.equal(simStats.leaderboard[1].score, 3);
assert.equal(simStats.leaderboard[0].rank, 1);
assert.equal(simStats.leaderboard[1].rank, 1);
assert.equal(simStats.leaderboard[2].score, 0);
assert.equal(simStats.mostFamiliarPair.mutualPct, 100);
assert.equal(simStats.hardestToRead.name, "Youssef");
assert.equal(simStats.hardestToRead.pct, 0);

// Unrevealed card exclusion check (partial/early finish)
const partialStats = computeCompetitionStats({
  players: compPlayers,
  deckIds: simIds,
  targets: simRound.targets,
  votesByCard: { [compCardKey(simIds[0], 1)]: simVotes[compCardKey(simIds[0], 1)] },
  revealedCardKeys: [compCardKey(simIds[0], 1)],
  roundNum: 1,
});
assert.equal(partialStats.completedCards, 1);

const shareEn = formatCompetitionShareText({ stats: simStats, roomCode: "TEST99", lang: "en" });
const shareAr = formatCompetitionShareText({ stats: simStats, roomCode: "TEST99", lang: "ar" });
assert.ok(shareEn.includes("TEST99") && shareEn.includes("Co-Champions"));
assert.ok(shareAr.includes("TEST99") && shareAr.includes("أبطال القعدة"));

// Round 2 unseen priority check
const seenR1 = new Set(simIds);
const round2 = buildCompetitionRound({ engine, cfg: compCfg, players: compPlayers, roundsPerPlayer: 3, excludeIds: seenR1, seed: 888 });
assert.ok(round2.deck.every((q) => !seenR1.has(q.id)), "Round 2 should pick 100% fresh unseen cards");

console.log(`PASS 7: Competition engine OK (3p/4p/5p fair rotation, exact scoring & tie ranks, awards, matrix, share text, Round 2 unseen).`);

// 8. Dutch (NL & NL A2) lazy-loaded language packs (if generated)
for (const lang of ["nl", "nl_a2"]) {
  const packPath = path.join(root, `docs/data/lang_${lang}.min.json`);
  if (!fs.existsSync(packPath)) {
    throw new Error(`Missing language pack: ${packPath}`);
  }
  const pack = JSON.parse(fs.readFileSync(packPath, "utf8"));
  const hydrated = engine.hydrateLanguagePack(lang, pack);
  assert.equal(hydrated, engine.questions.length, `${lang} pack must hydrate ALL ${engine.questions.length} questions (got ${hydrated})`);
  for (const q of engine.questions) {
    const txt = q[`text_${lang}`] || "";
    assert.ok(txt.length > 0, `Empty text_${lang} on ${q.id}`);
    assert.ok(!txt.includes("{p1}") && !txt.includes("{p2}") && !txt.includes("{p3}"), `Placeholder leak in text_${lang} on ${q.id}`);
    if (q.follow_up_en) {
      const fu = q[`follow_up_${lang}`] || "";
      assert.ok(fu.length > 0, `Empty follow_up_${lang} on ${q.id}`);
      assert.ok(!fu.includes("{p1}"), `Placeholder leak in follow_up_${lang} on ${q.id}`);
    }
    if (q.twist_variant_en) {
      const tw = q[`twist_variant_${lang}`] || "";
      assert.ok(tw.length > 0, `Empty twist_variant_${lang} on ${q.id}`);
      assert.ok(!tw.includes("{p1}"), `Placeholder leak in twist_variant_${lang} on ${q.id}`);
    }
    if (q.dynamic_mode && q.dynamic_text_en) {
      const dy = q[`dynamic_text_${lang}`] || "";
      assert.ok(dy.includes("{p1}"), `Missing {p1} in dynamic_text_${lang} on ${q.id}`);
      if (q.dynamic_mode === "vs2" || q.dynamic_mode === "spotlight2") {
        assert.ok(dy.includes("{p2}") && !dy.includes("{p3}"), `Bad {p2}/{p3} in dynamic_text_${lang} on ${q.id}`);
      } else if (q.dynamic_mode === "rank3") {
        assert.ok(dy.includes("{p2}") && dy.includes("{p3}"), `Missing {p2}/{p3} in dynamic_text_${lang} on ${q.id}`);
      } else if (q.dynamic_mode === "predict1") {
        assert.ok(!dy.includes("{p2}") && !dy.includes("{p3}"), `Extra {p2}/{p3} in predict1 dynamic_text_${lang} on ${q.id}`);
      }
    }
    if (q.has_choice_predict) {
      const cp = q[`choice_prompt_${lang}`] || "";
      const co = q[`choice_options_${lang}`] || [];
      assert.ok(cp.includes("{p1}") && !cp.includes("{p2}") && !cp.includes("{p3}"), `Bad choice_prompt_${lang} on ${q.id}`);
      assert.equal(co.length, q.choice_options_en.length, `Mismatched choice_options_${lang} length on ${q.id}`);
      assert.ok(co.every((x) => typeof x === "string" && x.length > 0 && !x.includes("{p1}")), `Bad choice_options_${lang} item on ${q.id}`);
    }
  }
  const shareNl = formatCompetitionShareText({ stats: simStats, roomCode: "NL2026", lang });
  assert.ok(shareNl.includes("NL2026") && shareNl.toLowerCase().includes("winnaar"), `Bad share text for ${lang}`);
  console.log(`PASS 8 (${lang}): 100% hydrated (${hydrated}/${engine.questions.length}), 0 empty/placeholder leaks, competition share OK.`);
}

console.log("\nALL RANDOMIZATION & STEERING TESTS PASSED!");
