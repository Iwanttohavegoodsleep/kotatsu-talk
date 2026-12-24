// Pure helpers for the avatar's face: mouth shapes from the X-Mouth timeline,
// mood weights (from the Mixamo prototype), blinking, eye darts, and which mood
// answers to keep. No DOM, no three.js. All tunable values are named constants
// in FACE below; the developer will tune them.

// --- Tunable face constants (the developer will tune these) ---
export const FACE = {
  // Rest face: a gentle smile instead of a blank stare (also while listening
  // and thinking, when no mood is set).
  REST_RELAXED: 0.5,

  // Happy: a soft smile, with a short full eyes-closed smile in the middle.
  // (Today's flat happy 0.6 gives half-closed eyes: do not use it.)
  HAPPY_SOFT_RELAXED: 1.0,
  HAPPY_SOFT_HAPPY: 0.15,
  HAPPY_FULL: 1.0,
  HAPPY_FULL_START_MS: 600, // the full smile starts after this
  HAPPY_FULL_END_MS: 2000, // ...and ends here (~1.4 s long)

  // Other moods (values from the prototype).
  ANGRY: 1.0,
  SAD: 0.95,
  SURPRISED_PEAK: 0.65, // initial surprised...
  SURPRISED_SETTLE: 0.25, // ...settling to this
  SURPRISED_SETTLE_MS: 1600,
  SHY_RELAXED: 0.9,
  SHY_HAPPY: 0.1,
  THINK_SAD: 0.25,

  // Easing: moods ease in and out, never snap. Vowels follow the speech fast.
  MOOD_TAU_MS: 200,
  VOWEL_TAU_MS: 55,

  // Lip sync: the vowel's shape opens to this. When a mood that also opens the
  // mouth is active, vowel shapes are capped so the mouth never goes too wide.
  MOUTH_OPEN: 0.8,
  SURPRISED_MOUTH_SHARE: 0.5, // how much "surprised" opens the mouth (0..1 of MOUTH_OPEN)
  HAPPY_FULL_MOUTH_SHARE: 0.3, // how much a full "happy" smile opens the mouth

  // Blinks: irregular, sometimes double; none while happy has the eyes closed.
  BLINK_MS: 160,
  BLINK_MIN_GAP_MS: 1800,
  BLINK_MAX_GAP_MS: 5000,
  BLINK_DOUBLE_CHANCE: 0.18,
  BLINK_DOUBLE_GAP_MS: 120,

  // Eyes: small irregular darts around the learner, now and then a short look
  // away; mostly at the learner while listening. No jitter (eased in avatar.js).
  // The X/Y constants are the full range, as in the prototype: the offset is
  // (rand - 0.5) * range, so a dart stays within ± half the range.
  EYE_DART_MIN_MS: 700,
  EYE_DART_MAX_MS: 2500,
  EYE_AWAY_CHANCE: 0.25,
  EYE_AWAY_CHANCE_LISTEN: 0.1, // mostly at the learner while listening
  EYE_AWAY_MIN_MS: 350,
  EYE_AWAY_MAX_MS: 850,
  EYE_DART_X: 0.12, // full horizontal dart range while at the learner (±0.06)
  EYE_DART_Y: 0.08,
  EYE_AWAY_X: 0.9, // look-away range (±0.45)
  EYE_AWAY_Y: 0.35,
};

const VOWEL_SHAPE = { a: "aa", i: "ih", u: "ou", e: "ee", o: "oh" };
const MOUTH_SHAPES = ["aa", "ih", "ou", "ee", "oh"];
const MOOD_SHAPES = ["happy", "angry", "sad", "relaxed", "surprised"];

// Finds the model's own name for an expression, ignoring case. The default
// avatar calls its expression "Surprised"; the app used to look for "surprised"
// and never found it. Returns the actual key, or null when the model lacks it.
export function findExpression(available, name) {
  const lower = name.toLowerCase();
  for (const key of available) {
    if (key.toLowerCase() === lower) return key;
  }
  return null;
}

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
  const have = MOUTH_SHAPES.filter((s) => findExpression(available, s));
  if (have.length === 0) return {};
  let open = null;
  if (vowel in VOWEL_SHAPE) {
    const want = VOWEL_SHAPE[vowel];
    const actual = findExpression(available, want);
    open = actual || findExpression(available, "aa") || have[0];
  }
  const result = {};
  for (const s of have) {
    const key = findExpression(available, s);
    result[key] = key === open ? FACE.MOUTH_OPEN : 0;
  }
  return result;
}

// Smoothly move current toward target over dtMs (exponential, time constant tauMs).
export function ease(current, target, dtMs, tauMs = 70) {
  return target + (current - target) * Math.exp(-dtMs / tauMs);
}

