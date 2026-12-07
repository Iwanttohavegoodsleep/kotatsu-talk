// The reveal: the tutor's reply appears unit by unit, in time with the speech
// audio. Every piece of text goes through ruby.escapeHtml; only the
// <span class="ch"> / <ruby> / <rt> / <br> tags this module adds are markup.

import { escapeHtml } from "./ruby.js";

// A safety net only: if the speech audio has not started this long after the
// reply arrived (something hung), the text shows in full. Normally the reveal
// waits for the voice however long VOICEVOX takes, and a speak error shows the
// text at once. 3 s was too tight: on the dev machine a normal reply's voice
// starts ~2.8 s after the reply (measured 2026-12-07), so the reveal was skipped.
export const REVEAL_FALLBACK_MS = 15000;

// count start times in ms, evenly spread over 0 … durationMs × 0.9.
export function revealDelays(count, durationMs) {
  if (count <= 0) return [];
  if (durationMs <= 0) return new Array(count).fill(0);
  const span = durationMs * 0.9;
  const step = count > 1 ? span / (count - 1) : 0;
  return Array.from({ length: count }, (_, i) => i * step);
}

function escapeWithBreaks(s) {
  return escapeHtml(s).replaceAll("\n", "<br>");
}

// The same safe HTML as ruby.renderRuby, but each plain character becomes a
// <span class="ch"> and each whole <ruby> gets class="ch" (one unit).
// "\n" stays a <br> and is not a unit.
export function renderRevealRuby(segments) {
  let html = "";
  let count = 0;
  for (const seg of segments) {
    if (seg.reading == null) {
      for (const ch of seg.text) {
        if (ch === "\n") html += "<br>";
        else {
          html += `<span class="ch">${escapeHtml(ch)}</span>`;
          count += 1;
        }
      }
    } else {
      html += `<ruby class="ch">${escapeWithBreaks(seg.text)}<rt>${escapeWithBreaks(seg.reading)}</rt></ruby>`;
      count += 1;
    }
  }
  return { html, count };
}
