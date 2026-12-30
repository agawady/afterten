import {
  BOUNDARY_META,
  CATEGORY_LABELS,
  COMPETITION_LENGTHS,
  DISLIKE_REASONS,
  I18N,
  LANGUAGES,
  MECHANIC_LABELS,
  PLAY_STYLES,
  PRESETS,
  RELATIONSHIP_LABELS,
  ROOM_MODES,
  SLIDER_META,
  THEME_LABELS,
} from "./config.js?v=14072-auto12301457";
import {
  buildCompetitionRound,
  compCardKey,
  computeCompetitionStats,
  countChoiceEligible,
  formatCompetitionShareText,
} from "./competitionEngine.js?v=14072-auto12301457";
import {
  DeckEngine,
  dynamicRequiredCount,
  pickCardPlayerNames,
  resolveCardRenderMode,
} from "./deckEngine.js?v=14072-auto12301457";
import { FeedbackStore } from "./feedbackStore.js";
import { normalizePlayerKey } from "./firebaseClient.js";
import {
  buildInviteURL,
  createRoomSync,
  generateRoomCode,
  parseInviteFromURL,
} from "./roomSync.js";

const PLAYER_NAME_STORAGE_KEY = "afterten_player_name_v1";
const SEEN_IDS_STORAGE_KEY = "afterten_seen_ids_v1";
const ACTIVE_ROOM_STORAGE_KEY = "afterten_active_room_v1";
const TAB_ROOM_STORAGE_KEY = "afterten_tab_room_v1";
const LANG_STORAGE_KEY = "afterten_lang_v1";
const ACTIVE_ROOM_TTL_MS = 12 * 60 * 60 * 1000; // 12 hours
const MAX_SEEN_IDS = 10000;

const TAB_LANG_STORAGE_KEY = "afterten_tab_lang_v1";

const DATA_VERSION = "14072-auto12301457";
const VALID_LANGS = new Set(["en", "ar", "nl", "nl_a2"]);
const langLoadPromises = new Map();

function normalizeLang(v) {
  return VALID_LANGS.has(v) ? v : "en";
}

function getLangMeta(lang = state.lang) {
  return LANGUAGES.find((l) => l.id === lang) || LANGUAGES[0];
}

function getSavedLang() {
  try {
    const tv = sessionStorage.getItem(TAB_LANG_STORAGE_KEY);
    if (VALID_LANGS.has(tv)) return tv;
  } catch {}
  try {
    const v = localStorage.getItem(LANG_STORAGE_KEY);
    return normalizeLang(v);
  } catch {
    return "en";
  }
}

function saveLang(lang) {
  const norm = normalizeLang(lang);
  try {
    sessionStorage.setItem(TAB_LANG_STORAGE_KEY, norm);
  } catch {}
  try {
    localStorage.setItem(LANG_STORAGE_KEY, norm);
  } catch {}
}

function ml(obj, lang = state.lang) {
  if (!obj) return "";
  return obj[lang] || obj.en || "";
}

function mlKey(obj, prefix, lang = state.lang) {
  if (!obj) return "";
  const suffix = lang === "nl_a2" ? "Nl_a2" : lang === "nl" ? "Nl" : lang === "ar" ? "Ar" : "En";
  return obj[`${prefix}${suffix}`] || obj[`${prefix}En`] || "";
}

function qField(q, base, lang = state.lang) {
  if (!q) return "";
  const val = q[`${base}_${lang}`];
  if (Array.isArray(val)) return val.length ? val : (q[`${base}_en`] || []);
  return val || q[`${base}_en`] || "";
}

