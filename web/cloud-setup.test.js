// Acceptance tests for the "How to set up Cloud" help (spec 2026-12-16-cloud-setup-help-design.md).
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  CLOUD_SETUP_HINT,
  CLOUD_PROVIDERS,
  setupBlock,
  showSetupHelp,
  createProviderState,
  withHealth,
} from "./provider.js";

const ids = () => CLOUD_PROVIDERS.map((p) => p.id);
const byId = (id) => CLOUD_PROVIDERS.find((p) => p.id === id);

test("the setup-screen hint names all three variables and points to the help", () => {
  for (const v of ["TUTOR_CLOUD_BASE_URL", "TUTOR_CLOUD_API_KEY", "TUTOR_CLOUD_MODEL"]) {
    assert.ok(CLOUD_SETUP_HINT.includes(v), `hint misses ${v}`);
  }
  assert.match(CLOUD_SETUP_HINT, /How to set up Cloud/);
});

test("three providers, Gemini first", () => {
  assert.deepEqual(ids(), ["gemini", "openai", "openrouter"]);
  for (const p of CLOUD_PROVIDERS) {
    for (const k of ["id", "name", "baseUrl", "model", "keyUrl", "note"]) {
      assert.equal(typeof p[k], "string", `${p.id}.${k}`);
      assert.ok(p[k].length > 0, `${p.id}.${k} empty`);
    }
    assert.match(p.keyUrl, /^https:\/\//);
  }
});

test("Gemini block is exactly the four lines from the spec", () => {
  assert.equal(
    setupBlock("gemini"),
    [
      'export TUTOR_CLOUD_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"',
      'export TUTOR_CLOUD_API_KEY="your-key-here"',
      'export TUTOR_CLOUD_MODEL="gemini-3.6-flash"',
      "uv run japanese-tutor",
    ].join("\n"),
  );
  assert.equal(byId("gemini").keyUrl, "https://aistudio.google.com/apikey");
});

test("OpenAI and OpenRouter base URLs", () => {
  assert.equal(byId("openai").baseUrl, "https://api.openai.com/v1");
  assert.equal(byId("openrouter").baseUrl, "https://openrouter.ai/api/v1");
  assert.ok(setupBlock("openai").includes('TUTOR_CLOUD_BASE_URL="https://api.openai.com/v1"'));
  assert.ok(setupBlock("openrouter").includes('TUTOR_CLOUD_BASE_URL="https://openrouter.ai/api/v1"'));
});

test("every block uses the placeholder key and nothing key-like", () => {
  for (const id of ids()) {
    const block = setupBlock(id);
    assert.ok(block.includes('TUTOR_CLOUD_API_KEY="your-key-here"'), id);
    assert.doesNotMatch(block, /sk-|AIza|Bearer/, id);
    assert.equal(block.split("\n").length, 4, id);
    assert.equal(block.split("\n")[3], "uv run japanese-tutor", id);
  }
});

test("unknown provider id falls back to the first provider", () => {
  assert.equal(setupBlock("nope"), setupBlock("gemini"));
});

test("help shows only while Cloud is unavailable (junk health counts as unavailable)", () => {
  assert.equal(showSetupHelp(createProviderState()), true);
  assert.equal(showSetupHelp(withHealth(createProviderState(), { cloud_available: false })), true);
  assert.equal(showSetupHelp(withHealth(createProviderState(), null)), true);
  assert.equal(showSetupHelp(withHealth(createProviderState(), "junk")), true);
  assert.equal(
    showSetupHelp(withHealth(createProviderState(), { cloud_available: true, cloud_host: "x" })),
    false,
  );
});

test("no HTML in the provider data", () => {
  for (const p of CLOUD_PROVIDERS) {
    for (const k of ["name", "note"]) assert.doesNotMatch(p[k], /[<>]/, `${p.id}.${k}`);
  }
});
