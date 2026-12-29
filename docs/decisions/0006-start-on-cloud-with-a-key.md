# Start on Cloud when a cloud key is set up

## Status

Accepted (2026-12-29, developer). Changes one ruling of `0002-opt-in-cloud-llm.md`.

## Context and Problem Statement

The page started on Local every time and asked before the first switch to Cloud.
The developer now uses Cloud instead of the local model, so they had to switch
by hand on every visit. Forgetting it loads the 6 GB local model.

## Decision Outcome

Setting up a key is the learner's OK. With a key, every page load starts on Cloud
without a question. Without one, the app is local as before.

### Consequences

- The notice with the provider's name stays visible on every screen while Cloud is on.
- Local is still one click away. The choice is not saved.
- Voice never leaves the computer, as before.
- The first LLM call waits until the page knows whether there is a key.
