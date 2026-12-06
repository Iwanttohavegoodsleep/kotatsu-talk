// Pure speech helpers: no DOM here, so node --test can cover them.

export const SPEED_KEY = "tutor.speed";

export function defaultSpeed(level) {
  return level === "N5" || level === "N4" ? "slow" : "normal";
}

export function chosenSpeed(saved, level) {
  return saved === "slow" || saved === "normal" ? saved : defaultSpeed(level);
}

// The tutor's English help is shown on the page but not spoken: a Japanese
// voice reading English is unintelligible, so only the Japanese is sent to
// the voice engine.
export function speakableText(text) {
  const pieces = text.match(/[^。！？!?.\n]+[。！？!?.]?/g) || [];
  const japanese = pieces.filter((p) => /[぀-ヿ一-鿿]/.test(p)).join("");
  return japanese
    .replace(/[A-Za-z][A-Za-z'’-]*/g, "")
    .replace(/["'“”‘’()\[\]:;]/g, "")
    .replace(/\s+/g, " ")
    .replace(/\s+([。！？!?.,、])/g, "$1")
    .trim();
}

// Maps an audio.play() rejection to the message the learner should see, or
// null to stay silent (AbortError: playback was interrupted on purpose).
export function playbackErrorMessage(err) {
  if (err && err.name === "AbortError") return null;
  if (err && err.name === "NotAllowedError") {
    return "The browser blocked the voice from playing. Press Replay to hear it.";
  }
  return "The voice couldn't play. Press Replay to try again.";
}
