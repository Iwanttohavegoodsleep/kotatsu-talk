import { test } from "node:test";
import assert from "node:assert/strict";
import { isReviewable, hasReviewable, reviewRequest } from "./review-logic.js";

// Same rule as the server (review.is_reviewable): kana or kanji present, and
// no lowercase Latin letters (half- or full-width); capitals like Tシャツ are fine.
test("isReviewable matches the Task 1 cases", () => {
  assert.equal(isReviewable("すしがすきです"), true);
  assert.equal(isReviewable("Tシャツをください"), true);
  assert.equal(isReviewable("ATMはどこですか"), true);
  assert.equal(isReviewable("sushi ga suki"), false);
  assert.equal(isReviewable("I like すし"), false);
  assert.equal(isReviewable("ｏｋです"), false);
  assert.equal(isReviewable("OK"), false);
  assert.equal(isReviewable(""), false);
});

test("hasReviewable is false for empty history and romaji-only history", () => {
  assert.equal(hasReviewable([]), false);
  assert.equal(hasReviewable([{ role: "assistant", content: "こんにちは" }]), false);
  assert.equal(
    hasReviewable([
      { role: "assistant", content: "Hello!" },
      { role: "user", content: "sushi ga suki", spoken: true },
    ]),
    false,
  );
});

test("hasReviewable is true when any learner line is Japanese", () => {
  assert.equal(
    hasReviewable([
      { role: "user", content: "sushi", spoken: false },
      { role: "assistant", content: "はい" },
      { role: "user", content: "すしがすきです", spoken: true },
    ]),
    true,
  );
});

test("reviewRequest keeps the order and the spoken flags", () => {
  const history = [
    { role: "assistant", content: "いらっしゃいませ" },
    { role: "user", content: "ラーメンをください", spoken: true },
    { role: "assistant", content: "はい、ラーメンですね" },
    { role: "user", content: "みずもおねがいします", spoken: false },
  ];
  const req = reviewRequest(history, "N5", "ramen shop");
  assert.equal(req.level, "N5");
  assert.equal(req.scenario, "ramen shop");
  assert.deepEqual(req.messages, [
    { role: "assistant", content: "いらっしゃいませ" },
    { role: "user", content: "ラーメンをください", spoken: true },
    { role: "assistant", content: "はい、ラーメンですね" },
    { role: "user", content: "みずもおねがいします", spoken: false },
  ]);
});

test("reviewRequest defaults a missing spoken flag to false", () => {
  const req = reviewRequest([{ role: "user", content: "すし" }], "N3", "");
  assert.deepEqual(req.messages, [{ role: "user", content: "すし", spoken: false }]);
  assert.equal(req.scenario, "");
});
