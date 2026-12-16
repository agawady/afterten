import {
  BOUNDARY_META,
  CATEGORY_LABELS,
  DISLIKE_REASONS,
  I18N,
  MECHANIC_LABELS,
  PRESETS,
  RELATIONSHIP_LABELS,
  SLIDER_META,
  THEME_LABELS,
} from "./config.js";
import { DeckEngine } from "./deckEngine.js";
import { FeedbackStore } from "./feedbackStore.js";
import {
  PeerRoomSync,
  buildInviteURL,
  generateRoomCode,
  parseInviteFromURL,
} from "./roomSync.js";

const state = {
  lang: "en",
  view: "home", // home | create | join | room
  engine: null,
  taxonomy: {},
  feedback: new FeedbackStore(),
  createCfg: {
    roomName: "",
    hostName: "Ahmed",
    relationship: "casual_friends",
    maxTier: 3,
    tier5Unlocked: false,
    presetId: "chill_hangout",
    sliders: [...PRESETS[0].sliders],
    categories: [],
    themes: [],
    sprinkleRatio: 0.25,
    seed: Math.floor(Math.random() * 900000) + 1000,
  },
  room: {
    active: false,
    code: "",
    isHost: true,
    cfg: null,
    deck: [],
    cardIdx: 0,
    players: [],
    activePlayerIdx: 0,
    myName: "",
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

function setDocumentLanguageAndTier() {
  const html = document.documentElement;
  html.lang = state.lang;
  html.dir = state.lang === "ar" ? "rtl" : "ltr";

  const tier = state.view === "room" && state.room.deck[state.room.cardIdx]
    ? state.room.deck[state.room.cardIdx].tierLevel
    : state.createCfg.maxTier;
  html.setAttribute("data-tier", String(tier || 3));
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
}

const roomSync = new PeerRoomSync({
  onStatusChange(mode, peerCount) {
    state.room.syncMode = mode;
    state.room.peerCount = peerCount;
    renderSyncBadge();
  },
  onRemoteVote(vote) {
    if (vote && vote.question_id && state.engine) {
      const q = state.engine.questions.find((x) => x.id === vote.question_id) || {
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
    if (msg.type === "PLAYER_JOINED" && state.room.isHost) {
      if (!state.room.players.includes(msg.name)) {
        state.room.players.push(msg.name);
        renderRoomPlayers();
      }
    } else if (msg.type === "FULL_SYNC" && !state.room.isHost && msg.payload) {
      const p = msg.payload;
      if (p.cfg && state.engine) {
        const cfgChanged = JSON.stringify(p.cfg) !== JSON.stringify(state.room.cfg);
        state.room.cfg = p.cfg;
        if (cfgChanged) {
          state.room.deck = state.engine.buildDeck(p.cfg, {
            deckSize: 60,
            deprioritizedIds: state.feedback.getDislikedOrSkippedSet(),
          });
        }
      }
      if (Array.isArray(p.players)) state.room.players = p.players;
      if (typeof p.cardIdx === "number") {
        if (p.cardIdx !== state.room.cardIdx) {
          state.room.showFollowUp = false;
          state.room.showTwist = false;
          state.room.showDna = false;
          state.room.showDislikeReasons = false;
        }
        state.room.cardIdx = p.cardIdx;
      }
      if (typeof p.activePlayerIdx === "number") state.room.activePlayerIdx = p.activePlayerIdx;
      renderRoomView();
    }
  },
});

function getRoomSnapshot() {
  return {
    cfg: state.room.cfg,
    cardIdx: state.room.cardIdx,
    players: state.room.players,
    activePlayerIdx: state.room.activePlayerIdx,
  };
}

function renderStaticI18n() {
  $("brandTitle").textContent = t("brandName");
  $("brandSub").textContent = t("brandSub");
  $("langToggleLabel").textContent = state.lang === "en" ? "العربية" : "English";
  $("navFeedbackLabel").textContent = t("navFeedback");
  $("loadingText").textContent = t("loadingData");

  $("heroBadge").textContent = t("heroBadge");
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
  $("hostNameLabel").textContent = t("hostNameLabel");
  $("hostNameInput").placeholder = t("hostNamePlaceholder");
  $("roomNameLabel").textContent = t("roomNameLabel");
  $("roomNameInput").placeholder = t("roomNamePlaceholder");
  $("groupWhoLabel").textContent = t("groupWhoLabel");
  $("comfortLabel").textContent = t("comfortLabel");
  $("tier5WarningText").textContent = t("tier5Warning");
  $("tier5ConfirmLabel").textContent = t("tier5Confirm");
  $("presetsLabel").textContent = t("presetsLabel");
  $("categoriesTitle").textContent = t("categoriesTitle");
  $("themesTitle").textContent = t("themesTitle");
  $("slidersTitle").textContent = t("slidersTitle");
  $("matchingCardsLabel").textContent = t("matchingCardsLabel");
  $("dealDeckLabel").textContent = t("dealDeckBtn");

  $("joinTitle").textContent = t("joinTitle");
  $("joinSub").textContent = t("joinSub");
  $("roomCodeLabel").textContent = t("roomCodeLabel");
  $("playerNameLabel").textContent = t("playerNameLabel");
  $("joinSubmitLabel").textContent = t("joinSubmitBtn");

  document.querySelectorAll("[data-i18n='backHome']").forEach((el) => {
    el.textContent = t("backHome");
  });

  $("copyInviteLabel").textContent = t("copyInviteBtn");
  $("playersBtnLabel").textContent = t("playersBtn");
  $("slidersDrawerLabel").textContent = t("slidersDrawerBtn");
  $("leaveRoomLabel").textContent = t("leaveRoomBtn");
  $("playersTitle").textContent = t("playersTitle");
  $("hotSeatHint").textContent = t("hotSeatHint");
  $("addPlayerInput").placeholder = t("addPlayerPlaceholder");
  $("addPlayerBtn").textContent = t("addPlayerBtn");

  $("turnPrefix").textContent = t("turnOf");
  $("peekLangBtn").textContent = t("peekOtherLang");
  $("toggleFollowUpBtn").textContent = t("followUpBtn");
  $("toggleTwistBtn").textContent = t("twistBtn");
  $("toggleDnaBtn").textContent = t("dnaBtn");
  $("dislikeBtnLabel").textContent = t("dislikeBtn");
  $("skipBtnLabel").textContent = t("skipBtn");
  $("loveBtnLabel").textContent = t("loveBtn");
  $("prevCardBtn").textContent = t("prevCardBtn");
  $("nextCardBtn").textContent = t("nextCardBtn");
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

function renderCurrentView() {
  renderStaticI18n();
  renderFeedbackBadge();
  if (state.view === "create") renderCreateView();
  else if (state.view === "room") renderRoomView();
}

function renderSliderItem(meta, val, onChange) {
  const wrap = document.createElement("div");
  wrap.className = "slider-item";
  const label = state.lang === "ar" ? meta.ar : meta.en;
  const low = state.lang === "ar" ? meta.lowAr : meta.lowEn;
  const high = state.lang === "ar" ? meta.highAr : meta.highEn;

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

function updateCreateMatchCounter() {
  if (!state.engine) return;
  const matches = state.engine.countMatches(state.createCfg);
  $("matchCounterPill").textContent = matches.toLocaleString();
  const warn = $("noMatchesWarn");
  const startBtn = $("startRoomBtn");
  const t5Blocked = state.createCfg.maxTier === 5 && !state.createCfg.tier5Unlocked;
  if (matches === 0) {
    warn.textContent = t("noMatchesWarn");
    warn.classList.remove("hidden");
    startBtn.disabled = true;
  } else {
    warn.classList.add("hidden");
    startBtn.disabled = t5Blocked;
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
    btn.textContent = state.lang === "ar" ? r.ar : r.en;
    btn.addEventListener("click", () => {
      cfg.relationship = r.id;
      if ((r.id === "strangers" || r.id === "coworkers") && cfg.maxTier > 2) {
        cfg.maxTier = 1;
      }
      renderCreateView();
    });
    relWrap.appendChild(btn);
  }

  // Comfort Tier selector
  const tierWrap = $("comfortSelector");
  tierWrap.innerHTML = "";
  for (const bm of BOUNDARY_META) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `tier-btn ${cfg.maxTier === bm.level ? "active" : ""}`;
    btn.style.setProperty("--t-color", bm.color);
    btn.textContent = state.lang === "ar" ? `ت${bm.level} · ${bm.shortAr}` : `T${bm.level} · ${bm.shortEn}`;
    btn.addEventListener("click", () => {
      cfg.maxTier = bm.level;
      setDocumentLanguageAndTier();
      renderCreateView();
    });
    tierWrap.appendChild(btn);
  }

  const guard = $("tier5Guard");
  if (cfg.maxTier === 5) {
    guard.classList.remove("hidden");
    $("tier5ConfirmCheck").checked = cfg.tier5Unlocked;
  } else {
    guard.classList.add("hidden");
  }

  // Presets
  const presetsWrap = $("presetsGrid");
  presetsWrap.innerHTML = "";
  for (const p of PRESETS) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = `preset-card ${cfg.presetId === p.id ? "active" : ""}`;
    card.innerHTML = `
      <span class="preset-head"><span>${p.icon}</span><span>${state.lang === "ar" ? p.ar : p.en}</span></span>
      <span class="preset-desc">${state.lang === "ar" ? p.descAr : p.descEn}</span>
    `;
    card.addEventListener("click", () => {
      cfg.presetId = p.id;
      cfg.maxTier = p.maxTier;
      cfg.relationship = p.relationship;
      cfg.categories = [...p.categories];
      cfg.sliders = [...p.sliders];
      cfg.sprinkleRatio = p.sprinkleRatio;
      if (p.maxTier < 5) cfg.tier5Unlocked = false;
      setDocumentLanguageAndTier();
      renderCreateView();
    });
    presetsWrap.appendChild(card);
  }

  // Categories
  const catWrap = $("categoryChips");
  catWrap.innerHTML = "";
  for (const [slug, meta] of Object.entries(CATEGORY_LABELS)) {
    const active = cfg.categories.includes(slug);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `chip ${active ? "active" : ""}`;
    btn.textContent = `${meta.icon} ${state.lang === "ar" ? meta.ar : meta.en}`;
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
    btn.textContent = `${meta.icon} ${state.lang === "ar" ? meta.ar : meta.en}`;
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

function openRoom({ code, cfg, myName, isHost }) {
  if (!state.engine) return;
  const normalizedCfg = {
    ...cfg,
    sliders: [...cfg.sliders],
    categories: [...(cfg.categories || [])],
    themes: [...(cfg.themes || [])],
  };

  const deck = state.engine.buildDeck(normalizedCfg, {
    deckSize: 60,
    deprioritizedIds: state.feedback.getDislikedOrSkippedSet(),
  });

  state.room = {
    active: true,
    code,
    isHost,
    cfg: normalizedCfg,
    deck,
    cardIdx: 0,
    players: [myName || normalizedCfg.hostName || "Host"],
    activePlayerIdx: 0,
    myName: myName || normalizedCfg.hostName || "Host",
    syncMode: "local",
    peerCount: 0,
    peekOtherLang: false,
    showFollowUp: false,
    showTwist: false,
    showDna: false,
    showDislikeReasons: false,
  };

  if (isHost) {
    window.history.replaceState(null, "", buildInviteURL(code, normalizedCfg));
    roomSync.startHost(code, getRoomSnapshot);
  } else {
    if (normalizedCfg.hostName && normalizedCfg.hostName !== state.room.myName) {
      state.room.players = [normalizedCfg.hostName, state.room.myName];
    }
    roomSync.joinGuest(code, state.room.myName);
  }

  switchView("room");
}

function renderSyncBadge() {
  const el = $("syncStatusPill");
  const m = state.room.syncMode;
  el.className = "sync-pill";
  if (m === "host_live") {
    el.classList.add("live");
    el.textContent = `${t("syncHostLive")} · ${state.room.peerCount}`;
  } else if (m === "guest_live") {
    el.classList.add("live");
    el.textContent = t("syncGuestLive");
  } else if (m === "connecting") {
    el.textContent = t("syncConnecting");
  } else {
    el.textContent = t("syncLocal");
  }
}

function renderRoomPlayers() {
  const r = state.room;
  $("playersCountBadge").textContent = String(r.players.length);
  const roster = $("playersRoster");
  roster.innerHTML = "";
  r.players.forEach((name, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `player-chip ${idx === r.activePlayerIdx ? "active" : ""}`;
    btn.textContent = `${idx === r.activePlayerIdx ? "🎙️ " : ""}${name}`;
    btn.addEventListener("click", () => {
      r.activePlayerIdx = idx;
      renderRoomView();
      if (r.isHost) roomSync.broadcastState(getRoomSnapshot());
    });
    roster.appendChild(btn);
  });
}

function recalibrateLiveDeck() {
  if (!state.engine || !state.room.cfg) return;
  const r = state.room;
  const currentCard = r.deck[r.cardIdx];
  const playedIds = new Set(r.deck.slice(0, r.cardIdx + 1).map((q) => q.id));
  const deprio = state.feedback.getDislikedOrSkippedSet();
  for (const pid of playedIds) deprio.add(pid);

  const fresh = state.engine.buildDeck(r.cfg, {
    deckSize: 60,
    deprioritizedIds: deprio,
  }).filter((q) => !playedIds.has(q.id));

  r.deck = [
    ...r.deck.slice(0, r.cardIdx + 1),
    ...fresh.slice(0, Math.max(20, 60 - (r.cardIdx + 1))),
  ];
  if (currentCard && r.deck[r.cardIdx]?.id !== currentCard.id) {
    r.deck[r.cardIdx] = currentCard;
  }
  if (r.isHost) {
    window.history.replaceState(null, "", buildInviteURL(r.code, r.cfg));
    roomSync.broadcastState(getRoomSnapshot());
  }
  $("cardCounterText").textContent = `${r.cardIdx + 1} ${t("cardOf")} ${r.deck.length}`;
}

function renderRoomSliders() {
  const r = state.room;
  if (!r.cfg) return;

  const tierMini = $("liveTierMini");
  tierMini.innerHTML = "";
  for (const bm of BOUNDARY_META) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `tier-mini-btn ${r.cfg.maxTier === bm.level ? "active" : ""}`;
    btn.textContent = state.lang === "ar" ? `ت${bm.level}` : `T${bm.level}`;
    btn.addEventListener("click", () => {
      r.cfg.maxTier = bm.level;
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

function renderRoomView() {
  const r = state.room;
  if (!r.active || !r.deck.length) return;
  setDocumentLanguageAndTier();

  $("roomCodeDisplay").textContent = r.code;
  $("roomNameDisplay").textContent = r.cfg.roomName ? `· ${r.cfg.roomName}` : "";
  renderSyncBadge();
  renderRoomPlayers();
  renderRoomSliders();

  const q = r.deck[r.cardIdx];
  $("activePlayerName").textContent = r.players[r.activePlayerIdx] || r.myName;
  $("cardCounterText").textContent = `${r.cardIdx + 1} ${t("cardOf")} ${r.deck.length}`;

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

  if (tierMeta) addTag(state.lang === "ar" ? tierMeta.ar : tierMeta.en, "meta-tag tier");
  if (catMeta) addTag(`${catMeta.icon} ${state.lang === "ar" ? catMeta.ar : catMeta.en}`);
  if (mechMeta) addTag(state.lang === "ar" ? mechMeta.ar : mechMeta.en);
  addTag(state.lang === "ar" ? `${q.est_discussion_mins} د` : `${q.est_discussion_mins}m`);
  if (q.is_theme_sprinkle) {
    for (const th of q.theme_flavors) {
      if (THEME_LABELS[th]) {
        const tm = THEME_LABELS[th];
        addTag(`${tm.icon} ${state.lang === "ar" ? tm.ar : tm.en}`);
      }
    }
  }

  // Question & Peek
  const primaryTxt = state.lang === "ar" ? q.text_ar : q.text_en;
  const secondaryTxt = state.lang === "ar" ? q.text_en : q.text_ar;
  $("cardQuestionText").textContent = primaryTxt;
  const peekEl = $("cardPeekText");
  if (r.peekOtherLang) {
    peekEl.textContent = secondaryTxt;
    peekEl.dir = state.lang === "ar" ? "ltr" : "rtl";
    peekEl.classList.remove("hidden");
  } else {
    peekEl.classList.add("hidden");
  }
  $("peekLangBtn").classList.toggle("active", r.peekOtherLang);

  // Follow-up & Twist & Card DNA
  const fuText = state.lang === "ar" ? q.follow_up_ar : q.follow_up_en;
  const twText = state.lang === "ar" ? q.twist_variant_ar : q.twist_variant_en;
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
      const lbl = state.lang === "ar" ? m.ar : m.en;
      return `<div><strong>${lbl}:</strong> ${q.scores[m.idx]}</div>`;
    }).join("");
    const vibes = q.vibe_tags.map((v) => state.taxonomy[v]?.[state.lang === "ar" ? "label_ar" : "label_en"] || v).join(" · ");
    dnaPanel.innerHTML = `
      <div><strong>${state.lang === "ar" ? "الوسوم:" : "Vibe Tags:"}</strong> ${vibes} · Q=${q.quality_score}</div>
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
      b.textContent = state.lang === "ar" ? dr.ar : dr.en;
      b.addEventListener("click", () => {
        recordCardVote("down", dr.id);
        r.showDislikeReasons = false;
        advanceCard(1);
      });
      chips.appendChild(b);
    }
  } else {
    reasonBar.classList.add("hidden");
  }

  $("prevCardBtn").disabled = r.cardIdx <= 0;
}

function advanceCard(delta = 1) {
  const r = state.room;
  if (!r.active || !r.deck.length) return;
  const next = Math.max(0, Math.min(r.deck.length - 1, r.cardIdx + delta));
  r.cardIdx = next;
  if (delta > 0 && r.players.length > 1) {
    r.activePlayerIdx = (r.activePlayerIdx + 1) % r.players.length;
  }
  r.showFollowUp = false;
  r.showTwist = false;
  r.showDna = false;
  r.showDislikeReasons = false;
  if (r.isHost) roomSync.broadcastState(getRoomSnapshot());
  renderRoomView();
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
    advanceCard(1);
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
    const text = state.lang === "ar" && ev.text_ar ? ev.text_ar : ev.text_en || ev.question_id;
    const reasonTag = ev.reason ? ` · <em>${ev.reason}</em>` : "";
    row.innerHTML = `
      <div>
        <div>${text}</div>
        <div class="muted tiny-text">${ev.boundary_tier || ""} · ${ev.room_code || "local"}${reasonTag}</div>
      </div>
      <strong>${icon}</strong>
    `;
    list.appendChild(row);
  }
}

function bindEvents() {
  $("brandBtn").addEventListener("click", () => {
    if (state.room.active) roomSync.destroy();
    state.room.active = false;
    switchView("home");
  });

  $("langToggleBtn").addEventListener("click", () => {
    state.lang = state.lang === "en" ? "ar" : "en";
    setDocumentLanguageAndTier();
    renderCurrentView();
    if (!$("feedbackModal").classList.contains("hidden")) renderFeedbackModal();
  });

  $("goCreateBtn").addEventListener("click", () => switchView("create"));
  $("createBackBtn").addEventListener("click", () => switchView("home"));
  $("goJoinBtn").addEventListener("click", () => switchView("join"));
  $("joinBackBtn").addEventListener("click", () => switchView("home"));

  $("hostNameInput").addEventListener("input", (e) => {
    state.createCfg.hostName = e.target.value;
  });
  $("roomNameInput").addEventListener("input", (e) => {
    state.createCfg.roomName = e.target.value;
  });
  $("tier5ConfirmCheck").addEventListener("change", (e) => {
    state.createCfg.tier5Unlocked = e.target.checked;
    updateCreateMatchCounter();
  });

  $("startRoomBtn").addEventListener("click", () => {
    const code = generateRoomCode();
    const cfg = {
      ...state.createCfg,
      hostName: state.createCfg.hostName.trim() || "Ahmed",
      seed: Math.floor(Math.random() * 900000) + 1000,
    };
    openRoom({ code, cfg, myName: cfg.hostName, isHost: true });
  });

  $("joinForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const code = ($("joinCodeInput").value || "").trim().toUpperCase();
    const name = ($("joinNameInput").value || "").trim() || "Guest";
    if (!code) return;
    const parsed = parseInviteFromURL();
    const cfg = (parsed.cfg && parsed.roomCode === code)
      ? parsed.cfg
      : { ...state.createCfg, roomName: `Room ${code}`, seed: [...code].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) };
    openRoom({ code, cfg, myName: name, isHost: false });
  });

  $("copyInviteBtn").addEventListener("click", async () => {
    const url = buildInviteURL(state.room.code, state.room.cfg);
    try {
      await navigator.clipboard.writeText(url);
      showToast(t("copiedToast"));
    } catch {
      showToast(url);
    }
  });

  $("togglePlayersBtn").addEventListener("click", () => {
    $("playersDrawer").classList.toggle("hidden");
  });
  $("toggleSlidersBtn").addEventListener("click", () => {
    $("slidersDrawer").classList.toggle("hidden");
  });
  $("leaveRoomBtn").addEventListener("click", () => {
    roomSync.destroy();
    state.room.active = false;
    switchView("home");
  });

  $("addPlayerForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const name = ($("addPlayerInput").value || "").trim();
    if (!name) return;
    if (!state.room.players.includes(name)) state.room.players.push(name);
    $("addPlayerInput").value = "";
    renderRoomPlayers();
    if (state.room.isHost) roomSync.broadcastState(getRoomSnapshot());
  });

  $("peekLangBtn").addEventListener("click", () => {
    state.room.peekOtherLang = !state.room.peekOtherLang;
    renderRoomView();
  });
  $("toggleFollowUpBtn").addEventListener("click", () => {
    state.room.showFollowUp = !state.room.showFollowUp;
    renderRoomView();
  });
  $("toggleTwistBtn").addEventListener("click", () => {
    state.room.showTwist = !state.room.showTwist;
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
  $("openFeedbackBtn").addEventListener("click", () => {
    state.clearConfirmPending = false;
    renderStaticI18n();
    renderFeedbackModal();
    $("feedbackModal").classList.remove("hidden");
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
    state.clearConfirmPending = false;
    renderStaticI18n();
    renderFeedbackBadge();
    renderFeedbackModal();
    if (state.room.active) renderRoomView();
  });

  // Keyboard shortcuts while playing
  document.addEventListener("keydown", (e) => {
    if (state.view !== "room") return;
    if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) return;
    if (e.key === "ArrowRight") advanceCard(1);
    else if (e.key === "ArrowLeft") advanceCard(-1);
    else if (e.key.toLowerCase() === "u") recordCardVote("up");
    else if (e.key.toLowerCase() === "d") recordCardVote("down");
    else if (e.key.toLowerCase() === "s") recordCardVote("skip");
    else if (e.key.toLowerCase() === "l") {
      state.room.peekOtherLang = !state.room.peekOtherLang;
      renderRoomView();
    }
  });
}

async function init() {
  bindEvents();
  renderStaticI18n();
  renderFeedbackBadge();

  try {
    const [qRes, tRes] = await Promise.all([
      fetch("data/questions.min.json"),
      fetch("data/taxonomy.json"),
    ]);
    const payload = await qRes.json();
    const taxonomy = await tRes.json();
    state.engine = new DeckEngine(payload, taxonomy);
    state.taxonomy = taxonomy;
    $("loadingBanner").classList.add("hidden");
  } catch (err) {
    $("loadingText").textContent = `Error loading dataset: ${err.message}`;
    return;
  }

  const invite = parseInviteFromURL();
  if (invite.roomCode) {
    $("joinCodeInput").value = invite.roomCode;
    if (invite.cfg) {
      const bm = BOUNDARY_META[(invite.cfg.maxTier || 3) - 1];
      const preview = $("joinInvitePreview");
      preview.textContent = `${invite.cfg.roomName || `Room ${invite.roomCode}`} · Hosted by ${invite.cfg.hostName} · ${bm ? bm.en : ""}`;
      preview.classList.remove("hidden");
    }
    switchView("join");
  } else {
    renderCreateView();
  }
}

init();
