# To do

**State 2026-12-23:** the old agent workflow is removed (decision 0001). PR #63 (setup redesign, option B) is open with the label `hold: user check`; its browser check passed 212/212. Waiting for the developer to look at http://127.0.0.1:8000 (run `uv run japanese-tutor` from worktree `~/orca/workspaces/japanese-tutor/setup-redesign`) and say ok; then remove the label and the "Do not merge" line, merge, and remove that worktree and branch. Known nit: at 390 px the title sits behind the avatar. The VOICEVOX credit stays (terms). Design canvas: "Japanese Tutor designs".
Active plan: Plan 7, cloud LLM option (`tasks/plan.md`). Plan 6 (avatar gestures) is parked: `docs/plans/2026-12-08-plan-6-gestures.md`.
Tick a box when its PR is merged. Put rulings, deviations and nits under Notes (one line each, with PR or commit).

## Plan 7: cloud LLM (spec `docs/specs/2026-12-08-cloud-llm-design.md`)
- [x] Task 1: settings + OpenAIClient (PR #49, follow-up #50)
- [x] Task 2: server routing + health (then checkpoint)
- [x] Task 3: setup screen, notice, confirm (PR #53)
- [x] Task 4: README (PR #55), provider fixes (PR #56), real-key check passed 2026-12-16 (Gemini gemini-3.6-flash, first reply 5.1 s, notice shown)
- [ ] Cloud setup help on the setup screen (spec `docs/specs/2026-12-16-cloud-setup-help-design.md`; Muse worker ctx_6c9528f30e8d, worktree `cloud-setup-help`)

## Plan 6 (parked: Task 2 needs Ollama on a GPU to test; the VPS has none)
- [x] Task 1: clips, base layer and mood reactions (PR #44)
- [ ] Task 2: the model names a gesture (later, on a GPU machine)

## Next
- [ ] Review view: phrase cards overlap (top furigana sticks into the card above), and ruby splits words (友 達) when the reading is wider than its kanji
- [ ] Setup screen looks plain: visual upgrade (developer 2026-12-16: fix the setup UI)
- [ ] Setup screen: preview of the selected avatar
- [ ] Avatar animations still look bad (developer 2026-12-16): find out which motions/poses, then fix
- [ ] VOICEVOX not running = no voice: make starting it easier (start script or one clear step on the page)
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
