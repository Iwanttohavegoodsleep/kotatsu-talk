import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import {
  IDLE_CLIPS,
  EXPLAIN_CLIPS,
  MOOD_REACTIONS,
  GESTURE_CLIPS,
  MIXAMO_IDLE,
  MIXAMO_EXPLAIN,
  MIXAMO_MOOD_REACTIONS,
  MIXAMO_GESTURE_CLIPS,
  ALL_MIXAMO,
  ALL_CLIPS,
  CLAP_REPEAT,
  MAX_REACTION_S,
  SAD_STRENGTH,
  CLIP_COVERS_POSE,
  pickClip,
  idlePool,
  explainPool,
  moodPool,
  gesturePool,
  reactionFor,
  baseFor,
  basePool,
  poseSuppressedByClip,
} from "./gestures.js";

// Loaded sets for the pool functions: "all Mixamo", "all CC0", "none".
const ALL_MX = new Set(ALL_MIXAMO);
const ALL_CC0 = new Set(ALL_CLIPS);
const NONE = new Set();

test("pickClip: an empty list gives null", () => {
  assert.equal(pickClip([], null, 0.5), null);
});

test("pickClip: a single option is picked even when it was the last one", () => {
  assert.equal(pickClip(["a"], "a", 0.9), "a");
});

test("pickClip: never the last clip when another option exists, for any rand", () => {
  for (let r = 0; r < 1; r += 0.05) {
    assert.equal(pickClip(["a", "b"], "a", r), "b");
    assert.equal(pickClip(["a", "b"], "b", r), "a");
  }
});

test("pickClip: rand picks among the options that are not last", () => {
  const seen = new Set();
  for (let r = 0; r < 1; r += 0.01) seen.add(pickClip(["a", "b", "c"], "a", r));
  assert.deepEqual([...seen].sort(), ["b", "c"]);
});

test("idlePool: Mixamo idles win when loaded, CC0 idles are the fallback", () => {
  assert.deepEqual(idlePool(ALL_MX, ALL_CC0), MIXAMO_IDLE);
  assert.deepEqual(idlePool(NONE, ALL_CC0), IDLE_CLIPS);
  assert.deepEqual(idlePool(NONE, NONE), []);
  // One missing Mixamo idle: the remaining Mixamo idles still win (per-role fallback).
  const partial = new Set(["idle-stand"]);
  assert.deepEqual(idlePool(partial, ALL_CC0), ["idle-stand"]);
});

test("explainPool: Mixamo talk clips win when loaded, CC0 explain are the fallback", () => {
  assert.deepEqual(explainPool(ALL_MX, ALL_CC0), MIXAMO_EXPLAIN);
  assert.deepEqual(explainPool(NONE, ALL_CC0), EXPLAIN_CLIPS);
});

test("moodPool: happy prefers Mixamo, surprised always CC0, angry/sad new Mixamo", () => {
  assert.deepEqual(moodPool("happy", ALL_MX, ALL_CC0), ["happy", "clap", "fist-pump", "excited"]);
  assert.deepEqual(moodPool("happy", NONE, ALL_CC0), ["clap", "fist-pump", "cheeks"]);
  // surprised has no Mixamo clip: always the CC0 surprise.
  assert.deepEqual(moodPool("surprised", ALL_MX, ALL_CC0), ["surprise"]);
  // angry and sad are new: Mixamo clips exist, no CC0 fallback.
  assert.deepEqual(moodPool("angry", ALL_MX, ALL_CC0), ["angry", "pout"]);
  assert.deepEqual(moodPool("angry", NONE, ALL_CC0), []);
  assert.deepEqual(moodPool("sad", ALL_MX, ALL_CC0), ["sad"]);
  assert.deepEqual(moodPool("sad", NONE, ALL_CC0), []);
  assert.deepEqual(moodPool("relaxed", ALL_MX, ALL_CC0), ["bashful"]);
  assert.deepEqual(moodPool("relaxed", NONE, ALL_CC0), ["shy", "cheek-tilt"]);
  assert.deepEqual(moodPool("neutral", ALL_MX, ALL_CC0), []);
});