async function ensureLanguageLoaded(lang) {
  const norm = normalizeLang(lang);
  if (norm === "en" || norm === "ar" || !state.engine) return true;
  if (state.engine.loadedLangs?.has(norm)) return true;
  if (langLoadPromises.has(norm)) return langLoadPromises.get(norm);

  const p = (async () => {
    try {
      const res = await fetch(`data/lang_${norm}.min.json?v=${DATA_VERSION}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const pack = await res.json();
      state.engine.hydrateLanguagePack(norm, pack);
      return true;
    } catch (err) {
      console.warn(`Failed to load language pack ${norm}:`, err);
      return false;
    } finally {
      langLoadPromises.delete(norm);
    }
  })();
  langLoadPromises.set(norm, p);
  return p;
}

function renderLangMenu() {
  const menu = $("langMenu");
  if (!menu) return;
  menu.textContent = "";
  for (const l of LANGUAGES) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.setAttribute("role", "option");
    btn.setAttribute("aria-selected", String(state.lang === l.id));
    btn.className = `lang-option ${state.lang === l.id ? "active" : ""}`;
    const txt = document.createElement("span");
    txt.className = "lang-opt-text";
    const main = document.createElement("span");
    main.textContent = l.label;
    txt.appendChild(main);
    if (l.sub) {
      const sub = document.createElement("span");
      sub.className = "lang-opt-sub";
      sub.textContent = l.sub;
      txt.appendChild(sub);
    }
    btn.appendChild(txt);
    if (state.lang === l.id) {
      const chk = document.createElement("span");
      chk.className = "lang-opt-check";
      chk.textContent = "✓";
      btn.appendChild(chk);
    }
    btn.addEventListener("click", async () => {
      closeLangMenu();
      await selectLanguage(l.id);
    });
    menu.appendChild(btn);
  }
}

function closeLangMenu() {
  const menu = $("langMenu");
  const btn = $("langToggleBtn");
  if (menu) menu.classList.add("hidden");
  if (btn) btn.setAttribute("aria-expanded", "false");
}

async function selectLanguage(nextLang) {
  const target = normalizeLang(nextLang);
  if ((target === "nl" || target === "nl_a2") && state.engine && !state.engine.loadedLangs?.has(target)) {
    const banner = $("loadingBanner");
    $("loadingText").textContent = target === "nl_a2" ? "Makkelijk Nederlands laden…" : "Nederlands laden…";
    if (banner) banner.classList.remove("hidden");
    const ok = await ensureLanguageLoaded(target);
    if (banner) banner.classList.add("hidden");
    if (!ok) {
      showToast(target === "nl_a2" ? "Kon Nederlands A2 niet laden." : "Kon Nederlands niet laden.");
      return;
    }
  }
  state.lang = target;
  saveLang(state.lang);
  setDocumentLanguageAndTier();
  renderCurrentView();
  if (!$("feedbackModal").classList.contains("hidden")) renderFeedbackModal();
}

function loadTabSession() {
  try {
    const raw = JSON.parse(sessionStorage.getItem(TAB_ROOM_STORAGE_KEY) || "null");
    if (!raw || !raw.code || !raw.savedAt) return null;
    if (Date.now() - Number(raw.savedAt) > ACTIVE_ROOM_TTL_MS) {
      sessionStorage.removeItem(TAB_ROOM_STORAGE_KEY);
      return null;
    }
    return raw;
  } catch {
    return null;
  }
}

function loadActiveSession() {
  const tab = loadTabSession();
  if (tab) return tab;
  try {
    const raw = JSON.parse(localStorage.getItem(ACTIVE_ROOM_STORAGE_KEY) || "null");
    if (!raw || !raw.code || !raw.savedAt) return null;
    if (Date.now() - Number(raw.savedAt) > ACTIVE_ROOM_TTL_MS) {
      localStorage.removeItem(ACTIVE_ROOM_STORAGE_KEY);
      return null;
    }
    return raw;
  } catch {
    return null;
  }
}

function saveActiveSession() {
  const r = state.room;
  if (!r || !r.active || !r.code) return;
  try {
    const cur = r.deck[r.cardIdx];
    const snap = {
      code: r.code,
      isHost: Boolean(r.isHost),
      myName: r.myName || "",
      ownerName: r.ownerName || "",
      cfg: r.cfg,
      cardIdx: r.cardIdx,
      currentCardId: cur ? cur.id : null,
      activeCardNames: Array.isArray(r.activeCardNames) ? r.activeCardNames : [],
      activeRenderMode: r.activeRenderMode || "standard",
      choiceRevealedCardKey: r.choiceRevealedCardKey || "",
      deckIds: r.deck.slice(0, 80).map((q) => q.id),
      roomMode: r.cfg?.roomMode || "hangout",
      roundsPerPlayer: Number(r.cfg?.roundsPerPlayer || 4),
      competitionStarted: Boolean(r.competitionStarted),
      competitionFinished: Boolean(r.competitionFinished),
      competitionRoundNum: Number(r.competitionRoundNum || 1),
      competitionDeckIds: Array.isArray(r.competitionDeckIds) ? r.competitionDeckIds : [],
      competitionTargets: Array.isArray(r.competitionTargets) ? r.competitionTargets : [],
      competitionRevealedKeys: Array.isArray(r.competitionRevealedKeys) ? r.competitionRevealedKeys : [],
      savedAt: Date.now(),
    };
    // Per-tab identity (isolated across tabs, survives hard refresh!)
    sessionStorage.setItem(TAB_ROOM_STORAGE_KEY, JSON.stringify(snap));
    // Home Resume Banner / closed-tab recovery: never let a Guest tab clobber an Owner session for the same room!
    let existing = null;
    try {
      existing = JSON.parse(localStorage.getItem(ACTIVE_ROOM_STORAGE_KEY) || "null");
    } catch {}
    const protectOwner = existing && existing.code === snap.code && existing.isHost && !snap.isHost;
    if (!protectOwner) {
      localStorage.setItem(ACTIVE_ROOM_STORAGE_KEY, JSON.stringify(snap));
    }
  } catch {}
}

function clearActiveSession(cleanUrl = true) {
  let tab = null;
  try {
    tab = JSON.parse(sessionStorage.getItem(TAB_ROOM_STORAGE_KEY) || "null");
    sessionStorage.removeItem(TAB_ROOM_STORAGE_KEY);
  } catch {}
  try {
    const existing = JSON.parse(localStorage.getItem(ACTIVE_ROOM_STORAGE_KEY) || "null");
    const protectOwner = tab && !tab.isHost && existing && existing.isHost && existing.code === tab.code;
    if (!protectOwner) {
      localStorage.removeItem(ACTIVE_ROOM_STORAGE_KEY);
    }
  } catch {}
  if (cleanUrl) {
    try {
      window.history.replaceState(null, "", window.location.pathname);
    } catch {}
  }
}

function cryptoSeed() {
  try {
    if (window.crypto && typeof window.crypto.getRandomValues === "function") {
      const buf = new Uint32Array(1);
      window.crypto.getRandomValues(buf);
      return buf[0] || 42;
    }
  } catch {}
  return Math.floor(Math.random() * 0xffffffff) >>> 0;
}

function loadSeenIds() {
  try {
    const raw = localStorage.getItem(SEEN_IDS_STORAGE_KEY);
    if (!raw) return [];
    const arr = JSON.parse(raw);
    return Array.isArray(arr) ? arr.filter((x) => typeof x === "string").slice(-MAX_SEEN_IDS) : [];
  } catch {
    return [];
  }
}

function persistSeenIds(arr) {
  try {
    localStorage.setItem(SEEN_IDS_STORAGE_KEY, JSON.stringify(arr.slice(-MAX_SEEN_IDS)));
  } catch {}
}

function markQuestionSeen(id) {
  if (!id || state.seenIds.has(id)) return;
  state.seenIds.add(id);
  state.seenOrder.push(id);
  if (state.seenOrder.length > MAX_SEEN_IDS) {
    const drop = state.seenOrder.shift();
    if (drop) state.seenIds.delete(drop);
  }
  persistSeenIds(state.seenOrder);
}

function clearSeenHistory() {
  state.seenIds = new Set();
  state.seenOrder = [];
  try {
    localStorage.removeItem(SEEN_IDS_STORAGE_KEY);
  } catch {}
}

const initialSeenOrder = loadSeenIds();

function getSavedPlayerName() {
  try {
    return (localStorage.getItem(PLAYER_NAME_STORAGE_KEY) || "").trim();
  } catch {
    return "";
  }
}

function savePlayerName(name) {
  const clean = String(name || "").trim();
  if (!clean) return;
  try {
    localStorage.setItem(PLAYER_NAME_STORAGE_KEY, clean);
  } catch {}
}

const state = {
  lang: getSavedLang(),
  view: "home", // home | create | join | room
  advancedOpen: false,
  leaveConfirmPending: false,
  resumeDismissed: false,
  engine: null,
  taxonomy: {},
  feedback: new FeedbackStore(),
  seenOrder: initialSeenOrder,
  seenIds: new Set(initialSeenOrder),
  createCfg: {
    roomName: "",
    hostName: getSavedPlayerName(),
    relationship: "casual_friends",
    selectedTiers: [...PRESETS[0].selectedTiers],
    playStyle: "everyone_answers",
    presetId: "chill_hangout",
    roomMode: "hangout",
    roundsPerPlayer: 4,
    sliders: [...PRESETS[0].sliders],
    categories: [],
    themes: [],
    sprinkleRatio: 0.25,
    playerNamesMode: true,
    seed: cryptoSeed(),
  },
  room: {
    active: false,
    code: "",
    isHost: true,
    localOverride: false,
    inviteDismissed: false,
    ownerName: "",
    cfg: null,
    deck: [],
    cardIdx: 0,
    displayCardIdx: 0,
    displayDeckLength: 60,
    players: [],
    playerMeta: [],
    activePlayerIdx: 0,
    activeCardNames: [],
    activeRenderMode: "standard",
    choiceRevealedCardKey: "",
    choiceVotesByCard: {},
    competitionStarted: false,
    competitionFinished: false,
    competitionRoundNum: 1,
    competitionDeckIds: [],
    competitionTargets: [],
    competitionRevealedKeys: [],
    localVotingAs: "",
    myName: "",
    hasSeenSelfInRoster: false,
    syncMode: "local",
    peerCount: 0,
    peekOtherLang: false,
    showFollowUp: false,
    showTwist: false,
    showDna: false,
    showDislikeReasons: false,
  },
  clearConfirmPending: false,
};

const $ = (id) => document.getElementById(id);

function t(key) {
  return (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
}

function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => el.classList.add("hidden"), 2600);
}

function canControlRoom() {
  return state.room.isHost || state.room.localOverride;
}

function setDocumentLanguageAndTier() {
  const html = document.documentElement;
  const meta = getLangMeta(state.lang);
  html.lang = meta.htmlLang;
  html.dir = meta.dir;

  let tier = 3;
  if (state.view === "room" && state.room.deck[state.room.cardIdx]) {
    tier = state.room.deck[state.room.cardIdx].tierLevel;
  } else if (state.createCfg.selectedTiers.length) {
    tier = Math.max(...state.createCfg.selectedTiers);
  }
  html.setAttribute("data-tier", String(tier));
}

function switchView(nextView) {
  state.view = nextView;
  for (const id of ["viewHome", "viewCreate", "viewJoin", "viewRoom"]) {
    $(id).classList.add("hidden");
  }
  const map = { home: "viewHome", create: "viewCreate", join: "viewJoin", room: "viewRoom" };
  $(map[nextView]).classList.remove("hidden");
  setDocumentLanguageAndTier();
  renderCurrentView();
  if (nextView === "join") {
    const saved = getSavedPlayerName();
    if (saved && !$("joinNameInput").value.trim()) $("joinNameInput").value = saved;
    if ($("joinCodeInput").value.trim()) $("joinNameInput").focus();
    else $("joinCodeInput").focus();
  } else if (nextView === "create" && !$("hostNameInput").value.trim()) {
    $("hostNameInput").focus();
  }
}

const roomSync = createRoomSync({
  onValidateJoin(name) {
    const clean = name.trim().toLowerCase();
    const exists = state.room.players.some((p) => p.trim().toLowerCase() === clean);
    if (exists) return { ok: false, reason: "NAME_TAKEN" };
    if (!state.room.players.includes(name.trim())) {
      state.room.players.push(name.trim());
      renderRoomPlayers();
    }
    return { ok: true };
  },
  onPlayersChange(players, metaList = null) {
    if (Array.isArray(players) && players.length) {
      const r = state.room;
      const myKey = normalizePlayerKey(r.myName);
      const stillInRoster = Boolean(myKey && players.some((p) => normalizePlayerKey(p) === myKey));
      if (stillInRoster) {
        r.hasSeenSelfInRoster = true;
      } else if (!r.isHost && r.active && r.hasSeenSelfInRoster && !r.localOverride) {
        roomSync.destroy();
        r.active = false;
        r.hasSeenSelfInRoster = false;
        clearActiveSession(true);
        switchView("home");
        showToast(t("removedFromRoomToast"));
        return;
      }

      const prevCount = r.players.length;
      r.players = players;
      if (Array.isArray(metaList)) {
        r.playerMeta = metaList;
      }
      if (r.activePlayerIdx >= r.players.length) r.activePlayerIdx = 0;
      if (state.view === "room") {
        renderRoomPlayers();
        if (
          canControlRoom() &&
          r.cfg?.playerNamesMode !== false &&
          ((prevCount < 2 && players.length >= 2) || (prevCount < 3 && players.length >= 3) || (prevCount < 4 && players.length >= 4))
        ) {
          recalibrateLiveDeck();
        } else {
          renderRoomView();
        }
      }
    }
  },
  onChoiceVotesChange(votesByCard) {
    state.room.choiceVotesByCard = votesByCard || {};
    if (state.view === "room" && (state.room.activeRenderMode === "choice_predict" || state.room.cfg?.roomMode === "competition")) {
      renderRoomView();
    }
  },
  onStatusChange(mode, peerCount) {
    state.room.syncMode = mode;
    state.room.peerCount = peerCount;
    if (state.view === "room") renderSyncAndPermissions();
  },
  onRemoteVote(vote) {
    if (vote && vote.question_id && state.engine) {
      const q = state.engine.byId.get(vote.question_id) || {
        id: vote.question_id,
        text_en: vote.text_en || "",
        text_ar: vote.text_ar || "",
        boundary_tier: vote.boundary_tier || "",
      };
      state.feedback.record({
        question: q,
        vote: vote.vote,
        reason: vote.reason || "",
        lang: vote.language || "en",
        roomCode: state.room.code,
        preset: state.room.cfg?.presetId || "",
        playerName: vote.player_name || "Guest",
      });
      renderFeedbackBadge();
    }
  },
  onStateUpdate(msg) {
    if (msg.type === "FULL_SYNC" && !state.room.isHost && !state.room.localOverride && msg.payload) {
      applyHostSnapshot(msg.payload);
    }
  },
});

function applyHostSnapshot(p) {
  const r = state.room;
  if (p.cfg && state.engine) {
    const cfgChanged = JSON.stringify(p.cfg) !== JSON.stringify(r.cfg);
    r.cfg = p.cfg;
    if (p.cfg.hostName) r.ownerName = p.cfg.hostName;
    if (cfgChanged) {
      r.deck = state.engine.buildDeck(p.cfg, {
        deckSize: 60,
        deprioritizedIds: state.feedback.getDislikedOrSkippedSet(),
        playerCount: (p.players || r.players || []).length,
      });
    }
  }
  if (Array.isArray(p.players)) r.players = p.players;
  if (Array.isArray(p.playerMeta)) r.playerMeta = p.playerMeta;
  if (Array.isArray(p.activeCardNames)) r.activeCardNames = p.activeCardNames;
  if (typeof p.activeRenderMode === "string" && p.activeRenderMode) {
    r.activeRenderMode = p.activeRenderMode;
  }
  if (typeof p.choiceRevealedCardKey === "string") {
    r.choiceRevealedCardKey = p.choiceRevealedCardKey;
  }
  if (p.hostName) r.ownerName = p.hostName;
  if (typeof p.activePlayerIdx === "number") r.activePlayerIdx = p.activePlayerIdx;
  if (typeof p.cardIdx === "number") r.displayCardIdx = p.cardIdx;
  if (typeof p.deckLength === "number" && p.deckLength > 0) r.displayDeckLength = p.deckLength;
  if (p.choiceVotesByCard && typeof p.choiceVotesByCard === "object") {
    r.choiceVotesByCard = p.choiceVotesByCard;
  }
  if (typeof p.roomMode === "string" && r.cfg) {
    r.cfg.roomMode = p.roomMode === "competition" ? "competition" : "hangout";
  }
  if (typeof p.roundsPerPlayer === "number" && r.cfg) {
    r.cfg.roundsPerPlayer = p.roundsPerPlayer;
  }
  if (typeof p.competitionStarted === "boolean") r.competitionStarted = p.competitionStarted;
  if (typeof p.competitionFinished === "boolean") r.competitionFinished = p.competitionFinished;
  if (typeof p.competitionRoundNum === "number" && p.competitionRoundNum > 0) {
    r.competitionRoundNum = p.competitionRoundNum;
  }
  if (Array.isArray(p.competitionDeckIds) && p.competitionDeckIds.length > 0 && state.engine) {
    r.competitionDeckIds = p.competitionDeckIds;
    if (r.cfg?.roomMode === "competition") {
      r.deck = p.competitionDeckIds.map((id) => state.engine.byId.get(id)).filter(Boolean);
    }
  }
  if (Array.isArray(p.competitionTargets)) r.competitionTargets = p.competitionTargets;
  if (Array.isArray(p.competitionRevealedKeys)) r.competitionRevealedKeys = p.competitionRevealedKeys;

  // Authoritative card sync via currentCardId so everyone sees the exact same card instantly
  let nextIdx = typeof p.cardIdx === "number" ? p.cardIdx : r.cardIdx;
  if (p.currentCardId && state.engine) {
    const idxInDeck = r.deck.findIndex((q) => q.id === p.currentCardId);
    if (idxInDeck >= 0) {
      nextIdx = idxInDeck;
    } else if (r.cfg?.roomMode !== "competition") {
      const exactQ = state.engine.byId.get(p.currentCardId);
      if (exactQ) {
        r.deck[nextIdx] = exactQ;
      }
    }
  }

  if (nextIdx !== r.cardIdx) {
    r.cardIdx = nextIdx;
    r.showDna = false;
    r.showDislikeReasons = false;
  }
  if (typeof p.showFollowUp === "boolean") r.showFollowUp = p.showFollowUp;
  if (typeof p.showTwist === "boolean") r.showTwist = p.showTwist;

  saveActiveSession();
  renderRoomView();
}

function getCardKey(q) {
  if (!q || !q.id) return "";
  if (state.room.cfg?.roomMode === "competition") {
    return compCardKey(q.id, state.room.competitionRoundNum || 1);
  }
  // Always key Firestore choiceVotes strictly by question ID (never local deck index)
  // so host & guests share the exact same vote bucket regardless of local deck ordering!
  return String(q.id);
}

function isCompetitionMode() {
  return state.room.cfg?.roomMode === "competition";
}

function prepareCardPresentation(q, cardIdx) {
  const r = state.room;
  if (!q) {
    r.activeRenderMode = "standard";
    r.activeCardNames = [];
    r.choiceRevealedCardKey = "";
    return;
  }
  if (r.cfg?.roomMode === "competition") {
    r.activeRenderMode = "choice_predict";
    const tg = r.competitionTargets[cardIdx];
    r.activeCardNames = tg ? [tg] : pickCardPlayerNames(r.players, r.cfg?.seed || 42, q.id, 1, cardIdx);
    const ck = compCardKey(q.id, r.competitionRoundNum || 1);
    r.choiceRevealedCardKey = (r.competitionRevealedKeys || []).includes(ck) ? ck : "";
    r.localVotingAs = r.myName;
    return;
  }
  const mode = resolveCardRenderMode(q, r.cfg, r.players.length, r.cfg?.seed || 42, cardIdx);
  r.activeRenderMode = mode;
  if (mode === "choice_predict") {
    r.activeCardNames = pickCardPlayerNames(r.players, r.cfg?.seed || 42, q.id, 1, cardIdx);
  } else if (mode === "dynamic") {
    const reqN = dynamicRequiredCount(q.dynamic_mode);
    r.activeCardNames = reqN > 0 ? pickCardPlayerNames(r.players, r.cfg?.seed || 42, q.id, reqN, cardIdx) : [];
  } else {
    r.activeCardNames = [];
  }
  r.choiceRevealedCardKey = "";
  r.localVotingAs = r.myName;
}

function getRoomSnapshot() {
  const r = state.room;
  const current = r.deck[r.cardIdx];
  return {
    cfg: r.cfg,
    hostName: r.ownerName,
    currentCardId: current ? current.id : null,
    activeCardNames: Array.isArray(r.activeCardNames) ? r.activeCardNames : [],
    activeRenderMode: r.activeRenderMode || "standard",
    choiceRevealedCardKey: r.choiceRevealedCardKey || "",
    cardIdx: r.cardIdx,
    deckLength: r.deck.length,
    players: r.players,
    activePlayerIdx: r.activePlayerIdx,
    showFollowUp: r.showFollowUp,
    showTwist: r.showTwist,
    roomMode: r.cfg?.roomMode || "hangout",
    roundsPerPlayer: Number(r.cfg?.roundsPerPlayer || 4),
    competitionStarted: Boolean(r.competitionStarted),
    competitionFinished: Boolean(r.competitionFinished),
    competitionRoundNum: Number(r.competitionRoundNum || 1),
    competitionDeckIds: Array.isArray(r.competitionDeckIds) ? r.competitionDeckIds : [],
    competitionTargets: Array.isArray(r.competitionTargets) ? r.competitionTargets : [],
    competitionRevealedKeys: Array.isArray(r.competitionRevealedKeys) ? r.competitionRevealedKeys : [],
  };
}

function renderStaticI18n() {
  const brandFullEl = document.querySelector("#brandTitle .brand-full");
  const brandShortEl = document.querySelector("#brandTitle .brand-short");
  if (brandFullEl && brandShortEl) {
    brandFullEl.textContent = t("brandName");
    brandShortEl.textContent = t("brandNameShort");
  } else {
    $("brandTitle").textContent = t("brandName");
  }
  $("brandSub").textContent = t("brandSub");
  $("langToggleLabel").textContent = getLangMeta(state.lang).short;
  renderLangMenu();
  $("navFeedbackLabel").textContent = t("navFeedback");
  $("loadingText").textContent = t("loadingData");

  $("heroBadge").textContent = state.engine
    ? `${state.engine.questions.length.toLocaleString()} ${t("heroBadge")}`
    : t("heroBadge");
  $("heroTitle").textContent = t("heroTitle");
  $("heroDesc").textContent = t("heroDesc");
  $("ctaCreateLabel").textContent = t("ctaCreate");
  $("ctaJoinLabel").textContent = t("ctaJoin");
  $("feature1Title").textContent = t("feature1Title");
  $("feature1Desc").textContent = t("feature1Desc");
  $("feature2Title").textContent = t("feature2Title");
  $("feature2Desc").textContent = t("feature2Desc");
  $("feature3Title").textContent = t("feature3Title");
  $("feature3Desc").textContent = t("feature3Desc");

  $("createTitle").textContent = t("createTitle");
  $("createSub").textContent = t("createSub");
  $("step1Title").textContent = t("step1Title");
  $("step3Title").textContent = t("step3Title");
  $("hostNameLabel").textContent = t("hostNameLabel");
  $("hostNameInput").placeholder = t("hostNamePlaceholder");
  $("roomNameLabel").textContent = t("roomNameLabel");
  $("roomNameInput").placeholder = t("roomNamePlaceholder");
  $("groupWhoLabel").textContent = t("groupWhoLabel");
  $("comfortLabel").textContent = t("comfortLabel");
  $("comfortHint").textContent = t("comfortHint");
  $("playStyleLabel").textContent = t("playStyleLabel");
  $("presetsLabel").textContent = t("presetsLabel");
  $("advancedTitle").textContent = t("advancedTitle");
  $("advancedOptionalLabel").textContent = t("advancedOptional");
  $("resetSlidersBtn").textContent = t("resetSlidersBtn");
  $("categoriesTitle").textContent = t("categoriesTitle");
  $("themesTitle").textContent = t("themesTitle");
  $("slidersTitle").textContent = t("slidersTitle");
  $("matchingCardsLabel").textContent = t("matchingCardsLabel");
  $("tier5InlineHint").textContent = t("tier5InlineHint");
  $("dealDeckLabel").textContent = t("dealDeckBtn");
  $("soloInviteLead").textContent = t("soloInviteLead");
  $("soloInviteUrlNote").textContent = t("soloInviteUrlNote");
  $("soloShareLabel").textContent = t("soloShareBtn");

  $("tier5ModalTitle").textContent = t("tier5ModalTitle");
  $("tier5ModalBody").textContent = t("tier5ModalBody");
  $("tier5ConfirmGoLabel").textContent = t("tier5ModalConfirm");
  $("tier5DropGoLabel").textContent = t("tier5ModalDrop");
  if ($("tier5CancelLabel")) $("tier5CancelLabel").textContent = t("tier5ModalCancel");

  $("joinTitle").textContent = t("joinTitle");
  $("joinSub").textContent = t("joinSub");
  $("roomCodeLabel").textContent = t("roomCodeLabel");
  $("playerNameLabel").textContent = t("playerNameLabel");
  $("joinNameInput").placeholder = t("joinNamePlaceholder");
  $("joinSubmitLabel").textContent = t("joinSubmitBtn");
  $("joinStatusText").textContent = t("joiningHostMsg");

  document.querySelectorAll("[data-i18n='backHome']").forEach((el) => {
    el.textContent = t("backHome");
  });
  document.querySelectorAll(".dir-arrow-back").forEach((el) => {
    el.textContent = state.lang === "ar" ? "→" : "←";
  });

  $("copyInviteLabel").textContent = t("copyInviteBtn");
  if ($("copyInviteShortLabel")) $("copyInviteShortLabel").textContent = t("copyInviteShortBtn");
  $("playersBtnLabel").textContent = t("playersBtn");
  if ($("langToggleBtn")) $("langToggleBtn").setAttribute("aria-label", t("switchLangAria"));
  if ($("openFeedbackBtn")) $("openFeedbackBtn").setAttribute("aria-label", t("navFeedback"));
  if ($("dismissResumeBtn")) $("dismissResumeBtn").setAttribute("aria-label", t("dismissAria"));
  if ($("dismissInviteBtn")) $("dismissInviteBtn").setAttribute("aria-label", t("dismissAria"));
  if ($("scoresBtnLabel")) $("scoresBtnLabel").textContent = t("scoresBtn");
  if ($("scoresDrawerTitle")) $("scoresDrawerTitle").textContent = t("scoresDrawerTitle");
  if ($("endCompetitionEarlyBtn")) $("endCompetitionEarlyBtn").textContent = t("endShowReportBtn");
  if ($("roomModeLabel")) $("roomModeLabel").textContent = t("roomModeLabel");
  if ($("compLengthLabel")) $("compLengthLabel").textContent = t("compLengthLabel");
  if ($("compLobbyBadge")) $("compLobbyBadge").textContent = t("compLobbyBadge");
  if ($("compLobbyTitle")) $("compLobbyTitle").textContent = t("compLobbyTitle");
  if ($("compLobbySub")) $("compLobbySub").textContent = t("compLobbySub");
  if ($("compLobbyShareLabel")) $("compLobbyShareLabel").textContent = t("soloShareBtn");
  if ($("compLobbyAddInput")) $("compLobbyAddInput").placeholder = t("addPlayerPlaceholder");
  if ($("compLobbyAddBtn")) $("compLobbyAddBtn").textContent = t("addPlayerBtn");
  if ($("compLobbyLengthLabel")) $("compLobbyLengthLabel").textContent = t("compLengthLabel");
  if ($("compStartBtn")) $("compStartBtn").textContent = t("compStartBtn");
  if ($("compReportBadge")) $("compReportBadge").textContent = t("compReportBadge");
  if ($("compLeaderboardTitle")) $("compLeaderboardTitle").textContent = t("compLeaderboardTitle");
  if ($("compAwardsTitle")) $("compAwardsTitle").textContent = t("compAwardsTitle");
  if ($("compMatrixTitle")) $("compMatrixTitle").textContent = t("compMatrixTitle");
  if ($("compMatrixSub")) $("compMatrixSub").textContent = t("compMatrixSub");
  if ($("compCopyResultsBtn")) $("compCopyResultsBtn").textContent = t("compCopyResultsBtn");
  if ($("compPlayAgainBtn")) $("compPlayAgainBtn").textContent = t("compPlayAgainBtn");
  if ($("compSwitchHangoutBtn")) $("compSwitchHangoutBtn").textContent = t("compSwitchHangoutBtn");
  $("slidersDrawerLabel").textContent = t("slidersDrawerBtn");
  if ($("slidersDrawerShortLabel")) $("slidersDrawerShortLabel").textContent = t("slidersDrawerShortBtn");
  if ($("liveSlidersHeading")) $("liveSlidersHeading").textContent = t("liveSlidersHeading");
  $("leaveRoomLabel").textContent = state.leaveConfirmPending ? t("confirmLeaveBtn") : t("leaveRoomBtn");
  $("leaveRoomBtn").classList.toggle("btn-confirm-danger", state.leaveConfirmPending);
  $("playersTitle").textContent = t("playersTitle");
  $("hotSeatHint").textContent = t("hotSeatHint");
  $("addPlayerInput").placeholder = t("addPlayerPlaceholder");
  $("addPlayerBtn").textContent = t("addPlayerBtn");

  $("peekLangBtn").textContent = t("peekOtherLang");
  $("toggleFollowUpBtn").textContent = t("followUpBtn");
  $("toggleTwistBtn").textContent = t("twistBtn");
  $("toggleDnaBtn").textContent = t("dnaBtn");
  $("dislikeBtnLabel").textContent = t("dislikeBtn");
  $("skipBtnLabel").textContent = t("skipBtn");
  $("loveBtnLabel").textContent = t("loveBtn");
  $("prevCardBtn").textContent = t("prevCardBtn");
  $("nextCardBtn").textContent = t("nextCardBtn");
  $("guestSwitchLocalBtn").textContent = t("guestSwitchLocalBtn");
  $("whyDislikeLabel").textContent = t("whyDislikePrompt");

  $("feedbackModalTitle").textContent = t("feedbackTitle");
  $("feedbackModalSub").textContent = t("feedbackSub");
  $("statUpLabel").textContent = t("lovedLabel");
  $("statDownLabel").textContent = t("dislikedLabel");
  $("statSkipLabel").textContent = t("skippedLabel");
  $("statTotalLabel").textContent = t("totalLabel");
  $("submitGithubLabel").textContent = t("submitGithubBtn");
  $("exportJsonLabel").textContent = t("exportJsonBtn");
  $("exportCsvLabel").textContent = t("exportCsvBtn");
  $("clearFeedbackLabel").textContent = state.clearConfirmPending ? t("confirmClearBtn") : t("clearFeedbackBtn");
  $("recentFeedbackTitle").textContent = t("recentFeedbackTitle");
}

function renderFeedbackBadge() {
  $("feedbackBadge").textContent = String(state.feedback.getStats().total);
}

function renderHomeResumeBanner() {
  const banner = $("resumeRoomBanner");
  if (!banner) return;
  const saved = loadActiveSession();
  if (!saved || state.resumeDismissed || state.room.active) {
    banner.classList.add("hidden");
    return;
  }
  $("resumeBannerTitle").textContent = t("resumeBannerTitle").replace("{code}", saved.code);
  $("resumeBannerSub").textContent = (saved.isHost ? t("resumeBannerSubOwner") : t("resumeBannerSubGuest")).replace("{name}", saved.myName || saved.ownerName || "");
  $("resumeRoomBtn").textContent = t("resumeRoomBtn");
  banner.classList.remove("hidden");
}

function renderCurrentView() {
  renderStaticI18n();
  renderFeedbackBadge();
  if (state.view === "home") renderHomeResumeBanner();
  else if (state.view === "create") renderCreateView();
  else if (state.view === "room") renderRoomView();
}

function renderSliderItem(meta, val, onChange) {
  const wrap = document.createElement("div");
  wrap.className = "slider-item";
  const label = ml(meta);
  const low = mlKey(meta, "low");
  const high = mlKey(meta, "high");

  wrap.innerHTML = `
    <div class="slider-label-row">
      <span>${label}</span>
      <span class="slider-val">${val}</span>
    </div>
    <input type="range" min="0" max="100" value="${val}" aria-label="${label}" />
    <div class="slider-ends"><span>${low}</span><span>${high}</span></div>
  `;
  const input = wrap.querySelector("input");
  const valBadge = wrap.querySelector(".slider-val");
  input.addEventListener("input", () => {
    const n = Number(input.value);
    valBadge.textContent = String(n);
    onChange(n);
  });
  return wrap;
}

function toggleTierInArray(arr, level) {
  const has = arr.includes(level);
  if (has) {
    if (arr.length <= 1) return arr; // keep at least 1 active
    return arr.filter((x) => x !== level);
  }
  return [...arr, level].sort((a, b) => a - b);
}

function formatTiersCompact(tiers) {
  const prefix = state.lang === "ar" ? "ت" : (state.lang === "nl" || state.lang === "nl_a2") ? "N" : "T";
  return [...tiers].sort((a, b) => a - b).map((n) => `${prefix}${n}`).join("+");
}

function updateCreateMatchCounter() {
  if (!state.engine) return;
  const cfg = state.createCfg;
  const isComp = cfg.roomMode === "competition";
  const matches = isComp ? countChoiceEligible(state.engine, cfg) : state.engine.countMatches(cfg);
  $("matchCounterPill").textContent = matches.toLocaleString();
  $("matchingCardsLabel").textContent = isComp ? t("compCardsReadySuffix") : t("matchingCardsLabel");

  const tiersText = formatTiersCompact(cfg.selectedTiers);
  $("tiersSummaryBadge").textContent = `${tiersText} · ${matches.toLocaleString()} ${isComp ? t("compCardsReadySuffix") : t("matchingCardsLabel")}`;

  const preset = PRESETS.find((p) => p.id === cfg.presetId);
  const vibeText = isComp
    ? `🏆 ${state.lang === "ar" ? "مسابقة" : state.lang === "nl_a2" ? "Quiz" : state.lang === "nl" ? "Quiz" : "Competition"}`
    : preset
      ? `${preset.icon} ${ml(preset)}`
      : `🎛️ ${t("customVibeLabel")}`;
  $("launchSummaryText").textContent = `${vibeText} · ${tiersText}`;

  const rel = RELATIONSHIP_LABELS.find((r) => r.id === cfg.relationship);
  const relText = rel ? ml(rel) : "";
  const topicCount = (cfg.categories?.length || 0) + (cfg.themes?.length || 0);
  const topicText = topicCount > 0
    ? (state.lang === "ar"
        ? `${topicCount} فلاتر محددة`
        : (state.lang === "nl" || state.lang === "nl_a2")
          ? `${topicCount} filters actief`
          : `${topicCount} filters active`)
    : t("allTopicsLabel");
  $("advancedSummaryText").textContent = `${relText} · ${t("slidersShortLabel")} · ${topicText}`;

  const warn = $("noMatchesWarn");
  const startBtn = $("startRoomBtn");
  const hasT5 = cfg.selectedTiers.includes(5);
  $("tier5InlineHint").classList.toggle("hidden", !hasT5 || matches === 0);

  if (matches === 0) {
    warn.textContent = t("noMatchesWarn");
    warn.classList.remove("hidden");
    startBtn.disabled = true;
  } else {
    warn.classList.add("hidden");
    startBtn.disabled = false;
  }
}

function renderCreateView() {
  const cfg = state.createCfg;
  $("hostNameInput").value = cfg.hostName;
  $("roomNameInput").value = cfg.roomName;

  // Relationship chips
  const relWrap = $("relationshipChips");
  relWrap.innerHTML = "";
  for (const r of RELATIONSHIP_LABELS) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `chip ${cfg.relationship === r.id ? "active" : ""}`;
    btn.textContent = ml(r);
    btn.addEventListener("click", () => {
      cfg.relationship = r.id;
      if ((r.id === "strangers" || r.id === "coworkers") && cfg.selectedTiers.some((x) => x > 2)) {
        cfg.selectedTiers = [1];
      }
      setDocumentLanguageAndTier();
      renderCreateView();
    });
    relWrap.appendChild(btn);
  }

  // Room Mode segmented selector (Hangout Deck default vs Competition Mode 3+)
  const modeWrap = $("roomModeGrid");
  if (modeWrap) {
    modeWrap.innerHTML = "";
    let activeMode = ROOM_MODES[0];
    for (const rm of ROOM_MODES) {
      const isActive = (cfg.roomMode || "hangout") === rm.id;
      if (isActive) activeMode = rm;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `playstyle-seg-btn ${isActive ? "active" : ""}`;
      const badge = rm.id === "hangout"
        ? `<span class="default-badge">${t("defaultBadge")}</span>`
        : `<span class="preset-tier-pill">${t("compMinPlayersBadge")}</span>`;
      btn.innerHTML = `<span>${rm.icon} ${ml(rm)}</span>${badge}`;
      btn.addEventListener("click", () => {
        cfg.roomMode = rm.id;
        renderCreateView();
      });
      modeWrap.appendChild(btn);
    }
    $("roomModeDescHint").textContent = mlKey(activeMode, "desc");
  }

  const isCompCfg = (cfg.roomMode || "hangout") === "competition";
  if ($("compLengthField")) $("compLengthField").classList.toggle("hidden", !isCompCfg);
  if ($("playStyleField")) $("playStyleField").classList.toggle("hidden", isCompCfg);
  if ($("createPlayerNamesRow")) $("createPlayerNamesRow").classList.toggle("hidden", isCompCfg);

  if (isCompCfg && $("compLengthGrid")) {
    const lenWrap = $("compLengthGrid");
    lenWrap.innerHTML = "";
    const curRpp = Number(cfg.roundsPerPlayer || 4);
    for (const cl of COMPETITION_LENGTHS) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `playstyle-seg-btn ${curRpp === cl.id ? "active" : ""}`;
      btn.textContent = `${cl.icon} ${ml(cl)}`;
      btn.addEventListener("click", () => {
        cfg.roundsPerPlayer = cl.id;
        renderCreateView();
      });
      lenWrap.appendChild(btn);
    }
    $("compLengthHint").textContent = t("compLengthHint")
      .replace("{rpp}", String(curRpp))
      .replace("{total}", String(curRpp * 3))
      .replace("{players}", "3");
  }

  // Multi-select Comfort Tier buttons
  const tierWrap = $("comfortSelector");
  tierWrap.innerHTML = "";
  for (const bm of BOUNDARY_META) {
    const active = cfg.selectedTiers.includes(bm.level);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `tier-btn ${active ? "active" : ""}`;
    btn.style.setProperty("--t-color", bm.color);
    const tPrefix = state.lang === "ar" ? "ت" : (state.lang === "nl" || state.lang === "nl_a2") ? "N" : "T";
    const label = `${tPrefix}${bm.level} · ${mlKey(bm, "short")}`;
    btn.innerHTML = `<span>${label}</span><span class="tier-check">${active ? "✓" : "+"}</span>`;
    btn.addEventListener("click", () => {
      cfg.selectedTiers = toggleTierInArray(cfg.selectedTiers, bm.level);
      cfg.presetId = "custom";
      setDocumentLanguageAndTier();
      renderCreateView();
    });
    tierWrap.appendChild(btn);
  }

  // Play Style segmented bar (default Everyone Answers)
  const psWrap = $("playStyleGrid");
  psWrap.innerHTML = "";
  let activePs = PLAY_STYLES[0];
  for (const ps of PLAY_STYLES) {
    const isActive = cfg.playStyle === ps.id;
    if (isActive) activePs = ps;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `playstyle-seg-btn ${isActive ? "active" : ""}`;
    const defBadge = ps.id === "everyone_answers" ? `<span class="default-badge">${t("defaultBadge")}</span>` : "";
    btn.innerHTML = `<span>${ps.icon} ${ml(ps)}</span>${defBadge}`;
    btn.addEventListener("click", () => {
      cfg.playStyle = ps.id;
      renderCreateView();
    });
    psWrap.appendChild(btn);
  }
  $("playStyleDescHint").textContent = mlKey(activePs, "desc");

  // Player-name dynamic cards toggle (auto-activates at 3+ players)
  const pnOn = cfg.playerNamesMode !== false;
  const pnBtn = $("createPlayerNamesToggle");
  if (pnBtn) {
    pnBtn.classList.toggle("active", pnOn);
    pnBtn.setAttribute("aria-pressed", String(pnOn));
    $("createPlayerNamesLabel").textContent = t("playerNamesToggleLabel");
    $("createPlayerNamesState").textContent = pnOn
      ? (state.lang === "ar" ? "تلقائي" : "AUTO")
      : (state.lang === "ar" ? "مغلق" : (state.lang === "nl" || state.lang === "nl_a2") ? "UIT" : "OFF");
    $("createPlayerNamesHint").textContent = pnOn ? t("playerNamesHintWaiting") : t("playerNamesHintOff");
  }

  // Presets (shown first with Default badge & tier pill)
  const presetsWrap = $("presetsGrid");
  presetsWrap.innerHTML = "";
  for (const p of PRESETS) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = `preset-card ${cfg.presetId === p.id ? "active" : ""}`;
    const tierBadge = `<span class="preset-tier-pill">${formatTiersCompact(p.selectedTiers)}</span>`;
    const defBadge = p.id === "chill_hangout" ? `<span class="default-badge">${t("defaultBadge")}</span>` : "";
    card.innerHTML = `
      <div class="preset-top-row">
        <span class="preset-head"><span>${p.icon}</span><span>${ml(p)}</span></span>
        <span class="preset-tags">${defBadge}${tierBadge}</span>
      </div>
      <span class="preset-desc">${mlKey(p, "desc")}</span>
    `;
    card.addEventListener("click", () => {
      cfg.presetId = p.id;
      cfg.selectedTiers = [...p.selectedTiers];
      cfg.relationship = p.relationship;
      cfg.categories = [...p.categories];
      cfg.sliders = [...p.sliders];
      cfg.sprinkleRatio = p.sprinkleRatio;
      setDocumentLanguageAndTier();
      renderCreateView();
    });
    presetsWrap.appendChild(card);
  }

  $("advancedToggleBtn").setAttribute("aria-expanded", String(state.advancedOpen));
  $("advancedSetupPanel").classList.toggle("hidden", !state.advancedOpen);

  // Categories
  const catWrap = $("categoryChips");
  catWrap.innerHTML = "";
  for (const [slug, meta] of Object.entries(CATEGORY_LABELS)) {
    const active = cfg.categories.includes(slug);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `chip ${active ? "active" : ""}`;
    btn.textContent = `${meta.icon} ${ml(meta)}`;
    btn.addEventListener("click", () => {
      cfg.presetId = "custom";
      if (active) cfg.categories = cfg.categories.filter((c) => c !== slug);
      else cfg.categories.push(slug);
      renderCreateView();
    });
    catWrap.appendChild(btn);
  }

  // Themes
  const thmWrap = $("themeChips");
  thmWrap.innerHTML = "";
  for (const [slug, meta] of Object.entries(THEME_LABELS)) {
    const active = cfg.themes.includes(slug);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `chip ${active ? "active" : ""}`;
    btn.textContent = `${meta.icon} ${ml(meta)}`;
    btn.addEventListener("click", () => {
      if (active) cfg.themes = cfg.themes.filter((x) => x !== slug);
      else cfg.themes.push(slug);
      renderCreateView();
    });
    thmWrap.appendChild(btn);
  }

  // Sliders
  const slWrap = $("createSlidersList");
  slWrap.innerHTML = "";
  for (const meta of SLIDER_META) {
    slWrap.appendChild(
      renderSliderItem(meta, cfg.sliders[meta.idx], (val) => {
        cfg.sliders[meta.idx] = val;
        cfg.presetId = "custom";
        updateCreateMatchCounter();
      })
    );
  }

  updateCreateMatchCounter();
}

function launchHostRoom(cfgToUse) {
  const code = generateRoomCode();
  const cfg = {
    ...cfgToUse,
    hostName: cfgToUse.hostName.trim(),
    selectedTiers: [...cfgToUse.selectedTiers],
    sliders: [...cfgToUse.sliders],
    categories: [...(cfgToUse.categories || [])],
    themes: [...(cfgToUse.themes || [])],
    seed: cryptoSeed(),
  };
  openRoom({ code, cfg, myName: cfg.hostName, isHost: true });
}

function openRoom({ code, cfg, myName, isHost, initialPayload = null, syncMode = "local", savedDeckIds = null, skipHostStart = false }) {
  if (!state.engine) return;
  const sourceCfg = initialPayload?.cfg || cfg;
  const normalizedCfg = {
    ...sourceCfg,
    selectedTiers: [...(sourceCfg.selectedTiers || [1, 2, 3])],
    playStyle: sourceCfg.playStyle || "everyone_answers",
    roomMode: initialPayload?.roomMode || sourceCfg.roomMode || "hangout",
    roundsPerPlayer: Number(initialPayload?.roundsPerPlayer || sourceCfg.roundsPerPlayer || 4),
    sliders: [...sourceCfg.sliders],
    categories: [...(sourceCfg.categories || [])],
    themes: [...(sourceCfg.themes || [])],
  };

  const isComp = normalizedCfg.roomMode === "competition";
  let competitionDeckIds = Array.isArray(initialPayload?.competitionDeckIds) ? [...initialPayload.competitionDeckIds] : [];
  let competitionTargets = Array.isArray(initialPayload?.competitionTargets) ? [...initialPayload.competitionTargets] : [];
  let competitionStarted = Boolean(initialPayload?.competitionStarted);
  let competitionFinished = Boolean(initialPayload?.competitionFinished);
  let competitionRoundNum = Number(initialPayload?.competitionRoundNum || 1);
  let competitionRevealedKeys = Array.isArray(initialPayload?.competitionRevealedKeys) ? [...initialPayload.competitionRevealedKeys] : [];

  let deck = [];
  if (isComp && competitionDeckIds.length > 0) {
    deck = competitionDeckIds.map((id) => state.engine.byId.get(id)).filter(Boolean);
  } else if (Array.isArray(savedDeckIds) && savedDeckIds.length > 0) {
    deck = savedDeckIds.map((id) => state.engine.byId.get(id)).filter(Boolean);
  }
  if (!isComp && deck.length < 10) {
    deck = state.engine.buildDeck(normalizedCfg, {
      deckSize: 60,
      excludeIds: isHost ? state.seenIds : new Set(),
      deprioritizedIds: state.feedback.getDislikedOrSkippedSet(),
      playerCount: isHost ? ((initialPayload?.players || []).length || 1) : (initialPayload?.players || []).length,
    });
  }

  let startIdx = typeof initialPayload?.cardIdx === "number" ? initialPayload.cardIdx : 0;
  if (initialPayload?.currentCardId && deck.length > 0) {
    const foundIdx = deck.findIndex((q) => q.id === initialPayload.currentCardId);
    if (foundIdx >= 0) {
      startIdx = foundIdx;
    } else if (!isComp) {
      const exactQ = state.engine.byId.get(initialPayload.currentCardId);
      if (exactQ) {
        startIdx = Math.max(0, Math.min(deck.length - 1, startIdx));
        deck[startIdx] = exactQ;
      }
    }
  }
  startIdx = deck.length > 0 ? Math.max(0, Math.min(deck.length - 1, startIdx)) : 0;
  if (deck[startIdx]?.id) markQuestionSeen(deck[startIdx].id);

  state.leaveConfirmPending = false;
  state.resumeDismissed = false;
  state.room = {
    active: true,
    code,
    isHost,
    localOverride: false,
    inviteDismissed: false,
    ownerName: initialPayload?.hostName || normalizedCfg.hostName || "Owner",
    cfg: normalizedCfg,
    deck,
    cardIdx: startIdx,
    displayCardIdx: typeof initialPayload?.cardIdx === "number" ? initialPayload.cardIdx : startIdx,
    displayDeckLength: isComp && competitionDeckIds.length > 0
      ? competitionDeckIds.length
      : (typeof initialPayload?.deckLength === "number" && initialPayload.deckLength > 0 ? initialPayload.deckLength : deck.length),
    players: isHost
      ? (Array.isArray(initialPayload?.players) && initialPayload.players.length ? initialPayload.players : [myName])
      : (initialPayload?.players || [normalizedCfg.hostName || "Owner", myName].filter((v, i, a) => v && a.indexOf(v) === i)),
    playerMeta: Array.isArray(initialPayload?.playerMeta) && initialPayload.playerMeta.length
      ? initialPayload.playerMeta
      : (isHost ? [{ name: myName, nameKey: normalizePlayerKey(myName), isOwner: true, isLocal: false }] : []),
    activePlayerIdx: initialPayload?.activePlayerIdx || 0,
    activeCardNames: Array.isArray(initialPayload?.activeCardNames) ? initialPayload.activeCardNames : [],
    activeRenderMode: isComp ? "choice_predict" : (initialPayload?.activeRenderMode || "standard"),
    choiceRevealedCardKey: initialPayload?.choiceRevealedCardKey || "",
    choiceVotesByCard: initialPayload?.choiceVotesByCard && typeof initialPayload.choiceVotesByCard === "object" ? initialPayload.choiceVotesByCard : {},
    competitionStarted,
    competitionFinished,
    competitionRoundNum,
    competitionDeckIds,
    competitionTargets,
    competitionRevealedKeys,
    localVotingAs: myName,
    myName,
    hasSeenSelfInRoster: isHost || Boolean(initialPayload?.players?.some((p) => normalizePlayerKey(p) === normalizePlayerKey(myName))),
    syncMode,
    peerCount: syncMode === "host_live" ? Math.max(0, ((initialPayload?.players || []).length || 1) - 1) : (syncMode === "guest_live" ? 1 : 0),
    peekOtherLang: false,
    showFollowUp: Boolean(initialPayload?.showFollowUp),
    showTwist: Boolean(initialPayload?.showTwist),
    showDna: false,
    showDislikeReasons: false,
  };

  if (isHost) {
    window.history.replaceState(null, "", buildInviteURL(code, normalizedCfg));
    if (!skipHostStart) {
      roomSync.startHost(code, getRoomSnapshot);
    }
  } else {
    window.history.replaceState(null, "", `${window.location.pathname}?room=${encodeURIComponent(code)}`);
    if (initialPayload) {
      applyHostSnapshot(initialPayload);
    }
  }

  saveActiveSession();
  switchView("room");
}

function renderSyncAndPermissions() {
  const r = state.room;
  const isAdmin = canControlRoom();

  $("roomOwnerBadge").textContent = `${t("ownerBadge")} ${r.ownerName}`;

  const el = $("syncStatusPill");
  el.className = "sync-pill";
  if (r.syncMode === "host_live") {
    el.classList.add("live");
    el.textContent = `${t("syncHostLive")} · ${r.peerCount}`;
  } else if (r.syncMode === "guest_live" && !r.localOverride) {
    el.classList.add("live");
    el.textContent = t("syncGuestLive");
  } else if (r.syncMode === "connecting") {
    el.textContent = t("syncConnecting");
  } else {
    el.textContent = t("syncLocal");
  }

  const isComp = isCompetitionMode();
  $("toggleSlidersBtn").classList.toggle("hidden", !isAdmin || isComp);
  if (!isAdmin || isComp) $("slidersDrawer").classList.add("hidden");
  $("toggleScoresBtn").classList.toggle("hidden", !(isComp && r.competitionStarted));
  if (!(isComp && r.competitionStarted)) $("scoresDrawer").classList.add("hidden");
  if ($("endCompetitionEarlyBtn")) {
    $("endCompetitionEarlyBtn").classList.toggle("hidden", !(isAdmin && isComp && r.competitionStarted && !r.competitionFinished));
  }
  $("addPlayerForm").classList.toggle("hidden", !isAdmin);

  $("ownerNavGroup").classList.toggle("hidden", !isAdmin);
  const guestBanner = $("guestSyncBanner");
  if (!isAdmin) {
    guestBanner.classList.remove("hidden");
    if (r.syncMode === "guest_live") {
      $("guestSyncText").textContent = t("guestWaitingHint").replace("{owner}", r.ownerName);
      $("guestSwitchLocalBtn").classList.add("hidden");
    } else {
      $("guestSyncText").textContent = t("guestLocalFallbackHint");
      $("guestSwitchLocalBtn").classList.remove("hidden");
    }
  } else {
    guestBanner.classList.add("hidden");
  }

  const showSoloInvite = !isComp && isAdmin && r.isHost && r.players.length <= 1 && !r.inviteDismissed;
  $("soloInviteBanner").classList.toggle("hidden", !showSoloInvite);
  $("soloInviteCode").textContent = r.code;
}

function renderRoomPlayers() {
  const r = state.room;
  const isAdmin = canControlRoom();
  $("playersCountBadge").textContent = String(r.players.length);
  $("soloInviteBanner").classList.toggle("hidden", !(isAdmin && r.isHost && r.players.length <= 1 && !r.inviteDismissed));
  const pnEnabled = r.cfg?.playerNamesMode !== false;
  const roomPnBtn = $("roomPlayerNamesToggle");
  if (roomPnBtn) {
    roomPnBtn.classList.toggle("active", pnEnabled);
    roomPnBtn.disabled = !isAdmin;
    roomPnBtn.setAttribute("aria-pressed", String(pnEnabled));
    roomPnBtn.textContent = state.lang === "ar"
      ? `🎲 أسئلة بالأسامي: ${pnEnabled ? "مفعّلة" : "مغلقة"}`
      : (state.lang === "nl" || state.lang === "nl_a2")
        ? `🎲 Naamkaarten: ${pnEnabled ? "AAN" : "UIT"}`
        : `🎲 Player-Name Cards: ${pnEnabled ? "ON" : "OFF"}`;
    const pnHint = $("roomPlayerNamesHint");
    if (pnHint) {
      pnHint.textContent = !pnEnabled
        ? t("playerNamesHintOff")
        : r.players.length >= 2
          ? t("playerNamesHintActive")
          : t("playerNamesHintWaiting");
    }
  }
  const roster = $("playersRoster");
  roster.innerHTML = "";
  r.players.forEach((name, idx) => {
    const isOwner = name.trim().toLowerCase() === r.ownerName.trim().toLowerCase();
    const wrap = document.createElement("span");
    wrap.className = "player-chip-wrap";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `player-chip ${idx === r.activePlayerIdx ? "active" : ""}`;
    btn.textContent = `${isOwner ? "👑 " : ""}${idx === r.activePlayerIdx ? "🎙️ " : ""}${name}`;
    if (isAdmin) {
      btn.addEventListener("click", () => {
        r.activePlayerIdx = idx;
        renderRoomView();
        saveActiveSession();
        if (r.isHost) roomSync.broadcastState(getRoomSnapshot());
      });
    } else {
      btn.disabled = true;
    }
    wrap.appendChild(btn);

    if (isAdmin && !isOwner) {
      const rmBtn = document.createElement("button");
      rmBtn.type = "button";
      rmBtn.className = "player-remove-btn";
      rmBtn.setAttribute("aria-label", `Remove ${name}`);
      rmBtn.textContent = "✕";
      rmBtn.addEventListener("click", async (e) => {
        e.stopPropagation();
        const prevTargets = JSON.stringify(r.activeCardNames || []);
        r.players = r.players.filter((p) => p !== name);
        r.playerMeta = (r.playerMeta || []).filter((m) => m.name !== name);
        if (r.activePlayerIdx >= r.players.length) r.activePlayerIdx = 0;
        if (r.localVotingAs === name) r.localVotingAs = r.myName;
        if (typeof roomSync.removePlayer === "function" && r.isHost) {
          await roomSync.removePlayer(name);
        }
        showToast(t("playerRemovedToast").replace("{name}", name));
        renderRoomPlayers();
        renderRoomView();
        if (r.isHost && JSON.stringify(r.activeCardNames || []) !== prevTargets) {
          roomSync.broadcastState(getRoomSnapshot());
        }
      });
      wrap.appendChild(rmBtn);
    }
    roster.appendChild(wrap);
  });
}

function recalibrateLiveDeck() {
  if (!state.engine || !state.room.cfg || !canControlRoom()) return;
  const r = state.room;
  const currentCard = r.deck[r.cardIdx];
  const playedIds = new Set(r.deck.slice(0, r.cardIdx + 1).map((q) => q.id));
  const excludeIds = new Set([...state.seenIds, ...playedIds]);
  const deprio = state.feedback.getDislikedOrSkippedSet();

  r.cfg = { ...r.cfg, seed: cryptoSeed() };

  const fresh = state.engine.buildDeck(r.cfg, {
    deckSize: 60,
    excludeIds,
    deprioritizedIds: deprio,
    playerCount: r.players.length,
  }).filter((q) => !playedIds.has(q.id));

  r.deck = [
    ...r.deck.slice(0, r.cardIdx + 1),
    ...fresh.slice(0, Math.max(20, 60 - (r.cardIdx + 1))),
  ];
  if (currentCard && r.deck[r.cardIdx]?.id !== currentCard.id) {
    r.deck[r.cardIdx] = currentCard;
  }
  if (r.isHost) {
    r.displayCardIdx = r.cardIdx;
    r.displayDeckLength = r.deck.length;
    window.history.replaceState(null, "", buildInviteURL(r.code, r.cfg));
    roomSync.broadcastState(getRoomSnapshot());
  }
  saveActiveSession();
  $("cardCounterText").textContent = `${r.cardIdx + 1} ${t("cardOf")} ${r.deck.length}`;
}

function renderRoomSliders() {
  const r = state.room;
  if (!r.cfg) return;

  const psRow = $("livePlayStyleRow");
  psRow.innerHTML = "";
  for (const ps of PLAY_STYLES) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `tier-mini-btn ${r.cfg.playStyle === ps.id ? "active" : ""}`;
    btn.textContent = `${ps.icon} ${ml(ps)}`;
    btn.addEventListener("click", () => {
      r.cfg.playStyle = ps.id;
      renderRoomSliders();
      renderRoomView();
      if (r.isHost) {
        window.history.replaceState(null, "", buildInviteURL(r.code, r.cfg));
        roomSync.broadcastState(getRoomSnapshot());
      }
    });
    psRow.appendChild(btn);
  }

  const tierMini = $("liveTierMini");
  tierMini.innerHTML = "";
  for (const bm of BOUNDARY_META) {
    const active = (r.cfg.selectedTiers || []).includes(bm.level);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `tier-mini-btn ${active ? "active" : ""}`;
    const tPrefix = state.lang === "ar" ? "ت" : (state.lang === "nl" || state.lang === "nl_a2") ? "N" : "T";
    btn.textContent = `${tPrefix}${bm.level}`;
    btn.addEventListener("click", () => {
      r.cfg.selectedTiers = toggleTierInArray(r.cfg.selectedTiers || [1, 2, 3], bm.level);
      recalibrateLiveDeck();
      renderRoomSliders();
      setDocumentLanguageAndTier();
    });
    tierMini.appendChild(btn);
  }

  const list = $("roomSlidersList");
  list.innerHTML = "";
  for (const meta of SLIDER_META) {
    list.appendChild(
      renderSliderItem(meta, r.cfg.sliders[meta.idx], (val) => {
        r.cfg.sliders[meta.idx] = val;
        clearTimeout(renderRoomSliders._recalcTimer);
        renderRoomSliders._recalcTimer = setTimeout(recalibrateLiveDeck, 180);
      })
    );
  }
}

function getCurrentCompetitionStats() {
  const r = state.room;
  return computeCompetitionStats({
    players: r.players,
    deckIds: r.competitionDeckIds || r.deck.map((q) => q.id),
    targets: r.competitionTargets || [],
    votesByCard: r.choiceVotesByCard || {},
    revealedCardKeys: r.competitionRevealedKeys || [],
    roundNum: r.competitionRoundNum || 1,
  });
}

function renderLeaderboardRows(container, stats) {
  if (!container) return;
  container.textContent = "";
  if (!stats.leaderboard.length || stats.completedCards === 0) {
    const empty = document.createElement("p");
    empty.className = "muted tiny-text";
    empty.textContent = t("compNoVotesYet");
    container.appendChild(empty);
    return;
  }
  const maxScore = Math.max(1, stats.leaderboard[0].score);
  for (const row of stats.leaderboard) {
    const wrap = document.createElement("div");
    wrap.className = `lb-row ${row.rank === 1 && row.score > 0 ? "is-leader" : ""}`;
    const medal = row.rank === 1 && row.score > 0 ? "🥇" : row.rank === 2 ? "🥈" : row.rank === 3 ? "🥉" : `#${row.rank}`;

    const top = document.createElement("div");
    top.className = "lb-row-top";
    const left = document.createElement("div");
    left.className = "lb-name-wrap";
    const rk = document.createElement("span");
    rk.className = "lb-rank";
    rk.textContent = medal;
    const nm = document.createElement("strong");
    nm.textContent = row.name;
    left.appendChild(rk);
    left.appendChild(nm);

    const right = document.createElement("div");
    right.className = "lb-score-wrap";
    const unit = row.score === 1
      ? (state.lang === "en" ? "pt" : (state.lang === "nl" || state.lang === "nl_a2") ? "punt" : t("compPtsLabel"))
      : t("compPtsLabel");
    right.textContent = `${row.score} ${unit} · ${row.accuracy}%`;
    top.appendChild(left);
    top.appendChild(right);

    const barBg = document.createElement("div");
    barBg.className = "lb-bar-bg";
    const barFill = document.createElement("div");
    barFill.className = "lb-bar-fill";
    barFill.style.width = `${Math.max(4, Math.round((row.score / maxScore) * 100))}%`;
    barBg.appendChild(barFill);

    wrap.appendChild(top);
    wrap.appendChild(barBg);
    container.appendChild(wrap);
  }
}

function renderCompetitionLobby() {
  const r = state.room;
  const isAdmin = canControlRoom();
  const lobby = $("competitionLobby");
  if (!lobby) return;
  lobby.classList.remove("hidden");

  $("compLobbyCode").textContent = r.code;
  const count = r.players.length;
  const ready = count >= 3;
  const rpp = Number(r.cfg?.roundsPerPlayer || 4);
  const banner = $("compReadinessBanner");
  banner.className = `comp-readiness-bar ${ready ? "is-ready" : ""}`;
  banner.textContent = ready
    ? t("compReadyToStart").replace("{count}", String(count)).replace("{total}", String(count * rpp))
    : t("compNeedPlayers").replace("{count}", String(count)).replace("{missing}", String(3 - count));

  const roster = $("compLobbyRoster");
  roster.textContent = "";
  for (const name of r.players) {
    const isOwner = normalizePlayerKey(name) === normalizePlayerKey(r.ownerName);
    const wrap = document.createElement("span");
    wrap.className = "player-chip-wrap";
    const pill = document.createElement("span");
    pill.className = `player-chip ${isOwner ? "active" : ""}`;
    pill.textContent = `${isOwner ? "👑 " : ""}${name}`;
    wrap.appendChild(pill);
    if (isAdmin && !isOwner) {
      const rmBtn = document.createElement("button");
      rmBtn.type = "button";
      rmBtn.className = "player-remove-btn";
      rmBtn.setAttribute("aria-label", `Remove ${name}`);
      rmBtn.textContent = "✕";
      rmBtn.addEventListener("click", async () => {
        r.players = r.players.filter((p) => p !== name);
        r.playerMeta = (r.playerMeta || []).filter((m) => m.name !== name);
        if (typeof roomSync.removePlayer === "function" && r.isHost) {
          await roomSync.removePlayer(name);
        }
        showToast(t("playerRemovedToast").replace("{name}", name));
        renderRoomView();
      });
      wrap.appendChild(rmBtn);
    }
    roster.appendChild(wrap);
  }

  $("compLobbyAddForm").classList.toggle("hidden", !isAdmin);
  $("compLobbyLengthWrap").classList.toggle("hidden", !isAdmin);
  if (isAdmin) {
    const lenGrid = $("compLobbyLengthGrid");
    lenGrid.textContent = "";
    for (const cl of COMPETITION_LENGTHS) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `playstyle-seg-btn ${rpp === cl.id ? "active" : ""}`;
      btn.textContent = `${cl.icon} ${ml(cl)}`;
      btn.addEventListener("click", () => {
        r.cfg.roundsPerPlayer = cl.id;
        saveActiveSession();
        if (r.isHost) roomSync.broadcastState(getRoomSnapshot());
        renderCompetitionLobby();
      });
      lenGrid.appendChild(btn);
    }
  }

  const startBtn = $("compStartBtn");
  startBtn.classList.toggle("hidden", !isAdmin);
  startBtn.disabled = !ready;

  const waitMsg = $("compGuestWaitMsg");
  waitMsg.classList.toggle("hidden", isAdmin);
  if (!isAdmin) {
    waitMsg.textContent = ready
      ? t("compWaitingOwnerStart").replace("{owner}", r.ownerName)
      : t("compWaitingOwnerNeedPlayers").replace("{count}", String(count));
  }
}

function renderCompetitionReport() {
  const r = state.room;
  const isAdmin = canControlRoom();
  const report = $("competitionReport");
  if (!report) return;
  report.classList.remove("hidden");

  const stats = getCurrentCompetitionStats();
  $("compChampionLabel").textContent = stats.champions.length > 1 ? t("compChampionTie") : t("compChampionSingle");
  $("compChampionNames").textContent = stats.champions.length ? stats.champions.join(" & ") : "—";
  $("compCompletedMeta").textContent = t("compCompletedMeta")
    .replace("{done}", String(stats.completedCards))
    .replace("{total}", String(stats.totalCards))
    .replace("{code}", r.code);

  renderLeaderboardRows($("compLeaderboardList"), stats);

  const awards = $("compAwardsGrid");
  awards.textContent = "";
  const makeAward = (icon, title, main, sub, cls) => {
    const card = document.createElement("div");
    card.className = `award-card ${cls || ""}`;
    const hd = document.createElement("div");
    hd.className = "award-head";
    hd.textContent = `${icon} ${title}`;
    const val = document.createElement("div");
    val.className = "award-value";
    val.textContent = main;
    const desc = document.createElement("div");
    desc.className = "muted tiny-text";
    desc.textContent = sub;
    card.appendChild(hd);
    card.appendChild(val);
    card.appendChild(desc);
    awards.appendChild(card);
  };

  if (stats.mostFamiliarPair) {
    const p = stats.mostFamiliarPair;
    makeAward(
      "💞",
      t("compMostFamiliarTitle"),
      `${p.a} & ${p.b} · ${p.mutualPct}%`,
      t("compMutualSub").replace("{hits}", String(p.mutualHits)).replace("{att}", String(p.mutualAttempts)),
      "award-good"
    );
  }
  if (stats.leastFamiliarPair) {
    const p = stats.leastFamiliarPair;
    makeAward(
      "🧊",
      t("compLeastFamiliarTitle"),
      `${p.a} & ${p.b} · ${p.mutualPct}%`,
      t("compMutualSub").replace("{hits}", String(p.mutualHits)).replace("{att}", String(p.mutualAttempts)),
      "award-cool"
    );
  }
  if (stats.openBook) {
    const tObj = stats.openBook;
    makeAward(
      "📖",
      t("compOpenBookTitle"),
      `${tObj.name} · ${tObj.pct}%`,
      `${t("compOpenBookSub")} (${t("compTargetSub").replace("{hits}", String(tObj.hits)).replace("{att}", String(tObj.attempts))})`,
      "award-warm"
    );
  }
  if (stats.hardestToRead) {
    const tObj = stats.hardestToRead;
    makeAward(
      "🎭",
      t("compHardestTitle"),
      `${tObj.name} · ${tObj.pct}%`,
      `${t("compHardestSub")} (${t("compTargetSub").replace("{hits}", String(tObj.hits)).replace("{att}", String(tObj.attempts))})`,
      "award-mystery"
    );
  }

  // Pairwise familiarity matrix table
  const mWrap = $("compMatrixWrap");
  mWrap.textContent = "";
  const hasAny = stats.completedCards > 0 && stats.players.length >= 2;
  $("compMatrixCard").classList.toggle("hidden", !hasAny);
  if (hasAny) {
    const tbl = document.createElement("table");
    tbl.className = "comp-matrix-table";
    const thead = document.createElement("thead");
    const hRow = document.createElement("tr");
    const corner = document.createElement("th");
    corner.textContent = state.lang === "ar"
      ? "المُخمّن \\ الهدف"
      : (state.lang === "nl" || state.lang === "nl_a2")
        ? "Rader \\ Doelwit"
        : "Guesser \\ Target";
    hRow.appendChild(corner);
    for (const tg of stats.players) {
      const th = document.createElement("th");
      th.textContent = tg;
      hRow.appendChild(th);
    }
    thead.appendChild(hRow);
    tbl.appendChild(thead);

    const tbody = document.createElement("tbody");
    for (const g of stats.players) {
      const tr = document.createElement("tr");
      const rHead = document.createElement("th");
      rHead.textContent = g;
      tr.appendChild(rHead);
      for (const tg of stats.players) {
        const td = document.createElement("td");
        const cell = stats.pairMatrix[g]?.[tg];
        if (!cell) {
          td.className = "mx-self";
          td.textContent = "—";
        } else if (cell.attempts === 0) {
          td.className = "mx-none";
          td.textContent = "·";
        } else {
          td.className = cell.pct >= 70 ? "mx-high" : cell.pct >= 40 ? "mx-mid" : "mx-low";
          td.textContent = `${cell.hits}/${cell.attempts}`;
          td.title = `${cell.pct}%`;
        }
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
    tbl.appendChild(tbody);
    mWrap.appendChild(tbl);
  }

  $("compPlayAgainBtn").classList.toggle("hidden", !isAdmin);
  $("compSwitchHangoutBtn").classList.toggle("hidden", !isAdmin);
}

function startCompetitionRound({ isReplay = false } = {}) {
  const r = state.room;
  if (!canControlRoom() || !state.engine) return;
  if (r.players.length < 3) {
    showToast(t("compNeed3Toast"));
    return;
  }
  const rpp = Number(r.cfg?.roundsPerPlayer || 4);
  const nextRoundNum = isReplay ? Number(r.competitionRoundNum || 1) + 1 : Number(r.competitionRoundNum || 1);
  const seed = cryptoSeed();
  const built = buildCompetitionRound({
    engine: state.engine,
    cfg: r.cfg,
    players: r.players,
    roundsPerPlayer: rpp,
    excludeIds: state.seenIds,
    deprioritizedIds: state.feedback.getDislikedOrSkippedSet(),
    seed,
  });
  if (!built.deck.length) {
    showToast(t("noMatchesWarn"));
    return;
  }
  r.cfg = { ...r.cfg, seed, roomMode: "competition", roundsPerPlayer: rpp };
  r.competitionRoundNum = nextRoundNum;
  r.competitionDeckIds = built.deck.map((q) => q.id);
  r.competitionTargets = built.targets;
  r.competitionRevealedKeys = [];
  r.competitionStarted = true;
  r.competitionFinished = false;
  r.deck = built.deck;
  r.cardIdx = 0;
  r.displayCardIdx = 0;
  r.displayDeckLength = built.deck.length;
  r.showFollowUp = false;
  r.showTwist = false;
  r.showDna = false;
  r.showDislikeReasons = false;
  prepareCardPresentation(r.deck[0], 0);
  if (r.isHost) {
    window.history.replaceState(null, "", buildInviteURL(r.code, r.cfg));
    roomSync.broadcastState(getRoomSnapshot());
  }
  saveActiveSession();
  showToast(t("compRoundStartedToast").replace("{round}", String(nextRoundNum)));
  renderRoomView();
}

function finishCompetitionRound() {
  const r = state.room;
  if (!canControlRoom()) return;
  r.competitionFinished = true;
  $("scoresDrawer").classList.add("hidden");
  saveActiveSession();
  if (r.isHost) roomSync.broadcastState(getRoomSnapshot());
  renderRoomView();
}

function renderRoomView() {
  const r = state.room;
  if (!r.active) return;
  setDocumentLanguageAndTier();

  $("roomCodeDisplay").textContent = r.code;
  $("roomNameDisplay").textContent = r.cfg.roomName ? `· ${r.cfg.roomName}` : "";
  renderSyncAndPermissions();
  renderRoomPlayers();

  const isComp = isCompetitionMode();
  const lobbyEl = $("competitionLobby");
  const reportEl = $("competitionReport");
  const liveStageEl = $("livePlayStage");

  if (isComp && !r.competitionStarted) {
    if (liveStageEl) liveStageEl.classList.add("hidden");
    if (reportEl) reportEl.classList.add("hidden");
    renderCompetitionLobby();
    return;
  }
  if (isComp && r.competitionFinished) {
    if (liveStageEl) liveStageEl.classList.add("hidden");
    if (lobbyEl) lobbyEl.classList.add("hidden");
    renderCompetitionReport();
    return;
  }

  if (lobbyEl) lobbyEl.classList.add("hidden");
  if (reportEl) reportEl.classList.add("hidden");
  if (liveStageEl) liveStageEl.classList.remove("hidden");
  if (isComp && !$("scoresDrawer").classList.contains("hidden")) {
    renderLeaderboardRows($("liveScoresList"), getCurrentCompetitionStats());
  }
  if (!r.deck.length) return;
  if (canControlRoom() && !isComp) renderRoomSliders();

  const q = r.deck[r.cardIdx];
  if (!q) return;
  markQuestionSeen(q.id);
  const turnPlayer = r.players[r.activePlayerIdx] || r.ownerName;
  const shownIdx = canControlRoom() ? r.cardIdx : (typeof r.displayCardIdx === "number" ? r.displayCardIdx : r.cardIdx);
  const shownLen = canControlRoom() ? r.deck.length : (r.displayDeckLength || r.deck.length);

  if (isComp) {
    $("playStyleText").textContent = t("compRoundBadge")
      .replace("{cur}", String(shownIdx + 1))
      .replace("{total}", String(shownLen));
    $("cardCounterText").textContent = `${shownIdx + 1} ${t("cardOf")} ${shownLen}`;
  } else {
    const cardMode = state.engine.resolveCardPlayStyle(q, r.cfg.playStyle);
    if (cardMode === "hot_seat") {
      $("playStyleText").textContent = `${t("hotSeatBadge")} ${turnPlayer}`;
    } else {
      const startNote = r.players.length > 1
        ? (state.lang === "ar"
            ? ` · ${t("startsBadge")} ${turnPlayer}`
            : ` · ${turnPlayer} ${t("startsBadge")}`)
        : "";
      $("playStyleText").textContent = `${t("everyoneAnswersBadge")}${startNote}`;
    }
    $("cardCounterText").textContent = `${shownIdx + 1} ${t("cardOf")} ${shownLen}`;
  }

  // Resolve authoritative presentation mode ("standard" | "dynamic" | "choice_predict")
  const hasChoiceCap = Boolean(q.has_choice_predict && (isComp || (r.cfg?.playerNamesMode !== false && r.players.length >= 2)));
  const reqNames = dynamicRequiredCount(q.dynamic_mode);
  const hasDynCap = Boolean(!isComp && reqNames > 0 && r.cfg?.playerNamesMode !== false && r.players.length >= q.min_players);

  let renderMode = isComp ? "choice_predict" : (r.activeRenderMode || "standard");
  if (!isComp) {
    if (renderMode === "choice_predict" && !hasChoiceCap) renderMode = hasDynCap ? "dynamic" : "standard";
    if (renderMode === "dynamic" && !hasDynCap) renderMode = hasChoiceCap ? "choice_predict" : "standard";
    if (canControlRoom() && renderMode === "standard" && (hasChoiceCap || hasDynCap)) {
      renderMode = resolveCardRenderMode(q, r.cfg, r.players.length, r.cfg?.seed || 42, r.cardIdx);
    }
  }
  r.activeRenderMode = renderMode;

  let activeDynNames = [];
  if (isComp && r.competitionTargets[r.cardIdx]) {
    activeDynNames = [r.competitionTargets[r.cardIdx]];
    r.activeCardNames = activeDynNames;
  } else if (renderMode === "choice_predict") {
    if (Array.isArray(r.activeCardNames) && r.activeCardNames.length === 1 && (!canControlRoom() || r.players.includes(r.activeCardNames[0]))) {
      activeDynNames = r.activeCardNames;
    } else {
      activeDynNames = pickCardPlayerNames(r.players, r.cfg?.seed || 42, q.id, 1, r.cardIdx);
      r.activeCardNames = activeDynNames;
    }
  } else if (renderMode === "dynamic" && hasDynCap) {
    if (Array.isArray(r.activeCardNames) && r.activeCardNames.length === reqNames && (!canControlRoom() || r.activeCardNames.every((n) => r.players.includes(n)))) {
      activeDynNames = r.activeCardNames;
    } else {
      activeDynNames = pickCardPlayerNames(r.players, r.cfg?.seed || 42, q.id, reqNames, r.cardIdx);
      r.activeCardNames = activeDynNames;
    }
  } else {
    r.activeCardNames = [];
  }

  // Badges
  const badgesEl = $("cardBadges");
  badgesEl.innerHTML = "";
  const tierMeta = BOUNDARY_META[q.tierLevel - 1];
  const catMeta = CATEGORY_LABELS[q.primary_category];
  const mechMeta = MECHANIC_LABELS[q.answer_mechanic];

  const addTag = (txt, cls = "meta-tag") => {
    const span = document.createElement("span");
    span.className = cls;
    span.textContent = txt;
    badgesEl.appendChild(span);
  };

  if (tierMeta) addTag(ml(tierMeta), "meta-tag tier");
  if (renderMode === "choice_predict" && activeDynNames.length > 0) {
    addTag(t("dynBadgeChoicePredict"), "meta-tag choice");
  } else if (renderMode === "dynamic" && q.dynamic_mode && activeDynNames.length > 0) {
    const dKey =
      q.dynamic_mode === "predict1"
        ? "dynBadgePredict1"
        : q.dynamic_mode === "rank3"
          ? "dynBadgeRank3"
          : q.dynamic_mode === "spotlight2"
            ? "dynBadgeSpotlight2"
            : "dynBadgeVs2";
    addTag(t(dKey), "meta-tag dyn");
  }
  if (catMeta) addTag(`${catMeta.icon} ${ml(catMeta)}`);
  if (mechMeta) addTag(ml(mechMeta));
  addTag(state.lang === "ar" ? `${q.est_discussion_mins} د` : `${q.est_discussion_mins}m`);
  if (q.is_theme_sprinkle) {
    for (const th of q.theme_flavors) {
      if (THEME_LABELS[th]) {
        const tm = THEME_LABELS[th];
        addTag(`${tm.icon} ${ml(tm)}`);
      }
    }
  }

  // Question & Peek (rendered safely via DOM nodes so player names never inject HTML!)
  const renderCardTemplate = (el, templateText, names) => {
    el.textContent = "";
    if (!names || names.length === 0) {
      el.textContent = templateText;
      return;
    }
    const parts = String(templateText).split(/(\{p[123]\})/g);
    for (let i = 0; i < parts.length; i++) {
      const part = parts[i];
      const m = part.match(/^\{p([123])\}$/);
      if (m) {
        const nameVal = names[Number(m[1]) - 1] || part;
        const nextRaw = i + 1 < parts.length ? parts[i + 1] : "";
        const tightMatch = nextRaw.match(/^\s*(['’]s\b|[,،.?!؟:;؛)])/);
        const pill = document.createElement("span");
        pill.className = `player-name-pill${tightMatch ? " has-tight-after" : ""}`;
        pill.textContent = nameVal;
        if (tightMatch) {
          const cluster = document.createElement("span");
          cluster.className = "player-name-cluster";
          cluster.appendChild(pill);
          cluster.appendChild(document.createTextNode(tightMatch[1]));
          el.appendChild(cluster);
          parts[i + 1] = nextRaw.slice(tightMatch[0].length);
        } else {
          el.appendChild(pill);
        }
      } else if (part) {
        el.appendChild(document.createTextNode(part));
      }
    }
  };

  const peekLang = state.lang === "en" ? "ar" : "en";
  const primaryTemplate =
    renderMode === "choice_predict" && activeDynNames.length > 0
      ? qField(q, "choice_prompt", state.lang)
      : renderMode === "dynamic" && activeDynNames.length > 0
        ? qField(q, "dynamic_text", state.lang)
        : qField(q, "text", state.lang);
  const secondaryTemplate =
    renderMode === "choice_predict" && activeDynNames.length > 0
      ? qField(q, "choice_prompt", peekLang)
      : renderMode === "dynamic" && activeDynNames.length > 0
        ? qField(q, "dynamic_text", peekLang)
        : qField(q, "text", peekLang);

  renderCardTemplate($("cardQuestionText"), primaryTemplate, activeDynNames);
  const peekEl = $("cardPeekText");
  if (r.peekOtherLang) {
    renderCardTemplate(peekEl, secondaryTemplate, activeDynNames);
    peekEl.dir = peekLang === "ar" ? "rtl" : "ltr";
    peekEl.classList.remove("hidden");
  } else {
    peekEl.classList.add("hidden");
  }
  $("peekLangBtn").classList.toggle("active", r.peekOtherLang);

  // Interactive Guess-My-Choice stage (secret voting + simultaneous auto-reveal)
  renderChoiceStage(q, renderMode, activeDynNames);

  // Follow-up & Twist & Card DNA
  const fuText = qField(q, "follow_up", state.lang);
  const twText = qField(q, "twist_variant", state.lang);
  $("toggleFollowUpBtn").classList.toggle("hidden", !fuText);
  $("toggleTwistBtn").classList.toggle("hidden", !twText);
  $("toggleFollowUpBtn").classList.toggle("active", r.showFollowUp);
  $("toggleTwistBtn").classList.toggle("active", r.showTwist);
  $("toggleDnaBtn").classList.toggle("active", r.showDna);

  const fuPanel = $("followUpPanel");
  if (r.showFollowUp && fuText) {
    fuPanel.textContent = fuText;
    fuPanel.classList.remove("hidden");
  } else fuPanel.classList.add("hidden");

  const twPanel = $("twistPanel");
  if (r.showTwist && twText) {
    twPanel.textContent = twText;
    twPanel.classList.remove("hidden");
  } else twPanel.classList.add("hidden");

  const dnaPanel = $("dnaPanel");
  if (r.showDna) {
    const scoreCells = SLIDER_META.map((m) => {
      const lbl = ml(m);
      return `<div><strong>${lbl}:</strong> ${q.scores[m.idx]}</div>`;
    }).join("");
    const taxKey = state.lang === "ar" ? "label_ar" : state.lang === "nl_a2" ? "label_nl_a2" : state.lang === "nl" ? "label_nl" : "label_en";
    const vibes = q.vibe_tags.map((v) => state.taxonomy[v]?.[taxKey] || state.taxonomy[v]?.label_en || v).join(" · ");
    const tagHeading = state.lang === "ar" ? "الوسوم:" : (state.lang === "nl" || state.lang === "nl_a2") ? "Tags:" : "Vibe Tags:";
    dnaPanel.innerHTML = `
      <div><strong>${tagHeading}</strong> ${vibes} · Q=${q.quality_score}</div>
      <div class="dna-grid">${scoreCells}</div>
    `;
    dnaPanel.classList.remove("hidden");
  } else dnaPanel.classList.add("hidden");

  // Vote states
  const existingVote = state.feedback.getVoteFor(q.id, r.code, r.myName);
  $("voteUpBtn").classList.toggle("active", existingVote?.vote === "up");
  $("voteDownBtn").classList.toggle("active", existingVote?.vote === "down");
  $("voteSkipBtn").classList.toggle("active", existingVote?.vote === "skip");

  const reasonBar = $("dislikeReasonBar");
  if (r.showDislikeReasons) {
    reasonBar.classList.remove("hidden");
    const chips = $("dislikeReasonChips");
    chips.innerHTML = "";
    for (const dr of DISLIKE_REASONS) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = `chip ${existingVote?.reason === dr.id ? "active" : ""}`;
      b.textContent = ml(dr);
      b.addEventListener("click", () => {
        recordCardVote("down", dr.id);
        r.showDislikeReasons = false;
        if (canControlRoom()) advanceCard(1);
        else renderRoomView();
      });
      chips.appendChild(b);
    }
  } else {
    reasonBar.classList.add("hidden");
  }

  $("prevCardBtn").disabled = r.cardIdx <= 0;
  if (isComp && r.cardIdx >= r.deck.length - 1) {
    $("nextCardBtn").textContent = t("viewFinalReportBtn");
  } else {
    $("nextCardBtn").textContent = t("nextCardBtn");
  }
}

function advanceCard(delta = 1) {
  const r = state.room;
  if (!r.active || !r.deck.length || !canControlRoom()) return;
  if (isCompetitionMode()) {
    if (!r.competitionStarted || r.competitionFinished) return;
    if (delta > 0 && r.cardIdx >= r.deck.length - 1) {
      finishCompetitionRound();
      return;
    }
    const nextComp = Math.max(0, Math.min(r.deck.length - 1, r.cardIdx + delta));
    r.cardIdx = nextComp;
    r.displayCardIdx = nextComp;
    r.displayDeckLength = r.deck.length;
    const nc = r.deck[r.cardIdx];
    if (nc?.id) markQuestionSeen(nc.id);
    prepareCardPresentation(nc, r.cardIdx);
    r.showFollowUp = false;
    r.showTwist = false;
    r.showDna = false;
    r.showDislikeReasons = false;
    saveActiveSession();
    if (r.isHost) roomSync.broadcastState(getRoomSnapshot());
    renderRoomView();
    return;
  }
  let next = Math.max(0, r.cardIdx + delta);

  // Endless fresh deck: auto-append 40 unseen cards when approaching the end of the deck
  if (delta > 0 && next >= r.deck.length - 5 && state.engine) {
    const existingIds = new Set(r.deck.map((q) => q.id));
    const excludeIds = new Set([...state.seenIds, ...existingIds]);
    const extraCfg = { ...r.cfg, seed: cryptoSeed() };
    const extra = state.engine.buildDeck(extraCfg, {
      deckSize: 40,
      excludeIds,
      deprioritizedIds: state.feedback.getDislikedOrSkippedSet(),
      playerCount: r.players.length,
    }).filter((q) => !existingIds.has(q.id));
    if (extra.length > 0) {
      r.deck.push(...extra);
    }
  }

  next = Math.max(0, Math.min(r.deck.length - 1, next));
  r.cardIdx = next;
  if (canControlRoom()) {
    r.displayCardIdx = r.cardIdx;
    r.displayDeckLength = r.deck.length;
  }
  const nextCard = r.deck[r.cardIdx];
  if (nextCard?.id) markQuestionSeen(nextCard.id);
  prepareCardPresentation(nextCard, r.cardIdx);
  if (delta > 0 && r.players.length > 1) {
    r.activePlayerIdx = (r.activePlayerIdx + 1) % r.players.length;
  }
  r.showFollowUp = false;
  r.showTwist = false;
  r.showDna = false;
  r.showDislikeReasons = false;
  saveActiveSession();
  if (r.isHost) roomSync.broadcastState(getRoomSnapshot());
  renderRoomView();
}

function renderChoiceStage(q, renderMode, activeDynNames) {
  const stage = $("choiceStage");
  if (!stage) return;
  const r = state.room;
  if (renderMode !== "choice_predict" || !q.has_choice_predict || !activeDynNames.length) {
    stage.classList.add("hidden");
    return;
  }
  stage.classList.remove("hidden");

  const targetName = activeDynNames[0];
  const targetKey = normalizePlayerKey(targetName);
  const cardKey = getCardKey(q, r.cardIdx);
  const votesMap = r.choiceVotesByCard[cardKey] || {};
  const isAdmin = canControlRoom();

  const localPlayers = (Array.isArray(r.playerMeta) ? r.playerMeta : [])
    .filter((m) => m.isLocal)
    .map((m) => m.name);
  const selectableVoters = isAdmin && localPlayers.length > 0
    ? [r.myName, ...localPlayers.filter((n) => n !== r.myName)]
    : [r.myName];
  if (!selectableVoters.includes(r.localVotingAs)) r.localVotingAs = r.myName;
  const activeVoterName = selectableVoters.length > 1 ? r.localVotingAs : r.myName;
  const activeVoterKey = normalizePlayerKey(activeVoterName);

  // Count ALL room players (including local players controlled via "Vote as:") so
  // numerator & denominator always match the displayed chips and never prematurely auto-reveal.
  const expectedVoters = r.players;
  const allExpectedVoted = expectedVoters.length >= 2 && expectedVoters.every((n) => Boolean(votesMap[normalizePlayerKey(n)]));
  const compRevealed = isCompetitionMode() && (r.competitionRevealedKeys || []).includes(cardKey);
  const isRevealed = r.choiceRevealedCardKey === cardKey || compRevealed || allExpectedVoted;

  if (isRevealed && isCompetitionMode()) {
    if (!Array.isArray(r.competitionRevealedKeys)) r.competitionRevealedKeys = [];
    if (!r.competitionRevealedKeys.includes(cardKey)) {
      r.competitionRevealedKeys.push(cardKey);
      if (r.isHost) {
        saveActiveSession();
        roomSync.broadcastState(getRoomSnapshot());
      }
    }
    if (!$("scoresDrawer").classList.contains("hidden")) {
      renderLeaderboardRows($("liveScoresList"), getCurrentCompetitionStats());
    }
  }

  const banner = $("choiceBanner");
  const isTargetSelf = activeVoterKey === targetKey;
  banner.className = `choice-banner ${isTargetSelf ? "is-target" : ""}`;
  banner.textContent = (isTargetSelf ? t("choiceBannerTarget") : t("choiceBannerGuesser")).replace("{name}", targetName);

  const actorBar = $("choiceLocalActorBar");
  actorBar.textContent = "";
  if (isAdmin && selectableVoters.length > 1) {
    actorBar.classList.remove("hidden");
    const lbl = document.createElement("span");
    lbl.className = "muted tiny-text";
    lbl.textContent = t("choiceVoteAsLabel");
    actorBar.appendChild(lbl);
    for (const vName of selectableVoters) {
      const chip = document.createElement("button");
      chip.type = "button";
      const hasV = Boolean(votesMap[normalizePlayerKey(vName)]);
      chip.className = `tier-mini-btn ${vName === activeVoterName ? "active" : ""}`;
      chip.textContent = `${hasV ? "✅ " : ""}${vName}`;
      chip.addEventListener("click", () => {
        r.localVotingAs = vName;
        renderRoomView();
      });
      actorBar.appendChild(chip);
    }
  } else {
    actorBar.classList.add("hidden");
  }

  const peekLang = state.lang === "en" ? "ar" : "en";
  const options = qField(q, "choice_options", state.lang);
  const altOptions = qField(q, "choice_options", peekLang);
  const letters = state.lang === "ar" ? ["أ", "ب", "ج", "د", "هـ"] : ["A", "B", "C", "D", "E"];
  const myChoiceIdx = votesMap[activeVoterKey]?.choiceIdx;
  const targetChoiceIdx = votesMap[targetKey]?.choiceIdx;

  const optWrap = $("choiceOptionsList");
  optWrap.textContent = "";
  options.forEach((optText, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    const classes = ["choice-option-btn"];
    if (myChoiceIdx === idx) classes.push("selected");
    if (isRevealed && targetChoiceIdx === idx) classes.push("revealed-truth");
    btn.className = classes.join(" ");
    btn.disabled = isRevealed;

    const badge = document.createElement("span");
    badge.className = "choice-letter";
    badge.textContent = letters[idx] || String(idx + 1);
    const txtWrap = document.createElement("span");
    txtWrap.className = "choice-opt-text";
    const mainTxt = document.createElement("span");
    mainTxt.textContent = optText;
    txtWrap.appendChild(mainTxt);
    if (r.peekOtherLang && altOptions[idx]) {
      const peekSub = document.createElement("span");
      peekSub.className = "choice-opt-peek";
      peekSub.dir = peekLang === "ar" ? "rtl" : "ltr";
      peekSub.textContent = altOptions[idx];
      txtWrap.appendChild(peekSub);
    }
    btn.appendChild(badge);
    btn.appendChild(txtWrap);

    btn.addEventListener("click", async () => {
      if (isRevealed) return;
      if (!r.choiceVotesByCard[cardKey]) r.choiceVotesByCard[cardKey] = {};
      r.choiceVotesByCard[cardKey][activeVoterKey] = {
        playerName: activeVoterName,
        playerKey: activeVoterKey,
        choiceIdx: idx,
      };
      renderRoomView();
      await roomSync.submitChoiceVote({ cardKey, playerName: activeVoterName, choiceIdx: idx });
    });
    optWrap.appendChild(btn);
  });

  const doneCount = expectedVoters.filter((n) => Boolean(votesMap[normalizePlayerKey(n)])).length;
  $("choiceProgressText").textContent = t("choiceLockedProgress")
    .replace("{done}", String(doneCount))
    .replace("{total}", String(expectedVoters.length));

  const chipsWrap = $("choiceVoterChips");
  chipsWrap.textContent = "";
  for (const pName of r.players) {
    const locked = Boolean(votesMap[normalizePlayerKey(pName)]);
    const sp = document.createElement("span");
    sp.className = `voter-chip ${locked ? "locked" : ""}`;
    sp.textContent = `${locked ? "✅" : "⏳"} ${pName}`;
    chipsWrap.appendChild(sp);
  }

  const revealBtn = $("choiceRevealBtn");
  revealBtn.textContent = t("choiceRevealBtn");
  revealBtn.classList.toggle("hidden", !isAdmin || isRevealed);

  const revealPanel = $("choiceRevealPanel");
  revealPanel.textContent = "";
  if (isRevealed) {
    revealPanel.classList.remove("hidden");
    const truthLine = document.createElement("div");
    truthLine.className = "reveal-truth-line";
    if (typeof targetChoiceIdx === "number" && options[targetChoiceIdx]) {
      truthLine.textContent = `${t("choiceTruthHeader").replace("{name}", targetName)} «${options[targetChoiceIdx]}»`;
    } else {
      truthLine.textContent = t("choiceTruthMissing").replace("{name}", targetName);
    }
    revealPanel.appendChild(truthLine);

    const listEl = document.createElement("div");
    listEl.className = "reveal-results-list";
    let hits = 0;
    let guesserTotal = 0;
    for (const pName of r.players) {
      const pk = normalizePlayerKey(pName);
      if (pk === targetKey) continue;
      const pv = votesMap[pk];
      if (!pv) continue;
      guesserTotal++;
      const isHit = typeof targetChoiceIdx === "number" && pv.choiceIdx === targetChoiceIdx;
      if (isHit) hits++;
      const row = document.createElement("div");
      row.className = `reveal-row ${typeof targetChoiceIdx === "number" ? (isHit ? "hit" : "miss") : ""}`;
      const left = document.createElement("span");
      left.textContent = pName;
      const right = document.createElement("span");
      const pickedTxt = options[pv.choiceIdx] || "";
      right.textContent = typeof targetChoiceIdx === "number"
        ? (isHit ? (isCompetitionMode() ? t("choiceHitPlusOne") : t("choiceHitTag")) : `${t("choiceMissTag")} ${pickedTxt}`)
        : pickedTxt;
      row.appendChild(left);
      row.appendChild(right);
      listEl.appendChild(row);
    }
    revealPanel.appendChild(listEl);

    if (typeof targetChoiceIdx === "number" && guesserTotal > 0) {
      const sum = document.createElement("span");
      sum.className = "reveal-summary-pill";
      sum.textContent = t("choiceAccuracySummary")
        .replace("{hits}", String(hits))
        .replace("{total}", String(guesserTotal))
        .replace("{name}", targetName);
      revealPanel.appendChild(sum);
    }
  } else {
    revealPanel.classList.add("hidden");
  }
}

function recordCardVote(vote, reason = "") {
  const r = state.room;
  const q = r.deck[r.cardIdx];
  if (!q) return;

  const entry = state.feedback.record({
    question: q,
    vote,
    reason,
    lang: state.lang,
    roomCode: r.code,
    preset: r.cfg?.presetId || "",
    playerName: r.myName,
  });
  if (!r.isHost) roomSync.sendVoteToHost(entry);
  renderFeedbackBadge();

  if (vote === "down") {
    r.showDislikeReasons = true;
    showToast(t("feedbackSavedToast"));
    renderRoomView();
  } else if (vote === "skip") {
    showToast(t("feedbackSavedToast"));
    if (canControlRoom()) advanceCard(1);
    else renderRoomView();
  } else {
    r.showDislikeReasons = false;
    showToast(t("feedbackSavedToast"));
    renderRoomView();
  }
}

function renderFeedbackModal() {
  const stats = state.feedback.getStats();
  $("statUp").textContent = String(stats.up);
  $("statDown").textContent = String(stats.down);
  $("statSkip").textContent = String(stats.skip);
  $("statTotal").textContent = String(stats.total);

  const list = $("feedbackList");
  list.innerHTML = "";
  if (state.feedback.events.length === 0) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = t("emptyFeedback");
    list.appendChild(p);
    return;
  }

  for (const ev of state.feedback.events.slice(0, 60)) {
    const row = document.createElement("div");
    row.className = "feedback-row";
    const icon = ev.vote === "up" ? "👍" : ev.vote === "down" ? "👎" : "⏭️";
    const qObj = state.engine?.byId.get(ev.question_id);
    const text = (qObj && qField(qObj, "text", state.lang)) || (state.lang === "ar" && ev.text_ar ? ev.text_ar : ev.text_en || ev.question_id);
    const tierObj = BOUNDARY_META.find((b) => b.id === ev.boundary_tier);
    const tierLabel = tierObj ? ml(tierObj) : (ev.boundary_tier || "");
    const reasonObj = ev.reason ? DISLIKE_REASONS.find((d) => d.id === ev.reason) : null;
    const reasonLabel = reasonObj ? ml(reasonObj) : (ev.reason || "");

    const left = document.createElement("div");
    const qLine = document.createElement("div");
    qLine.textContent = text;
    const metaLine = document.createElement("div");
    metaLine.className = "muted tiny-text";
    const bits = [];
    if (tierLabel) bits.push(tierLabel);
    bits.push(ev.room_code || "local");
    metaLine.textContent = bits.join(" · ");
    if (reasonLabel) {
      metaLine.appendChild(document.createTextNode(" · "));
      const em = document.createElement("em");
      em.textContent = reasonLabel;
      metaLine.appendChild(em);
    }
    left.appendChild(qLine);
    left.appendChild(metaLine);

    const right = document.createElement("strong");
    right.textContent = icon;
    row.appendChild(left);
    row.appendChild(right);
    list.appendChild(row);
  }
}

function bindEvents() {
  $("brandBtn").addEventListener("click", () => {
    if (state.room.active) {
      saveActiveSession();
      roomSync.destroy();
      state.room.active = false;
      state.leaveConfirmPending = false;
      state.resumeDismissed = false;
      try {
        window.history.replaceState(null, "", window.location.pathname);
      } catch {}
      showToast(t("roomSavedToast"));
    }
    switchView("home");
  });

  const resumeBtn = $("resumeRoomBtn");
  if (resumeBtn) {
    resumeBtn.addEventListener("click", async () => {
      const saved = loadActiveSession();
      if (!saved) {
        renderHomeResumeBanner();
        return;
      }
      await attemptResumeSession(saved);
    });
  }
  const dismissResumeBtn = $("dismissResumeBtn");
  if (dismissResumeBtn) {
    dismissResumeBtn.addEventListener("click", () => {
      state.resumeDismissed = true;
      clearActiveSession(false);
      $("resumeRoomBanner").classList.add("hidden");
    });
  }

  $("langToggleBtn").addEventListener("click", (e) => {
    e.stopPropagation();
    const menu = $("langMenu");
    if (!menu) return;
    const willOpen = menu.classList.contains("hidden");
    if (willOpen) {
      renderLangMenu();
      menu.classList.remove("hidden");
      $("langToggleBtn").setAttribute("aria-expanded", "true");
    } else {
      closeLangMenu();
    }
  });
  document.addEventListener("click", (e) => {
    const wrap = $("langMenuWrap");
    if (wrap && !wrap.contains(e.target)) closeLangMenu();
  });

  $("goCreateBtn").addEventListener("click", () => switchView("create"));
  $("createBackBtn").addEventListener("click", () => switchView("home"));
  $("goJoinBtn").addEventListener("click", () => switchView("join"));
  $("joinBackBtn").addEventListener("click", () => switchView("home"));

  $("hostNameInput").addEventListener("input", (e) => {
    state.createCfg.hostName = e.target.value;
    $("createErrorBox").classList.add("hidden");
  });
  $("roomNameInput").addEventListener("input", (e) => {
    state.createCfg.roomName = e.target.value;
  });

  $("startRoomBtn").addEventListener("click", () => {
    const hostName = (state.createCfg.hostName || "").trim();
    if (!hostName) {
      $("createErrorBox").textContent = t("nameRequiredError");
      $("createErrorBox").classList.remove("hidden");
      $("hostNameInput").scrollIntoView({ behavior: "smooth", block: "center" });
      setTimeout(() => $("hostNameInput").focus({ preventScroll: true }), 180);
      return;
    }
    savePlayerName(hostName);
    if (state.createCfg.selectedTiers.includes(5)) {
      renderStaticI18n();
      $("tier5ConfirmModal").classList.remove("hidden");
      return;
    }
    launchHostRoom(state.createCfg);
  });

  $("tier5ConfirmGoBtn").addEventListener("click", () => {
    $("tier5ConfirmModal").classList.add("hidden");
    launchHostRoom(state.createCfg);
  });

  $("tier5DropGoBtn").addEventListener("click", () => {
    $("tier5ConfirmModal").classList.add("hidden");
    const dropped = state.createCfg.selectedTiers.filter((x) => x !== 5);
    state.createCfg.selectedTiers = dropped.length ? dropped : [1, 2, 3];
    if (state.engine.countMatches(state.createCfg) === 0) {
      renderCreateView();
      return;
    }
    launchHostRoom(state.createCfg);
  });

  $("advancedToggleBtn").addEventListener("click", () => {
    state.advancedOpen = !state.advancedOpen;
    $("advancedToggleBtn").setAttribute("aria-expanded", String(state.advancedOpen));
    $("advancedSetupPanel").classList.toggle("hidden", !state.advancedOpen);
  });

  $("resetSlidersBtn").addEventListener("click", () => {
    const preset = PRESETS.find((p) => p.id === state.createCfg.presetId) || PRESETS[0];
    state.createCfg.sliders = [...preset.sliders];
    renderCreateView();
    showToast(t("slidersResetToast"));
  });

  $("joinCodeInput").addEventListener("input", (e) => {
    e.target.value = e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, "");
  });

  $("tier5ConfirmModal").addEventListener("click", (e) => {
    if (e.target === $("tier5ConfirmModal")) $("tier5ConfirmModal").classList.add("hidden");
  });
  if ($("tier5CloseBtn")) {
    $("tier5CloseBtn").addEventListener("click", () => $("tier5ConfirmModal").classList.add("hidden"));
  }
  if ($("tier5CancelBtn")) {
    $("tier5CancelBtn").addEventListener("click", () => $("tier5ConfirmModal").classList.add("hidden"));
  }

  $("joinCodeInput").addEventListener("input", () => $("joinErrorBox").classList.add("hidden"));
  $("joinNameInput").addEventListener("input", () => $("joinErrorBox").classList.add("hidden"));

  $("joinForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const code = ($("joinCodeInput").value || "").trim().toUpperCase();
    const name = ($("joinNameInput").value || "").trim();
    const errBox = $("joinErrorBox");
    errBox.classList.add("hidden");

    if (!code || !name) {
      errBox.textContent = t("joinFieldsRequiredError");
      errBox.classList.remove("hidden");
      (!code ? $("joinCodeInput") : $("joinNameInput")).focus();
      return;
    }

    const parsed = parseInviteFromURL();
    const cfg = (parsed.cfg && parsed.roomCode === code)
      ? parsed.cfg
      : { ...state.createCfg, hostName: "", roomName: `Room ${code}`, seed: [...code].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) };

    $("joinStatusMsg").classList.remove("hidden");
    $("joinSubmitBtn").disabled = true;

    const res = await roomSync.joinGuest(code, name, cfg.hostName);

    $("joinStatusMsg").classList.add("hidden");
    $("joinSubmitBtn").disabled = false;

    if (!res.ok) {
      errBox.textContent = res.reason === "ROOM_NOT_FOUND" ? t("roomNotFoundError") : t("duplicateNameError");
      errBox.classList.remove("hidden");
      if (res.reason === "ROOM_NOT_FOUND") {
        $("joinCodeInput").focus();
        $("joinCodeInput").select();
      } else {
        $("joinNameInput").focus();
        $("joinNameInput").select();
      }
      return;
    }

    savePlayerName(name);
    if (res.reclaimOwner && typeof roomSync.resumeHost === "function") {
      const hRes = await roomSync.resumeHost(code);
      if (hRes.ok) {
        const saved = loadActiveSession();
        openRoom({
          code,
          cfg: hRes.payload.cfg || cfg,
          myName: hRes.payload.hostName || name,
          isHost: true,
          initialPayload: hRes.payload,
          syncMode: "host_live",
          savedDeckIds: saved?.code === code ? saved.deckIds : null,
          skipHostStart: true,
        });
        showToast(t("reconnectedOwnerToast"));
        return;
      }
    }
    openRoom({
      code,
      cfg,
      myName: name,
      isHost: false,
      initialPayload: res.payload || null,
      syncMode: res.mode || "local",
    });
  });

  const shareInviteAction = async () => {
    const url = buildInviteURL(state.room.code, state.room.cfg);
    if (navigator.share) {
      try {
        await navigator.share({
          title: `AfterTen · ${state.room.code}`,
          text: `${state.room.ownerName} invited you to AfterTen! Code: ${state.room.code}`,
          url,
        });
        return;
      } catch (err) {
        if (err?.name === "AbortError") return;
      }
    }
    try {
      await navigator.clipboard.writeText(url);
      showToast(t("copiedToast"));
    } catch {
      showToast(url);
    }
  };

  $("copyInviteBtn").addEventListener("click", shareInviteAction);
  $("soloShareBtn").addEventListener("click", shareInviteAction);
  $("dismissInviteBtn").addEventListener("click", () => {
    state.room.inviteDismissed = true;
    $("soloInviteBanner").classList.add("hidden");
  });
  $("roomCodeBadge").addEventListener("click", async () => {
    if (!state.room.code) return;
    try {
      await navigator.clipboard.writeText(state.room.code);
      showToast(t("codeCopiedToast").replace("{code}", state.room.code));
    } catch {
      showToast(state.room.code);
    }
  });

  $("togglePlayersBtn").addEventListener("click", () => {
    $("playersDrawer").classList.toggle("hidden");
  });
  const createPnToggle = $("createPlayerNamesToggle");
  if (createPnToggle) {
    createPnToggle.addEventListener("click", () => {
      state.createCfg.playerNamesMode = state.createCfg.playerNamesMode === false;
      renderCreateView();
    });
  }
  const roomPnToggle = $("roomPlayerNamesToggle");
  if (roomPnToggle) {
    roomPnToggle.addEventListener("click", () => {
      if (!canControlRoom() || !state.room.cfg) return;
      state.room.cfg.playerNamesMode = state.room.cfg.playerNamesMode === false;
      recalibrateLiveDeck();
      renderRoomView();
    });
  }
  $("toggleSlidersBtn").addEventListener("click", () => {
    if (!canControlRoom() || isCompetitionMode()) return;
    $("slidersDrawer").classList.toggle("hidden");
  });
  if ($("toggleScoresBtn")) {
    $("toggleScoresBtn").addEventListener("click", () => {
      const dr = $("scoresDrawer");
      dr.classList.toggle("hidden");
      if (!dr.classList.contains("hidden")) {
        renderLeaderboardRows($("liveScoresList"), getCurrentCompetitionStats());
      }
    });
  }
  if ($("endCompetitionEarlyBtn")) {
    $("endCompetitionEarlyBtn").addEventListener("click", finishCompetitionRound);
  }
  if ($("compLobbyShareBtn")) {
    $("compLobbyShareBtn").addEventListener("click", shareInviteAction);
  }
  if ($("compStartBtn")) {
    $("compStartBtn").addEventListener("click", () => startCompetitionRound({ isReplay: false }));
  }
  if ($("compLobbyAddForm")) {
    $("compLobbyAddForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!canControlRoom()) return;
      const name = ($("compLobbyAddInput").value || "").trim();
      if (!name) return;
      if (state.room.players.some((p) => p.trim().toLowerCase() === name.toLowerCase())) {
        showToast(t("duplicateLocalPlayerToast"));
        return;
      }
      if (typeof roomSync.addLocalPlayer === "function" && state.room.isHost) {
        const res = await roomSync.addLocalPlayer(name);
        if (!res.ok && res.reason === "NAME_TAKEN") {
          showToast(t("duplicateLocalPlayerToast"));
          return;
        }
      }
      if (!state.room.players.some((p) => p.trim().toLowerCase() === name.toLowerCase())) {
        state.room.players.push(name);
        if (!Array.isArray(state.room.playerMeta)) state.room.playerMeta = [];
        state.room.playerMeta.push({ name, nameKey: normalizePlayerKey(name), isOwner: false, isLocal: true });
      }
      $("compLobbyAddInput").value = "";
      renderRoomView();
    });
  }
  if ($("compCopyResultsBtn")) {
    $("compCopyResultsBtn").addEventListener("click", async () => {
      const txt = formatCompetitionShareText({
        stats: getCurrentCompetitionStats(),
        roomCode: state.room.code,
        lang: state.lang,
      });
      try {
        await navigator.clipboard.writeText(txt);
        showToast(t("compCopiedResultsToast"));
      } catch {
        showToast(txt.slice(0, 120));
      }
    });
  }
  if ($("compPlayAgainBtn")) {
    $("compPlayAgainBtn").addEventListener("click", () => startCompetitionRound({ isReplay: true }));
  }
  if ($("compSwitchHangoutBtn")) {
    $("compSwitchHangoutBtn").addEventListener("click", () => {
      if (!canControlRoom()) return;
      const r = state.room;
      r.cfg = { ...r.cfg, roomMode: "hangout", seed: cryptoSeed() };
      r.competitionStarted = false;
      r.competitionFinished = false;
      r.deck = state.engine.buildDeck(r.cfg, {
        deckSize: 60,
        excludeIds: state.seenIds,
        deprioritizedIds: state.feedback.getDislikedOrSkippedSet(),
        playerCount: r.players.length,
      });
      r.cardIdx = 0;
      r.displayCardIdx = 0;
      r.displayDeckLength = r.deck.length;
      prepareCardPresentation(r.deck[0], 0);
      saveActiveSession();
      if (r.isHost) {
        window.history.replaceState(null, "", buildInviteURL(r.code, r.cfg));
        roomSync.broadcastState(getRoomSnapshot());
      }
      renderRoomView();
    });
  }
  $("leaveRoomBtn").addEventListener("click", () => {
    if (state.room.isHost && state.room.players.length > 1 && !state.leaveConfirmPending) {
      state.leaveConfirmPending = true;
      renderStaticI18n();
      clearTimeout(state._leaveTimer);
      state._leaveTimer = setTimeout(() => {
        state.leaveConfirmPending = false;
        renderStaticI18n();
      }, 4000);
      return;
    }
    clearTimeout(state._leaveTimer);
    state.leaveConfirmPending = false;
    roomSync.destroy();
    state.room.active = false;
    clearActiveSession(true);
    switchView("home");
  });

  $("guestSwitchLocalBtn").addEventListener("click", () => {
    state.room.localOverride = true;
    renderRoomView();
  });

  $("addPlayerForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!canControlRoom()) return;
    const name = ($("addPlayerInput").value || "").trim();
    if (!name) return;
    const dup = state.room.players.some((p) => p.trim().toLowerCase() === name.toLowerCase());
    if (dup) {
      showToast(t("duplicateLocalPlayerToast"));
      return;
    }
    if (typeof roomSync.addLocalPlayer === "function" && state.room.isHost) {
      const res = await roomSync.addLocalPlayer(name);
      if (!res.ok && res.reason === "NAME_TAKEN") {
        showToast(t("duplicateLocalPlayerToast"));
        return;
      }
    }
    const prevCount = state.room.players.length;
    if (!state.room.players.some((p) => p.trim().toLowerCase() === name.toLowerCase())) {
      state.room.players.push(name);
      if (!Array.isArray(state.room.playerMeta)) state.room.playerMeta = [];
      state.room.playerMeta.push({ name, nameKey: normalizePlayerKey(name), isOwner: false, isLocal: true });
    }
    $("addPlayerInput").value = "";
    renderRoomPlayers();
    if (
      canControlRoom() &&
      state.room.cfg?.playerNamesMode !== false &&
      ((prevCount < 2 && state.room.players.length >= 2) || (prevCount < 3 && state.room.players.length >= 3) || (prevCount < 4 && state.room.players.length >= 4))
    ) {
      recalibrateLiveDeck();
    } else if (state.room.isHost && !roomSync.isCloud) {
      roomSync.broadcastState(getRoomSnapshot());
    }
  });

  $("peekLangBtn").addEventListener("click", () => {
    state.room.peekOtherLang = !state.room.peekOtherLang;
    renderRoomView();
  });
  const revealBtn = $("choiceRevealBtn");
  if (revealBtn) {
    revealBtn.addEventListener("click", () => {
      if (!canControlRoom()) return;
      const q = state.room.deck[state.room.cardIdx];
      state.room.choiceRevealedCardKey = getCardKey(q, state.room.cardIdx);
      saveActiveSession();
      if (state.room.isHost) roomSync.broadcastState(getRoomSnapshot());
      renderRoomView();
    });
  }
  $("toggleFollowUpBtn").addEventListener("click", () => {
    state.room.showFollowUp = !state.room.showFollowUp;
    saveActiveSession();
    if (state.room.isHost) roomSync.broadcastState(getRoomSnapshot());
    renderRoomView();
  });
  $("toggleTwistBtn").addEventListener("click", () => {
    state.room.showTwist = !state.room.showTwist;
    saveActiveSession();
    if (state.room.isHost) roomSync.broadcastState(getRoomSnapshot());
    renderRoomView();
  });
  $("toggleDnaBtn").addEventListener("click", () => {
    state.room.showDna = !state.room.showDna;
    renderRoomView();
  });

  $("voteUpBtn").addEventListener("click", () => recordCardVote("up"));
  $("voteDownBtn").addEventListener("click", () => recordCardVote("down"));
  $("voteSkipBtn").addEventListener("click", () => recordCardVote("skip"));
  $("nextCardBtn").addEventListener("click", () => advanceCard(1));
  $("prevCardBtn").addEventListener("click", () => advanceCard(-1));

  // Feedback Modal
  $("openFeedbackBtn").addEventListener("click", async () => {
    state.clearConfirmPending = false;
    renderStaticI18n();
    renderFeedbackModal();
    $("feedbackModal").classList.remove("hidden");
    const loaded = await state.feedback.loadCloudFeedback(state.room.active ? state.room.code : "");
    if (loaded) {
      renderFeedbackBadge();
      renderFeedbackModal();
    }
  });
  $("closeFeedbackBtn").addEventListener("click", () => $("feedbackModal").classList.add("hidden"));
  $("feedbackModal").addEventListener("click", (e) => {
    if (e.target === $("feedbackModal")) $("feedbackModal").classList.add("hidden");
  });
  $("submitGithubBtn").addEventListener("click", () => state.feedback.openGithubIssue());
  $("exportJsonBtn").addEventListener("click", () => state.feedback.downloadJSON());
  $("exportCsvBtn").addEventListener("click", () => state.feedback.downloadCSV());
  $("clearFeedbackBtn").addEventListener("click", () => {
    if (!state.clearConfirmPending) {
      state.clearConfirmPending = true;
      renderStaticI18n();
      return;
    }
    state.feedback.clear();
    clearSeenHistory();
    state.clearConfirmPending = false;
    renderStaticI18n();
    renderFeedbackBadge();
    renderFeedbackModal();
    if (state.room.active) renderRoomView();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if ($("langMenu") && !$("langMenu").classList.contains("hidden")) {
        closeLangMenu();
        return;
      }
      if (!$("tier5ConfirmModal").classList.contains("hidden")) {
        $("tier5ConfirmModal").classList.add("hidden");
        return;
      }
      if (!$("feedbackModal").classList.contains("hidden")) {
        $("feedbackModal").classList.add("hidden");
        return;
      }
    }
    if (state.view !== "room") return;
    if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) return;
    if (e.key === "ArrowRight") advanceCard(state.lang === "ar" ? -1 : 1);
    else if (e.key === "ArrowLeft") advanceCard(state.lang === "ar" ? 1 : -1);
    else if (e.key.toLowerCase() === "u") recordCardVote("up");
    else if (e.key.toLowerCase() === "d") recordCardVote("down");
    else if (e.key.toLowerCase() === "s") recordCardVote("skip");
    else if (e.key.toLowerCase() === "l") {
      state.room.peekOtherLang = !state.room.peekOtherLang;
      renderRoomView();
    }
  });
}

