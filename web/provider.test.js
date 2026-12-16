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
  confirmText,
} from "./provider.js";

const AVAILABLE = { cloud_available: true, cloud_host: "api.example.com" };
const UNAVAILABLE = { cloud_available: false, cloud_host: "api.example.com" };
const NOTICE = "Your conversation text is sent to api.example.com. Your voice stays on this computer.";
const CONFIRM = "OK to send your conversation text to api.example.com?";

function availableState() {
  return withHealth(createProviderState(), AVAILABLE);
}

test("a fresh state starts on Local, so a reload starts Local (nothing is saved)", () => {
  assert.equal(createProviderState().provider, "local");
  const cloud = requestProvider(availableState(), "cloud", () => true);
  assert.equal(cloud.provider, "cloud");
  assert.equal(createProviderState().provider, "local"); // a new page load knows nothing
});

test("the header name and value", () => {
  assert.equal(PROVIDER_HEADER, "X-Tutor-Provider");
  assert.equal(providerHeader(createProviderState()), "local");
  assert.equal(providerHeader(requestProvider(availableState(), "cloud", () => true)), "cloud");
});

test("cloud unavailable: the plain hint, and Cloud cannot be chosen", () => {
  assert.equal(
    CLOUD_NOT_SETUP_HINT,
    "Cloud isn't set up. Set TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL, then restart.",
  );
  const state = withHealth(createProviderState(), UNAVAILABLE);
  assert.equal(state.cloudAvailable, false);
  let asked = false;
  const next = requestProvider(state, "cloud", () => {
    asked = true;
    return true;
  });
  assert.equal(next.provider, "local");
  assert.equal(asked, false);
});

test("the first switch to Cloud asks to confirm once per page load", () => {
  const calls = [];
  const confirmFn = (msg) => {
    calls.push(msg);
    return true;
  };
  const cloud = requestProvider(availableState(), "cloud", confirmFn);
  assert.deepEqual(calls, [CONFIRM]);
  assert.equal(cloud.provider, "cloud");
  assert.equal(cloud.confirmed, true);
  const local = requestProvider(cloud, "local", confirmFn);
  assert.equal(local.provider, "local");
  const again = requestProvider(local, "cloud", confirmFn);
  assert.equal(again.provider, "cloud");
  assert.deepEqual(calls, [CONFIRM]); // no second ask in this page load
});

test("cancel keeps Local, and the next try asks again", () => {
  const calls = [];
  const cancelled = requestProvider(availableState(), "cloud", (msg) => {
    calls.push(msg);
    return false;
  });
  assert.deepEqual(calls, [CONFIRM]);
  assert.equal(cancelled.provider, "local");
  assert.equal(cancelled.confirmed, false);
  const accepted = requestProvider(cancelled, "cloud", (msg) => {
    calls.push(msg);
    return true;
  });
  assert.equal(accepted.provider, "cloud");
  assert.equal(calls.length, 2);
});

test("the notice names the host and says voice stays local; empty while Local", () => {
  assert.equal(noticeText(createProviderState()), "");
  const cloud = requestProvider(availableState(), "cloud", () => true);
  assert.equal(noticeText(cloud), NOTICE);
});

test("the confirm text", () => {
  assert.equal(confirmText("api.example.com"), CONFIRM);
});

test("health shapes the state, and junk health means unavailable", () => {
  const state = withHealth(createProviderState(), AVAILABLE);
  assert.equal(state.cloudAvailable, true);
  assert.equal(state.cloudHost, "api.example.com");
  assert.equal(state.provider, "local"); // health alone never turns Cloud on
  for (const bad of [null, undefined, {}, { cloud_available: "yes" }]) {
    const s = withHealth(createProviderState(), bad);
    assert.equal(s.cloudAvailable, false);
    assert.equal(s.provider, "local");
  }
  const noHost = withHealth(createProviderState(), { cloud_available: true, cloud_host: 42 });
  assert.equal(noHost.cloudAvailable, true);
  assert.equal(noHost.cloudHost, "");
});
