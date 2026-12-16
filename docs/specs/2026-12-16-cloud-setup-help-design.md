# Cloud setup help on the setup screen

Delta to `docs/specs/2026-12-08-cloud-llm-design.md` (Plan 7). That spec's rules still hold: the key lives only in an env var, never in the page.

## Why

A new user who installs the app sees **Cloud** greyed out with "Cloud isn't set up. Set TUTOR_CLOUD_API_KEY and TUTOR_CLOUD_MODEL, then restart." That assumes they know environment variables, and it is incomplete: without `TUTOR_CLOUD_BASE_URL` the app calls OpenAI, so a Gemini or OpenRouter key gets "The API key was rejected". The README explains it, but a new user is looking at the page, not the README.

## Scope

- In scope:
  - The hint under the Local/Cloud choice names all three variables and says the help is below.
  - A fold-out **"How to set up Cloud"** under the choice, shown only while Cloud is unavailable, closed by default.
  - Inside: one short line on what Cloud does and what is sent (text only, voice stays local); a provider picker (Google Gemini, OpenAI, OpenRouter); for the picked provider, a ready-to-paste block of three `export` lines plus `uv run japanese-tutor`, with the placeholder `your-key-here`; a **Copy** button for the block; a link to where that provider gives keys; the line "Then restart the app and reload this page."
  - The provider data (name, base URL, example model, key page URL, one note) lives in `web/provider.js` as plain data with a pure function that builds the block, so `node --test` covers it.
- Out of scope: typing or storing a key in the page; any server change; checking the key from the page; Windows/macOS shell syntax (the app is Linux-only).

## Non-goals

- No key field, ever (hard rule; reversing it needs a decision record).
- No provider auto-detection, no live model list from the provider.
- No "remember my provider" setting.

## Scenarios

### Scenario: new user, Cloud not set up
- Given the server has no cloud key or model (`/api/health` says `cloud_available: false`),
- When the setup screen loads,
- Then Cloud is disabled, the hint names `TUTOR_CLOUD_BASE_URL`, `TUTOR_CLOUD_API_KEY` and `TUTOR_CLOUD_MODEL`, and a closed "How to set up Cloud" fold-out is visible under the choice.

### Scenario: user opens the help and picks a provider
- Given the fold-out is visible,
- When the user opens it and picks Google Gemini,
- Then the block shows exactly these lines, in this order:
  `export TUTOR_CLOUD_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"`,
  `export TUTOR_CLOUD_API_KEY="your-key-here"`,
  `export TUTOR_CLOUD_MODEL="gemini-3.6-flash"`,
  `uv run japanese-tutor`,
  with a link to `https://aistudio.google.com/apikey`.
- And picking OpenAI shows base URL `https://api.openai.com/v1`; picking OpenRouter shows `https://openrouter.ai/api/v1` (example models as in the README table; the note says to check current model names at the provider).

### Scenario: copy
- Given a provider is picked,
- When the user presses Copy,
- Then the clipboard gets exactly the shown block, and the button says "Copied" for about 2 s.
- And if the clipboard is unavailable (no permission, not a secure context), the button says "Select and copy the text" and nothing breaks.

### Scenario: Cloud already set up
- Given `/api/health` says `cloud_available: true`,
- When the setup screen loads,
- Then the fold-out is not shown, the hint is empty, and Cloud is selectable as before.

### Scenario: health fails or is junk
- Given `/api/health` errors or returns an unexpected shape,
- Then it counts as not set up: Cloud disabled and the fold-out shown (same as today's `withHealth`).

### Scenario: safe content
- Given any provider is picked,
- Then the block contains `your-key-here` and no other key-like text, all text is set with `textContent` (no HTML from data), key links open in a new tab with `rel="noopener noreferrer"`, all UI text is English, and there is no romaji.
