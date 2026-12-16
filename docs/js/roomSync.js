// Zero-cost room sharing (URL hash config + PeerJS WebRTC multi-device sync with graceful local fallback).

export function generateRoomCode() {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  let code = "";
  for (let i = 0; i < 6; i++) {
    code += chars[Math.floor(Math.random() * chars.length)];
  }
  return code;
}

export function encodeRoomHash(cfg) {
  const compact = {
    n: cfg.roomName || "",
    h: cfg.hostName || "Host",
    r: cfg.relationship || "casual_friends",
    t: cfg.maxTier || 3,
    p: cfg.presetId || "chill_hangout",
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
    return {
      roomName: obj.n || "",
      hostName: obj.h || "Host",
      relationship: obj.r || "casual_friends",
      maxTier: Number(obj.t || 3),
      presetId: obj.p || "chill_hangout",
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
 * Lightweight optional WebRTC P2P room coordinator via PeerJS public signaling.
 * Falls back transparently to local Pass-and-Play if PeerJS fails or devices are on strict NATs.
 */
export class PeerRoomSync {
  constructor({ onStateUpdate, onRemoteVote, onStatusChange }) {
    this.peer = null;
    this.conns = new Map(); // guestId -> DataConnection (when host)
    this.hostConn = null;   // DataConnection (when guest)
    this.isHost = false;
    this.roomCode = "";
    this.onStateUpdate = onStateUpdate;
    this.onRemoteVote = onRemoteVote;
    this.onStatusChange = onStatusChange;
  }

  destroy() {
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
      const peer = new window.Peer(`afterten-v1-${roomCode}`, { debug: 0 });
      this.peer = peer;
      this.onStatusChange("connecting", 0);

      peer.on("open", () => {
        this.onStatusChange("host_live", this.conns.size);
      });

      peer.on("connection", (conn) => {
        conn.on("open", () => {
          this.conns.set(conn.peer, conn);
          this.onStatusChange("host_live", this.conns.size);
          conn.send({ type: "STATE_SYNC", payload: getSnapshot() });
        });
        conn.on("data", (msg) => {
          if (!msg || typeof msg !== "object") return;
          if (msg.type === "GUEST_JOIN" && msg.name) {
            this.onStateUpdate({ type: "PLAYER_JOINED", name: msg.name, peerId: conn.peer });
            this.broadcastState(getSnapshot());
          } else if (msg.type === "REMOTE_VOTE" && msg.vote) {
            this.onRemoteVote(msg.vote);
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

  joinGuest(roomCode, playerName) {
    this.destroy();
    this.isHost = false;
    this.roomCode = roomCode;
    if (typeof window.Peer !== "function") {
      this.onStatusChange("local", 0);
      return;
    }
    try {
      const peer = new window.Peer(undefined, { debug: 0 });
      this.peer = peer;
      this.onStatusChange("connecting", 0);

      peer.on("open", () => {
        const conn = peer.connect(`afterten-v1-${roomCode}`, { reliable: true });
        this.hostConn = conn;
        conn.on("open", () => {
          this.onStatusChange("guest_live", 1);
          conn.send({ type: "GUEST_JOIN", name: playerName });
        });
        conn.on("data", (msg) => {
          if (msg && msg.type === "STATE_SYNC" && msg.payload) {
            this.onStateUpdate({ type: "FULL_SYNC", payload: msg.payload });
          }
        });
        conn.on("close", () => {
          this.onStatusChange("local", 0);
        });
        conn.on("error", () => {
          this.onStatusChange("local", 0);
        });
      });

      peer.on("error", () => {
        this.onStatusChange("local", 0);
      });
    } catch {
      this.onStatusChange("local", 0);
    }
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
