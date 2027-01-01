// AfterTen Unlisted Admin Question Review Studio (EN / AR + optional lazy NL / NL A2)

import {
  BOUNDARY_META,
  CATEGORY_LABELS,
  MECHANIC_LABELS,
  SLIDER_META,
  THEME_LABELS,
} from "./config.js?v=11696-admin01012257";
import { initFirebase, isFirebaseConfigured } from "./firebaseClient.js?v=11696-admin01012257";

const ADMIN_VERSION = "11696-admin01012257";
const REVIEWS_STORAGE_KEY = "afterten_admin_reviews_v1";
const UI_LANG_STORAGE_KEY = "afterten_admin_uilang_v1";

const $ = (id) => document.getElementById(id);

function escHtml(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmtNum(n) {
  return Number(n || 0).toLocaleString("en-US");
}

function fmtScore10(v) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
  return (Number(v) / 10).toFixed(1);
}

function scoreClass(v) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "score-none";
  if (v >= 90) return "score-high";
  if (v >= 85) return "score-mid";
  return "score-low";
}

function normalizeScoreBound(raw) {
  if (raw === "" || raw === null || raw === undefined) return null;
  const n = Number(String(raw).replace(",", "."));
  if (!Number.isFinite(n)) return null;
  return n <= 10 ? Math.round(n * 10) : Math.round(n);
}

// State
const state = {
  uiLang: localStorage.getItem(UI_LANG_STORAGE_KEY) === "en" ? "en" : "ar",
  allItems: [],
  itemById: new Map(),
  filtered: [],
  prodCount: 0,
  deletedCount: 0,
  deleteReasons: [],
  reviews: {}, // { [qid]: { question_id, action, comment, updated_at } }
  playerFb: new Map(), // { [qid]: { up, down, skip, reasons: [] } }
  expandedIds: new Set(),
  dutchLoaded: false,
  dutchLoading: false,
  showDutch: false,
  cloudReady: false,
  fbCtx: null,
  clearConfirm: false,
  clearTimer: null,
  commentTimers: new Map(),
  activePreset: "all_live",
  filters: {
    search: "",
    status: "production",
    tiers: new Set(), // empty = all
    category: "all",
    mechanic: "all",
    theme: "all",
    mode: "all",
    scoreMetric: "quality",
    minScore: "",
    maxScore: "",
    deleteReason: "all",
    reviewFilter: "all",
    sort: "quality_asc",
    limit: 0,
    pageSize: 50,
    page: 1,
  },
};

const UI = {
  ar: {
    brandTitle: "AfterTen · استوديو الأدمن",
    brandSub: "لوحة مراجعة الأسئلة (رابط خاص)",
    cloudOk: "متزامن على السحابة",
    cloudSaving: "جاري الحفظ...",
    cloudLocal: "محفوظ محلياً",
    nlShow: "+ هولندي NL/A2",
    nlHide: "إخفاء الهولندي",
    nlLoading: "جاري تحميل الهولندي...",
    kpiMatch: "المطابق للفلتر",
    kpiMatchSub: (total) => `من ${fmtNum(total)} سؤال`,
    kpiLive: "الأسئلة اللايف",
    kpiLiveSub: "في اللعبة حالياً",
    kpiDeleted: "المحذوفة / المرفوضة",
    kpiDeletedSub: "سخيف · مكرر · مرفوض",
    kpiAvg: "متوسط السكور",
    kpiAvgSub: "للمجموعة المعروضة",
    kpiRev: "ملاحظاتك المحفوظة",
    kpiRevSub: "قرار أو كومنت",
    copyAgent: "📋 نسخ ملخص للشات",
    clearBtn: "🧹 مسح الملاحظات",
    clearConfirm: "اضغط للتأكيد!",
    toggleFilters: "الفلاتر",
    resetFilters: "إعادة ضبط",
    tierFilter: "التير (متعدد):",
    searchPh: "ابحث في النص العربي أو الإنجليزي أو الهولندي أو الـ ID أو سبب الحذف أو ملاحظتك...",
    all: "الكل",
    allProdAndDel: "الكل (لايف + محذوف)",
    prodOnly: "لايف فقط",
    allDel: "كل المحذوفة",
    sillyDel: "محذوفة (سخيفة / مفلترة)",
    dupDel: "مكررة (أرشيف)",
    rejDel: "مرفوضة",
    philCombo: "🧠 فلسفية وفكرية (الفئتان معاً)",
    pageInfo: (from, to, total) => `عرض ${fmtNum(from)}–${fmtNum(to)} من ${fmtNum(total)}`,
    pageZero: "0 نتائج",
    prev: "→ السابق",
    next: "التالي ←",
    pageWord: "صفحة",
    detailsOpen: "تفاصيل ▾",
    detailsClose: "إغلاق ▴",
    copyId: "نسخ ID",
    commentPh: "اكتب ملاحظتك أو تعديلك المقترح هنا...",
    savedOk: "✓ تم الحفظ",
    stLive: "لايف",
    stSilly: "محذوف (سخيف)",
    stDup: "مكرر",
    stRej: "مرفوض",
    modeDyn: "ديناميكي",
    modeChoice: "اختيارات",
    actKeep: "تمام",
    actEdit: "تعديل",
    actDelete: "حذف",
    actRestore: "استرجاع",
    actConfirmDel: "تأكيد حذف",
    loadDutchInside: "🇳🇱 تحميل الهولندي (NL / A2) لهذا الكارت",
    noFb: "لا يوجد تقييم",
    reasonLabel: "سبب الحذف:",
    emptyTitle: "مفيش أسئلة مطابقة للفلتر الحالي",
    emptySub: "جرّب توسّع نطاق السكور أو تمسح البحث أو تضغط إعادة ضبط الفلاتر.",
    copiedId: "تم نسخ الـ ID",
    copiedAgent: (n) => `تم نسخ ملخص ${n} ملاحظة! الصقه في الشات.`,
    nothingExport: "مفيش ملاحظات أو قرارات للتصدير لسه!",
    clearedAll: "تم مسح كل الملاحظات.",
    nlLoadedToast: "تم تحميل كل ترجمات الهولندي (NL & A2)!",
    metaHdr: "التصنيف والتير",
    scoreHdr: "السكور",
    fbHdr: "تقييم اللاعبين",
    actionHdr: "قرارك",
    commentHdr: "ملاحظتك / كومنت",
    qHdr: "السؤال",
    subEng: "تفاعل",
    subOrig: "أصالة",
    subTrans: "ترجمة",
    subAr: "عربي",
    fuLbl: "متابعة:",
    twLbl: "تويست:",
    dynLbl: "بالأسماء:",
    cpLbl: "سؤال التوقع:",
    optLbl: "الاختيارات:",
    techMeta: "بيانات فنية",
    slidersTitle: "مؤشرات المزاج (9)",
    scoresTitle: "الدرجات الفرعية",
  },
  en: {
    brandTitle: "AfterTen · Admin Studio",
    brandSub: "Private Question Review Panel",
    cloudOk: "Synced to Cloud",
    cloudSaving: "Saving...",
    cloudLocal: "Saved Locally",
    nlShow: "+ Dutch NL/A2",
    nlHide: "Hide Dutch",
    nlLoading: "Loading Dutch...",
    kpiMatch: "Matching Filter",
    kpiMatchSub: (total) => `of ${fmtNum(total)} total`,
    kpiLive: "Live Questions",
    kpiLiveSub: "Currently in app",
    kpiDeleted: "Deleted / Rejected",
    kpiDeletedSub: "Silly · Dup · Rejected",
    kpiAvg: "Avg Quality",
    kpiAvgSub: "Current filtered slice",
    kpiRev: "Your Reviews",
    kpiRevSub: "Action or comment",
    copyAgent: "📋 Copy Summary for Chat",
    clearBtn: "🧹 Clear Reviews",
    clearConfirm: "Click to Confirm!",
    toggleFilters: "Filters",
    resetFilters: "Reset",
    tierFilter: "Tier (multi):",
    searchPh: "Search AR, EN, NL, ID, delete reason, or your comment...",
    all: "All",
    allProdAndDel: "All (Live + Deleted)",
    prodOnly: "Live only",
    allDel: "All deleted",
    sillyDel: "Quarantined (silly)",
    dupDel: "Archived duplicates",
    rejDel: "Rejected",
    philCombo: "🧠 Philosophy & Intellectual (both)",
    pageInfo: (from, to, total) => `Showing ${fmtNum(from)}–${fmtNum(to)} of ${fmtNum(total)}`,
    pageZero: "0 results",
    prev: "← Prev",
    next: "Next →",
    pageWord: "Page",
    detailsOpen: "Details ▾",
    detailsClose: "Hide ▴",
    copyId: "Copy ID",
    commentPh: "Write note or suggested edit...",
    savedOk: "✓ Saved",
    stLive: "Live",
    stSilly: "Quarantined",
    stDup: "Duplicate",
    stRej: "Rejected",
    modeDyn: "Dynamic",
    modeChoice: "Choice",
    actKeep: "Keep",
    actEdit: "Edit",
    actDelete: "Delete",
    actRestore: "Restore",
    actConfirmDel: "Keep Deleted",
    loadDutchInside: "🇳🇱 Load Dutch (NL / A2) packs",
    noFb: "No votes yet",
    reasonLabel: "Reason:",
    emptyTitle: "No questions match the current filters",
    emptySub: "Try widening your score range, clearing search, or resetting filters.",
    copiedId: "Copied ID",
    copiedAgent: (n) => `Copied ${n} reviewed items! Paste in chat.`,
    nothingExport: "No reviews or comments to export yet!",
    clearedAll: "All reviews cleared.",
    nlLoadedToast: "Loaded Dutch (NL & NL A2) packs!",
    metaHdr: "Category & Tier",
    scoreHdr: "Score",
    fbHdr: "Player Votes",
    actionHdr: "Action",
    commentHdr: "Comment / Note",
    qHdr: "Question",
    subEng: "Eng",
    subOrig: "Orig",
    subTrans: "Trans",
    subAr: "AR",
    fuLbl: "Follow-up:",
    twLbl: "Twist:",
    dynLbl: "Dynamic:",
    cpLbl: "Choice Prompt:",
    optLbl: "Options:",
    techMeta: "Metadata",
    slidersTitle: "Mood Sliders (9)",
    scoresTitle: "Sub-Scores",
  },
};

