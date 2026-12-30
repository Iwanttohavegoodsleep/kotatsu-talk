# The notebook look: one room, one notebook

Date: 2026-12-30
Status: approved by the developer from mockups (Start B, Chat B, notebook review without the red flower).
Mockups (match these): `docs/mockups/2026-12-30-notebook/` (`start.png`, `chat.png`, `try-night.png`, `done-night.png`, `done-day.png`; exact sizes and colours in `mockup.html?s=setupB|chatB|try|done&t=night|day`).

## Why
The three screens look like three different apps, and the review is plain text on an empty page. Now you choose a place, talk in it, and the notebook opens in that same place.

## The look
- **The place** fills the window on every screen. On the review it is blurred and dimmed.
- **Paper** holds what you read and choose: white by day (light theme), dimmer in the evening (dark theme), always dark ink, in a blue cover.
- **Red** is only the teacher's pen: corrections. Blue is what you can press.
- **Fonts:** Zen Maru Gothic for the interface, Klee One for Japanese on paper. Both are in `web/fonts/` (SIL OFL, bundled, never loaded from the internet). No monospace any more, except the cloud setup commands.
- Ruled lines never run through text.

## Review
- The open notebook. Left page: "Your review", what you did well, your fixes. Right page: phrases on a yellow note. Tabs "Review" and "Conversation" switch what the pages show. Buttons under the book.
- **Red pen:** the learner's sentence is written once. The wrong part is struck out and the right part stands above it in red. A missing part is written above the gap. The words above never touch their neighbours.
- **When red pen does not work** (more than half changed, or the new part needs furigana): the learner's sentence small and grey, the better sentence under it.
- **Misheard** is not a mistake: never struck out, never red. "Misheard?" and the better sentence under it.
- **Practising:** the sentence on the left page, the talk button on the right page. After the answer, the right page shows what was heard, the better sentence with furigana and play, and the next button.
- Waiting, failed and skipped use the same book, with the conversation on the pages.
- A long review makes the book longer and the window scrolls. On a phone the two pages become one, under each other.

## Starting page
- The place fills the window with the tutor standing on the right. Choosing another place changes the room at once.
- The notebook page on the left: name, six places and "All 18 places", level, speech speed, "What's happening?", "Start talking", and the Cloud or Local line with "Change".
- "Change" opens what the Tutor model card has now, including the Cloud setup help. "Change tutor" opens the avatar choices (default, your own .vrm, avatar off).
- The voice and local model status show only when something needs the learner: starting, off, or failed, with the button to fix it. The local model's status shows only when Local is chosen.
- The credits stay readable.

## Chat
- **Changed 2026-12-30 (developer):** the card in front of her cut her body in half. She now stands on the left with nothing over her, and the talk is on the right. `chat.png` shows the old layout; the rest of its look still holds.
- The place fills the window. On the right, the newest tutor line is large on a paper card, with the role name, play and English. The learner's last line is a blue bubble above it, and the controls are below.
- Upright phones are too narrow for that: a paper table fills the bottom with her line and the controls, and she stands behind it. With the avatar off, the talk is in the middle.
- "Earlier lines" opens the whole conversation, with play and English for each line, and closes again.
- Bottom: the round talk button, the text box and send. Top: level and place, "Earlier lines", light or dark, End.
- "replied in 0.4s", the mood line and the speed line go away.
- Long lines make the card scroll or shrink its text, never cover her. Errors show on the card's place in plain English.
- Works with the avatar off and at phone width.

## Limits
- Hard rules in `AGENTS.md` stay. The Cloud notice stays visible on all three screens.
- Speed: her drawing area gets bigger. Compare `experiments/avatar_timing.py` before and after.

## Build order
1. Fonts, colours and the review. 2. Starting page. 3. Chat. Each job is shown to the developer before it is pushed.
