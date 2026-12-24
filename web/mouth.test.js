import { test } from "node:test";
import assert from "node:assert/strict";
import {
  FACE,
  findExpression,
  parseMouth,
  vowelAt,
  mouthTargets,
  ease,
  moodTargets,
  combineFace,
  blinkScale,
  blinkShape,
  nextBlink,
  eyeDart,
  acceptMood,
} from "./mouth.js";

// The default avatar's expression names, including the capital-S "Surprised"
// that the old code never matched (the case bug).
const DEFAULT_AVATAR = new Set(["aa", "ih", "ou", "ee", "oh", "happy", "angry", "sad", "relaxed", "Surprised", "blink", "neutral"]);
const ALL = new Set(["aa", "ih", "ou", "ee", "oh", "happy", "angry", "sad", "relaxed", "surprised", "blink"]);

test("findExpression: matches ignoring case (the 'Surprised' bug)", () => {
  assert.equal(findExpression(DEFAULT_AVATAR, "surprised"), "Surprised");
  assert.equal(findExpression(DEFAULT_AVATAR, "Surprised"), "Surprised");
  assert.equal(findExpression(DEFAULT_AVATAR, "SURPRISED"), "Surprised");
  assert.equal(findExpression(ALL, "surprised"), "surprised");
  assert.equal(findExpression(DEFAULT_AVATAR, "happy"), "happy");
  assert.equal(findExpression(DEFAULT_AVATAR, "nonexistent"), null);
  assert.equal(findExpression(new Set(), "happy"), null);
});

test("parseMouth reads the X-Mouth header", () => {
  assert.deepEqual(parseMouth('[[0,"a"],[120,"i"],[300,"-"]]'), [[0, "a"], [120, "i"], [300, "-"]]);
});

test("parseMouth: missing, bad or non-ASCII input is []", () => {
  assert.deepEqual(parseMouth(null), []);
  assert.deepEqual(parseMouth(""), []);
  assert.deepEqual(parseMouth("not json"), []);
  assert.deepEqual(parseMouth('{"a":1}'), []);
  assert.deepEqual(parseMouth('[[0,"x"]]'), []);
  assert.deepEqual(parseMouth('[["0","a"]]'), []);
  assert.deepEqual(parseMouth('[[0,"あ"]]'), []);
});

test("vowelAt: the last entry with start <= ms, '-' outside the timeline", () => {
  const tl = [[100, "a"], [200, "i"], [300, "-"]];
  assert.equal(vowelAt(tl, 50), "-");
  assert.equal(vowelAt(tl, 100), "a");
  assert.equal(vowelAt(tl, 150), "a");
  assert.equal(vowelAt(tl, 200), "i");
  assert.equal(vowelAt(tl, 299), "i");
  assert.equal(vowelAt(tl, 300), "-");
  assert.equal(vowelAt(tl, 5000), "-");
  assert.equal(vowelAt([], 100), "-");
});

test("mouthTargets: the vowel's shape open, the others closed; names match ignoring case", () => {
  const t = mouthTargets("i", ALL);
  assert.equal(t.ih, FACE.MOUTH_OPEN);
  assert.equal(t.aa, 0);
  assert.equal(t.ou, 0);
  assert.deepEqual(mouthTargets("-", ALL), { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 });
  // Case-insensitive: the model's own key is used.
  const t2 = mouthTargets("a", new Set(["AA", "IH"]));
  assert.equal(t2.AA, FACE.MOUTH_OPEN);
  assert.equal(t2.IH, 0);
});

test("mouthTargets: only the keys the model has; missing shape falls back to aa", () => {
  assert.deepEqual(mouthTargets("i", new Set(["aa"])), { aa: FACE.MOUTH_OPEN });
  const t = mouthTargets("e", new Set(["aa", "oh"]));
  assert.equal(t.aa, FACE.MOUTH_OPEN);
  assert.equal(t.oh, 0);
});

test("mouthTargets: no aa either → the first available mouth shape", () => {
  assert.deepEqual(mouthTargets("i", new Set(["oh", "ou"])), { ou: FACE.MOUTH_OPEN, oh: 0 }); // order aa ih ou ee oh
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
  assert.ok(ease(0, 1, 35, 35) > 0.6);
});

test("moodTargets: neutral gives the rest face (a gentle smile, not a blank stare)", () => {
  const t = moodTargets("neutral", ALL);
  assert.equal(t.relaxed, FACE.REST_RELAXED);
  assert.equal(t.happy, 0);
  assert.equal(t.angry, 0);
  assert.equal(t.sad, 0);
  assert.equal(t.surprised, 0);
});

