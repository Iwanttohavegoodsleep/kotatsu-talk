// Which recorded clip plays when (Plan 6 Task 1; pure logic, no DOM, no three.js).
// The clip files live in web/motions/ (see its README for the source and CC0 credit);
// avatar.js plays what these functions pick. Clip names per the design's §4.1 table.

export const IDLE_CLIPS = ["idle-shy", "idle-clasped", "idle-foot"];
export const EXPLAIN_CLIPS = ["explain-1", "explain-2", "explain-3", "explain-4"];

// The reaction a mood maps to (approach A). angry/sad/neutral have no clip: the
// pack has none, so those moods keep the code-made pose from motion.js.
export const MOOD_REACTIONS = {
  happy: ["clap", "fist-pump", "cheeks"],
  surprised: ["surprise"],
  relaxed: ["shy", "cheek-tilt"],
  angry: [],
  sad: [],
  neutral: [],
};

// The reaction a gesture the model named maps to (approach B, Task 2); "none" is
// not a key: it means "no gesture named".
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

// Every clip name once: what avatar.js preloads.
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

// The reaction clip for a reply: a known gesture other than "none" wins; otherwise
// the mood's list. Unknown mood or gesture → the mood list / null.
export function reactionFor(mood, gesture, last, rand) {
  if (gesture && gesture !== "none" && GESTURE_CLIPS[gesture]) {
    return pickClip(GESTURE_CLIPS[gesture], last, rand);
  }
  return pickClip(MOOD_REACTIONS[mood] ?? [], last, rand);
}

// The looping base layer follows the speaking state.
export function baseFor(speaking) {
  return speaking ? "explain" : "idle";
}
