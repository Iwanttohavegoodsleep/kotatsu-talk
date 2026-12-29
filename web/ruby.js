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

// Like renderRuby, but pieces flagged mark: true (review-logic.markSegments)
// are wrapped in <em>: the changed part of the better sentence, shown green
// and bold. Every piece of text is escaped exactly as in renderRuby; only the
// <ruby>/<rt>/<br>/<em> tags this module adds are real markup.
export function renderMarkedRuby(segments) {
  return segments
    .map((seg) => {
      const inner =
        seg.reading == null
          ? escapeWithBreaks(seg.text)
          : `<ruby>${escapeWithBreaks(seg.text)}<rt>${escapeWithBreaks(seg.reading)}</rt></ruby>`;
      return seg.mark ? `<em>${inner}</em>` : inner;
    })
    .join("");
}
