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

// 4. Slider steering & Office Safe purity
const deep = PRESETS.find((p) => p.id === "deep_midnight") || PRESETS.find((p) => p.sliders[2] >= 65);
const chillDeck = engine.buildDeck({ ...chill, selectedTiers: [...chill.selectedTiers], sliders: [...chill.sliders], seed: 12345 }, { deckSize: 60 });
const deepDeck = engine.buildDeck({ ...deep, selectedTiers: [...deep.selectedTiers], sliders: [...deep.sliders], seed: 12345 }, { deckSize: 60 });
const avgDepth = (d) => d.reduce((s, q) => s + q.scores[2], 0) / d.length;
const chillDepth = avgDepth(chillDeck);
const deepDepth = avgDepth(deepDeck);
console.log(`PASS 4a check: Emotional depth Chill=${chillDepth.toFixed(1)} vs Deep=${deepDepth.toFixed(1)}`);
assert.ok(deepDepth > chillDepth + 15, "Deep preset should steer emotional depth noticeably higher than Chill Hangout");

const officeDeck = engine.buildDeck({ selectedTiers: [1], relationship: "coworkers", sliders: [45, 10, 15, 10, 5, 10, 75, 25, 65], seed: 555 }, { deckSize: 60 });
assert.ok(officeDeck.every((q) => q.tierLevel === 1), "Office Safe deck leaked non-Tier-1 card!");
console.log(`PASS 4b: Office Safe purity 100% Tier 1 (${officeDeck.length}/60).`);

console.log("\nALL RANDOMIZATION & STEERING TESTS PASSED!");
