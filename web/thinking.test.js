import { test } from "node:test";
import assert from "node:assert/strict";
import { THINKING_VERBS, pickVerb, formatElapsed, formatDetail } from "./thinking.js";

test("THINKING_VERBS: at least 8 playful English verbs ending in …, no gendered words", () => {
  assert.ok(THINKING_VERBS.length >= 8);
  for (const v of THINKING_VERBS) {
    assert.ok(v.endsWith("…"), `ends in …: ${v}`);
    assert.match(v, /^[A-Za-z][A-Za-z ]*…$/, `hand-written English only: ${v}`);
    assert.ok(!/\b(she|her|he|him|hers|his)\b/i.test(v.slice(0, -1)), `no gendered word: ${v}`);
  }
});

test("pickVerb cycles through the list", () => {
  assert.notEqual(pickVerb(0), pickVerb(1));
  assert.equal(pickVerb(THINKING_VERBS.length), pickVerb(0));
  assert.equal(pickVerb(THINKING_VERBS.length + 2), pickVerb(2));
});

test("formatElapsed: one decimal in seconds", () => {
  assert.equal(formatElapsed(1234), "(1.2s)");
  assert.equal(formatElapsed(0), "(0.0s)");
  assert.equal(formatElapsed(400), "(0.4s)");
});

test("formatDetail: with and without the voice time", () => {
  assert.equal(formatDetail(1300, 400), "replied in 1.3s · voice 0.4s");
  assert.equal(formatDetail(1300, null), "replied in 1.3s");
});
