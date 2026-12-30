import { test } from "node:test";
import assert from "node:assert/strict";
import { serviceLine, allOk, VOICE_LOG, OLLAMA_LOG, showsLine } from "./services.js";

test("voice lines: ok and starting have no button", () => {
  assert.deepEqual(serviceLine("voice", "ok"), { dot: "ok", text: "Voice engine is on", button: null });
  assert.deepEqual(serviceLine("voice", "starting"), {
    dot: "starting",
    text: "Starting the voice engine…",
    button: null,
  });
});

test("voice off offers Start voice; failed offers a retry and names the log", () => {
  assert.deepEqual(serviceLine("voice", "off"), {
    dot: "problem",
    text: "Voice engine is off",
    button: "Start voice",
  });
  const failed = serviceLine("voice", "failed");
  assert.equal(failed.button, "Start voice");
  assert.equal(failed.dot, "problem");
  assert.ok(failed.text.includes("couldn't start"));
  assert.ok(failed.text.includes(VOICE_LOG));
});

test("voice not installed says what to do once, no button", () => {
  const line = serviceLine("voice", "not_installed");
  assert.equal(line.button, null);
  assert.equal(line.dot, "problem");
  assert.ok(line.text.includes("isn't installed"));
  assert.ok(line.text.includes("README"));
});

test("local lines: ok, off with Start button", () => {
  assert.deepEqual(serviceLine("local_llm", "ok"), { dot: "ok", text: "Local model is on", button: null });
  assert.deepEqual(serviceLine("local_llm", "off"), {
    dot: "problem",
    text: "Local model is off",
    button: "Start local model",
  });
  assert.equal(serviceLine("local_llm", "starting").button, null);
});

test("local no_model names the pull command; Cloud is suggested only when set up", () => {
  const plain = serviceLine("local_llm", "no_model", false);
  assert.ok(plain.text.includes("The tutor model isn't downloaded yet"));
  assert.ok(plain.text.includes("ollama pull <your TUTOR_MODEL>"));
  assert.ok(!plain.text.includes("Cloud"));
  const withCloud = serviceLine("local_llm", "no_model", true);
  assert.ok(withCloud.text.includes("pick Cloud"));
  assert.ok(serviceLine("local_llm", "off", true).text.includes("pick Cloud"));
  assert.ok(!serviceLine("local_llm", "ok", true).text.includes("Cloud"));
});

test("local no_model uses the configured model from the server, never a hardcoded one", () => {
  const custom = serviceLine("local_llm", "no_model", false, "my-custom:7b");
  assert.ok(custom.text.includes("ollama pull my-custom:7b"));
  assert.ok(!custom.text.includes("qwen3.5:9b"));
  // Missing/empty model field: plain fallback wording.
  for (const missing of [undefined, null, ""]) {
    const line = serviceLine("local_llm", "no_model", false, missing);
    assert.ok(line.text.includes("ollama pull <your TUTOR_MODEL>"), String(missing));
  }
});

test("local failed names the log and offers a retry", () => {
  const failed = serviceLine("local_llm", "failed");
  assert.equal(failed.button, "Start local model");
  assert.ok(failed.text.includes(OLLAMA_LOG));
});

test("unknown states fall back to a checking line", () => {
  assert.equal(serviceLine("voice", undefined).button, null);
  assert.equal(serviceLine("local_llm", "junk").dot, "starting");
});

test("allOk is true only when both parts are ok", () => {
  assert.equal(allOk({ voice: "ok", local_llm: "ok" }), true);
  assert.equal(allOk({ voice: "ok", local_llm: "off" }), false);
  assert.equal(allOk({ voice: "starting", local_llm: "ok" }), false);
  assert.equal(allOk(null), false);
  assert.equal(allOk(undefined), false);
});

test("a service line shows only when it needs the learner", () => {
  assert.equal(showsLine("voice", "ok", "cloud"), false);
  assert.equal(showsLine("voice", undefined, "cloud"), false); // not checked yet: no flash
  for (const state of ["starting", "off", "failed", "not_installed"]) {
    assert.equal(showsLine("voice", state, "cloud"), true, state);
    assert.equal(showsLine("local_llm", state, "local"), true, state);
    assert.equal(showsLine("local_llm", state, "cloud"), false, state); // Cloud: its state doesn't matter
  }
});
