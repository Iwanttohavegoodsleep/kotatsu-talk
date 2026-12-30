# Review redesign: "what should I say differently next time?"

Date: 2026-12-29
Status: approved by the developer (2026-12-29) and built.
Changes `docs/specs/2026-12-06-review-design.md`. Everything not named here stays as written there.
Mockups (match these): `docs/mockups/2026-12-29-review/` (deleted 2026-12-30, still in the git history)

## Why

The screen after a conversation is the weakest part of the app. Fixes disappear after the last "Next", the mistake and the correction look the same, and all buttons look equally important. The review also never says what went well.

The review answers one question: **what should I say differently next time?** Anything that doesn't help with that stays out.

## Scope

**In: the content, in this order**
1. **What you did well:** one real sentence the learner said, and one or two plain English sentences on why it was good.
2. **Your fixes:** same limits (3 at N5-N4, 5 at N3-N1) and the same "try it first" step. After the last fix they all stay on the page: what was said, the better version, why, and a play button.
3. **Phrases you could have used:** up to 3 phrases that fit what the learner talked about, not general ones for the scenario.
4. **Read the conversation again:** closed until opened. Also there while waiting, when the review fails, and after Skip.

**In: the look**
- A text page: no tutor and no picture. The app's current blue style, in dark and light.
- The wrong part is underlined in red. The changed part of the better version is green and bold, so colour is not the only sign.
- One main blue button per step. The others are grey.

**In: small fixes elsewhere**
- Setup: "Start talking" is visible without scrolling at 1280 x 800.
- Setup at phone width: the service status no longer covers the app's name.
- Japanese text gets `lang="ja"`, so 、 is drawn correctly next to furigana.

**Out**
- The chat screen, except the 、 fix. The developer prefers it as it is.
- Scores, grades, pronunciation feedback, long grammar lessons, saving phrases, a goal for next time.

## How it works

**Server**
- `ReviewResponse` gets `praise: {said, why} | null`.
- Praise is dropped when its sentence isn't one of the learner's lines, also has a fix, or has no reason. A bad or missing praise never breaks the review.
- `build_review_prompt` asks for praise and for phrases that fit the conversation. No romaji, as before.
- Local and Cloud use the same prompt and rules.

**Page**
- Finding the changed part is a small pure function in `web/review-logic.js`: cut the same beginning and the same ending from both sentences, and what is left is the change. If more than half of the sentence changed, nothing is marked.
- Learner text and English go in with `textContent`; Japanese from the model only through `renderRuby`.
- The conversation comes from the history the page already has. Nothing new is sent.

## Scenarios

### Scenario: a normal review
- Given a conversation with two mistakes,
- When the learner presses End and goes through both fixes,
- Then praise, both fixes with reasons, the phrases, the closed conversation and the two end buttons are on one page.

### Scenario: nothing to fix
- Given only correct sentences,
- Then the page says "Nothing to fix this time." and still shows the other parts.

### Scenario: no usable praise
- Given the model praises a sentence that has a fix, or one the learner never said,
- Then "What you did well" is not shown and leaves no gap.

### Scenario: the review fails or is skipped
- Then the page says so in plain English, and the conversation and both end buttons still work.

### Scenario: "misheard"
- Then there is no try step, as before. In the finished list it is labelled as misheard, not as a mistake.

### Scenario: leaving early
- Given a try is being recorded or a sound is playing,
- When the learner leaves the review,
- Then the microphone and the sound stop, and a late answer is dropped.

### Scenario: long or odd text
- Given very long sentences, 40 turns, or HTML typed by the learner,
- Then nothing overflows at 390 px width, and the HTML shows as plain text.

## Checks
- `uv run pytest -v && node --test web/*.test.js`
- `experiments/browser_check.py` with a check for every scenario above.
- `experiments/review_check.py`, before and after the prompt change. It gets a `--cloud` option and counts praise given to a sentence with a planted mistake. False corrections and found mistakes may not get more than 15 points worse.
- The developer sees real examples of praise and phrases before this is pushed.
- The developer uses Cloud now, so these checks run on Cloud. The local model is **not measured** until someone runs the check on it.