function t(key, ...args) {
  const dict = UI[state.uiLang] || UI.ar;
  const val = dict[key] ?? UI.ar[key] ?? key;
  return typeof val === "function" ? val(...args) : val;
}

const PRESETS = [
  { id: "all_live", ar: () => `✨ كل اللايف (${fmtNum(state.prodCount)})`, en: () => `✨ All Live (${fmtNum(state.prodCount)})`, apply: { status: "production", sort: "quality_asc", limit: 0 } },
  { id: "worst_1000", ar: "📉 أسوأ 1000 سؤال", en: "📉 Worst 1,000", apply: { status: "production", sort: "quality_asc", limit: 1000 } },
  { id: "worst_2000", ar: "📉 أسوأ 2000 سؤال", en: "📉 Worst 2,000", apply: { status: "production", sort: "quality_asc", limit: 2000 } },
  { id: "lt_85", ar: "⚠️ أقل من 8.5", en: "⚠️ Under 8.5", apply: { status: "production", scoreMetric: "quality", maxScore: "8.4", sort: "quality_asc", limit: 0 } },
  { id: "lt_90", ar: "⚠️ أقل من 9.0", en: "⚠️ Under 9.0", apply: { status: "production", scoreMetric: "quality", maxScore: "8.9", sort: "quality_asc", limit: 0 } },
  { id: "top_95", ar: "⭐ أعلى سكور 9.5+", en: "⭐ Top 9.5+", apply: { status: "production", scoreMetric: "quality", minScore: "9.5", sort: "quality_desc", limit: 0 } },
  { id: "tier5", ar: "🔞 تير 5 فقط", en: "🔞 Tier 5 Only", apply: { status: "production", tiers: [5], sort: "quality_asc", limit: 0 } },
  { id: "philosophy", ar: "🧠 فلسفية وفكرية", en: "🧠 Philosophy", apply: { status: "production", category: "philosophy_intellectual", sort: "quality_desc", limit: 0 } },
  { id: "all_deleted", ar: () => `🗑️ كل المحذوفة (${fmtNum(state.deletedCount)})`, en: () => `🗑️ All Deleted (${fmtNum(state.deletedCount)})`, apply: { status: "all_deleted", sort: "quality_asc", limit: 0 } },
  { id: "silly_deleted", ar: () => `🤪 محذوفة (سخيفة ${fmtNum(state.allItems.filter((x) => x.status === "quarantined_silly").length)})`, en: () => `🤪 Quarantined (${fmtNum(state.allItems.filter((x) => x.status === "quarantined_silly").length)})`, apply: { status: "quarantined_silly", sort: "quality_asc", limit: 0 } },
  { id: "player_down", ar: "👎 تقييم لاعبين سلبي", en: "👎 Negative Votes", apply: { status: "production", sort: "player_down_desc", playerDownOnly: true, limit: 0 } },
  { id: "reviewed", ar: "💬 عليها مراجعتي", en: "💬 My Reviews", apply: { status: "all", reviewFilter: "any_reviewed", sort: "reviewed_desc", limit: 0 } },
];

const REASON_LABELS = {
  ai_slop_verbose_essay: { ar: "طويل / صياغة AI إنشائية", en: "AI-slop / verbose essay" },
  unclear_or_awkward_arabic: { ar: "عربي غير واضح أو ركيك", en: "Unclear / awkward Arabic" },
  loaded_or_unrelatable: { ar: "سؤال محمّل / غير قريب للناس", en: "Loaded / unrelatable" },
  boring_hr_or_flat: { ar: "ممل / جاف", en: "Boring / HR / flat" },
  reddit_meme_or_us_niche: { ar: "نكتة Reddit / ثقافة ضيقة", en: "Reddit meme / US niche" },
  cringe_weird_filler: { ar: "غريب / حشو", en: "Cringe / weird filler" },
  awkward_room_killer: { ar: "يقفل القعدة / محرج غلط", en: "Awkward room killer" },
  low_effort_or_gross_shock: { ar: "ضعيف / صدمة غير لطيفة", en: "Low effort / gross shock" },
  lost_in_arabic_translation: { ar: "فقد المعنى في الترجمة", en: "Lost in Arabic translation" },
  hard_cosine_dup: { ar: "تكرار شبه مطابق (Cosine)", en: "Hard duplicate (Cosine)" },
  missing_twist_variant_ar: { ar: "نقص twist عربي", en: "Missing Arabic twist" },
  playtester_reject: { ar: "مرفوض من محكّم اللعب", en: "Playtester rejected" },
  rejected_other: { ar: "سبب رفض آخر", en: "Other rejection" },
};

function reasonLabel(code) {
  const m = REASON_LABELS[code];
  if (!m) return code || "—";
  return state.uiLang === "en" ? m.en : m.ar;
}

function tierMeta(tierSlug) {
  return BOUNDARY_META.find((b) => b.id === tierSlug) || BOUNDARY_META[1];
}

function catLabel(slug) {
  const m = CATEGORY_LABELS[slug];
  if (!m) return slug || "—";
  return `${m.icon || ""} ${state.uiLang === "en" ? m.en : m.ar}`.trim();
}

function mechLabel(slug) {
  const m = MECHANIC_LABELS[slug];
  if (!m) return slug || "—";
  return state.uiLang === "en" ? m.en : m.ar;
}

function themeLabel(slug) {
  if (slug === "universal") return state.uiLang === "en" ? "Universal" : "عام (Universal)";
  const m = THEME_LABELS[slug];
  if (!m) return slug || "—";
  return `${m.icon || ""} ${state.uiLang === "en" ? m.en : m.ar}`.trim();
}

let toastTimer = null;
function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 2600);
}

