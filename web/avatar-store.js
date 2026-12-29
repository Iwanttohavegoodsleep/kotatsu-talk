// The learner's own avatar: checks a picked file and keeps it in the browser
// (IndexedDB database "japanese-tutor", store "avatar"), so it is used next time.
// Nothing leaves the computer.

export const DEFAULT_AVATAR_CREDIT =
  "Avatar: made with VRoid Studio (redistribution allowed)";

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

// The characters of bytes 128-255 in the old PC alphabet (code page 437).
const CP437_HIGH =
  "ÇüéâäàåçêëèïîìÄÅÉæÆôöòûùÿÖÜ¢£¥₧ƒáíóúñÑªº¿⌐¬½¼¡«»░▒▓│┤╡╢╖╕╣║╗╝╜╛┐" +
  "└┴┬├─┼╞╟╚╔╩╦╠═╬╧╨╤╥╙╘╒╓╫╪┘┌█▄▌▐▀αßΓπΣσµτΦΘΩδ∞φε∩≡±≥≤⌠⌡÷≈°∙·√ⁿ²■ ";

// A Japanese zip unpacked by a tool that guesses the wrong alphabet leaves names
// like "öNûûì╒.vrm" on the disk. Turns such a name back into Japanese ("年末祭.vrm");
// any other name comes back unchanged. For showing only: the file is not renamed.
export function readableName(name) {
  const bytes = [];
  let oddSymbol = false; // a non-letter like ╒: real European names ("Noël") have none
  for (const ch of name.normalize("NFC")) {
    const code = ch.codePointAt(0);
    const high = CP437_HIGH.indexOf(ch);
    if (code < 128) bytes.push(code);
    else if (high >= 0) bytes.push(128 + high);
    else return name;
    if (code >= 128 && !/\p{Script=Latin}/u.test(ch)) oddSymbol = true;
  }
  if (!oddSymbol) return name;
  try {
    const text = new TextDecoder("shift_jis", { fatal: true }).decode(new Uint8Array(bytes));
    return /[\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Han}]/u.test(text) ? text : name;
  } catch {
    return name; // not Japanese text after all
  }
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
