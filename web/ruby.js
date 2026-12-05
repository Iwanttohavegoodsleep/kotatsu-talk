// Turns furigana segments into safe HTML: every piece of text is escaped,
// and only the <ruby>/<rt>/<br> tags this module adds are real markup.

export function escapeHtml(s) {
  return s
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function escapeWithBreaks(s) {
  return escapeHtml(s).replaceAll("\n", "<br>");
}

export function renderRuby(segments) {
  return segments
    .map((seg) =>
      seg.reading == null
        ? escapeWithBreaks(seg.text)
        : `<ruby>${escapeWithBreaks(seg.text)}<rt>${escapeWithBreaks(seg.reading)}</rt></ruby>`
    )
    .join("");
}
