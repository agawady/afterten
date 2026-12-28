// Room sync layer: Firebase Cloud Firestore + Anonymous Auth (primary) with PeerJS WebRTC & URL hash seed fallback.

import { initFirebase, isFirebaseConfigured, normalizePlayerKey } from "./firebaseClient.js";

const ICE_SERVERS = [
  { urls: "stun:stun.l.google.com:19302" },
  { urls: "stun:stun1.l.google.com:19302" },
  { urls: "stun:stun.cloudflare.com:3478" },
];

export function generateRoomCode() {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  let code = "";
  for (let i = 0; i < 6; i++) {
    code += chars[Math.floor(Math.random() * chars.length)];
  }
  return code;
}

export function encodeRoomHash(cfg) {
  const tiers = Array.isArray(cfg.selectedTiers) && cfg.selectedTiers.length
    ? cfg.selectedTiers
    : [1, 2, 3];
  const compact = {
    n: cfg.roomName || "",
    h: cfg.hostName || "Owner",
    r: cfg.relationship || "casual_friends",
    t: tiers,
    p: cfg.presetId || "chill_hangout",
    ps: cfg.playStyle || "everyone_answers",
    s: cfg.sliders || [45, 45, 35, 30, 30, 42, 74, 48, 70],
    c: cfg.categories || [],
    m: cfg.themes || [],
    d: cfg.seed || 101,
    pn: cfg.playerNamesMode !== false ? 1 : 0,
    rm: cfg.roomMode || "hangout",
    rp: Number(cfg.roundsPerPlayer || 4),
  };
  const json = JSON.stringify(compact);
  const bytes = new TextEncoder().encode(json);
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function decodeRoomHash(encoded) {
  if (!encoded) return null;
  try {
    const pad = encoded.replace(/-/g, "+").replace(/_/g, "/");
    const bin = atob(pad);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const obj = JSON.parse(new TextDecoder().decode(bytes));

    let selectedTiers = [1, 2, 3];
    if (Array.isArray(obj.t) && obj.t.length) {
      selectedTiers = obj.t.map(Number).filter((n) => n >= 1 && n <= 5);
    } else if (typeof obj.t === "number") {
      selectedTiers = [];
      for (let i = 1; i <= obj.t; i++) selectedTiers.push(i);
    }
    if (!selectedTiers.length) selectedTiers = [1, 2, 3];

    return {
      roomName: obj.n || "",
      hostName: obj.h || "Owner",
      relationship: obj.r || "casual_friends",
      selectedTiers,
      presetId: obj.p || "chill_hangout",
      playStyle: obj.ps || "everyone_answers",
      sliders: Array.isArray(obj.s) && obj.s.length === 9 ? obj.s : [45, 45, 35, 30, 30, 42, 74, 48, 70],
      categories: Array.isArray(obj.c) ? obj.c : [],
      themes: Array.isArray(obj.m) ? obj.m : [],
      seed: Number(obj.d || 101),
      playerNamesMode: obj.pn !== 0,
      roomMode: obj.rm === "competition" ? "competition" : "hangout",
      roundsPerPlayer: Number(obj.rp || 4),
    };
  } catch {
    return null;
  }
}

export function parseInviteFromURL() {
  const url = new URL(window.location.href);
  const roomCode = (url.searchParams.get("room") || "").trim().toUpperCase();
  const hash = url.hash || "";
  const match = hash.match(/cfg=([^&]+)/);
  const cfg = match ? decodeRoomHash(match[1]) : null;
  return { roomCode, cfg };
}

export function buildInviteURL(roomCode, cfg) {
  const url = new URL(window.location.href.split("#")[0].split("?")[0]);
  url.searchParams.set("room", roomCode);
  url.hash = `cfg=${encodeRoomHash(cfg)}`;
  return url.toString();
}

function extractPlayerMeta(docs) {
  const rows = docs.map((d) => (typeof d.data === "function" ? d.data() : d));
  rows.sort((a, b) => {
    if (Boolean(a.isOwner) !== Boolean(b.isOwner)) return a.isOwner ? -1 : 1;
    const ta = a.joinedAt?.toMillis?.() ?? Number.MAX_SAFE_INTEGER;
    const tb = b.joinedAt?.toMillis?.() ?? Number.MAX_SAFE_INTEGER;
    if (ta !== tb) return ta - tb;
    return String(a.name || "").localeCompare(String(b.name || ""));
  });
  return rows
    .filter((r) => Boolean(r && r.name))
    .map((r) => ({
      name: r.name,
      nameKey: r.nameKey || normalizePlayerKey(r.name),
      isOwner: Boolean(r.isOwner),
      isLocal: Boolean(r.isLocal),
    }));
}

function sortPlayerDocs(docs) {
  return extractPlayerMeta(docs).map((m) => m.name);
}

function groupChoiceVotes(docs) {
  const byCard = {};
  for (const d of docs) {
    const v = typeof d.data === "function" ? d.data() : d;
    if (!v || !v.cardKey || typeof v.choiceIdx !== "number") continue;
    const pk = v.playerKey || normalizePlayerKey(v.playerName || "");
    if (!pk) continue;
    if (!byCard[v.cardKey]) byCard[v.cardKey] = {};
    byCard[v.cardKey][pk] = {
      playerName: v.playerName || "",
      playerKey: pk,
      choiceIdx: v.choiceIdx,
    };
  }
  return byCard;
}

/**
 * Primary Cloud Sync: Firebase Cloud Firestore + Anonymous Auth.
 * - Room state persists independently of phone lock / Wi-Fi switching.
 * - Server-enforced Firestore transactions prevent duplicate names atomically.
 * - Real-time onSnapshot listeners update every guest the instant Owner acts.
 */
export class FirebaseRoomSync {
  constructor({ onPlayersChange, onStateUpdate, onStatusChange, onChoiceVotesChange }) {
    this.isCloud = true;
    this.isHost = false;
    this.roomCode = "";
    this.fb = null;
    this._startPromise = null;
    this.unsubRoom = null;
    this.unsubPlayers = null;
    this.unsubVotes = null;
    this.onPlayersChange = onPlayersChange;
    this.onStateUpdate = onStateUpdate;
    this.onStatusChange = onStatusChange;
    this.onChoiceVotesChange = onChoiceVotesChange;
  }

  destroy() {
    if (this.unsubRoom) {
      try { this.unsubRoom(); } catch {}
      this.unsubRoom = null;
    }
    if (this.unsubPlayers) {
      try { this.unsubPlayers(); } catch {}
      this.unsubPlayers = null;
    }
    if (this.unsubVotes) {
      try { this.unsubVotes(); } catch {}
      this.unsubVotes = null;
    }
    this.isHost = false;
    this.roomCode = "";
    this._startPromise = null;
  }

  startHost(roomCode, getSnapshot) {
    this.destroy();
    this.isHost = true;
    this.roomCode = roomCode;
    this.onStatusChange("connecting", 0);

    this._startPromise = (async () => {
      const fb = await initFirebase();
      if (!fb) {
        this.onStatusChange("local", 0);
        return;
      }
      this.fb = fb;

      const { db, uid, fs } = fb;
      const snap = getSnapshot();
      const ownerName = (snap.hostName || "Owner").trim();
      const ownerNameKey = normalizePlayerKey(ownerName) || "owner";

      try {
        const batch = fs.writeBatch(db);
        const roomRef = fs.doc(db, "rooms", roomCode);
        const ownerPlayerRef = fs.doc(db, "rooms", roomCode, "players", ownerNameKey);

        batch.set(roomRef, {
          ownerUid: uid,
          ownerName,
          ownerNameKey,
          cfg: snap.cfg,
          currentCardId: snap.currentCardId || null,
          activeCardNames: Array.isArray(snap.activeCardNames) ? snap.activeCardNames : [],
          activeRenderMode: snap.activeRenderMode || "standard",
          choiceRevealedCardKey: snap.choiceRevealedCardKey || "",
          cardIdx: snap.cardIdx || 0,
          deckLength: snap.deckLength || 60,
          activePlayerIdx: snap.activePlayerIdx || 0,
          showFollowUp: Boolean(snap.showFollowUp),
          showTwist: Boolean(snap.showTwist),
          roomMode: snap.roomMode || "hangout",
          roundsPerPlayer: Number(snap.roundsPerPlayer || 4),
          competitionStarted: Boolean(snap.competitionStarted),
          competitionFinished: Boolean(snap.competitionFinished),
          competitionRoundNum: Number(snap.competitionRoundNum || 1),
          competitionDeckIds: Array.isArray(snap.competitionDeckIds) ? snap.competitionDeckIds : [],
          competitionTargets: Array.isArray(snap.competitionTargets) ? snap.competitionTargets : [],
          competitionRevealedKeys: Array.isArray(snap.competitionRevealedKeys) ? snap.competitionRevealedKeys : [],
          createdAt: fs.serverTimestamp(),
          updatedAt: fs.serverTimestamp(),
        });

        batch.set(ownerPlayerRef, {
          name: ownerName,
          nameKey: ownerNameKey,
          uid,
          isOwner: true,
          isLocal: false,
          joinedAt: fs.serverTimestamp(),
        });

        await batch.commit();

        const playersCol = fs.collection(db, "rooms", roomCode, "players");
        this.unsubPlayers = fs.onSnapshot(
          playersCol,
          (qs) => {
            const metaList = extractPlayerMeta(qs.docs);
            const names = metaList.map((m) => m.name);
            if (this.onPlayersChange) this.onPlayersChange(names, metaList);
            this.onStatusChange("host_live", Math.max(0, names.length - 1));
          },
          (err) => {
            console.warn("Host players listener error:", err);
          }
        );

        const votesCol = fs.collection(db, "rooms", roomCode, "choiceVotes");
        this.unsubVotes = fs.onSnapshot(
          votesCol,
          (qs) => {
            if (this.onChoiceVotesChange) this.onChoiceVotesChange(groupChoiceVotes(qs.docs));
          },
          (err) => {
            console.warn("Host choiceVotes listener error:", err);
          }
        );

        this.onStatusChange("host_live", 0);
      } catch (err) {
        console.warn("Firebase host start failed, falling back to local mode:", err);
        this.onStatusChange("local", 0);
      }
    })();

    return this._startPromise;
  }

  async checkRoomOwner(roomCode) {
    const fb = await initFirebase();
    if (!fb || !roomCode) return { exists: false, isOwner: false, ownerName: "" };
    const { db, uid, fs } = fb;
    try {
      const roomSnap = await fs.getDoc(fs.doc(db, "rooms", roomCode));
      if (!roomSnap.exists()) return { exists: false, isOwner: false, ownerName: "" };
      const data = roomSnap.data();
      return {
        exists: true,
        isOwner: Boolean(uid && data.ownerUid === uid),
        ownerName: data.ownerName || "",
      };
    } catch (err) {
      console.warn("checkRoomOwner error:", err);
      return { exists: false, isOwner: false, ownerName: "" };
    }
  }

  async resumeHost(roomCode) {
    this.destroy();
    this.isHost = true;
    this.roomCode = roomCode;
    this.onStatusChange("connecting", 0);

    const fb = await initFirebase();
    if (!fb) {
      this.onStatusChange("local", 0);
      return { ok: false, reason: "OFFLINE" };
    }
    this.fb = fb;
    const { db, uid, fs } = fb;

    try {
      const roomRef = fs.doc(db, "rooms", roomCode);
      const roomSnap = await fs.getDoc(roomRef);
      if (!roomSnap.exists()) {
        this.onStatusChange("local", 0);
        return { ok: false, reason: "ROOM_NOT_FOUND" };
      }
      const rd = roomSnap.data();
      if (!uid || rd.ownerUid !== uid) {
        this.isHost = false;
        this.onStatusChange("local", 0);
        return { ok: false, reason: "NOT_OWNER" };
      }

      const playersCol = fs.collection(db, "rooms", roomCode, "players");
      const votesCol = fs.collection(db, "rooms", roomCode, "choiceVotes");
      const [playersSnap, votesSnap] = await Promise.all([
        fs.getDocs(playersCol),
        fs.getDocs(votesCol),
      ]);
      const initialMeta = extractPlayerMeta(playersSnap.docs);
      const initialPlayers = initialMeta.map((m) => m.name);
      const initialVotes = groupChoiceVotes(votesSnap.docs);

      this.unsubPlayers = fs.onSnapshot(
        playersCol,
        (qs) => {
          const metaList = extractPlayerMeta(qs.docs);
          const names = metaList.map((m) => m.name);
          if (this.onPlayersChange) this.onPlayersChange(names, metaList);
          this.onStatusChange("host_live", Math.max(0, names.length - 1));
        },
        (err) => console.warn("Host players listener error:", err)
      );

      this.unsubVotes = fs.onSnapshot(
        votesCol,
        (qs) => {
          if (this.onChoiceVotesChange) this.onChoiceVotesChange(groupChoiceVotes(qs.docs));
        },
        (err) => console.warn("Host choiceVotes listener error:", err)
      );

      this.onStatusChange("host_live", Math.max(0, initialPlayers.length - 1));
      return {
        ok: true,
        mode: "host_live",
        payload: {
          cfg: rd.cfg,
          hostName: rd.ownerName,
          currentCardId: rd.currentCardId || null,
          activeCardNames: Array.isArray(rd.activeCardNames) ? rd.activeCardNames : [],
          activeRenderMode: rd.activeRenderMode || "standard",
          choiceRevealedCardKey: rd.choiceRevealedCardKey || "",
          cardIdx: typeof rd.cardIdx === "number" ? rd.cardIdx : 0,
          deckLength: typeof rd.deckLength === "number" ? rd.deckLength : 60,
          players: initialPlayers,
          playerMeta: initialMeta,
          activePlayerIdx: typeof rd.activePlayerIdx === "number" ? rd.activePlayerIdx : 0,
          showFollowUp: Boolean(rd.showFollowUp),
          showTwist: Boolean(rd.showTwist),
          choiceVotesByCard: initialVotes,
          roomMode: rd.roomMode || (rd.cfg?.roomMode === "competition" ? "competition" : "hangout"),
          roundsPerPlayer: Number(rd.roundsPerPlayer || rd.cfg?.roundsPerPlayer || 4),
          competitionStarted: Boolean(rd.competitionStarted),
          competitionFinished: Boolean(rd.competitionFinished),
          competitionRoundNum: Number(rd.competitionRoundNum || 1),
          competitionDeckIds: Array.isArray(rd.competitionDeckIds) ? rd.competitionDeckIds : [],
          competitionTargets: Array.isArray(rd.competitionTargets) ? rd.competitionTargets : [],
          competitionRevealedKeys: Array.isArray(rd.competitionRevealedKeys) ? rd.competitionRevealedKeys : [],
        },
      };
    } catch (err) {
      console.warn("resumeHost failed:", err);
      this.isHost = false;
      this.onStatusChange("local", 0);
      return { ok: false, reason: "ERROR" };
    }
  }

  async joinGuest(roomCode, playerName, fallbackHostName = "") {
    this.destroy();
    this.isHost = false;
    this.roomCode = roomCode;
    this.onStatusChange("connecting", 0);

    const fb = await initFirebase();
    if (!fb) {
      const cleanTrim = playerName.trim().toLowerCase();
      const hostTrim = (fallbackHostName || "").trim().toLowerCase();
      if (hostTrim && cleanTrim === hostTrim) {
        this.onStatusChange("local", 0);
        return { ok: false, reason: "NAME_TAKEN" };
      }
      this.onStatusChange("local", 0);
      return { ok: true, mode: "local" };
    }
    this.fb = fb;

    const { db, uid, fs } = fb;
    const cleanName = playerName.trim();
    const playerKey = normalizePlayerKey(cleanName);
    if (!playerKey) {
      this.onStatusChange("local", 0);
      return { ok: false, reason: "NAME_TAKEN" };
    }

    try {
      const roomRef = fs.doc(db, "rooms", roomCode);
      const playerRef = fs.doc(db, "rooms", roomCode, "players", playerKey);

      const txResult = await fs.runTransaction(db, async (tx) => {
        const roomSnap = await tx.get(roomRef);
        if (!roomSnap.exists()) {
          return { ok: false, reason: "ROOM_NOT_FOUND" };
        }
        const roomData = roomSnap.data();
        const playerSnap = await tx.get(playerRef);

        if (roomData.ownerUid === uid && roomData.ownerNameKey === playerKey) {
          return { ok: true, reclaimOwner: true, roomData };
        }
        if (playerSnap.exists() && playerSnap.data()?.uid === uid) {
          return { ok: true, rejoined: true, roomData };
        }
        if (roomData.ownerNameKey === playerKey || playerSnap.exists()) {
          return { ok: false, reason: "NAME_TAKEN" };
        }

        tx.set(playerRef, {
          name: cleanName,
          nameKey: playerKey,
          uid,
          isOwner: false,
          isLocal: false,
          joinedAt: fs.serverTimestamp(),
        });

        return { ok: true, roomData };
      });

      if (!txResult.ok) {
        this.onStatusChange("local", 0);
        return txResult;
      }
      if (txResult.reclaimOwner) {
        return { ok: true, reclaimOwner: true };
      }

      const playersCol = fs.collection(db, "rooms", roomCode, "players");
      const votesCol = fs.collection(db, "rooms", roomCode, "choiceVotes");
      const [playersSnap, votesSnap] = await Promise.all([
        fs.getDocs(playersCol),
        fs.getDocs(votesCol),
      ]);
      const initialMeta = extractPlayerMeta(playersSnap.docs);
      const initialPlayers = initialMeta.map((m) => m.name);
      const initialVotes = groupChoiceVotes(votesSnap.docs);
      if (!initialMeta.some((m) => m.nameKey === playerKey)) {
        initialPlayers.push(cleanName);
        initialMeta.push({ name: cleanName, nameKey: playerKey, isOwner: false, isLocal: false });
      }

      const rd = txResult.roomData;
      const initialPayload = {
        cfg: rd.cfg,
        hostName: rd.ownerName,
        currentCardId: rd.currentCardId || null,
        activeCardNames: Array.isArray(rd.activeCardNames) ? rd.activeCardNames : [],
        activeRenderMode: rd.activeRenderMode || "standard",
        choiceRevealedCardKey: rd.choiceRevealedCardKey || "",
        cardIdx: rd.cardIdx || 0,
        deckLength: rd.deckLength || 60,
        players: initialPlayers,
        playerMeta: initialMeta,
        activePlayerIdx: rd.activePlayerIdx || 0,
        showFollowUp: Boolean(rd.showFollowUp),
        showTwist: Boolean(rd.showTwist),
        choiceVotesByCard: initialVotes,
        roomMode: rd.roomMode || (rd.cfg?.roomMode === "competition" ? "competition" : "hangout"),
        roundsPerPlayer: Number(rd.roundsPerPlayer || rd.cfg?.roundsPerPlayer || 4),
        competitionStarted: Boolean(rd.competitionStarted),
        competitionFinished: Boolean(rd.competitionFinished),
        competitionRoundNum: Number(rd.competitionRoundNum || 1),
        competitionDeckIds: Array.isArray(rd.competitionDeckIds) ? rd.competitionDeckIds : [],
        competitionTargets: Array.isArray(rd.competitionTargets) ? rd.competitionTargets : [],
        competitionRevealedKeys: Array.isArray(rd.competitionRevealedKeys) ? rd.competitionRevealedKeys : [],
      };

      this.unsubRoom = fs.onSnapshot(
        roomRef,
        (docSnap) => {
          if (!docSnap.exists()) return;
          const d = docSnap.data();
          this.onStateUpdate({
            type: "FULL_SYNC",
            payload: {
              cfg: d.cfg,
              hostName: d.ownerName,
              currentCardId: d.currentCardId || null,
              activeCardNames: Array.isArray(d.activeCardNames) ? d.activeCardNames : [],
              activeRenderMode: d.activeRenderMode || "standard",
              choiceRevealedCardKey: d.choiceRevealedCardKey || "",
              cardIdx: d.cardIdx || 0,
              deckLength: d.deckLength || 60,
              activePlayerIdx: d.activePlayerIdx || 0,
              showFollowUp: Boolean(d.showFollowUp),
              showTwist: Boolean(d.showTwist),
              roomMode: d.roomMode || (d.cfg?.roomMode === "competition" ? "competition" : "hangout"),
              roundsPerPlayer: Number(d.roundsPerPlayer || d.cfg?.roundsPerPlayer || 4),
              competitionStarted: Boolean(d.competitionStarted),
              competitionFinished: Boolean(d.competitionFinished),
              competitionRoundNum: Number(d.competitionRoundNum || 1),
              competitionDeckIds: Array.isArray(d.competitionDeckIds) ? d.competitionDeckIds : [],
              competitionTargets: Array.isArray(d.competitionTargets) ? d.competitionTargets : [],
              competitionRevealedKeys: Array.isArray(d.competitionRevealedKeys) ? d.competitionRevealedKeys : [],
            },
          });
        },
        (err) => console.warn("Guest room listener error:", err)
      );

      this.unsubPlayers = fs.onSnapshot(
        playersCol,
        (qs) => {
          const metaList = extractPlayerMeta(qs.docs);
          const names = metaList.map((m) => m.name);
          if (this.onPlayersChange) this.onPlayersChange(names, metaList);
        },
        (err) => console.warn("Guest players listener error:", err)
      );

      const votesColExisting = votesCol;
      this.unsubVotes = fs.onSnapshot(
        votesColExisting,
        (qs) => {
          if (this.onChoiceVotesChange) this.onChoiceVotesChange(groupChoiceVotes(qs.docs));
        },
        (err) => console.warn("Guest choiceVotes listener error:", err)
      );

      this.onStatusChange("guest_live", Math.max(1, initialPlayers.length - 1));
      return { ok: true, mode: "guest_live", payload: initialPayload };
    } catch (err) {
      console.warn("Firebase join failed:", err);
      this.onStatusChange("local", 0);
      return { ok: true, mode: "local" };
    }
  }

  async addLocalPlayer(name) {
    if (this._startPromise) await this._startPromise;
    const cleanName = name.trim();
    const playerKey = normalizePlayerKey(cleanName);
    if (!playerKey || !this.fb || !this.isHost || !this.roomCode) {
      return { ok: false, reason: "INVALID" };
    }
    const { db, uid, fs } = this.fb;
    const roomRef = fs.doc(db, "rooms", this.roomCode);
    const playerRef = fs.doc(db, "rooms", this.roomCode, "players", playerKey);

    try {
      return await fs.runTransaction(db, async (tx) => {
        const roomSnap = await tx.get(roomRef);
        const playerSnap = await tx.get(playerRef);
        if (roomSnap.exists() && roomSnap.data().ownerNameKey === playerKey) {
          return { ok: false, reason: "NAME_TAKEN" };
        }
        if (playerSnap.exists()) {
          return { ok: false, reason: "NAME_TAKEN" };
        }
        tx.set(playerRef, {
          name: cleanName,
          nameKey: playerKey,
          uid,
          isOwner: false,
          isLocal: true,
          joinedAt: fs.serverTimestamp(),
        });
        return { ok: true };
      });
    } catch (err) {
      console.warn("Add local player failed:", err);
      return { ok: false, reason: "ERROR" };
    }
  }

  async removePlayer(name) {
    if (this._startPromise) await this._startPromise;
    const playerKey = normalizePlayerKey(name);
    if (!playerKey || !this.fb || !this.isHost || !this.roomCode) {
      return { ok: false };
    }
    const { db, fs } = this.fb;
    try {
      await fs.deleteDoc(fs.doc(db, "rooms", this.roomCode, "players", playerKey));
      return { ok: true };
    } catch (err) {
      console.warn("removePlayer failed:", err);
      return { ok: false };
    }
  }

  async broadcastState(snapshot) {
    if (this._startPromise) await this._startPromise;
    if (!this.isHost || !this.fb || !this.roomCode) return;
    const { db, fs } = this.fb;
    try {
      const roomRef = fs.doc(db, "rooms", this.roomCode);
      await fs.updateDoc(roomRef, {
        cfg: snapshot.cfg,
        currentCardId: snapshot.currentCardId || null,
        activeCardNames: Array.isArray(snapshot.activeCardNames) ? snapshot.activeCardNames : [],
        activeRenderMode: snapshot.activeRenderMode || "standard",
        choiceRevealedCardKey: snapshot.choiceRevealedCardKey || "",
        cardIdx: snapshot.cardIdx || 0,
        deckLength: snapshot.deckLength || 60,
        activePlayerIdx: snapshot.activePlayerIdx || 0,
        showFollowUp: Boolean(snapshot.showFollowUp),
        showTwist: Boolean(snapshot.showTwist),
        roomMode: snapshot.roomMode || "hangout",
        roundsPerPlayer: Number(snapshot.roundsPerPlayer || 4),
        competitionStarted: Boolean(snapshot.competitionStarted),
        competitionFinished: Boolean(snapshot.competitionFinished),
        competitionRoundNum: Number(snapshot.competitionRoundNum || 1),
        competitionDeckIds: Array.isArray(snapshot.competitionDeckIds) ? snapshot.competitionDeckIds : [],
        competitionTargets: Array.isArray(snapshot.competitionTargets) ? snapshot.competitionTargets : [],
        competitionRevealedKeys: Array.isArray(snapshot.competitionRevealedKeys) ? snapshot.competitionRevealedKeys : [],
        updatedAt: fs.serverTimestamp(),
      });
    } catch (err) {
      console.warn("Firebase broadcastState error:", err);
    }
  }

  async submitChoiceVote({ cardKey, playerName, choiceIdx }) {
    if (this._startPromise) await this._startPromise;
    if (!this.fb || !this.roomCode) return { ok: true, local: true };
    const cleanName = String(playerName || "").trim();
    const playerKey = normalizePlayerKey(cleanName);
    if (!cardKey || !playerKey || typeof choiceIdx !== "number") return { ok: false };
    const { db, uid, fs } = this.fb;
    try {
      const voteId = `${cardKey}__${playerKey}`;
      const voteRef = fs.doc(db, "rooms", this.roomCode, "choiceVotes", voteId);
      await fs.setDoc(voteRef, {
        cardKey,
        playerName: cleanName,
        playerKey,
        choiceIdx,
        uid,
        updatedAt: fs.serverTimestamp(),
      });
      return { ok: true };
    } catch (err) {
      console.warn("submitChoiceVote failed:", err);
      return { ok: false, error: err };
    }
  }

  sendVoteToHost() {
    // Cloud feedback writes directly to Firestore from every client; no relay needed.
  }
}

/**
 * Fallback P2P WebRTC room coordinator when Firebase is unavailable.
 */
export class PeerRoomSync {
  constructor({ onValidateJoin, onStateUpdate, onRemoteVote, onStatusChange }) {
    this.isCloud = false;
    this.peer = null;
    this.conns = new Map();
    this.hostConn = null;
    this.heartbeatTimer = null;
    this.isHost = false;
    this.roomCode = "";
    this.onValidateJoin = onValidateJoin;
    this.onStateUpdate = onStateUpdate;
    this.onRemoteVote = onRemoteVote;
    this.onStatusChange = onStatusChange;
  }

  destroy() {
    clearInterval(this.heartbeatTimer);
    this.heartbeatTimer = null;
    for (const c of this.conns.values()) {
      try { c.close(); } catch {}
    }
    this.conns.clear();
    if (this.hostConn) {
      try { this.hostConn.close(); } catch {}
      this.hostConn = null;
    }
    if (this.peer) {
      try { this.peer.destroy(); } catch {}
      this.peer = null;
    }
  }

  startHost(roomCode, getSnapshot) {
    this.destroy();
    this.isHost = true;
    this.roomCode = roomCode;
    if (typeof window.Peer !== "function") {
      this.onStatusChange("local", 0);
      return;
    }
    try {
      const peer = new window.Peer(`afterten-v1-${roomCode}`, {
        debug: 0,
        config: { iceServers: ICE_SERVERS },
      });
      this.peer = peer;
      this.onStatusChange("connecting", 0);

      peer.on("open", () => {
        this.onStatusChange("host_live", this.conns.size);
      });

      peer.on("connection", (conn) => {
        conn.on("data", (msg) => {
          if (!msg || typeof msg !== "object") return;
          if (msg.type === "JOIN_REQUEST" && msg.name) {
            const verdict = this.onValidateJoin ? this.onValidateJoin(msg.name) : { ok: true };
            if (!verdict.ok) {
              try {
                conn.send({ type: "JOIN_REJECTED", reason: verdict.reason || "NAME_TAKEN" });
              } catch {}
              setTimeout(() => { try { conn.close(); } catch {} }, 350);
              return;
            }
            this.conns.set(conn.peer, conn);
            this.onStatusChange("host_live", this.conns.size);
            try {
              conn.send({ type: "JOIN_ACCEPTED", payload: getSnapshot() });
            } catch {}
            this.broadcastState(getSnapshot());
          } else if (msg.type === "REMOTE_VOTE" && msg.vote) {
            this.onRemoteVote(msg.vote);
          } else if (msg.type === "PING") {
            try { conn.send({ type: "PONG" }); } catch {}
          }
        });

        conn.on("close", () => {
          this.conns.delete(conn.peer);
          this.onStatusChange("host_live", this.conns.size);
        });
      });

      peer.on("error", () => {
        this.onStatusChange("local", 0);
      });
    } catch {
      this.onStatusChange("local", 0);
    }
  }

  joinGuest(roomCode, playerName, fallbackHostName = "") {
    this.destroy();
    this.isHost = false;
    this.roomCode = roomCode;

    const cleanTrim = playerName.trim().toLowerCase();
    const hostTrim = (fallbackHostName || "").trim().toLowerCase();
    if (hostTrim && cleanTrim === hostTrim) {
      return Promise.resolve({ ok: false, reason: "NAME_TAKEN" });
    }

    if (typeof window.Peer !== "function") {
      this.onStatusChange("local", 0);
      return Promise.resolve({ ok: true, mode: "local" });
    }

    return new Promise((resolve) => {
      let settled = false;
      const done = (res) => {
        if (settled) return;
        settled = true;
        clearTimeout(timeoutId);
        resolve(res);
      };

      const timeoutId = setTimeout(() => {
        this.onStatusChange("local", 0);
        done({ ok: true, mode: "local" });
      }, 4500);

      try {
        const peer = new window.Peer(undefined, {
          debug: 0,
          config: { iceServers: ICE_SERVERS },
        });
        this.peer = peer;
        this.onStatusChange("connecting", 0);

        peer.on("open", () => {
          const conn = peer.connect(`afterten-v1-${roomCode}`, { reliable: true });
          this.hostConn = conn;

          conn.on("open", () => {
            try {
              conn.send({ type: "JOIN_REQUEST", name: playerName.trim() });
            } catch {}
          });

          conn.on("data", (msg) => {
            if (!msg || typeof msg !== "object") return;
            if (msg.type === "JOIN_REJECTED") {
              this.destroy();
              this.onStatusChange("local", 0);
              done({ ok: false, reason: msg.reason || "NAME_TAKEN" });
            } else if (msg.type === "JOIN_ACCEPTED" && msg.payload) {
              this.onStatusChange("guest_live", 1);
              this._startHeartbeat();
              done({ ok: true, mode: "guest_live", payload: msg.payload });
            } else if (msg.type === "STATE_SYNC" && msg.payload) {
              this.onStateUpdate({ type: "FULL_SYNC", payload: msg.payload });
            }
          });

          conn.on("close", () => {
            clearInterval(this.heartbeatTimer);
            this.onStatusChange("local", 0);
          });

          conn.on("error", () => {
            clearInterval(this.heartbeatTimer);
            this.onStatusChange("local", 0);
            done({ ok: true, mode: "local" });
          });
        });

        peer.on("error", () => {
          this.onStatusChange("local", 0);
          done({ ok: true, mode: "local" });
        });
      } catch {
        this.onStatusChange("local", 0);
        done({ ok: true, mode: "local" });
      }
    });
  }

  _startHeartbeat() {
    clearInterval(this.heartbeatTimer);
    this.heartbeatTimer = setInterval(() => {
      if (this.hostConn && this.hostConn.open) {
        try { this.hostConn.send({ type: "PING" }); } catch {}
      }
    }, 8000);
  }

  broadcastState(snapshot) {
    if (!this.isHost || this.conns.size === 0) return;
    const msg = { type: "STATE_SYNC", payload: snapshot };
    for (const conn of this.conns.values()) {
      if (conn.open) {
        try { conn.send(msg); } catch {}
      }
    }
  }

  async checkRoomOwner() {
    return { exists: false, isOwner: false, ownerName: "" };
  }

  async resumeHost() {
    return { ok: false, reason: "OFFLINE" };
  }

  async removePlayer() {
    return { ok: true };
  }

  async submitChoiceVote() {
    return { ok: true, local: true };
  }

  sendVoteToHost(votePayload) {
    if (!this.isHost && this.hostConn && this.hostConn.open) {
      try {
        this.hostConn.send({ type: "REMOTE_VOTE", vote: votePayload });
      } catch {}
    }
  }
}

export function createRoomSync(callbacks) {
  if (isFirebaseConfigured()) {
    return new FirebaseRoomSync(callbacks);
  }
  return new PeerRoomSync(callbacks);
}
