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
  redPen,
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

// --- redPen: what to draw for one fix ---------------------------------------

const seg = (t) => [{ text: t, reading: null }];

test("redPen: a replacement strikes the wrong part and writes the right part above", () => {
  // みずをくださいです。 -> みずをください。: です is struck, nothing above (deletion)
  // きのうはともだちとこうえんをいきました。 -> ...こうえんにいきました。: を→に (replace)
  const result = redPen(
    "きのうはともだちとこうえんをいきました。",
    "きのうはともだちとこうえんにいきました。",
    seg("きのうはともだちとこうえんにいきました。"),
  );
  assert.equal(result.kind, "replace");
  assert.equal(result.replacement, "に");
  // pieces: the struck part is を
  const marked = result.pieces.filter((p) => p.mark);
  assert.equal(marked.length, 1);
  assert.equal(marked[0].text, "を");
  // the full sentence is preserved across pieces
  assert.equal(result.pieces.map((p) => p.text).join(""), "きのうはともだちとこうえんをいきました。");
});

test("redPen: a deletion strikes the extra part, nothing above", () => {
  const result = redPen("みずをくださいです。", "みずをください。", seg("みずをください。"));
  assert.equal(result.kind, "delete");
  const marked = result.pieces.filter((p) => p.mark);
  assert.equal(marked.length, 1);
  assert.equal(marked[0].text, "です");
  assert.equal(result.pieces.map((p) => p.text).join(""), "みずをくださいです。");
});

test("redPen: an insertion writes the missing part above the gap", () => {
  const result = redPen("公園行きました", "公園に行きました", seg("公園に行きました"));
  assert.equal(result.kind, "insert");
  assert.equal(result.at, 2); // code-point offset after 公園
  assert.equal(result.text, "に");
  // no piece is marked: nothing in said is wrong
  assert.equal(result.pieces.every((p) => !p.mark), true);
  assert.equal(result.pieces.map((p) => p.text).join(""), "公園行きました");
});

test("redPen: more than half changed → two lines", () => {
  assert.deepEqual(redPen("abc", "xyz", seg("xyz")), { kind: "two-lines" });
  assert.deepEqual(redPen("あいうえお", "かきくけこ", seg("かきくけこ")), { kind: "two-lines" });
});

test("redPen: identical sentences → two lines (nothing to mark)", () => {
  assert.deepEqual(redPen("すしです", "すしです", seg("すしです")), { kind: "two-lines" });
});

test("redPen: empty sentence → two lines", () => {
  assert.deepEqual(redPen("", "すしです", seg("すしです")), { kind: "two-lines" });
  assert.deepEqual(redPen("すしです", "", seg("")), { kind: "two-lines" });
});

test("redPen: the changed part needs furigana → two lines", () => {
  // The better sentence has 公園 with reading こうえん. When the change touches
  // that ruby piece, the red word above cannot carry a reading: two lines.
  const segments = [
    { text: "公園", reading: "こうえん" },
    { text: "にいきました。", reading: null },
  ];
  // said has 公えんを, better has 公園に: the change covers 園 (inside the ruby)
  const result = redPen("公えんをいきました。", "公園にいきました。", segments);
  assert.equal(result.kind, "two-lines");

  // But when the change is after the ruby piece (を→に, plain text), it is a replace:
  const segments2 = [
    { text: "昨日", reading: "きのう" },
    { text: "、公園", reading: null },
    { text: "にいきました。", reading: null },
  ];
  const result2 = redPen("昨日、公園をいきました。", "昨日、公園にいきました。", segments2);
  assert.equal(result2.kind, "replace");
  assert.equal(result2.replacement, "に");
});

test("redPen: replacement text comes from the better sentence", () => {
  const result = redPen("すしをたべますた", "すしをたべました", seg("すしをたべました"));
  assert.equal(result.kind, "replace");
  assert.equal(result.replacement, "し");
  const marked = result.pieces.filter((p) => p.mark);
  assert.equal(marked[0].text, "す");
});

test("redPen: insertion at the very start", () => {
  const result = redPen("行きました", "に行きました", seg("に行きました"));
  assert.equal(result.kind, "insert");
  assert.equal(result.at, 0);
  assert.equal(result.text, "に");
});

test("redPen: insertion at the very end", () => {
  const result = redPen("すしをたべまし", "すしをたべました", seg("すしをたべました"));
  assert.equal(result.kind, "insert");
  assert.equal(result.at, 7); // after すしをたべまし (7 code points)
  assert.equal(result.text, "た");
});
