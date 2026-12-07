// The thinking line: a playful verb and a live timer while the tutor works on
// the reply. English only, no romaji, nothing gendered.

export const THINKING_VERBS = [
  "Simmering…",
  "Pondering…",
  "Choosing words…",
  "Flipping the dictionary…",
  "Counting kanji…",
  "Brewing tea…",
  "Sketching sentences…",
  "Tuning the radio…",
  "Warming up…",
  "Stargazing…",
];

export function pickVerb(n) {
  return THINKING_VERBS[n % THINKING_VERBS.length];
}

export function formatElapsed(ms) {
  return `(${(ms / 1000).toFixed(1)}s)`;
}

// "replied in 1.3s · voice 0.4s", or just "replied in 1.3s" without the voice.
export function formatDetail(chatMs, speakMs) {
  const base = `replied in ${(chatMs / 1000).toFixed(1)}s`;
  return speakMs === null ? base : `${base} · voice ${(speakMs / 1000).toFixed(1)}s`;
}
