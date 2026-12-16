# Allow an opt-in cloud LLM next to the local model

## Status

Accepted (2026-12-08, developer). Built in Plan 7 (PRs #49–#53).

## Context and Problem Statement

The spec said everything runs locally, open-source models only. Not everyone
has a GPU (the dev VPS has none), and a cloud model can be stronger at
Japanese than a 9B local one.

## Considered Options

- Local only (the original rule).
- Opt-in cloud LLM with the learner's own key; voice stays local.
- Cloud for everything, voice included.

## Decision Outcome

Chosen option: **opt-in cloud LLM**. Local stays the default and works with no
key. OpenAI-style `/v1/chat/completions` only; key in an environment variable
only; Local/Cloud choice on the setup screen; a visible notice while Cloud is on.
Voice never leaves the computer. Full design and rulings:
`docs/specs/2026-12-08-cloud-llm-design.md`.

### Consequences

- The "everything local" hard rule became "local by default, voice always local".
- Plan 6 (avatar gestures) was parked: its Task 2 needs Ollama on a GPU.
- Planned real-key test (Task 4): a free Gemini API key through Gemini's
  OpenAI-compatible URL (`tasks/todo.md`, 2026-12-12).
