import { test } from "node:test";
import assert from "node:assert/strict";
import { bodyPose, BONES } from "./motion.js";

const IDLE = { speaking: false, mouth: 0, mood: "neutral", moodWeight: 0, listening: false };
const STATES = [
  IDLE,
  { ...IDLE, speaking: true, mouth: 0.8 },
  { ...IDLE, listening: true },
  ...["happy", "sad", "surprised", "angry", "relaxed"].map((mood) => ({ ...IDLE, mood, moodWeight: 1 })),
];

// Samples one bone axis over [from, to) seconds every 1/30 s.
function series(state, bone, axis, from = 0, to = 10) {
  const out = [];
  for (let t = from; t < to; t += 1 / 30) out.push(bodyPose(t, state)[bone][axis]);
  return out;
}
const range = (xs) => Math.max(...xs) - Math.min(...xs);
const mean = (xs) => xs.reduce((a, b) => a + b, 0) / xs.length;
// Mean absolute frame-to-frame change: how much the bone moves.
const motion = (xs) => mean(xs.slice(1).map((x, i) => Math.abs(x - xs[i])));

test("bodyPose returns every bone as three finite angles within ±1.4 rad, in every state", () => {
  for (const state of STATES) {
    for (let t = 0; t < 60; t += 0.05) {
      const pose = bodyPose(t, state);
      assert.deepEqual(Object.keys(pose).sort(), [...BONES].sort());
      for (const [bone, angles] of Object.entries(pose)) {
        assert.equal(angles.length, 3, bone);
        for (const a of angles) assert.ok(Number.isFinite(a) && Math.abs(a) <= 1.4, `${bone} ${a} at t=${t}`);
      }
    }
  }
});

test("bodyPose is deterministic", () => {
  assert.deepEqual(bodyPose(12.34, STATES[1]), bodyPose(12.34, STATES[1]));
});

test("idle: the head and spine really move (not a picture)", () => {
  assert.ok(range(series(IDLE, "head", 0)) > 0.02, "head pitch");
  assert.ok(range(series(IDLE, "head", 1)) > 0.02, "head turn");
  assert.ok(range(series(IDLE, "spine", 2)) > 0.02, "spine sway");
  assert.ok(range(series(IDLE, "chest", 0)) > 0.02, "breathing");
});

test("the arms hang down (upper arm z near ∓1.2) and still swing a little", () => {
  const left = series(IDLE, "leftUpperArm", 2);
  assert.ok(mean(left) < -1.0 && mean(left) > -1.35, `left ${mean(left)}`);
  assert.ok(mean(series(IDLE, "rightUpperArm", 2)) > 1.0);
  assert.ok(range(left) > 0.01);
});

test("speaking moves the head more than idle", () => {
  const talk = { ...IDLE, speaking: true, mouth: 0.8 };
  assert.ok(motion(series(talk, "head", 0)) > 1.5 * motion(series(IDLE, "head", 0)));
});

test("listening leans the spine forward and tilts the head", () => {
  const listen = { ...IDLE, listening: true };
  assert.ok(mean(series(listen, "spine", 0)) > mean(series(IDLE, "spine", 0)) + 0.03);
  assert.ok(Math.abs(mean(series(listen, "head", 2))) > Math.abs(mean(series(IDLE, "head", 2))) + 0.03);
});

test("sad lowers the head; surprised leans back", () => {
  const sad = { ...IDLE, mood: "sad", moodWeight: 1 };
  const surprised = { ...IDLE, mood: "surprised", moodWeight: 1 };
  assert.ok(mean(series(sad, "head", 0)) > mean(series(IDLE, "head", 0)) + 0.08);
  assert.ok(mean(series(surprised, "spine", 0)) < mean(series(IDLE, "spine", 0)) - 0.03);
});

test("a mood's pose scales with its weight", () => {
  const half = { ...IDLE, mood: "sad", moodWeight: 0.5 };
  const full = { ...IDLE, mood: "sad", moodWeight: 1 };
  const base = mean(series(IDLE, "head", 0));
  const h = mean(series(half, "head", 0)) - base;
  const f = mean(series(full, "head", 0)) - base;
  assert.ok(Math.abs(h - f / 2) < 0.02, `half ${h}, full ${f}`);
});

test("the avatar glances to the side at least once in any 15 s", () => {
  for (const from of [0, 15, 40, 100]) {
    const turn = series(IDLE, "head", 1, from, from + 15);
    assert.ok(Math.max(...turn.map(Math.abs)) > 0.18, `no glance in ${from}–${from + 15} s`);
  }
});
