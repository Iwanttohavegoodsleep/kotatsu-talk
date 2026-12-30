// Pure review helpers: no DOM here, so node --test can cover them.
// isReviewable mirrors the server rule (tutor.review.is_reviewable).

const HAS_JAPANESE = /[぀-ヿ一-鿿]/; // hiragana, katakana, kanji
const HAS_LOWERCASE_LATIN = /[a-zａ-ｚ]/; // romaji or English; capitals are fine

export function isReviewable(text) {
  return HAS_JAPANESE.test(text) && !HAS_LOWERCASE_LATIN.test(text);
}

// A conversation gets a review only if the learner said at least one
// reviewable (Japanese) line.
export function hasReviewable(history) {
  return history.some((m) => m.role === "user" && isReviewable(m.content));
}

// The POST /api/review body: level, scenario and the conversation, with a
// spoken flag on each learner line.
export function reviewRequest(history, level, scenario) {
  return {
    level,
    scenario,
    messages: history.map((m) =>
      m.role === "user"
        ? { role: "user", content: m.content, spoken: m.spoken === true }
        : { role: m.role, content: m.content },
    ),
  };
}

// The server sends praise as {said, why} or null. A missing, non-string or
// whitespace-only part means there is nothing to show, so the page renders no
// empty praise box. Returned values are trimmed.
export function praiseParts(praise) {
  if (!praise || typeof praise !== "object") return null;
  const said = typeof praise.said === "string" ? praise.said.trim() : "";
  const why = typeof praise.why === "string" ? praise.why.trim() : "";
  return said && why ? { said, why } : null;
}

// --- Marking the changed part of a fix -------------------------------------
// Cut the same beginning and the same ending from both sentences; what is
// left is the change. Everything here works on code points (Array.from), so
// a surrogate pair is never split. Ranges are [start, end) in code points.

// Returns { said, better } with a range per side, or null for a side whose
// change is empty (a pure insertion marks only the better side, a pure
// deletion only the said side). Returns null altogether when there is nothing
// to mark: one sentence is empty, the sentences are identical, or more than
// half of a sentence changed (then underlining would just noise up the line).
export function changedParts(said, better) {
  const a = Array.from(said);
  const b = Array.from(better);
  if (a.length === 0 || b.length === 0) return null;
  let pre = 0;
  while (pre < a.length && pre < b.length && a[pre] === b[pre]) pre += 1;
  let suf = 0;
  while (
    suf < a.length - pre &&
    suf < b.length - pre &&
    a[a.length - 1 - suf] === b[b.length - 1 - suf]
  ) {
    suf += 1;
  }
  const aChange = a.length - pre - suf;
  const bChange = b.length - pre - suf;
  if (aChange === 0 && bChange === 0) return null; // identical
  if (aChange * 2 > a.length || bChange * 2 > b.length) return null; // mostly rewritten
  return {
    said: aChange === 0 ? null : [pre, pre + aChange],
    better: bChange === 0 ? null : [pre, pre + bChange],
  };
}

// Splits a plain sentence into pieces around the changed range, for the
// "You said" line (learner text: the page builds these with textContent).
export function markPieces(text, range) {
  if (!range) return [{ text, mark: false }];
  const pts = Array.from(text);
  const [start, end] = range;
  const out = [];
  if (start > 0) out.push({ text: pts.slice(0, start).join(""), mark: false });
  out.push({ text: pts.slice(start, end).join(""), mark: true });
  if (end < pts.length) out.push({ text: pts.slice(end).join(""), mark: false });
  return out;
}

// Flags the furigana segments the changed range touches, for the "Better"
// line. A ruby piece (a segment with a reading) is marked whole when any part
// of it changed, so the reading never sits on a half-marked word; plain text
// is split at the range edges so only the changed part is marked.
export function markSegments(segments, range) {
  if (!range) return segments.map((seg) => ({ ...seg, mark: false }));
  const [start, end] = range;
  const out = [];
  let pos = 0; // code-point offset of the segment's first character
  for (const seg of segments) {
    const pts = Array.from(seg.text);
    const from = pos;
    pos += pts.length;
    const to = pos;
    if (to <= start || from >= end) {
      out.push({ ...seg, mark: false });
      continue;
    }
    if (seg.reading != null) {
      out.push({ ...seg, mark: true }); // the whole ruby piece
      continue;
    }
    const cut0 = Math.max(start - from, 0);
    const cut1 = Math.min(end - from, pts.length);
    if (cut0 > 0) out.push({ text: pts.slice(0, cut0).join(""), reading: null, mark: false });
    out.push({ text: pts.slice(cut0, cut1).join(""), reading: null, mark: true });
    if (cut1 < pts.length) out.push({ text: pts.slice(cut1).join(""), reading: null, mark: false });
  }
  return out;
}

// --- The red pen: what to draw for one fix ---------------------------------
// Takes the learner's sentence (said), the better sentence (better) and the
// better sentence's furigana segments, and returns what the page draws:
//
//   { kind: "replace", pieces, replacement }
//     The wrong part of said is struck through (pieces with mark: true) and
//     the right part is written above it in red (replacement).
//   { kind: "delete", pieces }
//     The extra part of said is struck through; nothing is written above.
//   { kind: "insert", pieces, at, text }
//     Nothing in said is wrong; text is written above the gap at code-point
//     offset `at` in said. pieces are all unmarked.
//   { kind: "two-lines" }
//     Red pen does not work here: said is shown small and grey,
//     the better sentence under it. This happens when more than half of a
//     sentence changed, when the changed part of better needs furigana (a
//     ruby piece), or when there is nothing to mark at all.
//
// The page renders "replace"/"delete"/"insert" with <del> for the struck part
// and <ins> for the red text above, and gives screen readers the full better
// sentence once (a visually-hidden element).
export function redPen(said, better, segments) {
  const parts = changedParts(said, better);
  // Nothing to mark (identical, empty, or more than half changed): two lines.
  if (!parts) return { kind: "two-lines" };

  // The changed part of better must not need furigana: a red word above the
  // line cannot carry a reading without touching its neighbours.
  if (parts.better) {
    const marked = markSegments(segments, parts.better);
    if (marked.some((s) => s.mark && s.reading != null)) return { kind: "two-lines" };
  }

  // Pure insertion: nothing wrong in said, a part was added in better.
  if (!parts.said && parts.better) {
    const [start, end] = parts.better;
    const betterPts = Array.from(better);
    return {
      kind: "insert",
      pieces: markPieces(said, null),
      at: start,
      text: betterPts.slice(start, end).join(""),
    };
  }

  // Pure deletion: an extra part in said, nothing added in better.
  if (parts.said && !parts.better) {
    return { kind: "delete", pieces: markPieces(said, parts.said) };
  }

  // Replacement: the wrong part of said is struck, the right part stands above.
  const [bStart, bEnd] = parts.better;
  const betterPts = Array.from(better);
  return {
    kind: "replace",
    pieces: markPieces(said, parts.said),
    replacement: betterPts.slice(bStart, bEnd).join(""),
  };
}
