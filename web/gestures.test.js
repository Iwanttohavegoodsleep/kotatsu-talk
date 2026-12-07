import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import {
  IDLE_CLIPS,
  EXPLAIN_CLIPS,
  MOOD_REACTIONS,
  GESTURE_CLIPS,
  ALL_CLIPS,
  pickClip,
  reactionFor,
  baseFor,
} from "./gestures.js";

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

test("reactionFor: mood lists map to their clips", () => {
  assert.equal(reactionFor("surprised", "none", null, 0), "surprise");
  assert.equal(reactionFor("angry", "none", null, 0), null);
  assert.equal(reactionFor("sad", "none", null, 0), null);
  assert.equal(reactionFor("neutral", "none", null, 0), null);
  assert.ok(MOOD_REACTIONS.happy.includes(reactionFor("happy", "none", null, 0.5)));
  assert.ok(MOOD_REACTIONS.relaxed.includes(reactionFor("relaxed", "none", null, 0)));
});

test("reactionFor: a known gesture other than 'none' wins over the mood", () => {
  assert.equal(reactionFor("happy", "bow", null, 0), "bow");
  assert.equal(reactionFor("surprised", "heart", null, 0), "heart");
});

test("reactionFor: an unknown gesture falls back to the mood's list", () => {
  assert.ok(MOOD_REACTIONS.happy.includes(reactionFor("happy", "dance", null, 0)));
  assert.equal(reactionFor("angry", "dance", null, 0), null);
});

test("reactionFor: an unknown mood gives null", () => {
  assert.equal(reactionFor("weird", "none", null, 0), null);
});

test("reactionFor: the last reaction is not repeated when a variant exists", () => {
  assert.equal(reactionFor("surprised", "none", "surprise", 0.5), "surprise"); // only one option
  const r = reactionFor("happy", "none", "clap", 0.99);
  assert.notEqual(r, "clap");
  assert.ok(MOOD_REACTIONS.happy.includes(r));
});

test("baseFor: speaking → explain, otherwise idle", () => {
  assert.equal(baseFor(true), "explain");
  assert.equal(baseFor(false), "idle");
});

test("every clip in ALL_CLIPS has a file web/motions/<name>.vrma, and ALL_CLIPS has no duplicates", () => {
  assert.equal(new Set(ALL_CLIPS).size, ALL_CLIPS.length, "duplicates in ALL_CLIPS");
  const dir = readdirSync(new URL("./motions/", import.meta.url));
  for (const name of ALL_CLIPS) {
    assert.ok(dir.includes(`${name}.vrma`), `missing web/motions/${name}.vrma`);
  }
});

test("the clip tables contain exactly the names of spec §4.1", () => {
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