// Local reviews persistence
function loadLocalReviews() {
  try {
    const raw = localStorage.getItem(REVIEWS_STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}

function saveLocalReviews() {
  try {
    localStorage.setItem(REVIEWS_STORAGE_KEY, JSON.stringify(state.reviews));
  } catch {
    // ignore storage errors
  }
}

function setCloudStatus(mode) {
  const pill = $("cloudStatusPill");
  const txt = $("cloudStatusText");
  pill.classList.remove("cloud", "saving", "local");
  if (mode === "cloud") {
    pill.classList.add("cloud");
    txt.textContent = t("cloudOk");
  } else if (mode === "saving") {
    pill.classList.add("saving");
    txt.textContent = t("cloudSaving");
  } else {
    pill.classList.add("local");
    txt.textContent = t("cloudLocal");
  }
}

// Firestore sync
async function syncCloudInit() {
  if (!isFirebaseConfigured()) {
    setCloudStatus("local");
    return;
  }
  const fb = await initFirebase();
  if (!fb || !fb.uid) {
    setCloudStatus("local");
    return;
  }
  state.fbCtx = fb;
  state.cloudReady = true;
  setCloudStatus("cloud");

  const { db, fs } = fb;
  // Load admin_reviews & feedback in parallel
  try {
    const [revSnap, fbSnap] = await Promise.all([
      fs.getDocs(fs.collection(db, "admin_reviews")),
      fs.getDocs(fs.collection(db, "feedback")),
    ]);

    // Merge admin_reviews by latest updated_at
    let mergedChanges = false;
    for (const d of revSnap.docs) {
      const data = d.data();
      if (!data || !data.question_id) continue;
      const local = state.reviews[data.question_id];
      const remoteTs = String(data.updated_at || "");
      const localTs = String(local?.updated_at || "");
      if (!local || remoteTs > localTs) {
        state.reviews[data.question_id] = {
          question_id: data.question_id,
          action: data.action || "",
          comment: data.comment || "",
          updated_at: remoteTs || new Date().toISOString(),
        };
        mergedChanges = true;
      }
    }
    if (mergedChanges) saveLocalReviews();

    // Aggregate player feedback counts per question
    const agg = new Map();
    for (const d of fbSnap.docs) {
      const data = d.data();
      if (!data || !data.question_id || !data.vote) continue;
      let cur = agg.get(data.question_id);
      if (!cur) {
        cur = { up: 0, down: 0, skip: 0, reasons: [] };
        agg.set(data.question_id, cur);
      }
      if (data.vote === "up") cur.up++;
      else if (data.vote === "down") {
        cur.down++;
        if (data.reason && !cur.reasons.includes(data.reason)) cur.reasons.push(data.reason);
      } else if (data.vote === "skip") cur.skip++;
    }
    state.playerFb = agg;

    updateExportCounts();
    applyFiltersAndRender(false);
  } catch (err) {
    console.warn("Admin Firestore sync warning:", err);
    setCloudStatus("local");
  }
}

async function persistReviewCloud(qid, rev) {
  if (!state.cloudReady || !state.fbCtx) return;
  const { db, fs } = state.fbCtx;
  setCloudStatus("saving");
  try {
    const ref = fs.doc(db, "admin_reviews", qid);
    if (!rev || (!rev.action && !(rev.comment || "").trim())) {
      await fs.deleteDoc(ref);
    } else {
      await fs.setDoc(
        ref,
        {
          question_id: qid,
          action: rev.action || "",
          comment: String(rev.comment || "").slice(0, 4000),
          updated_at: rev.updated_at || new Date().toISOString(),
        },
        { merge: true }
      );
    }
    setCloudStatus("cloud");
  } catch (err) {
    console.warn("Cloud review save failed:", err);
    setCloudStatus("local");
  }
}

function setReview(qid, patch, { saveCloudNow = true } = {}) {
  const existing = state.reviews[qid] || { question_id: qid, action: "", comment: "", updated_at: "" };
  const next = {
    question_id: qid,
    action: patch.action !== undefined ? patch.action : existing.action,
    comment: patch.comment !== undefined ? String(patch.comment) : existing.comment,
    updated_at: new Date().toISOString(),
  };

  if (!next.action && !next.comment.trim()) {
    delete state.reviews[qid];
  } else {
    state.reviews[qid] = next;
  }
  saveLocalReviews();
  updateExportCounts();

  if (saveCloudNow) {
    persistReviewCloud(qid, state.reviews[qid] || null);
  }
}

// Search blob builder
function buildSearchBlob(item) {
  const rev = state.reviews[item.id];
  const parts = [
    item.id,
    item.text_ar,
    item.text_en,
    item.follow_up_ar,
    item.follow_up_en,
    item.twist_variant_ar,
    item.twist_variant_en,
    item.dynamic_text_ar,
    item.dynamic_text_en,
    item.choice_prompt_ar,
    item.choice_prompt_en,
    ...(item.choice_options_ar || []),
    ...(item.choice_options_en || []),
    item.reason_code,
    item.reason_note,
    item.wave_id,
    item.text_nl || "",
    item.text_nl_a2 || "",
    rev?.comment || "",
  ];
  return parts.filter(Boolean).join(" ").toLowerCase();
}

// Data loading
async function loadData() {
  const qUrl = `data/questions.min.json?v=${ADMIN_VERSION}`;
  const metaUrl = `data/admin_prod_meta.min.json?v=${ADMIN_VERSION}`;
  const delUrl = `data/admin_deleted.min.json?v=${ADMIN_VERSION}`;

  const [qRes, metaRes, delRes] = await Promise.all([
    fetch(qUrl),
    fetch(metaUrl),
    fetch(delUrl),
  ]);
  if (!qRes.ok) throw new Error(`Failed to load questions.min.json (${qRes.status})`);
  if (!metaRes.ok) throw new Error(`Failed to load admin_prod_meta.min.json (${metaRes.status})`);
  if (!delRes.ok) throw new Error(`Failed to load admin_deleted.min.json (${delRes.status})`);

  const [qData, metaData, delData] = await Promise.all([
    qRes.json(),
    metaRes.json(),
    delRes.json(),
  ]);

  const items = [];
  const byId = new Map();
  const enums = qData.enums;
  const metaMap = metaData.m || {};

  // Hydrate production questions
  for (const row of qData.q) {
    const id = row[0];
    const meta = metaMap[id] || [0, 0, 0, 0, "", 0, ""];
    const dynMode = row[19] || "";
    const choiceOptsEn = row[24] || [];
    const item = {
      id,
      status: "production",
      text_en: row[1] || "",
      text_ar: row[2] || "",
      follow_up_en: row[3] || "",
      follow_up_ar: row[4] || "",
      twist_variant_en: row[5] || "",
      twist_variant_ar: row[6] || "",
      primary_category: enums.c[row[7]] || "familiarity",
      boundary_tier: enums.b[row[8]] || "tier_2_casual_candid",
      tier_level: (row[8] ?? 1) + 1,
      scores9: row[9] || [],
      themes: (row[13] || []).map((i) => enums.t[i]).filter(Boolean),
      answer_mechanic: enums.m[row[14]] || "story",
      quality_score: row[17] ?? null,
      eng_score: meta[0] || null,
      orig_score: meta[1] || null,
      trans_score: meta[2] || null,
      ar_nat_score: meta[3] || null,
      wave_id: meta[4] || "",
      rewrite_cycles: meta[5] || 0,
      updated_at: meta[6] || "",
      reason_code: "",
      reason_note: "",
      dynamic_mode: dynMode,
      dynamic_text_en: row[20] || "",
      dynamic_text_ar: row[21] || "",
      choice_prompt_en: row[22] || "",
      choice_prompt_ar: row[23] || "",
      choice_options_en: choiceOptsEn,
      choice_options_ar: row[25] || [],
      has_dynamic: Boolean(dynMode && (row[20] || row[21])),
      has_choice: Boolean((row[22] || row[23]) && choiceOptsEn.length >= 2),
      text_nl: "",
      follow_up_nl: "",
      twist_variant_nl: "",
      dynamic_text_nl: "",
      choice_prompt_nl: "",
      choice_options_nl: [],
      text_nl_a2: "",
      follow_up_nl_a2: "",
      twist_variant_nl_a2: "",
      dynamic_text_nl_a2: "",
      choice_prompt_nl_a2: "",
      choice_options_nl_a2: [],
    };
    item._search = buildSearchBlob(item);
    items.push(item);
    byId.set(id, item);
  }

  state.prodCount = items.length;

  // Hydrate deleted/quarantined/duplicate/rejected questions
  const dEnums = delData.enums;
  const reasonSet = new Set();
  for (const row of delData.q) {
    const id = row[0];
    const dynMode = row[20] || "";
    const coEn = row[25] || [];
    const rCode = row[17] || "";
    if (rCode) reasonSet.add(rCode);
    const item = {
      id,
      status: row[1],
      text_en: row[2] || "",
      text_ar: row[3] || "",
      follow_up_en: row[4] || "",
      follow_up_ar: row[5] || "",
      twist_variant_en: row[6] || "",
      twist_variant_ar: row[7] || "",
      primary_category: dEnums.c[row[8]] || "familiarity",
      boundary_tier: dEnums.b[row[9]] || "tier_2_casual_candid",
      tier_level: (row[9] ?? 1) + 1,
      answer_mechanic: dEnums.m[row[10]] || "story",
      themes: (row[11] || []).map((i) => dEnums.t[i]).filter(Boolean),
      quality_score: row[12],
      eng_score: row[13],
      orig_score: row[14],
      trans_score: row[15],
      ar_nat_score: row[16],
      reason_code: rCode,
      reason_note: row[18] || "",
      updated_at: row[19] || "",
      wave_id: "",
      rewrite_cycles: 0,
      dynamic_mode: dynMode,
      dynamic_text_en: row[21] || "",
      dynamic_text_ar: row[22] || "",
      choice_prompt_en: row[23] || "",
      choice_prompt_ar: row[24] || "",
      choice_options_en: coEn,
      choice_options_ar: row[26] || [],
      scores9: row[27] || [],
      has_dynamic: Boolean(dynMode && (row[21] || row[22])),
      has_choice: Boolean((row[23] || row[24]) && coEn.length >= 2),
      text_nl: "",
      text_nl_a2: "",
    };
    item._search = buildSearchBlob(item);
    items.push(item);
    byId.set(id, item);
  }

  state.deletedCount = delData.q.length;
  state.deleteReasons = Array.from(reasonSet).sort();
  state.allItems = items;
  state.itemById = byId;
}

async function ensureDutchLoaded() {
  if (state.dutchLoaded) return true;
  if (state.dutchLoading) return false;
  state.dutchLoading = true;
  $("toggleDutchLabel").textContent = t("nlLoading");
  $("toggleDutchBtn").disabled = true;
  try {
    const [nlRes, a2Res] = await Promise.all([
      fetch(`data/lang_nl.min.json?v=${ADMIN_VERSION}`),
      fetch(`data/lang_nl_a2.min.json?v=${ADMIN_VERSION}`),
    ]);
    if (!nlRes.ok || !a2Res.ok) throw new Error("Dutch packs failed to load");
    const [nlData, a2Data] = await Promise.all([nlRes.json(), a2Res.json()]);

    const hydrate = (data, suffix) => {
      const m = data.m || {};
      for (const [id, arr] of Object.entries(m)) {
        const item = state.itemById.get(id);
        if (!item) continue;
        item[`text_${suffix}`] = arr[0] || "";
        item[`follow_up_${suffix}`] = arr[1] || "";
        item[`twist_variant_${suffix}`] = arr[2] || "";
        item[`dynamic_text_${suffix}`] = arr[3] || "";
        item[`choice_prompt_${suffix}`] = arr[4] || "";
        item[`choice_options_${suffix}`] = arr[5] || [];
      }
    };
    hydrate(nlData, "nl");
    hydrate(a2Data, "nl_a2");

    for (const item of state.allItems) {
      if (item.text_nl || item.text_nl_a2) {
        item._search = buildSearchBlob(item);
      }
    }

    state.dutchLoaded = true;
    showToast(t("nlLoadedToast"));
    return true;
  } catch (err) {
    console.warn(err);
    showToast("Failed to load Dutch packs");
    return false;
  } finally {
    state.dutchLoading = false;
    $("toggleDutchBtn").disabled = false;
    updateDutchButton();
  }
}

function updateDutchButton() {
  const btn = $("toggleDutchBtn");
  btn.classList.toggle("active", state.showDutch);
  btn.setAttribute("aria-pressed", state.showDutch ? "true" : "false");
  $("toggleDutchLabel").textContent = state.showDutch ? t("nlHide") : t("nlShow");
}

// Filtering & sorting
function getMetricValue(item, metric) {
  if (metric === "engagement") return item.eng_score;
  if (metric === "originality") return item.orig_score;
  if (metric === "translation") return item.trans_score;
  if (metric === "arabic") return item.ar_nat_score;
  return item.quality_score;
}

function applyFiltersAndRender(resetPage = true) {
  const f = state.filters;
  const search = f.search.trim().toLowerCase();
  const minS = normalizeScoreBound(f.minScore);
  const maxS = normalizeScoreBound(f.maxScore);
  const playerDownOnly = state.activePreset === "player_down";

  const out = [];
  for (const item of state.allItems) {
    // Status
    if (f.status === "production" && item.status !== "production") continue;
    if (f.status === "all_deleted" && item.status === "production") continue;
    if (
      f.status !== "all" &&
      f.status !== "production" &&
      f.status !== "all_deleted" &&
      item.status !== f.status
    ) continue;

    // Tier multi-select
    if (f.tiers.size > 0 && !f.tiers.has(item.tier_level)) continue;

    // Category
    if (f.category === "philosophy_intellectual") {
      if (item.primary_category !== "intellectual" && item.answer_mechanic !== "philosophy") continue;
    } else if (f.category !== "all" && item.primary_category !== f.category) {
      continue;
    }

    // Mechanic
    if (f.mechanic !== "all" && item.answer_mechanic !== f.mechanic) continue;

    // Theme
    if (f.theme !== "all" && !(item.themes || []).includes(f.theme)) continue;

    // Card mode
    if (f.mode === "standard" && (item.has_dynamic || item.has_choice)) continue;
    if (f.mode === "dynamic" && !item.has_dynamic) continue;
    if (f.mode === "choice_predict" && !item.has_choice) continue;

    // Delete reason
    if (f.deleteReason !== "all" && item.reason_code !== f.deleteReason) continue;

    // Score bounds
    if (minS !== null || maxS !== null) {
      const sv = getMetricValue(item, f.scoreMetric);
      if (sv === null || sv === undefined) continue;
      if (minS !== null && sv < minS) continue;
      if (maxS !== null && sv > maxS) continue;
    }

    // Player negative votes quick preset
    if (playerDownOnly) {
      const fb = state.playerFb.get(item.id);
      if (!fb || fb.down <= 0) continue;
    }

    // Review filter
    const rev = state.reviews[item.id];
    const hasAction = Boolean(rev && rev.action);
    const hasComment = Boolean(rev && (rev.comment || "").trim());
    if (f.reviewFilter === "any_reviewed" && !(hasAction || hasComment)) continue;
    if (f.reviewFilter === "unreviewed" && (hasAction || hasComment)) continue;
    if (f.reviewFilter === "has_comment" && !hasComment) continue;
    if (["delete", "edit", "restore", "keep"].includes(f.reviewFilter) && rev?.action !== f.reviewFilter) continue;

    // Search
    if (search) {
      const inBlob = item._search.includes(search);
      const inComment = (rev?.comment || "").toLowerCase().includes(search);
      if (!inBlob && !inComment) continue;
    }

    out.push(item);
  }

  // Sort
  const cmpNullLast = (a, b, asc) => {
    const aNull = a === null || a === undefined;
    const bNull = b === null || b === undefined;
    if (aNull && bNull) return 0;
    if (aNull) return 1;
    if (bNull) return -1;
    return asc ? a - b : b - a;
  };

  out.sort((a, b) => {
    switch (f.sort) {
      case "quality_asc":
        return cmpNullLast(a.quality_score, b.quality_score, true) || a.id.localeCompare(b.id);
      case "quality_desc":
        return cmpNullLast(a.quality_score, b.quality_score, false) || a.id.localeCompare(b.id);
      case "eng_asc":
        return cmpNullLast(a.eng_score, b.eng_score, true) || cmpNullLast(a.quality_score, b.quality_score, true);
      case "orig_asc":
        return cmpNullLast(a.orig_score, b.orig_score, true) || cmpNullLast(a.quality_score, b.quality_score, true);
      case "ar_asc":
        return cmpNullLast(a.ar_nat_score, b.ar_nat_score, true) || cmpNullLast(a.quality_score, b.quality_score, true);
      case "tier_asc":
        return a.tier_level - b.tier_level || cmpNullLast(a.quality_score, b.quality_score, true);
      case "tier_desc":
        return b.tier_level - a.tier_level || cmpNullLast(a.quality_score, b.quality_score, true);
      case "player_down_desc": {
        const da = state.playerFb.get(a.id)?.down || 0;
        const db = state.playerFb.get(b.id)?.down || 0;
        return db - da || cmpNullLast(a.quality_score, b.quality_score, true);
      }
      case "reviewed_desc": {
        const ta = state.reviews[a.id]?.updated_at || "";
        const tb = state.reviews[b.id]?.updated_at || "";
        return tb.localeCompare(ta) || cmpNullLast(a.quality_score, b.quality_score, true);
      }
      default:
        return cmpNullLast(a.quality_score, b.quality_score, true);
    }
  });

  // Top/Bottom N limit
  const sliced = f.limit > 0 ? out.slice(0, f.limit) : out;
  state.filtered = sliced;

  if (resetPage) state.filters.page = 1;
  const totalPages = Math.max(1, Math.ceil(sliced.length / f.pageSize));
  if (state.filters.page > totalPages) state.filters.page = totalPages;

  updateKpis();
  updateSortIndicators();
  renderTable();
  renderPagination();
}

function updateKpis() {
  $("kpiMatchVal").textContent = fmtNum(state.filtered.length);
  $("kpiMatchSub").textContent = t("kpiMatchSub", state.allItems.length);
  $("kpiLiveVal").textContent = fmtNum(state.prodCount);
  $("kpiDeletedVal").textContent = fmtNum(state.deletedCount);

  let sum = 0;
  let cnt = 0;
  for (const item of state.filtered) {
    if (item.quality_score !== null && item.quality_score !== undefined) {
      sum += item.quality_score;
      cnt++;
    }
  }
  $("kpiAvgVal").textContent = cnt > 0 ? `${(sum / cnt / 10).toFixed(2)} / 10` : "—";
  $("kpiAvgSub").textContent = cnt > 0 ? `${(sum / cnt).toFixed(1)} · ${t("kpiAvgSub")}` : t("kpiAvgSub");
  updateExportCounts();
}

function updateExportCounts() {
  let del = 0, edt = 0, rst = 0, kp = 0, cmt = 0;
  const vals = Object.values(state.reviews);
  for (const r of vals) {
    if (r.action === "delete") del++;
    else if (r.action === "edit") edt++;
    else if (r.action === "restore") rst++;
    else if (r.action === "keep") kp++;
    if ((r.comment || "").trim()) cmt++;
  }
  $("kpiReviewedVal").textContent = fmtNum(vals.length);
  $("cntDelete").textContent = `🗑️ ${t("actDelete")}: ${del}`;
  $("cntEdit").textContent = `✏️ ${t("actEdit")}: ${edt}`;
  $("cntRestore").textContent = `♻️ ${t("actRestore")}: ${rst}`;
  $("cntKeep").textContent = `✅ ${t("actKeep")}: ${kp}`;
  $("cntComment").textContent = `💬 ${state.uiLang === "en" ? "Notes" : "كومنت"}: ${cmt}`;
}

function updateSortIndicators() {
  document.querySelectorAll(".admin-table thead th.sortable").forEach((th) => {
    const col = th.dataset.sortCol;
    const ind = th.querySelector(".sort-ind");
    if (!ind) return;
    if (col === "quality") {
      ind.textContent = state.filters.sort === "quality_asc" ? "↑" : state.filters.sort === "quality_desc" ? "↓" : "";
    } else if (col === "tier") {
      ind.textContent = state.filters.sort === "tier_asc" ? "↑" : state.filters.sort === "tier_desc" ? "↓" : "";
    } else if (col === "player_down") {
      ind.textContent = state.filters.sort === "player_down_desc" ? "↓" : "";
    }
  });
}

function statusBadgeHtml(status) {
  if (status === "production") return `<span class="badge badge-live">${escHtml(t("stLive"))}</span>`;
  if (status === "quarantined_silly") return `<span class="badge badge-silly">${escHtml(t("stSilly"))}</span>`;
  if (status === "archived_duplicate") return `<span class="badge badge-dup">${escHtml(t("stDup"))}</span>`;
  return `<span class="badge badge-rej">${escHtml(t("stRej"))}</span>`;
}

function renderDetailHtml(item) {
  const dutchSection = state.dutchLoaded
    ? `
      <div class="lang-block" dir="ltr">
        <div class="lang-block-head">🇳🇱 Nederlands (NL)</div>
        ${item.text_nl ? `<p><strong>${escHtml(item.text_nl)}</strong></p>` : `<p class="muted">—</p>`}
        ${item.follow_up_nl ? `<p><span class="sub-lbl">Follow-up:</span> ${escHtml(item.follow_up_nl)}</p>` : ""}
        ${item.twist_variant_nl ? `<p><span class="sub-lbl">Twist:</span> ${escHtml(item.twist_variant_nl)}</p>` : ""}
        ${item.dynamic_text_nl ? `<p><span class="sub-lbl">Dynamic (${escHtml(item.dynamic_mode)}):</span> ${escHtml(item.dynamic_text_nl)}</p>` : ""}
        ${item.choice_prompt_nl ? `<p><span class="sub-lbl">Choice:</span> ${escHtml(item.choice_prompt_nl)}</p>` : ""}
        ${(item.choice_options_nl || []).length ? `<ul class="choice-list">${item.choice_options_nl.map((o) => `<li>${escHtml(o)}</li>`).join("")}</ul>` : ""}
      </div>
      <div class="lang-block" dir="ltr">
        <div class="lang-block-head">🇳🇱 Nederlands A2</div>
        ${item.text_nl_a2 ? `<p><strong>${escHtml(item.text_nl_a2)}</strong></p>` : `<p class="muted">—</p>`}
        ${item.follow_up_nl_a2 ? `<p><span class="sub-lbl">Extra vraag:</span> ${escHtml(item.follow_up_nl_a2)}</p>` : ""}
        ${item.twist_variant_nl_a2 ? `<p><span class="sub-lbl">Draai:</span> ${escHtml(item.twist_variant_nl_a2)}</p>` : ""}
        ${item.dynamic_text_nl_a2 ? `<p><span class="sub-lbl">Met namen:</span> ${escHtml(item.dynamic_text_nl_a2)}</p>` : ""}
        ${item.choice_prompt_nl_a2 ? `<p><span class="sub-lbl">Keuzevraag:</span> ${escHtml(item.choice_prompt_nl_a2)}</p>` : ""}
        ${(item.choice_options_nl_a2 || []).length ? `<ul class="choice-list">${item.choice_options_nl_a2.map((o) => `<li>${escHtml(o)}</li>`).join("")}</ul>` : ""}
      </div>
    `
    : `<button type="button" class="btn btn-secondary btn-sm" data-load-dutch="1">${escHtml(t("loadDutchInside"))}</button>`;

  const subScores = [
    [state.uiLang === "en" ? "Quality" : "الجودة", item.quality_score],
    [t("subEng"), item.eng_score],
    [t("subOrig"), item.orig_score],
    [t("subTrans"), item.trans_score],
    [t("subAr"), item.ar_nat_score],
  ];

  const slidersHtml = SLIDER_META.map((s) => {
    const val = item.scores9?.[s.idx];
    const pct = val !== null && val !== undefined ? Math.max(0, Math.min(100, val)) : 0;
    const lbl = state.uiLang === "en" ? s.en : s.ar;
    return `
      <div class="s9-item">
        <div class="s9-head"><span>${escHtml(lbl)}</span><strong>${val ?? "—"}</strong></div>
        <div class="s9-track"><div class="s9-fill" style="width:${pct}%"></div></div>
      </div>
    `;
  }).join("");

  const themesStr = (item.themes || []).map(themeLabel).join(" · ");

  return `
    <div class="detail-card">
      <div class="detail-section">
        <h4>${escHtml(state.uiLang === "en" ? "Full Multilingual Card" : "الكارت الكامل بكل اللغات")}</h4>
        <div class="lang-block" dir="rtl">
          <div class="lang-block-head">🇪🇬 العربية</div>
          <p><strong>${escHtml(item.text_ar)}</strong></p>
          ${item.follow_up_ar ? `<p><span class="sub-lbl">${escHtml(t("fuLbl"))}</span> ${escHtml(item.follow_up_ar)}</p>` : ""}
          ${item.twist_variant_ar ? `<p><span class="sub-lbl">${escHtml(t("twLbl"))}</span> ${escHtml(item.twist_variant_ar)}</p>` : ""}
          ${item.dynamic_text_ar ? `<p><span class="sub-lbl">${escHtml(t("dynLbl"))}</span> ${escHtml(item.dynamic_text_ar)}</p>` : ""}
          ${item.choice_prompt_ar ? `<p><span class="sub-lbl">${escHtml(t("cpLbl"))}</span> ${escHtml(item.choice_prompt_ar)}</p>` : ""}
          ${(item.choice_options_ar || []).length ? `<ul class="choice-list">${item.choice_options_ar.map((o) => `<li>${escHtml(o)}</li>`).join("")}</ul>` : ""}
        </div>
        <div class="lang-block" dir="ltr">
          <div class="lang-block-head">🇬🇧 English</div>
          <p><strong>${escHtml(item.text_en)}</strong></p>
          ${item.follow_up_en ? `<p><span class="sub-lbl">Follow-up:</span> ${escHtml(item.follow_up_en)}</p>` : ""}
          ${item.twist_variant_en ? `<p><span class="sub-lbl">Twist:</span> ${escHtml(item.twist_variant_en)}</p>` : ""}
          ${item.dynamic_text_en ? `<p><span class="sub-lbl">Dynamic (${escHtml(item.dynamic_mode)}):</span> ${escHtml(item.dynamic_text_en)}</p>` : ""}
          ${item.choice_prompt_en ? `<p><span class="sub-lbl">Choice:</span> ${escHtml(item.choice_prompt_en)}</p>` : ""}
          ${(item.choice_options_en || []).length ? `<ul class="choice-list">${item.choice_options_en.map((o) => `<li>${escHtml(o)}</li>`).join("")}</ul>` : ""}
        </div>
        ${dutchSection}
      </div>

      <div class="detail-section">
        <h4>${escHtml(t("scoresTitle"))}</h4>
        <div class="scores5-grid">
          ${subScores
            .map(
              ([lbl, val]) => `
            <div class="score-chip">
              <span>${escHtml(lbl)}</span>
              <strong>${val !== null && val !== undefined ? `${fmtScore10(val)} (${val})` : "—"}</strong>
            </div>`
            )
            .join("")}
        </div>

        <h4>${escHtml(t("slidersTitle"))}</h4>
        <div class="sliders9-grid">${slidersHtml}</div>

        <h4>${escHtml(t("techMeta"))}</h4>
        <div class="meta-kv">
          <div><strong>ID:</strong> <code>${escHtml(item.id)}</code></div>
          <div><strong>Themes:</strong> ${escHtml(themesStr || "—")}</div>
          ${item.dynamic_mode ? `<div><strong>Dynamic mode:</strong> ${escHtml(item.dynamic_mode)}</div>` : ""}
          ${item.wave_id ? `<div><strong>Wave:</strong> ${escHtml(item.wave_id)}</div>` : ""}
          ${item.rewrite_cycles ? `<div><strong>Rewrites:</strong> ${escHtml(item.rewrite_cycles)}</div>` : ""}
          ${item.updated_at ? `<div><strong>Updated:</strong> ${escHtml(item.updated_at)}</div>` : ""}
          ${item.reason_code ? `<div><strong>Reason code:</strong> <code>${escHtml(item.reason_code)}</code></div>` : ""}
          ${item.reason_note ? `<div><strong>Reason note:</strong> ${escHtml(item.reason_note)}</div>` : ""}
        </div>
      </div>
    </div>
  `;
}

function renderTable() {
  const tbody = $("questionsTbody");
  const empty = $("emptyState");
  const list = state.filtered;
  if (!list.length) {
    tbody.innerHTML = "";
    empty.classList.remove("hidden");
    return;
  }
  empty.classList.add("hidden");

  const start = (state.filters.page - 1) * state.filters.pageSize;
  const pageItems = list.slice(start, start + state.filters.pageSize);
  const htmlParts = [];

  for (let i = 0; i < pageItems.length; i++) {
    const item = pageItems[i];
    const rowNum = start + i + 1;
    const rev = state.reviews[item.id] || { action: "", comment: "" };
    const fb = state.playerFb.get(item.id);
    const tMeta = tierMeta(item.boundary_tier);
    const isExp = state.expandedIds.has(item.id);

    const actionClass = rev.action ? `has-action-${rev.action}` : "";

    const actionBtns = item.status === "production"
      ? `
        <button type="button" class="act-btn ${rev.action === "keep" ? "active-keep" : ""}" data-act="keep" data-id="${escHtml(item.id)}" title="${escHtml(t("actKeep"))}">✅</button>
        <button type="button" class="act-btn ${rev.action === "edit" ? "active-edit" : ""}" data-act="edit" data-id="${escHtml(item.id)}" title="${escHtml(t("actEdit"))}">✏️</button>
        <button type="button" class="act-btn ${rev.action === "delete" ? "active-delete" : ""}" data-act="delete" data-id="${escHtml(item.id)}" title="${escHtml(t("actDelete"))}">🗑️</button>
      `
      : `
        <button type="button" class="act-btn ${rev.action === "restore" ? "active-restore" : ""}" data-act="restore" data-id="${escHtml(item.id)}" title="${escHtml(t("actRestore"))}">♻️</button>
        <button type="button" class="act-btn ${rev.action === "edit" ? "active-edit" : ""}" data-act="edit" data-id="${escHtml(item.id)}" title="${escHtml(t("actEdit"))}">✏️</button>
        <button type="button" class="act-btn ${rev.action === "keep" ? "active-keep" : ""}" data-act="keep" data-id="${escHtml(item.id)}" title="${escHtml(t("actConfirmDel"))}">✅</button>
      `;

    const actionLbl = rev.action
      ? (rev.action === "delete" ? t("actDelete") : rev.action === "edit" ? t("actEdit") : rev.action === "restore" ? t("actRestore") : (item.status === "production" ? t("actKeep") : t("actConfirmDel")))
      : "";

    const fbHtml = fb
      ? `<div class="fb-pills">
          <span class="fb-up">👍 ${fb.up}</span>
          <span class="fb-down">👎 ${fb.down}</span>
          <span class="fb-skip">⏭️ ${fb.skip}</span>
        </div>`
      : `<span class="fb-zero">—</span>`;

    const reasonHtml = item.status !== "production" && (item.reason_code || item.reason_note)
      ? `<div class="reason-banner">
          <strong>${escHtml(t("reasonLabel"))}</strong> ${escHtml(reasonLabel(item.reason_code))}
          <code>${escHtml(item.reason_code)}</code>
          ${item.reason_note ? `<div dir="ltr" style="text-align:start;margin-top:3px">${escHtml(item.reason_note)}</div>` : ""}
        </div>`
      : "";

    const nlPreview = state.showDutch && state.dutchLoaded
      ? `${item.text_nl ? `<div class="q-text-nl"><strong>NL</strong> ${escHtml(item.text_nl)}</div>` : ""}
         ${item.text_nl_a2 ? `<div class="q-text-nl"><strong>A2</strong> ${escHtml(item.text_nl_a2)}</div>` : ""}`
      : "";

    htmlParts.push(`
      <tr class="q-row ${actionClass}" data-row-id="${escHtml(item.id)}">
        <td class="idx-cell">${rowNum}</td>
        <td>
          <div class="q-text-ar">${escHtml(item.text_ar)}</div>
          <div class="q-text-en">${escHtml(item.text_en)}</div>
          ${nlPreview}
          ${reasonHtml}
          <div class="q-row-tools">
            <button type="button" class="mini-tool-btn ${isExp ? "open" : ""}" data-expand="${escHtml(item.id)}">${escHtml(isExp ? t("detailsClose") : t("detailsOpen"))}</button>
            <button type="button" class="mini-tool-btn" data-copy-id="${escHtml(item.id)}">${escHtml(t("copyId"))}: ${escHtml(item.id.slice(0, 8))}</button>
          </div>
        </td>
        <td>
          <div class="meta-stack">
            ${statusBadgeHtml(item.status)}
            <span class="badge" style="color:${tMeta.color};border-color:${tMeta.color}66">T${tMeta.level} · ${escHtml(state.uiLang === "en" ? tMeta.shortEn : tMeta.shortAr)}</span>
            <span class="badge">${escHtml(catLabel(item.primary_category))}</span>
            <span class="badge">${escHtml(mechLabel(item.answer_mechanic))}</span>
            ${item.has_dynamic ? `<span class="badge badge-mode-dyn">🎲 ${escHtml(t("modeDyn"))}</span>` : ""}
            ${item.has_choice ? `<span class="badge badge-mode-choice">🎯 ${escHtml(t("modeChoice"))}</span>` : ""}
          </div>
        </td>
        <td class="score-cell">
          <div class="score-main ${scoreClass(item.quality_score)}">
            ${item.quality_score !== null && item.quality_score !== undefined
              ? `${fmtScore10(item.quality_score)} <small>(${item.quality_score})</small>`
              : "—"}
          </div>
          <div class="sub-scores">
            <span>${escHtml(t("subEng"))}: ${item.eng_score ?? "—"}</span>
            <span>${escHtml(t("subOrig"))}: ${item.orig_score ?? "—"}</span>
            <span>${escHtml(t("subAr"))}: ${item.ar_nat_score ?? "—"}</span>
          </div>
        </td>
        <td>${fbHtml}</td>
        <td>
          <div class="action-group">${actionBtns}</div>
          ${actionLbl ? `<div class="act-label">${escHtml(actionLbl)}</div>` : ""}
        </td>
        <td>
          <div class="comment-wrap">
            <textarea class="comment-input" rows="2" data-comment-id="${escHtml(item.id)}" placeholder="${escHtml(t("commentPh"))}">${escHtml(rev.comment || "")}</textarea>
            <span class="comment-saved" data-saved-id="${escHtml(item.id)}">${escHtml(t("savedOk"))}</span>
          </div>
        </td>
      </tr>
    `);

    if (isExp) {
      htmlParts.push(`
        <tr class="detail-row" data-detail-id="${escHtml(item.id)}">
          <td colspan="7">${renderDetailHtml(item)}</td>
        </tr>
      `);
    }
  }

  tbody.innerHTML = htmlParts.join("");
}

function renderPagination() {
  const total = state.filtered.length;
  const ps = state.filters.pageSize;
  const totalPages = Math.max(1, Math.ceil(total / ps));
  const page = state.filters.page;
  const from = total ? (page - 1) * ps + 1 : 0;
  const to = Math.min(total, page * ps);
  const infoText = total ? t("pageInfo", from, to, total) : t("pageZero");

  $("topPagerInfo").textContent = infoText;
  $("bottomPagerInfo").textContent = infoText;
  $("topPageTotal").textContent = `/ ${totalPages}`;
  $("bottomPageTotal").textContent = `/ ${totalPages}`;
  $("topPageInput").value = String(page);
  $("bottomPageInput").value = String(page);
  $("topPageInput").max = String(totalPages);
  $("bottomPageInput").max = String(totalPages);

  $("topPrevBtn").disabled = page <= 1;
  $("bottomPrevBtn").disabled = page <= 1;
  $("topNextBtn").disabled = page >= totalPages;
  $("bottomNextBtn").disabled = page >= totalPages;

  // Active filter pill summary
  const f = state.filters;
  const pills = [];
  if (f.tiers.size > 0) pills.push(`T${Array.from(f.tiers).sort().join(",T")}`);
  if (f.minScore !== "") pills.push(`≥ ${f.minScore}`);
  if (f.maxScore !== "") pills.push(`≤ ${f.maxScore}`);
  if (f.limit > 0) pills.push(`Top/Bot ${f.limit}`);
  const sumEl = $("activeFilterSummary");
  if (pills.length) {
    sumEl.textContent = pills.join(" · ");
    sumEl.classList.remove("hidden");
  } else {
    sumEl.classList.add("hidden");
  }
}

// Populate dynamic selects & presets
function renderPresets() {
  $("presetsStrip").innerHTML = PRESETS.map((p) => {
    const raw = state.uiLang === "en" ? p.en : p.ar;
    const label = typeof raw === "function" ? raw() : raw;
    return `
    <button type="button" class="preset-pill ${state.activePreset === p.id ? "active" : ""}" data-preset="${p.id}">
      ${escHtml(label)}
    </button>`;
  }).join("");
}

function renderTierPills() {
  $("tierPills").innerHTML = BOUNDARY_META.map(
    (b) => `
    <button type="button" class="tier-toggle ${state.filters.tiers.has(b.level) ? "active" : ""}"
      data-tier="${b.level}"
      style="--t-col:${b.color};--t-bg:${b.color}2e">
      T${b.level} · ${escHtml(state.uiLang === "en" ? b.shortEn : b.shortAr)}
    </button>`
  ).join("");
}

function populateSelects() {
  // Categories
  const curCat = state.filters.category;
  $("categorySelect").innerHTML = `
    <option value="all">${escHtml(t("all"))}</option>
    <option value="philosophy_intellectual">${escHtml(t("philCombo"))}</option>
    ${Object.keys(CATEGORY_LABELS).map((k) => `<option value="${k}">${escHtml(catLabel(k))}</option>`).join("")}
  `;
  $("categorySelect").value = curCat;

  // Mechanics
  const curMech = state.filters.mechanic;
  $("mechanicSelect").innerHTML = `
    <option value="all">${escHtml(t("all"))}</option>
    ${Object.keys(MECHANIC_LABELS).map((k) => `<option value="${k}">${escHtml(mechLabel(k))}</option>`).join("")}
  `;
  $("mechanicSelect").value = curMech;

  // Themes
  const curTheme = state.filters.theme;
  $("themeSelect").innerHTML = `
    <option value="all">${escHtml(t("all"))}</option>
    <option value="universal">${escHtml(themeLabel("universal"))}</option>
    ${Object.keys(THEME_LABELS).map((k) => `<option value="${k}">${escHtml(themeLabel(k))}</option>`).join("")}
  `;
  $("themeSelect").value = curTheme;

  // Delete reasons
  const curReason = state.filters.deleteReason;
  $("deleteReasonSelect").innerHTML = `
    <option value="all">${escHtml(t("all"))}</option>
    ${state.deleteReasons.map((r) => `<option value="${escHtml(r)}">${escHtml(reasonLabel(r))}</option>`).join("")}
  `;
  $("deleteReasonSelect").value = curReason;
}

function applyUiLang() {
  const isEn = state.uiLang === "en";
  document.documentElement.lang = isEn ? "en" : "ar";
  document.documentElement.dir = isEn ? "ltr" : "rtl";
  document.title = isEn ? "AfterTen · Admin Question Studio" : "AfterTen · استوديو الأدمن";

  $("brandTitle").textContent = t("brandTitle");
  $("brandSub").textContent = t("brandSub");
  $("uiLangLabel").textContent = isEn ? "عربي" : "EN";
  updateDutchButton();
  setCloudStatus(state.cloudReady ? "cloud" : "local");

  $("kpiMatchLabel").textContent = t("kpiMatch");
  $("kpiLiveLabel").textContent = t("kpiLive");
  $("kpiLiveSub").textContent = t("kpiLiveSub");
  $("kpiDeletedLabel").textContent = t("kpiDeleted");
  $("kpiDeletedSub").textContent = t("kpiDeletedSub");
  $("kpiAvgLabel").textContent = t("kpiAvg");
  $("kpiReviewedLabel").textContent = t("kpiRev");
  $("kpiReviewedSub").textContent = t("kpiRevSub");

  $("copyAgentBtn").textContent = t("copyAgent");
  $("clearReviewsBtn").textContent = state.clearConfirm ? t("clearConfirm") : t("clearBtn");
  $("toggleFiltersLabel").textContent = t("toggleFilters");
  $("resetFiltersLabel").textContent = t("resetFilters");
  $("tierFilterLabel").textContent = t("tierFilter");
  $("searchInput").placeholder = t("searchPh");

  $("thQuestion").textContent = t("qHdr");
  $("thMeta").firstChild.textContent = `${t("metaHdr")} `;
  $("thScore").firstChild.textContent = `${t("scoreHdr")} `;
  $("thFb").firstChild.textContent = `${t("fbHdr")} `;
  $("thAction").textContent = t("actionHdr");
  $("thComment").textContent = t("commentHdr");

  $("topPrevBtn").textContent = t("prev");
  $("bottomPrevBtn").textContent = t("prev");
  $("topNextBtn").textContent = t("next");
  $("bottomNextBtn").textContent = t("next");
  $("lblPageTop").textContent = t("pageWord");
  $("lblPageBottom").textContent = t("pageWord");

  $("emptyTitle").textContent = t("emptyTitle");
  $("emptySub").textContent = t("emptySub");

  // Status select labels
  const stMap = {
    all: t("allProdAndDel"),
    production: t("prodOnly"),
    all_deleted: t("allDel"),
    quarantined_silly: t("sillyDel"),
    archived_duplicate: t("dupDel"),
    rejected: t("rejDel"),
  };
  Array.from($("statusSelect").options).forEach((opt) => {
    if (stMap[opt.value]) opt.textContent = stMap[opt.value];
  });

  // Translate all remaining filter field labels & option texts cleanly
  const lbls = isEn
    ? {
        lblStatus: "Status",
        lblCategory: "Category",
        lblMechanic: "Answer Mechanic",
        lblTheme: "Theme Flavor",
        lblMode: "Card Mode",
        lblScoreMetric: "Score Metric",
        lblMinScoreTxt: "Min Score (≥)",
        hintMinScore: "0–10 or 0–100",
        lblMaxScoreTxt: "Max Score (≤)",
        hintMaxScore: "0–10 or 0–100",
        lblDeleteReason: "Delete Reason",
        lblReviewFilter: "Review Status",
        lblSort: "Sort By",
        lblLimit: "Limit (Top/Worst N)",
        lblPageSize: "Rows per Page",
      }
    : {
        lblStatus: "الحالة",
        lblCategory: "التصنيف",
        lblMechanic: "نوع الإجابة / الميكانيك",
        lblTheme: "الموضوع (Theme)",
        lblMode: "شكل الكارت",
        lblScoreMetric: "معيار السكور",
        lblMinScoreTxt: "من سكور (≥)",
        hintMinScore: "0–10 أو 0–100",
        lblMaxScoreTxt: "إلى سكور (≤)",
        hintMaxScore: "0–10 أو 0–100",
        lblDeleteReason: "سبب الحذف",
        lblReviewFilter: "حالة مراجعتك",
        lblSort: "الترتيب",
        lblLimit: "حد العرض (أسوأ/أعلى N)",
        lblPageSize: "عدد الصفوف بالصفحة",
      };
  for (const [id, text] of Object.entries(lbls)) {
    if ($(id)) $(id).textContent = text;
  }
  $("minScoreInput").placeholder = isEn ? "e.g. 8 or 85" : "مثال: 8 أو 85";
  $("maxScoreInput").placeholder = isEn ? "e.g. 8.9 or 89" : "مثال: 8.9 أو 89";

  const optMaps = {
    modeSelect: isEn
      ? { all: "All", standard: "Standard", dynamic: "Dynamic Names", choice_predict: "Choice Predict" }
      : { all: "الكل", standard: "عادي (Standard)", dynamic: "ديناميكي بالأسماء", choice_predict: "توقع واختيارات" },
    scoreMetricSelect: isEn
      ? { quality: "Overall Quality", engagement: "Engagement", originality: "Originality", translation: "Translation", arabic: "Arabic Naturalness" }
      : { quality: "الجودة الكلية", engagement: "التفاعل (Engagement)", originality: "الأصالة (Originality)", translation: "دقة الترجمة", arabic: "طبيعية العربي" },
    reviewFilterSelect: isEn
      ? { all: "All", any_reviewed: "Has Action or Comment", unreviewed: "Unreviewed", delete: "Action: Delete 🗑️", edit: "Action: Edit ✏️", restore: "Action: Restore ♻️", keep: "Action: Keep ✅", has_comment: "Has Comment Only 💬" }
      : { all: "الكل", any_reviewed: "عليها قرار أو كومنت", unreviewed: "لم تُراجع بعد", delete: "قرار: حذف 🗑️", edit: "قرار: تعديل ✏️", restore: "قرار: استرجاع ♻️", keep: "قرار: تمام ✅", has_comment: "عليها كومنت فقط 💬" },
    sortSelect: isEn
      ? { quality_asc: "Quality: Worst First ↑", quality_desc: "Quality: Best First ↓", eng_asc: "Engagement: Lowest ↑", orig_asc: "Originality: Lowest ↑", ar_asc: "Arabic: Lowest ↑", tier_asc: "Tier: 1 → 5", tier_desc: "Tier: 5 → 1", player_down_desc: "👎 Player Downvotes ↓", reviewed_desc: "Recently Reviewed ↓" }
      : { quality_asc: "الجودة: من الأسوأ للأفضل ↑", quality_desc: "الجودة: من الأفضل للأسوأ ↓", eng_asc: "التفاعل: من الأقل ↑", orig_asc: "الأصالة: من الأقل ↑", ar_asc: "طبيعية العربي: من الأقل ↑", tier_asc: "التير: 1 ← 5", tier_desc: "التير: 5 ← 1", player_down_desc: "👎 تقييم اللاعبين السلبي ↓", reviewed_desc: "الأحدث مراجعة ↓" },
    limitSelect: isEn
      ? { "0": "All results", "100": "First 100", "500": "First 500", "1000": "First 1,000", "2000": "First 2,000" }
      : { "0": "كل النتائج", "100": "أول 100", "500": "أول 500", "1000": "أول 1000", "2000": "أول 2000" },
  };
  for (const [selId, map] of Object.entries(optMaps)) {
    const sel = $(selId);
    if (!sel) continue;
    Array.from(sel.options).forEach((opt) => {
      if (map[opt.value]) opt.textContent = map[opt.value];
    });
  }

  renderPresets();
  renderTierPills();
  populateSelects();
  updateKpis();
  renderTable();
  renderPagination();
}

function resetFiltersToDefault() {
  state.activePreset = "all_live";
  state.filters.search = "";
  state.filters.status = "production";
  state.filters.tiers = new Set();
  state.filters.category = "all";
  state.filters.mechanic = "all";
  state.filters.theme = "all";
  state.filters.mode = "all";
  state.filters.scoreMetric = "quality";
  state.filters.minScore = "";
  state.filters.maxScore = "";
  state.filters.deleteReason = "all";
  state.filters.reviewFilter = "all";
  state.filters.sort = "quality_asc";
  state.filters.limit = 0;
  state.filters.page = 1;
  syncControlsFromState();
  applyFiltersAndRender(true);
}

function syncControlsFromState() {
  const f = state.filters;
  $("searchInput").value = f.search;
  $("clearSearchBtn").classList.toggle("hidden", !f.search);
  $("statusSelect").value = f.status;
  $("categorySelect").value = f.category;
  $("mechanicSelect").value = f.mechanic;
  $("themeSelect").value = f.theme;
  $("modeSelect").value = f.mode;
  $("scoreMetricSelect").value = f.scoreMetric;
  $("minScoreInput").value = f.minScore;
  $("maxScoreInput").value = f.maxScore;
  $("deleteReasonSelect").value = f.deleteReason;
  $("reviewFilterSelect").value = f.reviewFilter;
  $("sortSelect").value = f.sort;
  $("limitSelect").value = String(f.limit);
  $("pageSizeSelect").value = String(f.pageSize);
  renderTierPills();
  renderPresets();
}

function applyPreset(presetId) {
  const p = PRESETS.find((x) => x.id === presetId);
  if (!p) return;
  resetFiltersToDefault();
  state.activePreset = presetId;
  const a = p.apply;
  if (a.status !== undefined) state.filters.status = a.status;
  if (a.tiers !== undefined) state.filters.tiers = new Set(a.tiers);
  if (a.category !== undefined) state.filters.category = a.category;
  if (a.scoreMetric !== undefined) state.filters.scoreMetric = a.scoreMetric;
  if (a.minScore !== undefined) state.filters.minScore = a.minScore;
  if (a.maxScore !== undefined) state.filters.maxScore = a.maxScore;
  if (a.reviewFilter !== undefined) state.filters.reviewFilter = a.reviewFilter;
  if (a.sort !== undefined) state.filters.sort = a.sort;
  if (a.limit !== undefined) state.filters.limit = a.limit;
  syncControlsFromState();
  applyFiltersAndRender(true);
}

// Export helpers
function buildExportRows() {
  const rows = [];
  for (const rev of Object.values(state.reviews)) {
    const item = state.itemById.get(rev.question_id);
    rows.push({
      id: rev.question_id,
      status: item?.status || "unknown",
      tier: item ? `T${item.tier_level}` : "",
      category: item?.primary_category || "",
      quality_score: item?.quality_score ?? null,
      action: rev.action || "comment_only",
      comment: (rev.comment || "").trim(),
      text_ar: item?.text_ar || "",
      text_en: item?.text_en || "",
      reason_code: item?.reason_code || "",
      updated_at: rev.updated_at || "",
    });
  }
  rows.sort((a, b) => b.updated_at.localeCompare(a.updated_at));
  return rows;
}

async function copyForAgent() {
  const rows = buildExportRows();
  if (!rows.length) {
    showToast(t("nothingExport"));
    return;
  }
  const groups = { delete: [], edit: [], restore: [], keep: [], comment_only: [] };
  for (const r of rows) {
    (groups[r.action] || groups.comment_only).push(r);
  }
  const lines = [
    `### AfterTen Admin Review Summary (${rows.length} items)`,
    `- Delete: ${groups.delete.length} | Edit: ${groups.edit.length} | Restore: ${groups.restore.length} | Keep: ${groups.keep.length} | Comment only: ${groups.comment_only.length}`,
    "",
  ];
  for (const [grp, arr] of Object.entries(groups)) {
    if (!arr.length) continue;
    lines.push(`#### ${grp.toUpperCase()} (${arr.length})`);
    for (const r of arr) {
      lines.push(`- \`${r.id}\` [${r.status} · ${r.tier} · Q=${r.quality_score ?? "—"}] ${r.text_ar}${r.comment ? ` — **Note:** ${r.comment}` : ""}`);
    }
    lines.push("");
  }
  lines.push("```json");
  lines.push(JSON.stringify({ schema: "afterten_admin_reviews_v1", exported_at: new Date().toISOString(), items: rows }, null, 2));
  lines.push("```");

  try {
    await navigator.clipboard.writeText(lines.join("\n"));
    showToast(t("copiedAgent", rows.length));
  } catch {
    showToast("Copy blocked — use JSON download instead.");
  }
}

function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function downloadJSON() {
  const rows = buildExportRows();
  if (!rows.length) {
    showToast(t("nothingExport"));
    return;
  }
  const payload = {
    schema: "afterten_admin_reviews_v1",
    exported_at: new Date().toISOString(),
    count: rows.length,
    items: rows,
  };
  triggerDownload(
    new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }),
    `afterten-admin-reviews-${new Date().toISOString().slice(0, 10)}.json`
  );
}

