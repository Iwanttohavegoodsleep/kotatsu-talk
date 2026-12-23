---
name: mockup
description: Mockup first for any visual change to this app's pages (setup, chat, review). Before a spec or a worker brief for a new screen, a redesign or a look change, make 2 options from the app's real colours and pictures (on the project design canvas, or as a cheap HTML screenshot for small picks) and let the developer pick. Use for "redesign", "make it look better", "preview", "mockup", or anything judged by eye.
---

# Mockup first (Japanese Tutor)

## Which route
- **Design canvas (default for real design work):** a new screen, the look of the whole app, or anything with several rounds. Use the project's ONE canvas, "Japanese Tutor designs": https://claude.ai/artifact/9jvP8uuswWQx1SBXe5aSDK (slug `46c73ec7-eeb1-48b0-9451-4466fde7c056`). Add a new page or artboards to it; never create another canvas. Reading its instructions costs ~20k tokens once per session, then each change is small, so batch design rounds in one session.
- **Plain HTML + screenshot (cheap):** a small "A or B?" pick (one button, one card). Steps 3-4 below.
- Either way, step 5 saves the chosen option in `docs/mockups/`.

1. **Look first.** Start the app if it isn't running (`uv run japanese-tutor`, in the background) and screenshot the current screen with Playwright (`uv run python <script>`, headless Chromium). For the avatar, click Start and screenshot `#avatar-panel`.
2. **Use the app's own parts:** colours from `web/style.css` (`body.dark` / `body.light` variables), pictures from `web/scenes/`, place names from `web/places.js`. Read `.claude/skills/frontend-design/SKILL.md` for the look.
3. **Build 2 options (max 3).** Canvas: one artboard per option on a new page, labelled A and B. Plain route: ONE HTML file in the session scratchpad, side by side, labelled A and B. Inline CSS; reference pictures by absolute file path. Real labels from the app.
4. **Show it:** canvas: give the canvas link. Plain route: screenshot the file (full page, 1280 wide) and give the developer the PNG path. Ask: "A or B? Anything to change?" Change only what they name; repeat until ok.
5. **Then:** copy the chosen option to `docs/mockups/<date>-<name>.html` plus its PNG, point the spec and the worker brief at it ("match docs/mockups/<file>; screenshot yours next to it").

## Rules for this app (AGENTS.md wins over any skill)
- UI text is English, sentence case. No romaji anywhere. Japanese only in tutor replies, not in the UI.
- Dark and light theme both have to work.
- Errors and status lines say in plain English what to do.
- Before committing: review the changed `web/` files with `.claude/skills/web-design-guidelines` (skip its React/Next.js-only rules and its "Title Case" rule: this app uses sentence case).
