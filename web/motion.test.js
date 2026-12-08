import { test } from "node:test";
import assert from "node:assert/strict";
import { bodyPose, poseOffsets, BONES } from "./motion.js";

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

// poseOffsets (Plan 6 Task 1): the code-made layer on top of the clips — only the
// listening lean and the angry/sad pose terms, zeros elsewhere.
test("poseOffsets: neutral and not listening is all zeros, over every bone", () => {
  const off = poseOffsets({ mood: "neutral", moodWeight: 0, listening: false });
  assert.deepEqual(Object.keys(off).sort(), [...BONES].sort());
  for (const [bone, angles] of Object.entries(off)) {
    assert.equal(angles.length, 3, bone);
    for (const a of angles) assert.ok(a === 0, `${bone} ${a}`); // === treats -0 as 0
  }
});

test("poseOffsets: listening leans the spine forward (x > 0)", () => {
  const off = poseOffsets({ mood: "neutral", moodWeight: 0, listening: true });
  assert.ok(off.spine[0] > 0, `spine x ${off.spine[0]}`);
});

test("poseOffsets: sad lowers the head (head x > 0), and scales with the weight", () => {
  const full = poseOffsets({ mood: "sad", moodWeight: 1, listening: false });
  assert.ok(full.head[0] > 0, `head x ${full.head[0]}`);
  const half = poseOffsets({ mood: "sad", moodWeight: 0.5, listening: false });
  assert.ok(Math.abs(half.head[0] - full.head[0] / 2) < 1e-9, `half ${half.head[0]}, full ${full.head[0]}`);
});

test("poseOffsets: angry/sad are the only mood terms; happy and surprised stay zero", () => {
  for (const mood of ["happy", "surprised", "relaxed"]) {
    const off = poseOffsets({ mood, moodWeight: 1, listening: false });
    for (const a of Object.values(off).flat()) assert.ok(a === 0, `${mood} ${a}`);
  }
  const angry = poseOffsets({ mood: "angry", moodWeight: 1, listening: false });
  assert.ok(Object.values(angry).flat().some((a) => a !== 0), "angry has a pose");
});
