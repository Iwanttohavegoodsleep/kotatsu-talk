# Setup screen redesign (option B: stage on top)

## Why

The setup screen is a long column of dropdowns with no picture: the learner can't see who they will talk to or where. The developer picked option B from the mockup canvas (2026-12-17): a wide stage on top showing the selected place with the selected avatar in it, places picked as pictures, and short cards below.

Visual target: `docs/mockups/2026-12-17-setup-redesign-b.png` (+ `.html`) (deleted 2026-12-30, still in the git history). Match its layout; exact pixels don't matter.

## Scope

- In scope:
  - **Stage** (top, full width, ~440 px tall): the selected place's picture (`pickImage` from `places.js`) with the **live avatar** standing in it (same renderer as the chat, `avatar.js`), title "Japanese Tutor" top-left, the two service status lines (from #59, same text and Start buttons) top-right, and at the bottom "Avatar: <name>" plus buttons **Load your own .vrm** and **Avatar off** / **Avatar on**. Avatar off: the stage shows only the place picture and the line "Avatar off (for slower computers)".
  - **Places as pictures**: a grid of tiles (picture + label), the first 6 places plus the selected one if it isn't among them, then a **More places (N)** tile that shows all of them. Clicking a tile selects the place and updates the stage at once.
  - **Your level** card: N5 N4 N3 N2 N1 as one row of buttons (one pressed), and Speech speed Slow / Normal the same way.
  - **Tutor model** card: Local / Cloud as two buttons (Cloud disabled until it is set up, same rules and hint as now), the "How to set up Cloud" fold-out stays here unchanged.
  - **Scenario** card: the textarea, label "Scenario (optional)".
  - **Start talking** button, bottom right, large.
  - Both themes (dark default, light) use the existing variables in `web/style.css`.
- The existing `<select>` elements (`#level`, `#speed`, `#provider`, `#place`, `#avatar-toggle`, `#avatar-select`) and `#start-btn` stay in the page and stay the source of truth (visually hidden where replaced). The new buttons set their value and fire `change`, so `app.js` and `experiments/browser_check.py` keep working.
- Out of scope: the chat and review views, new places, new avatars, any server change.

## Non-goals

- No Japanese text in the UI (AGENTS.md: UI is English; no romaji anywhere).
- No new settings.

## Scenarios

### Scenario: level buttons

- Given the setup screen,
- When the learner clicks **N3**,
- Then only N3 shows as pressed (`aria-pressed="true"`), `#level` is "N3", and after Start the chat's place tag starts with "N3".

### Scenario: place tile updates the stage

- Given "Your room" is selected,
- When the learner clicks the **Café** tile,
- Then the Café tile is marked selected, `#place` is "cafe", and the stage background becomes a Café picture.

### Scenario: selected place beyond the first six

- Given the stored place is "Beach" (not in the first 6),
- When the setup screen loads,
- Then the grid shows 6 tiles plus Beach (selected) and a "More places (11)" tile.

### Scenario: avatar preview

- Given avatar on and the default model,
- When the setup screen loads,
- Then the stage shows the default avatar rendered in 3D; after **Load your own .vrm** with a file, the stage shows that model and "Avatar: <file name>".

### Scenario: avatar off

- Given the stage shows the avatar,
- When the learner clicks **Avatar off**,
- Then no avatar renders on the stage, the stage says "Avatar off (for slower computers)", `#avatar-toggle` is "off", and the button reads **Avatar on**.

### Scenario: keyboard only

- Given the setup screen,
- When the learner uses only Tab, Space and Enter,
- Then every button and tile is reachable, shows a visible focus ring, and works.

### Scenario: failure: avatar can't load

- Given the avatar file fails to load,
- When the stage tries to show it,
- Then the stage shows the place picture and a plain line saying the avatar couldn't load and to pick another model or turn it off; Start still works.