async function attemptResumeSession(saved) {
  if (!saved || !saved.code) return false;
  if (saved.isHost && typeof roomSync.resumeHost === "function") {
    const hRes = await roomSync.resumeHost(saved.code);
    if (hRes.ok) {
      openRoom({
        code: saved.code,
        cfg: hRes.payload.cfg || saved.cfg,
        myName: hRes.payload.hostName || saved.myName || saved.ownerName || "Owner",
        isHost: true,
        initialPayload: hRes.payload,
        syncMode: "host_live",
        savedDeckIds: saved.deckIds || null,
        skipHostStart: true,
      });
      showToast(t("reconnectedOwnerToast"));
      return true;
    }
    if (hRes.reason === "ROOM_NOT_FOUND") {
      clearActiveSession(false);
    }
    return false;
  }
  if (!saved.isHost && saved.myName) {
    const gRes = await roomSync.joinGuest(saved.code, saved.myName, saved.ownerName || "");
    if (gRes.ok && gRes.reclaimOwner && typeof roomSync.resumeHost === "function") {
      const hRes = await roomSync.resumeHost(saved.code);
      if (hRes.ok) {
        openRoom({
          code: saved.code,
          cfg: hRes.payload.cfg || saved.cfg,
          myName: hRes.payload.hostName || saved.myName,
          isHost: true,
          initialPayload: hRes.payload,
          syncMode: "host_live",
          savedDeckIds: saved.deckIds || null,
          skipHostStart: true,
        });
        showToast(t("reconnectedOwnerToast"));
        return true;
      }
    }
    if (gRes.ok && gRes.payload) {
      openRoom({
        code: saved.code,
        cfg: gRes.payload.cfg || saved.cfg || state.createCfg,
        myName: saved.myName,
        isHost: false,
        initialPayload: gRes.payload,
        syncMode: gRes.mode || "guest_live",
      });
      showToast(t("reconnectedGuestToast").replace("{code}", saved.code));
      return true;
    }
    if (gRes.reason === "ROOM_NOT_FOUND") {
      clearActiveSession(false);
    }
  }
  return false;
}

