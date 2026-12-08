# To do: Plan 6, avatar gestures

Plan: `tasks/plan.md`. Design: `docs/specs/2026-12-08-avatar-gestures-design.md`.
Tick a box when its PR is merged. Put rulings, deviations and nits under Notes (one line each, with PR or commit).

## Plan 6
- [ ] Task 1: clips, base layer and mood reactions (PR #44: bot re-review of b028163 and developer feel test pending)
- [ ] Task 2: the model names a gesture

## Next (from the developer's feel test, 2026-12-08)
- [ ] Review view: phrase cards overlap (top furigana sticks into the card above), and ruby splits words (友 達) when the reading is wider than its kanji
- [ ] Setup screen looks plain: visual upgrade
- [ ] Optional: let the tutor pick the place ("Surprise me")
- [ ] Bug: a Japanese own-model file name shows garbled text (wrong decoding)
- [ ] Bug: End → Skip before the review loads → empty Review page that feels frozen
- [ ] Idea: cloud LLM through an OpenAI-style API with the user's key (changes the spec's "everything local" rule: developer decides)

## Notes
- Workflow moved off Superpowers (2026-12-08): plans are written with the `planning-and-task-breakdown` skill. Old plans and ledgers: `docs/plans/`, `.superpowers/sdd/` (local only, not committed).
- PR #45 (keep the model loaded): bot ready, README nit fixed in 8cb8a8f. Waiting for merge.
- Nits logged, not chased: PR #41 playEntry catch drops the glow on AbortError; `web/icons.js:2` comment mentions the removed renderRevealRuby. PR #42: fade 40px and padding 48px are separate literals.