// Weights for the mood shapes the model has, from the prototype. elapsedMs is how
// long the mood has been showing (for time-dependent moods like happy and
// surprised). Names are matched ignoring case; shapes the model lacks are skipped.
// "neutral" (and anything unknown) gives the rest face: a gentle smile.
export function moodTargets(mood, available, elapsedMs = 0) {
  const result = {};
  const set = (name, value) => {
    const key = findExpression(available, name);
    if (key) result[key] = value;
  };
  // Zero every mood shape the model has, then set the active ones.
  for (const shape of MOOD_SHAPES) {
    const key = findExpression(available, shape);
    if (key) result[key] = 0;
  }
  switch (mood) {
    case "happy":
      if (elapsedMs > FACE.HAPPY_FULL_START_MS && elapsedMs < FACE.HAPPY_FULL_END_MS) {
        set("happy", FACE.HAPPY_FULL);
      } else {
        set("relaxed", FACE.HAPPY_SOFT_RELAXED);
        set("happy", FACE.HAPPY_SOFT_HAPPY);
      }
      break;
    case "angry":
      set("angry", FACE.ANGRY);
      break;
    case "sad":
      set("sad", FACE.SAD);
      break;
    case "surprised":
      set("surprised", elapsedMs < FACE.SURPRISED_SETTLE_MS ? FACE.SURPRISED_PEAK : FACE.SURPRISED_SETTLE);
      break;
    case "relaxed":
    case "shy":
      set("relaxed", FACE.SHY_RELAXED);
      set("happy", FACE.SHY_HAPPY);
      break;
    case "think":
      set("sad", FACE.THINK_SAD);
      break;
    default: // "neutral" and anything unknown: the rest face
      set("relaxed", FACE.REST_RELAXED);
      break;
  }
  return result;
}

// Combines mouth (vowel) targets with mood targets into final weights. A mood
// that also opens the mouth (surprised, a full happy smile) stacks with the vowel
// shapes; the vowel shapes are capped so the mouth never goes too wide and the
// vowels stay readable on top of the mood.
export function combineFace(mouthTgts, moodTgts) {
  const findIn = (tgts, name) => {
    for (const [k, v] of Object.entries(tgts)) {
      if (k.toLowerCase() === name) return v;
    }
    return 0;
  };
  const surprised = findIn(moodTgts, "surprised");
  const happy = findIn(moodTgts, "happy");
  const moodOpen =
    surprised * FACE.SURPRISED_MOUTH_SHARE * FACE.MOUTH_OPEN +
    (happy >= FACE.HAPPY_FULL ? FACE.HAPPY_FULL_MOUTH_SHARE * FACE.MOUTH_OPEN : 0);
  const cap = Math.max(0, FACE.MOUTH_OPEN - moodOpen);
  const out = { ...moodTgts };
  for (const [k, v] of Object.entries(mouthTgts)) {
    out[k] = Math.min(v, cap);
  }
  return out;
}

// Blinks fade out while happy is strong (happy already closes the eyes).
// happyWeight is the current eased weight of the "happy" expression.
export function blinkScale(happyWeight) {
  return Math.max(0, 1 - happyWeight / FACE.HAPPY_FULL);
}

// The blink shape at `into` ms into a blink: a 0→1→0 triangle over BLINK_MS.
export function blinkShape(into) {
  if (into < 0 || into >= FACE.BLINK_MS) return 0;
  return 1 - Math.abs((into / FACE.BLINK_MS) * 2 - 1);
}

// Schedules the next blink: an irregular gap, sometimes a double blink.
// rand1, rand2 in [0, 1). Returns { at, doubleAt } (ms timestamps; doubleAt is
// null for a single blink).
export function nextBlink(now, rand1, rand2) {
  const gap = FACE.BLINK_MIN_GAP_MS + rand1 * (FACE.BLINK_MAX_GAP_MS - FACE.BLINK_MIN_GAP_MS);
  const at = now + gap;
  const doubleAt = rand2 < FACE.BLINK_DOUBLE_CHANCE ? at + FACE.BLINK_MS + FACE.BLINK_DOUBLE_GAP_MS : null;
  return { at, doubleAt };
}

// An eye dart target: mostly small darts around the learner, now and then a
// short look away. While listening, mostly at the learner. rand1..rand4 in [0, 1).
// Returns { x, y, durationMs }.
export function eyeDart(rand1, rand2, rand3, rand4, listening) {
  const awayChance = listening ? FACE.EYE_AWAY_CHANCE_LISTEN : FACE.EYE_AWAY_CHANCE;
  if (rand1 < awayChance) {
    return {
      x: (rand2 - 0.5) * FACE.EYE_AWAY_X,
      y: (rand3 - 0.5) * FACE.EYE_AWAY_Y,
      durationMs: FACE.EYE_AWAY_MIN_MS + rand4 * (FACE.EYE_AWAY_MAX_MS - FACE.EYE_AWAY_MIN_MS),
    };
  }
  return {
    x: (rand2 - 0.5) * FACE.EYE_DART_X,
    y: (rand3 - 0.5) * FACE.EYE_DART_Y,
    durationMs: FACE.EYE_DART_MIN_MS + rand4 * (FACE.EYE_DART_MAX_MS - FACE.EYE_DART_MIN_MS),
  };
}

// Keep a mood answer only for the current turn, before its speech has finished.
export function acceptMood(answerTurn, currentTurn, turnFinished) {
  return answerTurn === currentTurn && !turnFinished;
}
