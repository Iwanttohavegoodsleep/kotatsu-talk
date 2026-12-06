import { test } from "node:test";
import assert from "node:assert/strict";
import {
  createChatState,
  startConversation,
  endConversation,
  currentConversation,
  isStale,
  commitTurn,
} from "./chat-state.js";

test("stale reply is ignored after End then Start", () => {
  const s = createChatState();
  startConversation(s);
  const id = currentConversation(s);
  endConversation(s);
  startConversation(s);
  assert.ok(isStale(s, id));
  assert.equal(s.history.length, 0);
});

test("reply is not stale while the same conversation is active", () => {
  const s = createChatState();
  startConversation(s);
  const id = currentConversation(s);
  assert.ok(!isStale(s, id));
});

test("failed send leaves history unchanged", () => {
  const s = createChatState();
  startConversation(s);
  commitTurn(s, null, "こんにちは"); // opening reply
  // learner's send fails: nothing is committed, history still holds only the opening
  assert.deepEqual(s.history, [{ role: "assistant", content: "こんにちは" }]);
});

test("successful send adds user and assistant exactly once", () => {
  const s = createChatState();
  startConversation(s);
  commitTurn(s, "ラーメンをください", "はい、ラーメンですね");
  assert.deepEqual(s.history, [
    { role: "user", content: "ラーメンをください", spoken: false },
    { role: "assistant", content: "はい、ラーメンですね" },
  ]);
  commitTurn(s, "水もお願いします", "かしこまりました");
  assert.equal(s.history.length, 4);
  assert.deepEqual(s.history[2], { role: "user", content: "水もお願いします", spoken: false });
});

test("commitTurn stores the spoken flag on the user entry", () => {
  const s = createChatState();
  startConversation(s);
  commitTurn(s, "すし", "はい", true);
  assert.deepEqual(s.history[0], { role: "user", content: "すし", spoken: true });
  commitTurn(s, "みず", "どうぞ"); // no 4th argument: typed turn
  assert.deepEqual(s.history[2], { role: "user", content: "みず", spoken: false });
});

test("opening reply adds only the assistant turn", () => {
  const s = createChatState();
  startConversation(s);
  commitTurn(s, null, "いらっしゃいませ");
  assert.deepEqual(s.history, [{ role: "assistant", content: "いらっしゃいませ" }]);
});
