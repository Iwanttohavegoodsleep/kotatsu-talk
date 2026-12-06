// The learner's own avatar: checks a picked file and keeps it in the browser
// (IndexedDB database "japanese-tutor", store "avatar"), so it is used next time.
// Nothing leaves the computer.

export const DEFAULT_AVATAR_CREDIT =
  "Avatar: VRM1_Constraint_Twist_Sample by pixiv Inc. (VRM Public License 1.0, redistribution allowed)";

const MAX_BYTES = 100 * 1024 * 1024;
const DB_NAME = "japanese-tutor";
const STORE = "avatar";
const KEY = "current";

// An error message for a file that can't be an avatar, or null if it's fine.
export function checkVrmFile(file) {
  if (!/\.vrm$/i.test(file.name)) return "Pick a .vrm file (VRoid Studio and most VTuber tools export it).";
  if (file.size > MAX_BYTES) return "That file is too big (over 100 MB). Pick a smaller .vrm.";
  return null;
}

function openDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(STORE);
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function withStore(mode, fn) {
  const db = await openDb();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE, mode);
      const req = fn(tx.objectStore(STORE));
      tx.oncomplete = () => resolve(req.result);
      tx.onerror = () => reject(tx.error);
      tx.onabort = () => reject(tx.error);
    });
  } finally {
    db.close();
  }
}

export async function saveAvatar(blob, name) {
  await withStore("readwrite", (s) => s.put({ blob, name }, KEY));
}

export async function loadSavedAvatar() {
  const saved = await withStore("readonly", (s) => s.get(KEY));
  return saved && saved.blob && typeof saved.name === "string" ? saved : null;
}

export async function clearAvatar() {
  await withStore("readwrite", (s) => s.delete(KEY));
}
