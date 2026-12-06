import { test } from "node:test";
import assert from "node:assert/strict";
import {
  parseMouth,
  vowelAt,
  mouthTargets,
  ease,
  moodTargets,
  blinkScale,
  acceptMood,
} from "./mouth.js";

const ALL = new Set(["aa", "ih", "ou", "ee", "oh", "happy", "angry", "sad", "relaxed", "surprised", "blink"]);

test("parseMouth reads the X-Mouth header", () => {
  assert.deepEqual(parseMouth('[[0,"a"],[120,"i"],[300,"-"]]'), [[0, "a"], [120, "i"], [300, "-"]]);
});

test("parseMouth: missing, bad or non-ASCII input is []", () => {
  assert.deepEqual(parseMouth(null), []);
  assert.deepEqual(parseMouth(""), []);
  assert.deepEqual(parseMouth("not json"), []);
  assert.deepEqual(parseMouth('{"a":1}'), []);
  assert.deepEqual(parseMouth('[[0,"x"]]'), []); // not a vowel
  assert.deepEqual(parseMouth('[["0","a"]]'), []); // time not a number
  assert.deepEqual(parseMouth('[[0,"あ"]]'), []); // non-ASCII
});

test("vowelAt: the last entry with start <= ms, '-' outside the timeline", () => {
  const tl = [[100, "a"], [200, "i"], [300, "-"]];
  assert.equal(vowelAt(tl, 50), "-"); // before the first entry
  assert.equal(vowelAt(tl, 100), "a"); // exact start
  assert.equal(vowelAt(tl, 150), "a"); // between entries
  assert.equal(vowelAt(tl, 200), "i");
  assert.equal(vowelAt(tl, 299), "i");
  assert.equal(vowelAt(tl, 300), "-"); // the end marker
  assert.equal(vowelAt(tl, 5000), "-"); // past the end
  assert.equal(vowelAt([], 100), "-");
});

test("mouthTargets: the vowel's shape at 0.8, the others 0", () => {
  assert.deepEqual(mouthTargets("i", ALL), { aa: 0, ih: 0.8, ou: 0, ee: 0, oh: 0 });
  assert.deepEqual(mouthTargets("-", ALL), { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 });
});

test("mouthTargets: only the keys the model has; missing shape falls back to aa", () => {
  assert.deepEqual(mouthTargets("i", new Set(["aa"])), { aa: 0.8 });
  assert.deepEqual(mouthTargets("e", new Set(["aa", "oh"])), { aa: 0.8, oh: 0 });
});

test("mouthTargets: no aa either → the first available mouth shape", () => {
  assert.deepEqual(mouthTargets("i", new Set(["oh", "ou"])), { ou: 0.8, oh: 0 }); // order aa ih ou ee oh
});

test("mouthTargets: no mouth shapes at all → {}", () => {
  assert.deepEqual(mouthTargets("a", new Set()), {});
  assert.deepEqual(mouthTargets("a", new Set(["happy", "blink"])), {});
});

test("ease moves toward the target and never overshoots", () => {
  assert.equal(ease(0, 1, 0), 0);
  const one = ease(0, 1, 70);
  assert.ok(one > 0.6 && one < 0.65, `one tau ≈ 1 - 1/e, got ${one}`);
  assert.ok(ease(0, 1, 10000) <= 1);
  assert.ok(Math.abs(ease(0, 1, 10000) - 1) < 1e-6);
  assert.ok(ease(1, 0, 70) < 0.4);
  assert.ok(ease(0, 1, 35, 35) > 0.6); // custom tau
});

test("moodTargets: the mood at 0.6, the rest 0", () => {
  assert.deepEqual(moodTargets("happy", ALL), { happy: 0.6, angry: 0, sad: 0, relaxed: 0, surprised: 0 });
  assert.deepEqual(moodTargets("neutral", ALL), { happy: 0, angry: 0, sad: 0, relaxed: 0, surprised: 0 });
});

test("moodTargets: angry is only 0.3", () => {
  assert.equal(moodTargets("angry", ALL).angry, 0.3);
});

test("moodTargets: only keys the model has; none → {}", () => {
  assert.deepEqual(moodTargets("surprised", new Set(["happy", "sad"])), { happy: 0, sad: 0 });
  assert.deepEqual(moodTargets("happy", new Set()), {});
  assert.deepEqual(moodTargets("happy", new Set(["aa", "blink"])), {});
});

test("blinkScale fades blinks while happy is strong", () => {
  assert.equal(blinkScale(0), 1);
  assert.equal(blinkScale(0.3), 0.5);
  assert.equal(blinkScale(0.6), 0);
  assert.equal(blinkScale(0.9), 0);
});

test("acceptMood: only the current turn, before it finished", () => {
  assert.equal(acceptMood(4, 4, false), true); // before or during speech
  assert.equal(acceptMood(4, 4, true), false); // that reply already finished
  assert.equal(acceptMood(3, 4, false), false); // a newer turn started
});
