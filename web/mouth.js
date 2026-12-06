// Pure helpers for the avatar's face: mouth shapes from the X-Mouth timeline,
// mood weights, blinking and which mood answers to keep. No DOM, no three.js.

const VOWEL_SHAPE = { a: "aa", i: "ih", u: "ou", e: "ee", o: "oh" };
const MOUTH_SHAPES = ["aa", "ih", "ou", "ee", "oh"];
const MOOD_SHAPES = ["happy", "angry", "sad", "relaxed", "surprised"];
const MOUTH_OPEN = 0.8;
const MOOD_WEIGHT = 0.6;
const ANGRY_WEIGHT = 0.3;

// X-Mouth header → [[startMs, vowel], ...]. Anything unexpected → [] (closed mouth).
export function parseMouth(header) {
  if (typeof header !== "string" || header === "" || !/^[\x20-\x7e]*$/.test(header)) return [];
  let data;
  try {
    data = JSON.parse(header);
  } catch {
    return [];
  }
  if (!Array.isArray(data)) return [];
  for (const entry of data) {
    if (!Array.isArray(entry) || entry.length !== 2) return [];
    const [ms, v] = entry;
    if (typeof ms !== "number" || !Number.isFinite(ms) || !(v in VOWEL_SHAPE || v === "-")) return [];
  }
  return data.map(([ms, v]) => [ms, v]);
}

// The vowel sounding at ms: the last entry that started at or before it.
export function vowelAt(timeline, ms) {
  let vowel = "-";
  for (const [start, v] of timeline) {
    if (start > ms) break;
    vowel = v;
  }
  return vowel;
}

// Weights for the mouth shapes the model has: the vowel's shape open, the rest closed.
export function mouthTargets(vowel, available) {
  const have = MOUTH_SHAPES.filter((s) => available.has(s));
  if (have.length === 0) return {};
  let open = null;
  if (vowel in VOWEL_SHAPE) {
    const want = VOWEL_SHAPE[vowel];
    open = available.has(want) ? want : available.has("aa") ? "aa" : have[0];
  }
  return Object.fromEntries(have.map((s) => [s, s === open ? MOUTH_OPEN : 0]));
}

// Smoothly move current toward target over dtMs (exponential, time constant tauMs).
export function ease(current, target, dtMs, tauMs = 70) {
  return target + (current - target) * Math.exp(-dtMs / tauMs);
}

// Weights for the mood shapes the model has: the mood shown, the rest 0.
export function moodTargets(mood, available) {
  const have = MOOD_SHAPES.filter((s) => available.has(s));
  return Object.fromEntries(have.map((s) => [s, s === mood ? (s === "angry" ? ANGRY_WEIGHT : MOOD_WEIGHT) : 0]));
}

// Blinks fade out while happy is strong (happy already squints the eyes).
export function blinkScale(happyWeight) {
  return Math.max(0, 1 - happyWeight / MOOD_WEIGHT);
}

// Keep a mood answer only for the current turn, before its speech has finished.
export function acceptMood(answerTurn, currentTurn, turnFinished) {
  return answerTurn === currentTurn && !turnFinished;
}
