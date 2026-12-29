import { test } from "node:test";
import assert from "node:assert/strict";
import { MIN_HOLD_MS, isTalkKey, holdResult, talkKeyInput } from "./talk.js";

test("MIN_HOLD_MS is 300", () => {
  assert.equal(MIN_HOLD_MS, 300);
});

test("isTalkKey: space on the page body starts a recording", () => {
  assert.equal(isTalkKey({ code: "Space", repeat: false, targetTag: "BODY" }), true);
});

test("isTalkKey: space inside a text field types a space instead", () => {
  assert.equal(isTalkKey({ code: "Space", repeat: false, targetTag: "INPUT" }), false);
  assert.equal(isTalkKey({ code: "Space", repeat: false, targetTag: "TEXTAREA" }), false);
  assert.equal(isTalkKey({ code: "Space", repeat: false, targetTag: "SELECT" }), false);
  assert.equal(isTalkKey({ code: "Space", repeat: false, targetTag: "BUTTON" }), false);
});

test("isTalkKey: a held-down space (auto-repeat) does not restart recording", () => {
  assert.equal(isTalkKey({ code: "Space", repeat: true, targetTag: "BODY" }), false);
});

test("isTalkKey: other keys never start recording", () => {
  assert.equal(isTalkKey({ code: "Enter", repeat: false, targetTag: "BODY" }), false);
});

test("talkKeyInput maps a KeyboardEvent-like object to the isTalkKey input", () => {
  const e = { code: "Space", repeat: false, target: { tagName: "INPUT" } };
  assert.deepEqual(talkKeyInput(e), { code: "Space", repeat: false, targetTag: "INPUT" });
});

test("talkKeyInput: a missing target maps to an empty targetTag", () => {
  assert.deepEqual(talkKeyInput({ code: "Space", repeat: false, target: null }), {
    code: "Space",
    repeat: false,
    targetTag: "",
  });
  assert.deepEqual(talkKeyInput({ code: "Space", repeat: false }), {
    code: "Space",
    repeat: false,
    targetTag: "",
  });
});

test("talkKeyInput + isTalkKey: space in the text box types a space, space on the body records", () => {
  const inBox = { code: "Space", repeat: false, target: { tagName: "INPUT" } };
  const onBody = { code: "Space", repeat: false, target: { tagName: "BODY" } };
  assert.equal(isTalkKey(talkKeyInput(inBox)), false);
  assert.equal(isTalkKey(talkKeyInput(onBody)), true);
});

test("holdResult: under MIN_HOLD_MS is a mis-click, at or above sends", () => {
  assert.equal(holdResult(0, 299), "ignore");
  assert.equal(holdResult(0, 300), "send");
  assert.equal(holdResult(1000, 5000), "send");
});

test("isTalkKey: space on the focused talk button records too", () => {
  assert.equal(isTalkKey({ code: "Space", repeat: false, targetTag: "BUTTON", talkButton: true }), true);
});

test("isTalkKey: space on any other button keeps its normal job", () => {
  assert.equal(isTalkKey({ code: "Space", repeat: false, targetTag: "BUTTON" }), false);
  assert.equal(isTalkKey({ code: "Space", repeat: false, targetTag: "BUTTON", talkButton: false }), false);
});

test("isTalkKey: space on a summary toggles the fold-out instead of recording", () => {
  assert.equal(isTalkKey({ code: "Space", repeat: false, targetTag: "SUMMARY" }), false);
  assert.equal(isTalkKey({ code: "Space", repeat: false, targetTag: "SUMMARY", talkButton: true }), false);
});

test("talkKeyInput flags the talk button through closest, other buttons stay plain", () => {
  const talkBtn = { tagName: "BUTTON", closest: (sel) => (sel.includes("talk-btn") ? {} : null) };
  const otherBtn = { tagName: "BUTTON", closest: () => null };
  assert.deepEqual(talkKeyInput({ code: "Space", repeat: false, target: talkBtn }), {
    code: "Space",
    repeat: false,
    targetTag: "BUTTON",
    talkButton: true,
  });
  assert.deepEqual(talkKeyInput({ code: "Space", repeat: false, target: otherBtn }), {
    code: "Space",
    repeat: false,
    targetTag: "BUTTON",
  });
});
