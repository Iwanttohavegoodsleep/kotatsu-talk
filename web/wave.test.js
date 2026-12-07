import { test } from "node:test";
import assert from "node:assert/strict";
import { micLevel } from "./wave.js";

test("silence is 0", () => {
  assert.equal(micLevel(new Float32Array(100)), 0);
  assert.equal(micLevel(new Float32Array(0)), 0);
});

test("a full-scale square wave clamps to 1", () => {
  const samples = new Float32Array(100).fill(1).map((_, i) => (i % 2 ? -1 : 1));
  assert.equal(micLevel(samples), 1);
});

test("a 0.1-amplitude square wave is strictly between 0 and 1", () => {
  const samples = new Float32Array(100).map((_, i) => (i % 2 ? -0.1 : 0.1));
  const level = micLevel(samples);
  assert.ok(level > 0 && level < 1, `level ${level}`);
});
