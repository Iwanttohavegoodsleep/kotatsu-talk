// Which recorded clip plays when (Plan 6 Task 1 + Mixamo follow-up; pure logic,
// no DOM, no three.js).
//
// Two clip sets:
// - Mixamo FBX files, served at /mixamo/<name>.fbx from the developer's local
//   folder (TUTOR_MIXAMO_DIR, never committed; Adobe's licence forbids passing
//   the raw files on). Preferred when present.
// - CC0 .vrma clips in web/motions/ (see its README for source and credit), the
//   per-role fallback when a Mixamo file is missing. Without the Mixamo folder
//   everything works exactly as before with these.
//
// avatar.js loads what it can, then picks from what actually loaded, preferring
// Mixamo per role. Clip names below have no extension; avatar.js adds .fbx or
// .vrma and the /mixamo/ or /motions/ prefix.

// --- CC0 fallback clips (web/motions/<name>.vrma) ---
export const IDLE_CLIPS = ["idle-shy", "idle-clasped", "idle-foot"];
export const EXPLAIN_CLIPS = ["explain-1", "explain-2", "explain-3", "explain-4"];

// The CC0 reaction a mood maps to. angry/sad have no CC0 clip: without Mixamo
// those moods keep the code-made pose from motion.js, as before.
export const MOOD_REACTIONS = {
  happy: ["clap", "fist-pump", "cheeks"],
  surprised: ["surprise"],
  relaxed: ["shy", "cheek-tilt"],
  angry: [],
  sad: [],
  neutral: [],
};

// The CC0 reaction a gesture the model named maps to; "none" is not a key.
export const GESTURE_CLIPS = {
  wave: ["wave", "wave-small"],
  bow: ["bow"],
  clap: ["clap"],
  cheer: ["fist-pump"],
  shock: ["surprise"],
  shy: ["shy"],
  think: ["cheek-tilt"],
  heart: ["heart"],
};

// --- Mixamo clips (/mixamo/<name>.fbx): preferred over the CC0 ones above ---
export const MIXAMO_IDLE = ["idle-weight", "idle-stand", "idle-short", "idle-female"];
export const MIXAMO_EXPLAIN = ["talk-general", "talk-question", "talk-two-hands", "talk-one-hand"];

export const MIXAMO_MOOD_REACTIONS = {
  happy: ["happy", "clap", "fist-pump", "excited"],
  surprised: [], // no Mixamo clip: keeps the CC0 surprise
  relaxed: ["bashful"],
  angry: ["angry", "pout"], // new: these moods had no clip before
  sad: ["sad"], // new; softened to SAD_STRENGTH when loaded (see the prototype)
  neutral: [],
};

export const MIXAMO_GESTURE_CLIPS = {
  wave: ["wave-small"],
  bow: ["bow-formal", "bow-informal", "thankful"],
  clap: ["clap"],
  cheer: ["fist-pump", "excited"],
  shock: [], // keeps the CC0 surprise
  shy: ["bashful"],
  think: ["thinking", "nod"],
  heart: [], // keeps the CC0 heart
};

// --- Playback constants (avatar.js reads these; the developer will tune them) ---
export const CLAP_REPEAT = 3; // the Mixamo clap is 1.2 s long: loop it about 3 times
export const MAX_REACTION_S = 6; // a long reaction fades back to the base after ~6 s
export const SAD_STRENGTH = 0.4; // the sad clip is softened to 40% of its movement

// Moods whose Mixamo clip replaces the code-made pose (motion.js poseOffsets):
// while their clip plays, the code-made angry/sad pose is NOT added on top.
export const CLIP_COVERS_POSE = new Set(["angry", "sad"]);

// Every Mixamo clip name once: what avatar.js tries to load from /mixamo/.
export const ALL_MIXAMO = [
  ...new Set([
    ...MIXAMO_IDLE,
    ...MIXAMO_EXPLAIN,
    ...Object.values(MIXAMO_MOOD_REACTIONS).flat(),
    ...Object.values(MIXAMO_GESTURE_CLIPS).flat(),
  ]),
];

