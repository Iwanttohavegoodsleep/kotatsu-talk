// The avatar's body pose as a pure function of time and state (no DOM, no three.js).
// Angles are radians on the VRM's normalized humanoid bones, in VRM 1.0 directions:
// +x on the head and spine = forward/down, +z on the left shoulder = up.
// avatar.js eases each bone toward this pose and mirrors x and z for VRM 0.x models.
// "Lively" (developer, 2026-12-07): visible breathing, sway, head drifts, glances,
// nods and arm movement while the avatar speaks, mood poses, leaning in while listening.

export const BONES = [
  "hips", "spine", "chest", "neck", "head",
  "leftShoulder", "rightShoulder", "leftUpperArm", "rightUpperArm", "leftLowerArm", "rightLowerArm",
];

const TAU = 2 * Math.PI;
const ARMS_DOWN = 1.2; // upper arms rotated down from the T-pose
const GLANCE_EVERY = 9; // s: one glance per slot, starting 1–5 s into it
const GLANCE_LENGTH = 1.6; // s
const GLANCE_TURN = 0.4; // rad

const wave = (t, hz, phase = 0) => Math.sin(TAU * hz * t + phase);
const clamp01 = (x) => Math.min(1, Math.max(0, Number(x) || 0));
const smooth = (u) => u * u * (3 - 2 * u);

// A repeatable pseudo-random number in [0, 1) for slot k.
function hash(k) {
  const x = Math.sin(k * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}

// Head turn of the occasional glance to the side (0 most of the time).
function glance(t) {
  const k = Math.floor(t / GLANCE_EVERY);
  const start = k * GLANCE_EVERY + 1 + 4 * hash(k);
  const u = (t - start) / GLANCE_LENGTH;
  if (u <= 0 || u >= 1) return 0;
  const shape = u < 0.3 ? smooth(u / 0.3) : u > 0.7 ? smooth((1 - u) / 0.3) : 1; // turn, hold, turn back
  return (hash(k + 0.5) < 0.5 ? -1 : 1) * GLANCE_TURN * shape;
}

// One step of a spring without bounce: moves toward target, starting and stopping
// gently (about 95% there after 0.6 s). dtS in seconds; exact for any step length.
const SPRING_SPEED = 8; // 1/s
export function springTo({ value, velocity }, target, dtS) {
  const offset = value - target;
  const push = velocity + SPRING_SPEED * offset;
  const decay = Math.exp(-SPRING_SPEED * dtS);
  return {
    value: target + (offset + push * dtS) * decay,
    velocity: (velocity - SPRING_SPEED * push * dtS) * decay,
  };
}

export function bodyPose(t, state) {
  const speak = state.speaking ? 1 : 0;
  const mouth = clamp01(state.mouth);
  const listen = clamp01(state.listening); // 0..1: avatar.js eases it
  const w = clamp01(state.moodWeight);
  const mood = (name) => (state.mood === name ? w : 0);
  const happy = mood("happy");
  const sad = mood("sad");
  const surprised = mood("surprised");
  const angry = mood("angry");
  const relaxed = mood("relaxed");

  const breath = wave(t, 0.25); // ~4 s per breath
  const swayA = wave(t, 0.13);
  const swayB = wave(t, 0.09, 1.3);
  const headPitch = 0.05 * wave(t, 0.11, 0.4) + 0.03 * wave(t, 0.23, 2.1);
  const headTurn = 0.1 * wave(t, 0.07, 0.9) + 0.04 * wave(t, 0.19);
  const headTilt = 0.06 * wave(t, 0.08, 2.7);
  const look = glance(t);

  // Talking: nods and bobs with the syllables, small turns, hands moving.
  const nod = speak * (0.045 * wave(t, 2.4) + 0.03 * mouth);
  const talkTurn = speak * 0.04 * wave(t, 1.3, 0.5);
  const gesture = speak * 0.12;
  const bounce = happy * 0.03 * wave(t, 1.6); // a happy little bounce

  const lean = 0.03 * speak + 0.09 * listen + 0.06 * sad - 0.1 * surprised + 0.07 * angry + bounce;
  const shoulderUp = 0.015 * (breath + 1) + 0.05 * happy + 0.04 * surprised - 0.06 * sad + 0.03 * angry;
  const armsIn = 0.12 * angry - 0.1 * surprised; // angry: arms held tight; surprised: a little out
  const elbow = 0.25 + speak * 0.15 * (1 + wave(t, 0.9, 0.8)) / 2;

  return {
    hips: [0, 0.04 * swayB, 0.03 * swayA],
    spine: [lean, 0.05 * swayB, 0.04 * swayA],
    chest: [0.035 * breath + 0.02 * sad, 0.03 * swayB, 0.02 * swayA],
    neck: [0.4 * headPitch, 0.35 * headTurn + 0.25 * look, 0.4 * headTilt],
    head: [
      0.6 * headPitch + nod + 0.18 * sad - 0.12 * surprised + 0.06 * angry + 0.05 * listen,
      0.65 * headTurn + 0.75 * look + talkTurn,
      0.6 * headTilt + 0.14 * listen + 0.14 * happy + 0.1 * relaxed,
    ],
    leftShoulder: [0, 0, shoulderUp],
    rightShoulder: [0, 0, -shoulderUp],
    leftUpperArm: [0.04 * swayB + gesture * wave(t, 0.8), 0, -ARMS_DOWN - armsIn + 0.03 * swayA],
    rightUpperArm: [0.04 * swayA + gesture * wave(t, 0.8, 1.7), 0, ARMS_DOWN + armsIn - 0.03 * swayB],
    leftLowerArm: [0, -elbow, 0],
    rightLowerArm: [0, elbow, 0],
  };
}

// The code-made layer that stays on top of the recorded clips (Plan 6): only the
// listening lean and the angry/sad pose terms of bodyPose, zeros elsewhere.
// Same bone names and directions as bodyPose; avatar.js adds these after the mixer.
// state.suppress = { angry: bool, sad: bool }: when true, that mood's pose terms
// are zeroed (its Mixamo clip already shows the mood; no double pose on top).
export function poseOffsets(state) {
  const listen = clamp01(state.listening); // 0..1: avatar.js eases it
  const w = clamp01(state.moodWeight);
  const suppress = state.suppress || {};
  const mood = (name) => (state.mood === name && !suppress[name] ? w : 0);
  const sad = mood("sad");
  const angry = mood("angry");
  const lean = 0.09 * listen + 0.06 * sad + 0.07 * angry;
  const shoulderUp = -0.06 * sad + 0.03 * angry;
  const armsIn = 0.12 * angry;
  return {
    hips: [0, 0, 0],
    spine: [lean, 0, 0],
    chest: [0.02 * sad, 0, 0],
    neck: [0, 0, 0],
    head: [0.18 * sad + 0.06 * angry + 0.05 * listen, 0, 0.14 * listen],
    leftShoulder: [0, 0, shoulderUp],
    rightShoulder: [0, 0, -shoulderUp],
    leftUpperArm: [0, 0, -armsIn],
    rightUpperArm: [0, 0, armsIn],
    leftLowerArm: [0, 0, 0],
    rightLowerArm: [0, 0, 0],
  };
}