test("gesturePool: wave/bow/clap/cheer/shy/think prefer Mixamo; shock/heart stay CC0", () => {
  assert.deepEqual(gesturePool("wave", ALL_MX, ALL_CC0), ["wave-small"]);
  assert.deepEqual(gesturePool("wave", NONE, ALL_CC0), ["wave", "wave-small"]);
  assert.deepEqual(gesturePool("bow", ALL_MX, ALL_CC0), ["bow-formal", "bow-informal", "thankful"]);
  assert.deepEqual(gesturePool("bow", NONE, ALL_CC0), ["bow"]);
  assert.deepEqual(gesturePool("clap", ALL_MX, ALL_CC0), ["clap"]);
  assert.deepEqual(gesturePool("cheer", ALL_MX, ALL_CC0), ["fist-pump", "excited"]);
  assert.deepEqual(gesturePool("shy", ALL_MX, ALL_CC0), ["bashful"]);
  assert.deepEqual(gesturePool("think", ALL_MX, ALL_CC0), ["thinking", "nod"]);
  // shock and heart have no Mixamo clip: always CC0.
  assert.deepEqual(gesturePool("shock", ALL_MX, ALL_CC0), ["surprise"]);
  assert.deepEqual(gesturePool("heart", ALL_MX, ALL_CC0), ["heart"]);
});

test("reactionFor: a known gesture other than 'none' wins over the mood", () => {
  assert.equal(reactionFor("happy", "bow", null, 0, ALL_MX, ALL_CC0), "bow-formal");
  assert.equal(reactionFor("surprised", "heart", null, 0, ALL_MX, ALL_CC0), "heart");
});

test("reactionFor: an unknown gesture falls back to the mood's list", () => {
  const r = reactionFor("happy", "dance", null, 0, ALL_MX, ALL_CC0);
  assert.ok(MIXAMO_MOOD_REACTIONS.happy.includes(r));
  assert.equal(reactionFor("angry", "dance", null, 0, NONE, ALL_CC0), null);
});

test("reactionFor: an unknown mood gives null", () => {
  assert.equal(reactionFor("weird", "none", null, 0, ALL_MX, ALL_CC0), null);
});

test("reactionFor: the last reaction is not repeated when a variant exists", () => {
  assert.equal(reactionFor("surprised", "none", "surprise", 0.5, ALL_MX, ALL_CC0), "surprise"); // only one option
  const r = reactionFor("happy", "none", "happy", 0.99, ALL_MX, ALL_CC0);
  assert.notEqual(r, "happy");
  assert.ok(MIXAMO_MOOD_REACTIONS.happy.includes(r));
});

test("reactionFor: without Mixamo, everything works as before with CC0 clips", () => {
  assert.equal(reactionFor("surprised", "none", null, 0, NONE, ALL_CC0), "surprise");
  assert.equal(reactionFor("angry", "none", null, 0, NONE, ALL_CC0), null);
  assert.equal(reactionFor("sad", "none", null, 0, NONE, ALL_CC0), null);
  assert.ok(MOOD_REACTIONS.happy.includes(reactionFor("happy", "none", null, 0.5, NONE, ALL_CC0)));
  assert.ok(MOOD_REACTIONS.relaxed.includes(reactionFor("relaxed", "none", null, 0, NONE, ALL_CC0)));
});

test("baseFor: speaking → explain, otherwise idle", () => {
  assert.equal(baseFor(true), "explain");
  assert.equal(baseFor(false), "idle");
});

test("basePool: the base pool follows the kind and what loaded", () => {
  assert.deepEqual(basePool("idle", ALL_MX, ALL_CC0), MIXAMO_IDLE);
  assert.deepEqual(basePool("explain", ALL_MX, ALL_CC0), MIXAMO_EXPLAIN);
  assert.deepEqual(basePool("idle", NONE, ALL_CC0), IDLE_CLIPS);
  assert.deepEqual(basePool("explain", NONE, ALL_CC0), EXPLAIN_CLIPS);
});