// Every CC0 clip name once: what avatar.js loads as fallback from /motions/.
export const ALL_CLIPS = [
  ...new Set([
    ...IDLE_CLIPS,
    ...EXPLAIN_CLIPS,
    ...Object.values(MOOD_REACTIONS).flat(),
    ...Object.values(GESTURE_CLIPS).flat(),
  ]),
];

// Picks one of options; null for an empty list. The clip played last is avoided
// when another option exists; rand in [0, 1) picks among the rest.
export function pickClip(options, last, rand) {
  if (!options || options.length === 0) return null;
  const rest = last ? options.filter((o) => o !== last) : options;
  const pool = rest.length > 0 ? rest : options;
  const r = Math.min(Math.max(Number(rand) || 0, 0), 0.999999);
  return pool[Math.floor(r * pool.length)];
}

// The pool for a role, given what loaded. mixamoLoaded and cc0Loaded are Sets of
// clip names (no extension). Mixamo names that loaded win; if none did, the CC0
// fallback names that loaded. Returns clip names (no extension, no prefix).
function poolFor(mixamoNames, cc0Names, mixamoLoaded, cc0Loaded) {
  const mx = (mixamoNames || []).filter((n) => mixamoLoaded.has(n));
  if (mx.length > 0) return mx;
  return (cc0Names || []).filter((n) => cc0Loaded.has(n));
}

// The idle base pool (looping while she waits).
export function idlePool(mixamoLoaded, cc0Loaded) {
  return poolFor(MIXAMO_IDLE, IDLE_CLIPS, mixamoLoaded, cc0Loaded);
}

// The talking base pool (looping while her voice plays).
export function explainPool(mixamoLoaded, cc0Loaded) {
  return poolFor(MIXAMO_EXPLAIN, EXPLAIN_CLIPS, mixamoLoaded, cc0Loaded);
}

// The reaction pool for a mood.
export function moodPool(mood, mixamoLoaded, cc0Loaded) {
  return poolFor(MIXAMO_MOOD_REACTIONS[mood], MOOD_REACTIONS[mood], mixamoLoaded, cc0Loaded);
}

// The reaction pool for a gesture the model named.
export function gesturePool(gesture, mixamoLoaded, cc0Loaded) {
  return poolFor(MIXAMO_GESTURE_CLIPS[gesture], GESTURE_CLIPS[gesture], mixamoLoaded, cc0Loaded);
}

// The reaction clip for a reply: a known gesture other than "none" wins; otherwise
// the mood's list. Unknown mood or gesture → the mood list / null.
// Returns a clip name (no extension) or null.
export function reactionFor(mood, gesture, last, rand, mixamoLoaded, cc0Loaded) {
  if (gesture && gesture !== "none" && GESTURE_CLIPS[gesture]) {
    return pickClip(gesturePool(gesture, mixamoLoaded, cc0Loaded), last, rand);
  }
  return pickClip(moodPool(mood, mixamoLoaded, cc0Loaded), last, rand);
}

// The looping base layer follows the speaking state.
export function baseFor(speaking) {
  return speaking ? "explain" : "idle";
}

// The base pool for a kind ("idle" | "explain"), given what loaded.
export function basePool(kind, mixamoLoaded, cc0Loaded) {
  return kind === "explain" ? explainPool(mixamoLoaded, cc0Loaded) : idlePool(mixamoLoaded, cc0Loaded);
}

// Whether a mood's code-made pose should be suppressed because its Mixamo clip
// is currently playing as the reaction. clipMood is the mood whose clip is
// playing (null when no reaction clip is on).
export function poseSuppressedByClip(mood, clipMood, mixamoLoaded) {
  if (!CLIP_COVERS_POSE.has(mood)) return false;
  if (clipMood !== mood) return false;
  return (MIXAMO_MOOD_REACTIONS[mood] || []).some((n) => mixamoLoaded.has(n));
}