function downloadCSV() {
  const rows = buildExportRows();
  if (!rows.length) {
    showToast(t("nothingExport"));
    return;
  }
  const header = ["id", "status", "tier", "category", "quality_score", "action", "comment", "text_ar", "text_en", "reason_code", "updated_at"];
  const esc = (val) => `"${String(val ?? "").replace(/"/g, '""')}"`;
  const lines = [header.join(",")];
  for (const r of rows) {
    lines.push(header.map((k) => esc(r[k])).join(","));
  }
  triggerDownload(
    new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8" }),
    `afterten-admin-reviews-${new Date().toISOString().slice(0, 10)}.csv`
  );
}

async function clearAllReviews() {
  if (!state.clearConfirm) {
    state.clearConfirm = true;
    $("clearReviewsBtn").textContent = t("clearConfirm");
    $("clearReviewsBtn").classList.add("btn-confirm-danger");
    clearTimeout(state.clearTimer);
    state.clearTimer = setTimeout(() => {
      state.clearConfirm = false;
      $("clearReviewsBtn").textContent = t("clearBtn");
      $("clearReviewsBtn").classList.remove("btn-confirm-danger");
    }, 3500);
    return;
  }
  clearTimeout(state.clearTimer);
  state.clearConfirm = false;
  $("clearReviewsBtn").textContent = t("clearBtn");
  $("clearReviewsBtn").classList.remove("btn-confirm-danger");

  const ids = Object.keys(state.reviews);
  state.reviews = {};
  saveLocalReviews();
  updateExportCounts();
  applyFiltersAndRender(false);

  if (state.cloudReady && state.fbCtx && ids.length) {
    setCloudStatus("saving");
    const { db, fs } = state.fbCtx;
    await Promise.allSettled(ids.map((id) => fs.deleteDoc(fs.doc(db, "admin_reviews", id))));
    setCloudStatus("cloud");
  }
  showToast(t("clearedAll"));
}