test("poseSuppressedByClip: angry/sad code pose is suppressed only when their Mixamo clip plays", () => {
  // angry clip playing, angry mood: suppressed.
  assert.equal(poseSuppressedByClip("angry", "angry", ALL_MX), true);
  // angry clip playing, sad mood: not suppressed (different mood).
  assert.equal(poseSuppressedByClip("sad", "angry", ALL_MX), false);
  // No clip playing: not suppressed.
  assert.equal(poseSuppressedByClip("angry", null, ALL_MX), false);
  // Mixamo angry not loaded: not suppressed (CC0 has no angry clip anyway).
  assert.equal(poseSuppressedByClip("angry", "angry", NONE), false);
  // happy is not in CLIP_COVERS_POSE: never suppressed.
  assert.equal(poseSuppressedByClip("happy", "happy", ALL_MX), false);
});

test("playback constants: clap repeats, reactions cap at 6 s, sad at 40%", () => {
  assert.equal(CLAP_REPEAT, 3);
  assert.equal(MAX_REACTION_S, 6);
  assert.equal(SAD_STRENGTH, 0.4);
  assert.ok(CLIP_COVERS_POSE.has("angry") && CLIP_COVERS_POSE.has("sad"));
});

test("every CC0 clip in ALL_CLIPS has a file web/motions/<name>.vrma, and ALL_CLIPS has no duplicates", () => {
  assert.equal(new Set(ALL_CLIPS).size, ALL_CLIPS.length, "duplicates in ALL_CLIPS");
  const dir = readdirSync(new URL("./motions/", import.meta.url));
  for (const name of ALL_CLIPS) {
    assert.ok(dir.includes(`${name}.vrma`), `missing web/motions/${name}.vrma`);
  }
});

test("ALL_MIXAMO has no duplicates and covers every Mixamo table entry", () => {
  assert.equal(new Set(ALL_MIXAMO).size, ALL_MIXAMO.length, "duplicates in ALL_MIXAMO");
  for (const n of [...MIXAMO_IDLE, ...MIXAMO_EXPLAIN]) assert.ok(ALL_MIXAMO.includes(n));
  for (const list of Object.values(MIXAMO_MOOD_REACTIONS)) for (const n of list) assert.ok(ALL_MIXAMO.includes(n));
  for (const list of Object.values(MIXAMO_GESTURE_CLIPS)) for (const n of list) assert.ok(ALL_MIXAMO.includes(n));
});

test("the CC0 clip tables contain exactly the names of spec §4.1 (unchanged fallback)", () => {
  assert.deepEqual(IDLE_CLIPS, ["idle-shy", "idle-clasped", "idle-foot"]);
  assert.deepEqual(EXPLAIN_CLIPS, ["explain-1", "explain-2", "explain-3", "explain-4"]);
  assert.deepEqual(MOOD_REACTIONS, {
    happy: ["clap", "fist-pump", "cheeks"],
    surprised: ["surprise"],
    relaxed: ["shy", "cheek-tilt"],
    angry: [],
    sad: [],
    neutral: [],
  });
  assert.deepEqual(GESTURE_CLIPS, {
    wave: ["wave", "wave-small"],
    bow: ["bow"],
    clap: ["clap"],
    cheer: ["fist-pump"],
    shock: ["surprise"],
    shy: ["shy"],
    think: ["cheek-tilt"],
    heart: ["heart"],
  });
});

test("the Mixamo clip tables match the task mapping", () => {
  assert.deepEqual(MIXAMO_IDLE, ["idle-weight", "idle-stand", "idle-short", "idle-female"]);
  assert.deepEqual(MIXAMO_EXPLAIN, ["talk-general", "talk-question", "talk-two-hands", "talk-one-hand"]);
  assert.deepEqual(MIXAMO_MOOD_REACTIONS, {
    happy: ["happy", "clap", "fist-pump", "excited"],
    surprised: [],
    relaxed: ["bashful"],
    angry: ["angry", "pout"],
    sad: ["sad"],
    neutral: [],
  });
  assert.deepEqual(MIXAMO_GESTURE_CLIPS, {
    wave: ["wave-small"],
    bow: ["bow-formal", "bow-informal", "thankful"],
    clap: ["clap"],
    cheer: ["fist-pump", "excited"],
    shock: [],
    shy: ["bashful"],
    think: ["thinking", "nod"],
    heart: [],
  });
});
