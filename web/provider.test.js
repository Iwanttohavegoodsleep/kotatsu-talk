import { test } from "node:test";
import assert from "node:assert/strict";
import {
  PROVIDER_HEADER,
  CLOUD_NOT_SETUP_HINT,
  createProviderState,
  withHealth,
  requestProvider,
  providerHeader,
  noticeText,
} from "./provider.js";

const AVAILABLE = { cloud_available: true, cloud_host: "api.example.com" };
const UNAVAILABLE = { cloud_available: false, cloud_host: "api.example.com" };
const NOTICE = "Your conversation text is sent to api.example.com. Your voice stays on this computer.";

function availableState() {
  return withHealth(createProviderState(), AVAILABLE);
}

test("Cloud is chosen by itself when the server has a key", () => {
  assert.equal(createProviderState().provider, "local"); // until the server has answered
  assert.equal(availableState().provider, "cloud");
});

test("a choice made before the server answered is kept", () => {
  const picked = requestProvider(createProviderState(), "local");
  const state = withHealth(picked, AVAILABLE);
  assert.equal(state.provider, "local");
  assert.equal(state.cloudAvailable, true);
});

test("the header name and value", () => {
  assert.equal(PROVIDER_HEADER, "X-Tutor-Provider");
  assert.equal(providerHeader(createProviderState()), "local");
  assert.equal(providerHeader(availableState()), "cloud");
});

test("cloud unavailable: the plain hint, and Cloud cannot be chosen", () => {
  assert.equal(
    CLOUD_NOT_SETUP_HINT,
    "Cloud isn't set up. Set TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL, then restart.",
  );
  const state = withHealth(createProviderState(), UNAVAILABLE);
  assert.equal(state.cloudAvailable, false);
  assert.equal(state.provider, "local");
  assert.equal(requestProvider(state, "cloud").provider, "local");
});

test("switching to Local and back works as often as wanted", () => {
  const local = requestProvider(availableState(), "local");
  assert.equal(local.provider, "local");
  assert.equal(noticeText(local), "");
  const cloud = requestProvider(local, "cloud");
  assert.equal(cloud.provider, "cloud");
  assert.equal(requestProvider(cloud, "local").provider, "local");
});

test("an unknown choice changes nothing", () => {
  assert.equal(requestProvider(availableState(), "other").provider, "cloud");
});

test("the notice names the host and says voice stays local; empty while Local", () => {
  assert.equal(noticeText(createProviderState()), "");
  const cloud = availableState();
  assert.equal(noticeText(cloud), NOTICE);
});

test("health shapes the state, and junk health means unavailable", () => {
  const state = withHealth(createProviderState(), AVAILABLE);
  assert.equal(state.cloudAvailable, true);
  assert.equal(state.cloudHost, "api.example.com");
  assert.equal(state.provider, "cloud"); // a key on the server is the learner's OK
  for (const bad of [null, undefined, {}, { cloud_available: "yes" }]) {
    const s = withHealth(createProviderState(), bad);
    assert.equal(s.cloudAvailable, false);
    assert.equal(s.provider, "local");
  }
  const noHost = withHealth(createProviderState(), { cloud_available: true, cloud_host: 42 });
  assert.equal(noHost.cloudAvailable, true);
  assert.equal(noHost.cloudHost, "");
});