async function init() {
  setDocumentLanguageAndTier();
  bindEvents();
  renderStaticI18n();
  renderFeedbackBadge();

  try {
    const [qRes, tRes] = await Promise.all([
      fetch(`data/questions.min.json?v=${DATA_VERSION}`),
      fetch(`data/taxonomy.json?v=${DATA_VERSION}`),
    ]);
    const payload = await qRes.json();
    const taxonomy = await tRes.json();
    state.engine = new DeckEngine(payload, taxonomy);
    state.taxonomy = taxonomy;
    if (state.lang === "nl" || state.lang === "nl_a2") {
      await ensureLanguageLoaded(state.lang);
    }
    $("loadingBanner").classList.add("hidden");
    renderStaticI18n();
  } catch (err) {
    $("loadingText").textContent = `Error loading dataset: ${err.message}`;
    return;
  }

  const invite = parseInviteFromURL();
  const saved = loadActiveSession();

  if (invite.roomCode) {
    if (saved && saved.code === invite.roomCode) {
      const ok = await attemptResumeSession(saved);
      if (ok) {
        state.feedback.loadCloudFeedback(invite.roomCode).then((loaded) => {
          if (loaded) renderFeedbackBadge();
        });
        return;
      }
    }
    // Even if localStorage was cleared, check if this browser's Firebase Auth UID owns the room!
    if (typeof roomSync.checkRoomOwner === "function") {
      const check = await roomSync.checkRoomOwner(invite.roomCode);
      if (check.isOwner) {
        const hRes = await roomSync.resumeHost(invite.roomCode);
        if (hRes.ok) {
          openRoom({
            code: invite.roomCode,
            cfg: hRes.payload.cfg || invite.cfg || state.createCfg,
            myName: hRes.payload.hostName || check.ownerName || "Owner",
            isHost: true,
            initialPayload: hRes.payload,
            syncMode: "host_live",
            skipHostStart: true,
          });
          showToast(t("reconnectedOwnerToast"));
          return;
        }
      }
    }
    $("joinCodeInput").value = invite.roomCode;
    if (invite.cfg) {
      const tiersLabel = (invite.cfg.selectedTiers || [1, 2, 3]).map((x) => `T${x}`).join("+");
      const preview = $("joinInvitePreview");
      preview.textContent = `${invite.cfg.roomName || `Room ${invite.roomCode}`} · 👑 ${invite.cfg.hostName} · ${tiersLabel}`;
      preview.classList.remove("hidden");
    }
    switchView("join");
  } else {
    renderHomeResumeBanner();
    renderCreateView();
  }

  state.feedback.loadCloudFeedback("").then((ok) => {
    if (ok) renderFeedbackBadge();
  });
}

init();
