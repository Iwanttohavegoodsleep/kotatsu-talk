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
