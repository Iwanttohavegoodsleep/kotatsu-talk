// Pure hold-to-talk rules: no DOM here, so node --test can cover them.

export const MIN_HOLD_MS = 300;

// Maps a DOM KeyboardEvent (or a test double) to the plain object isTalkKey
// takes: the raw event has no targetTag, so the form-field check needs this.
// talkButton is set when the event target is the talk button itself (or inside
// it): Space on the focused "Hold to talk" records too, as its label promises.
export function talkKeyInput(e) {
  const target = e.target;
  const input = { code: e.code, repeat: e.repeat, targetTag: target?.tagName ?? "" };
  if (target?.closest?.(".review-talk-btn, #talk-btn")) input.talkButton = true;
  return input;
}

// Space starts recording only on a fresh keydown outside form fields, so a
// space typed in the text box stays a space and a held key (repeat: true)
// never restarts or stacks a recording. Buttons and summaries keep Space for
// their own job (activation, fold-out toggle) unless it is the talk button.
export function isTalkKey(e) {
  return (
    e.code === "Space" &&
    e.repeat === false &&
    !["INPUT", "TEXTAREA", "SELECT", "SUMMARY"].includes(e.targetTag) &&
    (e.talkButton === true || e.targetTag !== "BUTTON")
  );
}

// Shorter than MIN_HOLD_MS is a mis-click and is ignored.
export function holdResult(pressedAt, releasedAt) {
  return releasedAt - pressedAt >= MIN_HOLD_MS ? "send" : "ignore";
}
