import { test } from "node:test";
import assert from "node:assert/strict";
import { MIN_HOLD_MS, isTalkKey, holdResult } from "./talk.js";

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

test("holdResult: under MIN_HOLD_MS is a mis-click, at or above sends", () => {
  assert.equal(holdResult(0, 299), "ignore");
  assert.equal(holdResult(0, 300), "send");
  assert.equal(holdResult(1000, 5000), "send");
});
