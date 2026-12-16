# To do

**State 2026-12-16:** workflow set up (PR #54 merged); Plan 7 Tasks 1–3 merged. PR Bot fixed on the VPS (clones in ~/review-clones, deleted after; `pr-bot` status now a required check on master; first live run still to watch). Next: Plan 7 Task 4 (README + real Gemini key check). Paste evidence and the evaluator verdict into PRs (tasks/briefs is not committed).
Active plan: Plan 7, cloud LLM option (`tasks/plan.md`). Plan 6 (avatar gestures) is parked: `docs/plans/2026-12-08-plan-6-gestures.md`.
Tick a box when its PR is merged. Put rulings, deviations and nits under Notes (one line each, with PR or commit).

## Plan 7: cloud LLM (spec `docs/specs/2026-12-08-cloud-llm-design.md`)
- [x] Task 1: settings + OpenAIClient (PR #49, follow-up #50)
- [x] Task 2: server routing + health (then checkpoint)
- [x] Task 3: setup screen, notice, confirm (PR #53)
- [ ] Task 4: README + real-key check

## Plan 6 (parked: Task 2 needs Ollama on a GPU to test; the VPS has none)
- [x] Task 1: clips, base layer and mood reactions (PR #44)
- [ ] Task 2: the model names a gesture (later, on a GPU machine)

## Next
- [ ] Review view: phrase cards overlap (top furigana sticks into the card above), and ruby splits words (友 達) when the reading is wider than its kanji
- [ ] Setup screen looks plain: visual upgrade
- [ ] Optional: let the tutor pick the place ("Surprise me")
- [ ] Bug: a Japanese own-model file name shows garbled text (wrong decoding)
- [ ] Bug: End → Skip before the review loads → empty Review page that feels frozen

## Notes
- Workflow moved off Superpowers (2026-12-08): plans are written with the `planning-and-task-breakdown` skill. Old plans and ledgers: `docs/plans/`, `.superpowers/sdd/` (local only, not committed).
- PR #45 (keep the model loaded): merged.
- Nits logged, not chased: PR #41 playEntry catch drops the glow on AbortError; `web/icons.js:2` comment mentions the removed renderRevealRuby. PR #42: fade 40px and padding 48px are separate literals.
- PR #49 was merged before its last fix (temperature 0.2, fence stripping) was pushed; carried over in PR #50.
- Nit (PR #50): `_strip_code_fences` only handles fences on their own lines; no worse than before.
- Decision 2026-12-12: the Task 4 real-key test uses a free Gemini API key (AI Studio) through Gemini's OpenAI-compatible URL `https://generativelanguage.googleapis.com/v1beta/openai/`. Subscriptions (ChatGPT Plus etc.) give no API key. Check: Gemini's default thinking may slow replies; free tier may use the text for training.
