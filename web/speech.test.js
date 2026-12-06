import { test } from "node:test";
import assert from "node:assert/strict";
import { defaultSpeed, chosenSpeed, SPEED_KEY, speakableText, playbackErrorMessage } from "./speech.js";

test("defaultSpeed is slow at N5/N4 and normal at N3-N1", () => {
  assert.equal(defaultSpeed("N5"), "slow");
  assert.equal(defaultSpeed("N4"), "slow");
  assert.equal(defaultSpeed("N3"), "normal");
  assert.equal(defaultSpeed("N2"), "normal");
  assert.equal(defaultSpeed("N1"), "normal");
});

test("chosenSpeed: a saved valid value wins, otherwise the level default", () => {
  assert.equal(chosenSpeed("normal", "N5"), "normal");
  assert.equal(chosenSpeed("slow", "N1"), "slow");
  assert.equal(chosenSpeed(null, "N5"), "slow");
  assert.equal(chosenSpeed(null, "N3"), "normal");
  assert.equal(chosenSpeed("bogus", "N2"), "normal");
});

test("SPEED_KEY is the localStorage key for the speed choice", () => {
  assert.equal(SPEED_KEY, "tutor.speed");
});

test("speakableText keeps plain Japanese", () => {
  assert.equal(speakableText("こんにちは。"), "こんにちは。");
});

test("speakableText drops English-only pieces and Latin words inside mixed pieces", () => {
  assert.equal(
    speakableText("Hello means こんにちは. Say it! げんきですか？"),
    "こんにちは. げんきですか？",
  );
});

test("speakableText of English only is empty", () => {
  assert.equal(speakableText("Try again."), "");
});

test("speakableText strips Latin words and leftover quote/bracket marks", () => {
  assert.equal(
    speakableText("Say 'arigatou' (ありがとう) when someone helps you."),
    "ありがとう.",
  );
});

test("speakableText keeps Japanese pieces around English sentences", () => {
  assert.equal(
    speakableText("\"Genki\" means healthy. げんき is written 元気. Now you try: おげんきですか？"),
    "げんき 元気. おげんきですか？",
  );
});

test("speakableText keeps katakana names in a Japanese sentence", () => {
  assert.equal(
    speakableText("わたしは アンナです。よろしく！"),
    "わたしは アンナです。よろしく！",
  );
});

test("speakableText keeps a decimal number with the part before the dot", () => {
  assert.equal(speakableText("3.5キロです。"), "3.5キロです。");
});

test("speakableText keeps a decimal number inside a sentence", () => {
  assert.equal(speakableText("今日は 1.5 時間 勉強しました。"), "今日は 1.5 時間 勉強しました。");
});

test("speakableText still splits at a dot followed by a space", () => {
  // Only passes if the split happens: the English-only piece after "3. " is dropped.
  assert.equal(speakableText("それは3. Next one."), "それは3.");
});

test("playbackErrorMessage: AbortError is silent (playback interrupted on purpose)", () => {
  assert.equal(playbackErrorMessage({ name: "AbortError" }), null);
});

test("playbackErrorMessage: NotAllowedError tells the learner to press Replay", () => {
  assert.equal(
    playbackErrorMessage({ name: "NotAllowedError" }),
    "The browser blocked the voice from playing. Press Replay to hear it.",
  );
});

test("playbackErrorMessage: any other error gets the generic Replay hint", () => {
  assert.equal(
    playbackErrorMessage({ name: "NotSupportedError" }),
    "The voice couldn't play. Press Replay to try again.",
  );
  assert.equal(
    playbackErrorMessage(new Error("boom")),
    "The voice couldn't play. Press Replay to try again.",
  );
});
