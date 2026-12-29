import { test } from "node:test";
import assert from "node:assert/strict";
import {
  isReviewable,
  hasReviewable,
  reviewRequest,
  changedParts,
  markPieces,
  markSegments,
  praiseParts,
} from "./review-logic.js";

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

// --- changedParts: the changed part of a fix --------------------------------

test("changedParts cuts the same beginning and ending from both sentences", () => {
  // 昨日、公園を行きました。 -> 昨日、公園に行きました。: only を/に changed
  assert.deepEqual(changedParts("昨日、公園を行きました。", "昨日、公園に行きました。"), {
    said: [5, 6],
    better: [5, 6],
  });
  // すしをたべますた -> すしをたべました: す/し changed, た shared at the end
  assert.deepEqual(changedParts("すしをたべますた", "すしをたべました"), {
    said: [6, 7],
    better: [6, 7],
  });
});

test("changedParts marks nothing when the sentences are identical", () => {
  assert.equal(changedParts("すしです", "すしです"), null);
});

test("changedParts marks nothing when one side is empty", () => {
  assert.equal(changedParts("", "すしです"), null);
  assert.equal(changedParts("すしです", ""), null);
  assert.equal(changedParts("", ""), null);
});

test("changedParts marks nothing when more than half of a sentence changed", () => {
  assert.equal(changedParts("abc", "xyz"), null); // all of it
  assert.equal(changedParts("あいうえお", "かきくけこ"), null);
  // 3 of 8 is not more than half, so this one IS marked:
  assert.deepEqual(changedParts("abcdefgh", "abcdeXYZ"), { said: [5, 8], better: [5, 8] });
  assert.equal(changedParts("abcde", "abXYZ"), null); // 3 of 5 is more than half
  // exactly half is still marked (the rule is "more than half"):
  assert.deepEqual(changedParts("abcd", "abXY"), { said: [2, 4], better: [2, 4] });
});

test("changedParts never splits a surrogate pair", () => {
  // 😀 is one code point (two code units); the change after it must not cut it
  const parts = changedParts("😀をください", "😀がください");
  assert.deepEqual(parts, { said: [1, 2], better: [1, 2] });
  assert.deepEqual(markPieces("😀をください", parts.said).map((p) => p.text), ["😀", "を", "ください"]);
  // an emoji-only difference is more than half of a one-character sentence
  assert.equal(changedParts("😀", "😁"), null);
});

test("changedParts leaves the empty side unmarked on a pure insertion or deletion", () => {
  // insertion: nothing wrong in what was said, the added part is marked in better
  assert.deepEqual(changedParts("公園行きました", "公園に行きました"), { said: null, better: [2, 3] });
  // deletion: the extra part is marked in said, nothing to mark in better
  assert.deepEqual(changedParts("公園にを行きました", "公園に行きました"), { said: [3, 4], better: null });
});

test("markPieces splits around the range and keeps the text whole", () => {
  assert.deepEqual(markPieces("すしをたべますた", [6, 7]), [
    { text: "すしをたべま", mark: false },
    { text: "す", mark: true },
    { text: "た", mark: false },
  ]);
  assert.deepEqual(markPieces("すし", null), [{ text: "すし", mark: false }]);
  assert.deepEqual(markPieces("abcd", [0, 4]), [{ text: "abcd", mark: true }]);
});

test("markSegments marks a whole ruby piece when any part of it changed", () => {
  const segments = [
    { text: "昨日", reading: "きのう" },
    { text: "、", reading: null },
    { text: "公園", reading: "こうえん" },
    { text: "を", reading: null },
    { text: "行きました。", reading: null },
  ];
  // the change is the を (code points 5..6): plain text splits around it
  const marked = markSegments(segments, [5, 6]);
  assert.deepEqual(marked.map((s) => [s.text, s.mark]), [
    ["昨日", false],
    ["、", false],
    ["公園", false],
    ["を", true],
    ["行きました。", false],
  ]);
  // the change inside 公園 (code points 3..5) marks the whole ruby piece
  const marked2 = markSegments(segments, [3, 4]);
  assert.deepEqual(marked2.map((s) => [s.text, s.mark]), [
    ["昨日", false],
    ["、", false],
    ["公園", true],
    ["を", false],
    ["行きました。", false],
  ]);
  // no range: nothing marked, segments untouched
  assert.deepEqual(markSegments(segments, null).every((s) => s.mark === false), true);
});

test("markSegments splits plain text at the range edges", () => {
  const segments = [{ text: "すしをたべました", reading: null }];
  assert.deepEqual(markSegments(segments, [6, 7]).map((s) => [s.text, s.mark]), [
    ["すしをたべま", false],
    ["し", true],
    ["た", false],
  ]);
});

test("praiseParts: null, missing or whitespace-only praise shows nothing", () => {
  assert.equal(praiseParts(null), null);
  assert.equal(praiseParts(undefined), null);
  assert.equal(praiseParts({}), null);
  assert.equal(praiseParts({ said: "   ", why: "   " }), null);
  assert.equal(praiseParts({ said: "友達と話しました。", why: "  " }), null);
  assert.equal(praiseParts({ said: " ", why: "Good." }), null);
  assert.equal(praiseParts({ said: 42, why: "Good." }), null);
  assert.equal(praiseParts({ said: "友達と話しました。" }), null);
});

test("praiseParts: a real praise is trimmed", () => {
  assert.deepEqual(praiseParts({ said: " 友達と話しました。 ", why: " You used と well. " }), {
    said: "友達と話しました。",
    why: "You used と well.",
  });
});