test("moodTargets: happy is a soft smile with a short full eyes-closed smile", () => {
  // Before the full smile: soft (relaxed + a little happy).
  const soft = moodTargets("happy", ALL, 0);
  assert.equal(soft.relaxed, FACE.HAPPY_SOFT_RELAXED);
  assert.equal(soft.happy, FACE.HAPPY_SOFT_HAPPY);
  // During the full smile (~0.6 s to 2 s): happy at full.
  const full = moodTargets("happy", ALL, 1000);
  assert.equal(full.happy, FACE.HAPPY_FULL);
  assert.equal(full.relaxed, 0);
  // After: back to soft.
  const after = moodTargets("happy", ALL, 3000);
  assert.equal(after.relaxed, FACE.HAPPY_SOFT_RELAXED);
  assert.equal(after.happy, FACE.HAPPY_SOFT_HAPPY);
  // The full smile window is about 1.4 s.
  assert.ok(FACE.HAPPY_FULL_END_MS - FACE.HAPPY_FULL_START_MS >= 1300);
  assert.ok(FACE.HAPPY_FULL_END_MS - FACE.HAPPY_FULL_START_MS <= 1500);
});

test("moodTargets: angry 1, sad 0.95, surprised 0.65 then 0.25 (prototype values)", () => {
  assert.equal(moodTargets("angry", ALL).angry, FACE.ANGRY);
  assert.equal(FACE.ANGRY, 1.0);
  assert.equal(moodTargets("sad", ALL).sad, FACE.SAD);
  assert.equal(FACE.SAD, 0.95);
  // Surprised: peak first, then settling.
  assert.equal(moodTargets("surprised", ALL, 0).surprised, FACE.SURPRISED_PEAK);
  assert.equal(FACE.SURPRISED_PEAK, 0.65);
  assert.equal(moodTargets("surprised", ALL, FACE.SURPRISED_SETTLE_MS + 1).surprised, FACE.SURPRISED_SETTLE);
  assert.equal(FACE.SURPRISED_SETTLE, 0.25);
});

test("moodTargets: case-insensitive names (the default avatar's 'Surprised')", () => {
  const t = moodTargets("surprised", DEFAULT_AVATAR, 0);
  assert.equal(t.Surprised, FACE.SURPRISED_PEAK);
  assert.equal(t.surprised, undefined); // the lowercase key does not exist on this model
});

test("moodTargets: shy/relaxed and think from the prototype", () => {
  const shy = moodTargets("relaxed", ALL);
  assert.equal(shy.relaxed, FACE.SHY_RELAXED);
  assert.equal(shy.happy, FACE.SHY_HAPPY);
  const think = moodTargets("think", ALL);
  assert.equal(think.sad, FACE.THINK_SAD);
});

test("moodTargets: only keys the model has; none → {}", () => {
  const t = moodTargets("surprised", new Set(["happy", "sad"]));
  assert.deepEqual(t, { happy: 0, sad: 0 }); // no surprised on this model: all zero
  assert.deepEqual(moodTargets("happy", new Set()), {});
  assert.deepEqual(moodTargets("happy", new Set(["aa", "blink"])), {});
});

test("combineFace: vowel shapes are capped when a mouth-opening mood is active", () => {
  const mouth = { aa: FACE.MOUTH_OPEN, ih: 0, ou: 0, ee: 0, oh: 0 };
  // No mood: vowels pass through unchanged.
  const plain = combineFace(mouth, { happy: 0, angry: 0, sad: 0, relaxed: 0.5, surprised: 0 });
  assert.equal(plain.aa, FACE.MOUTH_OPEN);
  // Surprised at peak opens the mouth too: the vowel is capped so the total
  // never goes too wide.
  const surprised = combineFace(mouth, { surprised: FACE.SURPRISED_PEAK });
  assert.ok(surprised.aa < FACE.MOUTH_OPEN, `aa capped to ${surprised.aa}`);
  assert.ok(surprised.aa > 0, "aa still readable");
  assert.equal(surprised.surprised, FACE.SURPRISED_PEAK); // mood passes through
  // A full happy smile also caps the vowel.
  const happyFull = combineFace(mouth, { happy: FACE.HAPPY_FULL });
  assert.ok(happyFull.aa < FACE.MOUTH_OPEN);
  // A soft happy smile (low happy) does not cap.
  const happySoft = combineFace(mouth, { happy: FACE.HAPPY_SOFT_HAPPY, relaxed: 1 });
  assert.equal(happySoft.aa, FACE.MOUTH_OPEN);
});

