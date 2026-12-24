// Quantitative verification of AfterTen randomization & zero-repeat guarantees against the real 8,479-question dataset.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { DeckEngine } from "../docs/js/deckEngine.js";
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

// 5. Dynamic player-name auto-gating tests (predict1 at 2+, vs2/spotlight2 at 3+, rank3 at 4+)
const d1 = engine.buildDeck({ ...chill, playerNamesMode: true, seed: 101 }, { deckSize: 60, playerCount: 1 });
assert.equal(d1.filter((q) => q.dynamic_mode).length, 0, "playerCount=1 must yield 0 dynamic cards");

const d2 = engine.buildDeck({ ...chill, playerNamesMode: true, seed: 101 }, { deckSize: 60, playerCount: 2 });
const d2Dyn = d2.filter((q) => q.dynamic_mode);
assert.ok(d2Dyn.length >= 6, `Expected >=6 predict1 cards at 2 players, got ${d2Dyn.length}`);
assert.ok(
  d2Dyn.every((q) => q.dynamic_mode === "predict1"),
  `Expected 100% predict1 at 2 players, found modes: ${[...new Set(d2Dyn.map((q) => q.dynamic_mode))].join(", ")}`
);

const d3 = engine.buildDeck({ ...chill, playerNamesMode: true, seed: 101 }, { deckSize: 60, playerCount: 3 });
const d3Dyn = d3.filter((q) => q.dynamic_mode);
assert.ok(d3Dyn.length >= 8, `Expected >=8 dynamic cards at 3 players, got ${d3Dyn.length}`);
assert.equal(d3Dyn.filter((q) => q.dynamic_mode === "rank3").length, 0, "rank3 must NOT appear at 3 players");

const d4 = engine.buildDeck({ ...chill, playerNamesMode: true, seed: 101 }, { deckSize: 60, playerCount: 4 });
const d4Dyn = d4.filter((q) => q.dynamic_mode);
assert.ok(d4Dyn.length >= 8, `Expected >=8 dynamic cards at 4 players, got ${d4Dyn.length}`);

const dOff = engine.buildDeck({ ...chill, playerNamesMode: false, seed: 101 }, { deckSize: 60, playerCount: 5 });
assert.equal(dOff.filter((q) => q.dynamic_mode).length, 0, "playerNamesMode=false must yield 0 dynamic cards");

console.log(`PASS 5: Dynamic auto-gating OK (p1=0, p2=${d2Dyn.length} predict1-only, p3=${d3Dyn.length} w/0 rank3, p4=${d4Dyn.length}, off=0).`);

console.log("\nALL RANDOMIZATION & STEERING TESTS PASSED!");
