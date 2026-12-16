// The Local/Cloud choice, as pure logic: no DOM and no storage, so node --test can
// cover it. The choice is never saved: every page load starts on Local, and the
// first switch to Cloud in a page load asks once (spec 2026-12-08, rulings §8).

export const PROVIDER_HEADER = "X-Tutor-Provider";

// The same plain words the server uses when Cloud is requested without a key.
export const CLOUD_NOT_SETUP_HINT =
  "Cloud isn't set up. Set TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL, then restart.";

// Shown on the setup screen while Cloud is unavailable: names all three
// variables (without TUTOR_CLOUD_BASE_URL a Gemini/OpenRouter key would be
// sent to OpenAI) and points at the "How to set up Cloud" help below it.
export const CLOUD_SETUP_HINT =
  "Cloud isn't set up. Set TUTOR_CLOUD_BASE_URL, TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL, then restart. See \"How to set up Cloud\" below.";

// The providers the setup help offers, in picker order. Plain data only: the
// page sets every field with textContent, never as HTML. The key itself is
// never here: the block carries the "your-key-here" placeholder only.
export const CLOUD_PROVIDERS = [
  {
    id: "gemini",
    name: "Google Gemini",
    baseUrl: "https://generativelanguage.googleapis.com/v1beta/openai/",
    model: "gemini-3.6-flash",
    keyUrl: "https://aistudio.google.com/apikey",
    note: "Check the current model names in AI Studio.",
  },
  {
    id: "openai",
    name: "OpenAI",
    baseUrl: "https://api.openai.com/v1",
    model: "gpt-4o-mini",
    keyUrl: "https://platform.openai.com/api-keys",
    note: "Check the current model names at OpenAI.",
  },
  {
    id: "openrouter",
    name: "OpenRouter",
    baseUrl: "https://openrouter.ai/api/v1",
    model: "openai/gpt-4o-mini",
    keyUrl: "https://openrouter.ai/keys",
    note: "Check the current model names at OpenRouter.",
  },
];

// The ready-to-paste block for a provider: the three export lines plus the
// start command, exactly as shown on the setup screen and copied from it.
// An unknown id falls back to the first provider.
export function setupBlock(id) {
  const provider = CLOUD_PROVIDERS.find((p) => p.id === id) || CLOUD_PROVIDERS[0];
  return [
    `export TUTOR_CLOUD_BASE_URL="${provider.baseUrl}"`,
    'export TUTOR_CLOUD_API_KEY="your-key-here"',
    `export TUTOR_CLOUD_MODEL="${provider.model}"`,
    "uv run japanese-tutor",
  ].join("\n");
}

// The setup help shows only while Cloud is unavailable. Junk state or junk
// health counts as unavailable, the same way withHealth keeps Cloud off.
export function showSetupHelp(state) {
  return !state || state.cloudAvailable !== true;
}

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