test("blinkScale fades blinks while happy has the eyes closed", () => {
  assert.equal(blinkScale(0), 1);
  assert.equal(blinkScale(FACE.HAPPY_FULL), 0);
  assert.equal(blinkScale(FACE.HAPPY_FULL * 2), 0);
  assert.ok(blinkScale(FACE.HAPPY_FULL / 2) > 0 && blinkScale(FACE.HAPPY_FULL / 2) < 1);
});

test("blinkShape: a 0→1→0 triangle over BLINK_MS", () => {
  assert.equal(blinkShape(-1), 0);
  assert.equal(blinkShape(0), 0);
  assert.equal(blinkShape(FACE.BLINK_MS / 2), 1);
  assert.equal(blinkShape(FACE.BLINK_MS - 1), blinkShape(1));
  assert.equal(blinkShape(FACE.BLINK_MS), 0);
  assert.equal(blinkShape(FACE.BLINK_MS + 100), 0);
});

test("nextBlink: irregular gap, sometimes a double blink", () => {
  // rand1=0 → shortest gap; rand1=1 → longest gap.
  const fast = nextBlink(1000, 0, 0.99);
  assert.equal(fast.at, 1000 + FACE.BLINK_MIN_GAP_MS);
  assert.equal(fast.doubleAt, null); // rand2 high: no double
  const slow = nextBlink(1000, 0.9999, 0.99);
  assert.ok(slow.at > 1000 + FACE.BLINK_MAX_GAP_MS - 10);
  // rand2 below the chance → a double blink follows.
  const dbl = nextBlink(1000, 0.5, 0);
  assert.ok(dbl.doubleAt !== null);
  assert.ok(dbl.doubleAt > dbl.at);
  const single = nextBlink(1000, 0.5, 0.99);
  assert.equal(single.doubleAt, null);
});

test("eyeDart: mostly small darts at the learner, now and then a look away", () => {
  // The ranges match the prototype: the offset is (rand - 0.5) * range, so it
  // stays within ± half the range (a dart within ±0.06, a look away within ±0.45).
  const half = (v) => v / 2;
  // rand1 high → at the learner: small offsets, within ± half the dart range.
  const atMax = eyeDart(0.99, 0.999999, 0.999999, 0.5, false);
  assert.ok(Math.abs(atMax.x) <= half(FACE.EYE_DART_X) && Math.abs(atMax.x) > half(FACE.EYE_DART_X) - 0.001);
  assert.ok(Math.abs(atMax.y) <= half(FACE.EYE_DART_Y) && Math.abs(atMax.y) > half(FACE.EYE_DART_Y) - 0.001);
  const atMin = eyeDart(0.99, 0, 0, 0.5, false);
  assert.ok(Math.abs(atMin.x) <= half(FACE.EYE_DART_X) && Math.abs(atMin.x) > half(FACE.EYE_DART_X) - 0.001);
  assert.ok(atMax.durationMs >= FACE.EYE_DART_MIN_MS && atMax.durationMs <= FACE.EYE_DART_MAX_MS);
  // rand1 low → look away: larger offsets, within ± half the away range.
  const away = eyeDart(0, 0.999999, 0.999999, 0.5, false);
  assert.ok(Math.abs(away.x) <= half(FACE.EYE_AWAY_X) && Math.abs(away.x) > half(FACE.EYE_DART_X));
  assert.ok(Math.abs(away.y) <= half(FACE.EYE_AWAY_Y));
  assert.ok(away.durationMs >= FACE.EYE_AWAY_MIN_MS && away.durationMs <= FACE.EYE_AWAY_MAX_MS);
  // While listening, looking away is rarer (lower chance).
  const listenAway = eyeDart(FACE.EYE_AWAY_CHANCE_LISTEN - 0.01, 0.999999, 0.5, 0.5, true);
  assert.ok(Math.abs(listenAway.x) > half(FACE.EYE_DART_X)); // below the listen chance: away
  const listenAt = eyeDart(FACE.EYE_AWAY_CHANCE_LISTEN + 0.01, 0.999999, 0.5, 0.5, true);
  assert.ok(Math.abs(listenAt.x) <= half(FACE.EYE_DART_X)); // above it: at the learner, small dart
});

test("acceptMood: only the current turn, before it finished", () => {
  assert.equal(acceptMood(4, 4, false), true);
  assert.equal(acceptMood(4, 4, true), false);
  assert.equal(acceptMood(3, 4, false), false);
});