// Event binding
function bindEvents() {
  $("uiLangBtn").addEventListener("click", () => {
    state.uiLang = state.uiLang === "ar" ? "en" : "ar";
    localStorage.setItem(UI_LANG_STORAGE_KEY, state.uiLang);
    applyUiLang();
  });

  $("toggleDutchBtn").addEventListener("click", async () => {
    if (!state.dutchLoaded) {
      const ok = await ensureDutchLoaded();
      if (!ok) return;
      state.showDutch = true;
    } else {
      state.showDutch = !state.showDutch;
    }
    updateDutchButton();
    renderTable();
  });

  $("toggleFiltersBtn").addEventListener("click", () => {
    const body = $("filtersBody");
    const collapsed = body.classList.toggle("collapsed-mobile");
    $("toggleFiltersBtn").setAttribute("aria-expanded", collapsed ? "false" : "true");
  });

  $("resetFiltersBtn").addEventListener("click", resetFiltersToDefault);
  $("emptyResetBtn").addEventListener("click", resetFiltersToDefault);
  $("copyAgentBtn").addEventListener("click", copyForAgent);
  $("exportJsonBtn").addEventListener("click", downloadJSON);
  $("exportCsvBtn").addEventListener("click", downloadCSV);
  $("clearReviewsBtn").addEventListener("click", clearAllReviews);

  // Presets
  $("presetsStrip").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-preset]");
    if (btn) applyPreset(btn.dataset.preset);
  });

  // Tier multi-select
  $("tierPills").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-tier]");
    if (!btn) return;
    const lv = Number(btn.dataset.tier);
    if (state.filters.tiers.has(lv)) state.filters.tiers.delete(lv);
    else state.filters.tiers.add(lv);
    state.activePreset = "";
    renderPresets();
    renderTierPills();
    applyFiltersAndRender(true);
  });

  // Debounced search
  let searchTimer = null;
  $("searchInput").addEventListener("input", (e) => {
    const val = e.target.value;
    $("clearSearchBtn").classList.toggle("hidden", !val);
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.filters.search = val;
      applyFiltersAndRender(true);
    }, 180);
  });
  $("clearSearchBtn").addEventListener("click", () => {
    $("searchInput").value = "";
    $("clearSearchBtn").classList.add("hidden");
    state.filters.search = "";
    applyFiltersAndRender(true);
  });

  // Filter selects
  const wireFilter = (id, key, transform = (v) => v) => {
    $(id).addEventListener("change", (e) => {
      state.filters[key] = transform(e.target.value);
      state.activePreset = "";
      renderPresets();
      applyFiltersAndRender(true);
    });
  };
  wireFilter("statusSelect", "status");
  wireFilter("categorySelect", "category");
  wireFilter("mechanicSelect", "mechanic");
  wireFilter("themeSelect", "theme");
  wireFilter("modeSelect", "mode");
  wireFilter("scoreMetricSelect", "scoreMetric");
  wireFilter("deleteReasonSelect", "deleteReason");
  wireFilter("reviewFilterSelect", "reviewFilter");
  wireFilter("sortSelect", "sort");
  wireFilter("limitSelect", "limit", Number);
  wireFilter("pageSizeSelect", "pageSize", Number);

  let scoreTimer = null;
  const wireScore = (id, key) => {
    $(id).addEventListener("input", (e) => {
      clearTimeout(scoreTimer);
      scoreTimer = setTimeout(() => {
        state.filters[key] = e.target.value.trim();
        state.activePreset = "";
        renderPresets();
        applyFiltersAndRender(true);
      }, 200);
    });
  };
  wireScore("minScoreInput", "minScore");
  wireScore("maxScoreInput", "maxScore");

  // Sortable table headers
  document.querySelectorAll(".admin-table thead th.sortable").forEach((th) => {
    th.addEventListener("click", () => {
      const col = th.dataset.sortCol;
      if (col === "quality") {
        state.filters.sort = state.filters.sort === "quality_asc" ? "quality_desc" : "quality_asc";
      } else if (col === "tier") {
        state.filters.sort = state.filters.sort === "tier_asc" ? "tier_desc" : "tier_asc";
      } else if (col === "player_down") {
        state.filters.sort = "player_down_desc";
      }
      state.activePreset = "";
      syncControlsFromState();
      applyFiltersAndRender(true);
    });
  });

  // Pagination
  document.querySelectorAll("[data-page-nav]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const totalPages = Math.max(1, Math.ceil(state.filtered.length / state.filters.pageSize));
      if (btn.dataset.pageNav === "prev" && state.filters.page > 1) state.filters.page--;
      else if (btn.dataset.pageNav === "next" && state.filters.page < totalPages) state.filters.page++;
      renderTable();
      renderPagination();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });

  ["topPageInput", "bottomPageInput"].forEach((id) => {
    $(id).addEventListener("change", (e) => {
      const totalPages = Math.max(1, Math.ceil(state.filtered.length / state.filters.pageSize));
      let n = parseInt(e.target.value, 10);
      if (!Number.isFinite(n) || n < 1) n = 1;
      if (n > totalPages) n = totalPages;
      state.filters.page = n;
      renderTable();
      renderPagination();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });

  // Table delegation (actions, expand, copy ID, load Dutch)
  $("questionsTbody").addEventListener("click", async (e) => {
    const actBtn = e.target.closest("[data-act]");
    if (actBtn) {
      const qid = actBtn.dataset.id;
      const act = actBtn.dataset.act;
      const cur = state.reviews[qid]?.action || "";
      setReview(qid, { action: cur === act ? "" : act }, { saveCloudNow: true });
      renderTable();
      return;
    }

    const expBtn = e.target.closest("[data-expand]");
    if (expBtn) {
      const qid = expBtn.dataset.expand;
      if (state.expandedIds.has(qid)) state.expandedIds.delete(qid);
      else state.expandedIds.add(qid);
      renderTable();
      return;
    }

    const copyBtn = e.target.closest("[data-copy-id]");
    if (copyBtn) {
      try {
        await navigator.clipboard.writeText(copyBtn.dataset.copyId);
        showToast(t("copiedId"));
      } catch {
        showToast(copyBtn.dataset.copyId);
      }
      return;
    }

    const loadNlBtn = e.target.closest("[data-load-dutch]");
    if (loadNlBtn) {
      const ok = await ensureDutchLoaded();
      if (ok) {
        state.showDutch = true;
        updateDutchButton();
        renderTable();
      }
    }
  });

  // Inline comment auto-save (debounce + blur)
  const flashSaved = (qid) => {
    const ind = document.querySelector(`[data-saved-id="${CSS.escape(qid)}"]`);
    if (!ind) return;
    ind.classList.add("show");
    setTimeout(() => ind.classList.remove("show"), 1600);
  };

  $("questionsTbody").addEventListener("input", (e) => {
    const ta = e.target.closest("[data-comment-id]");
    if (!ta) return;
    const qid = ta.dataset.commentId;
    const val = ta.value;
    setReview(qid, { comment: val }, { saveCloudNow: false });
    clearTimeout(state.commentTimers.get(qid));
    const timer = setTimeout(() => {
      persistReviewCloud(qid, state.reviews[qid] || null);
      flashSaved(qid);
    }, 550);
    state.commentTimers.set(qid, timer);
  });

  $("questionsTbody").addEventListener(
    "blur",
    (e) => {
      const ta = e.target.closest("[data-comment-id]");
      if (!ta) return;
      const qid = ta.dataset.commentId;
      clearTimeout(state.commentTimers.get(qid));
      if (state.reviews[qid]) {
        persistReviewCloud(qid, state.reviews[qid]);
        flashSaved(qid);
      }
    },
    true
  );
}

// Init
async function init() {
  state.reviews = loadLocalReviews();
  if (window.innerWidth <= 900) {
    $("filtersBody").classList.add("collapsed-mobile");
  }
  bindEvents();

  try {
    await loadData();
    $("loadingBanner").classList.add("hidden");
    $("adminApp").classList.remove("hidden");
    applyUiLang();
    syncControlsFromState();
    applyFiltersAndRender(true);
    // Non-blocking cloud sync (reviews + live player feedback)
    syncCloudInit();
  } catch (err) {
    console.error("Admin Studio init failed:", err);
    $("loadingBanner").classList.add("hidden");
    $("errorBanner").textContent = `Error loading admin data: ${err.message}`;
    $("errorBanner").classList.remove("hidden");
  }
}

init();
