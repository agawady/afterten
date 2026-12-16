// Local + Firebase Cloud Firestore feedback persistence (up / down / skip), JSON/CSV export, & GitHub Issues reporter.

import { FEEDBACK_WEBHOOK_URL, GITHUB_REPO } from "./config.js";
import { initFirebase, isFirebaseConfigured, normalizePlayerKey } from "./firebaseClient.js";

const STORAGE_KEY = "afterten_question_feedback_v1";

export class FeedbackStore {
  constructor() {
    this.events = this._load();
    this.cloudSynced = false;
  }

  _load() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  _save() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(this.events));
    } catch {
      // Ignore storage quota errors in restricted browsing modes
    }
  }

  _upsertLocal(entry) {
    const idx = this.events.findIndex(
      (e) =>
        e.question_id === entry.question_id &&
        e.room_code === entry.room_code &&
        (e.player_name || "").trim().toLowerCase() === (entry.player_name || "").trim().toLowerCase()
    );
    if (idx >= 0) {
      if (!entry.voted_at || !this.events[idx].voted_at || entry.voted_at >= this.events[idx].voted_at) {
        this.events[idx] = { ...this.events[idx], ...entry };
      }
    } else {
      this.events.unshift(entry);
    }
  }

  async _persistToCloud(entry) {
    if (!isFirebaseConfigured()) return;
    const fb = await initFirebase();
    if (!fb || !fb.uid) return;
    const { db, uid, fs } = fb;
    const playerKey = normalizePlayerKey(entry.player_name || "anon") || "anon";
    const docId = `${entry.room_code || "solo"}_${uid}_${playerKey}_${entry.question_id}`;
    try {
      await fs.setDoc(
        fs.doc(db, "feedback", docId),
        {
          question_id: entry.question_id,
          text_en: entry.text_en || "",
          text_ar: entry.text_ar || "",
          vote: entry.vote,
          reason: entry.reason || "",
          language: entry.language || "en",
          room_code: entry.room_code || "",
          preset: entry.preset || "",
          boundary_tier: entry.boundary_tier || "",
          player_name: entry.player_name || "",
          voted_at: entry.voted_at,
          uid,
          updated_at: fs.serverTimestamp(),
        },
        { merge: true }
      );
      this.cloudSynced = true;
    } catch (err) {
      console.warn("Cloud feedback save skipped:", err);
    }
  }

  async loadCloudFeedback(roomCode = "") {
    if (!isFirebaseConfigured()) return false;
    const fb = await initFirebase();
    if (!fb || !fb.uid) return false;
    const { db, uid, fs } = fb;

    try {
      const col = fs.collection(db, "feedback");
      const queries = [fs.getDocs(fs.query(col, fs.where("uid", "==", uid)))];
      if (roomCode) {
        queries.push(fs.getDocs(fs.query(col, fs.where("room_code", "==", roomCode))));
      }
      const snaps = await Promise.all(queries);
      for (const qs of snaps) {
        for (const d of qs.docs) {
          const data = d.data();
          if (data && data.question_id && data.vote) {
            this._upsertLocal({
              question_id: data.question_id,
              text_en: data.text_en || "",
              text_ar: data.text_ar || "",
              vote: data.vote,
              reason: data.reason || "",
              language: data.language || "en",
              room_code: data.room_code || "",
              preset: data.preset || "",
              boundary_tier: data.boundary_tier || "",
              player_name: data.player_name || "",
              voted_at: data.voted_at || "",
            });
          }
        }
      }
      this.events.sort((a, b) => String(b.voted_at || "").localeCompare(String(a.voted_at || "")));
      this._save();
      this.cloudSynced = true;
      return true;
    } catch (err) {
      console.warn("Cloud feedback load skipped:", err);
      return false;
    }
  }

  record({ question, vote, reason = "", lang = "en", roomCode = "", preset = "", playerName = "" }) {
    const entry = {
      question_id: question.id,
      text_en: question.text_en,
      text_ar: question.text_ar,
      vote,
      reason: reason || "",
      language: lang,
      room_code: roomCode,
      preset,
      boundary_tier: question.boundary_tier,
      player_name: playerName,
      voted_at: new Date().toISOString(),
    };

    this._upsertLocal(entry);
    this._save();
    this._persistToCloud(entry);

    if (FEEDBACK_WEBHOOK_URL) {
      fetch(FEEDBACK_WEBHOOK_URL, {
        method: "POST",
        mode: "no-cors",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(entry),
      }).catch(() => {});
    }
    return entry;
  }

  getVoteFor(questionId, roomCode = "", playerName = "") {
    return (
      this.events.find(
        (e) =>
          e.question_id === questionId &&
          e.room_code === roomCode &&
          (e.player_name || "").trim().toLowerCase() === (playerName || "").trim().toLowerCase()
      ) || null
    );
  }

  getDislikedOrSkippedSet() {
    const blocked = new Set();
    for (const ev of this.events) {
      if (ev.vote === "down" || ev.vote === "skip") {
        blocked.add(ev.question_id);
      }
    }
    return blocked;
  }

  getStats() {
    let up = 0;
    let down = 0;
    let skip = 0;
    for (const ev of this.events) {
      if (ev.vote === "up") up++;
      else if (ev.vote === "down") down++;
      else if (ev.vote === "skip") skip++;
    }
    return { up, down, skip, total: this.events.length };
  }

  clear() {
    this.events = [];
    this._save();
  }

  toExportPayload() {
    return {
      schema: "afterten_feedback_v1",
      exported_at: new Date().toISOString(),
      stats: this.getStats(),
      events: this.events.map(({ question_id, vote, reason, language, room_code, preset, boundary_tier, player_name, voted_at }) => ({
        question_id,
        vote,
        reason,
        language,
        room_code,
        preset,
        boundary_tier,
        player_name,
        voted_at,
      })),
    };
  }

  downloadJSON() {
    const blob = new Blob([JSON.stringify(this.toExportPayload(), null, 2)], { type: "application/json" });
    this._triggerDownload(blob, `afterten-feedback-${new Date().toISOString().slice(0, 10)}.json`);
  }

  downloadCSV() {
    const header = ["question_id", "vote", "reason", "language", "room_code", "preset", "boundary_tier", "player_name", "voted_at", "text_en"];
    const esc = (val) => `"${String(val ?? "").replace(/"/g, '""')}"`;
    const lines = [header.join(",")];
    for (const ev of this.events) {
      lines.push(header.map((k) => esc(ev[k])).join(","));
    }
    const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8" });
    this._triggerDownload(blob, `afterten-feedback-${new Date().toISOString().slice(0, 10)}.csv`);
  }

  openGithubIssue() {
    const stats = this.getStats();
    const compact = this.events.slice(0, 40).map((e) => ({
      qid: e.question_id,
      vote: e.vote,
      reason: e.reason || undefined,
      lang: e.language,
      room: e.room_code,
      preset: e.preset,
      tier: e.boundary_tier,
      player: e.player_name || undefined,
      ts: e.voted_at,
    }));
    const body = [
      `### AfterTen Question Feedback Batch (${stats.up} up / ${stats.down} down / ${stats.skip} skip)`,
      "",
      "Import directly into SQLite via:",
      "```bash",
      "python scripts/import_feedback.py feedback.json",
      "```",
      "",
      "```json",
      JSON.stringify({ events: compact }, null, 2),
      "```",
    ].join("\n");

    const title = encodeURIComponent(`Feedback Batch: +${stats.up} / -${stats.down} (${compact.length} cards)`);
    const url = `https://github.com/${GITHUB_REPO}/issues/new?title=${title}&labels=feedback&body=${encodeURIComponent(body)}`;
    window.open(url, "_blank", "noopener,noreferrer");
  }

  _triggerDownload(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}
