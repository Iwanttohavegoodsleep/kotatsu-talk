// The Local/Cloud choice, as pure logic: no DOM and no storage, so node --test can
// cover it. The choice is never saved: every page load starts on Local, and the
// first switch to Cloud in a page load asks once (spec 2026-12-08, rulings §8).

export const PROVIDER_HEADER = "X-Tutor-Provider";

// The same plain words the server uses when Cloud is requested without a key.
export const CLOUD_NOT_SETUP_HINT =
  "Cloud isn't set up. Set TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL, then restart.";

export function createProviderState() {
  return { provider: "local", confirmed: false, cloudAvailable: false, cloudHost: "" };
}

// /api/health gives only cloud_available and the host name: never the key or the URL.
// Junk health (server down, old shape) means unavailable, so Cloud stays off.
export function withHealth(state, health) {
  const available = !!(health && health.cloud_available === true);
  const host = health && typeof health.cloud_host === "string" ? health.cloud_host : "";
  return {
    ...state,
    cloudAvailable: available,
    cloudHost: host,
    provider: available ? state.provider : "local",
  };
}

export function confirmText(host) {
  return `OK to send your conversation text to ${host || "your cloud provider"}?`;
}

export function noticeText(state) {
  if (state.provider !== "cloud") return "";
  return `Your conversation text is sent to ${state.cloudHost || "your cloud provider"}. Your voice stays on this computer.`;
}

export function providerHeader(state) {
  return state.provider;
}

// Switching to Cloud for the first time in this page load needs a confirm; cancel
// keeps Local (and asks again next time). Later switches back to Cloud do not ask.
export function requestProvider(state, wanted, confirmFn) {
  if (wanted === "local") return { ...state, provider: "local" };
  if (wanted !== "cloud" || !state.cloudAvailable) return { ...state };
  if (state.confirmed) return { ...state, provider: "cloud" };
  const ok = confirmFn ? confirmFn(confirmText(state.cloudHost)) : false;
  if (!ok) return { ...state, provider: "local" };
  return { ...state, provider: "cloud", confirmed: true };
}
