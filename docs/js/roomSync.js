// Authoritative Owner-driven live room sync (PeerJS WebRTC + public STUN + duplicate-name rejection + URL hash seed).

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

/**
 * Authoritative Owner-to-Guests WebRTC P2P room coordinator.
 * - Owner holds master state and validates every joining player name (case-insensitive uniqueness).
 * - Guests receive instant STATE_SYNC updates with currentCardId whenever Owner clicks Next/Prev/Sliders.
 * - Heartbeat + clean local Link-Sync fallback if Host is offline or network blocks WebRTC.
 */
export class PeerRoomSync {
  constructor({ onValidateJoin, onStateUpdate, onRemoteVote, onStatusChange }) {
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

  /**
   * Attempt authoritative join with Owner; resolves with:
   * - { ok: true, mode: "guest_live", payload }
   * - { ok: false, reason: "NAME_TAKEN" }
   * - { ok: true, mode: "local" } if Host is offline/timed out after 4.5s
   */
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

  sendVoteToHost(votePayload) {
    if (!this.isHost && this.hostConn && this.hostConn.open) {
      try {
        this.hostConn.send({ type: "REMOTE_VOTE", vote: votePayload });
      } catch {}
    }
  }
}
