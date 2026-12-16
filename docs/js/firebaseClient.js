// Lazy-loaded Firebase v11 Modular SDK client (Anonymous Auth + Cloud Firestore).

import { FIREBASE_CONFIG } from "./firebaseConfig.js";

const SDK_VERSION = "11.6.0";
const APP_URL = `https://www.gstatic.com/firebasejs/${SDK_VERSION}/firebase-app.js`;
const AUTH_URL = `https://www.gstatic.com/firebasejs/${SDK_VERSION}/firebase-auth.js`;
const FS_URL = `https://www.gstatic.com/firebasejs/${SDK_VERSION}/firebase-firestore.js`;

let initPromise = null;
let sdkModules = null;

export function isFirebaseConfigured() {
  return Boolean(
    FIREBASE_CONFIG &&
      FIREBASE_CONFIG.apiKey &&
      FIREBASE_CONFIG.projectId &&
      FIREBASE_CONFIG.appId
  );
}

/**
 * Normalize a player's display name into a deterministic, URL/Firestore-safe unique key
 * (case-insensitive, whitespace-trimmed).
 */
export function normalizePlayerKey(name) {
  const clean = String(name || "")
    .trim()
    .replace(/\s+/g, " ")
    .toLowerCase();
  if (!clean) return "";
  return encodeURIComponent(clean).replace(/%/g, "_").slice(0, 120);
}

export async function loadFirebaseSDK() {
  if (sdkModules) return sdkModules;
  const [appMod, authMod, fsMod] = await Promise.all([
    import(APP_URL),
    import(AUTH_URL),
    import(FS_URL),
  ]);
  sdkModules = { ...appMod, ...authMod, ...fsMod };
  return sdkModules;
}

/**
 * Initialize Firebase App, Cloud Firestore, and Anonymous Auth once.
 * Returns { app, auth, db, uid, fs } or null if unavailable/offline.
 */
export async function initFirebase() {
  if (!isFirebaseConfigured()) return null;
  if (initPromise) return initPromise;

  initPromise = (async () => {
    try {
      const sdk = await loadFirebaseSDK();
      const existingApps = sdk.getApps();
      const app = existingApps.length ? existingApps[0] : sdk.initializeApp(FIREBASE_CONFIG);
      const auth = sdk.getAuth(app);
      const db = sdk.getFirestore(app);

      if (!auth.currentUser) {
        await sdk.signInAnonymously(auth);
      }

      return {
        app,
        auth,
        db,
        uid: auth.currentUser?.uid || "",
        fs: sdk,
      };
    } catch (err) {
      console.warn("Firebase init failed, falling back cleanly:", err);
      initPromise = null;
      return null;
    }
  })();

  return initPromise;
}
