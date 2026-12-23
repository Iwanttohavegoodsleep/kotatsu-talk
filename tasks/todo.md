# To do

## Where we are
Updated: 2026-12-23. Overwrite these lines, don't add history (skill `catchup`).

- **Now:** new workflow is in (AGENTS.md "Workflow", decision 0005). The Mistral and Gemini loop has not run in this repo yet; the first big task will be its first run.
- **Waiting on you:**
  - PR #63 (setup screen redesign, option B): look at it, then say ok or what to change. Run `uv run japanese-tutor` in `~/orca/workspaces/japanese-tutor/setup-redesign` and open http://127.0.0.1:8000. Browser check passed 212/212. Known nit: at 390 px the title sits behind the avatar. After the ok: merge into `master`, close the PR, remove the worktree and branch.
  - Skip fix (`web/app.js`, `experiments/browser_check.py`, uncommitted in the main folder): say ok and it gets pushed.
- **Next:** pick from the "Next" list below.
- **Open jobs:** none

## Plan
No active plan. Last one: Plan 7, cloud LLM option, finished (`tasks/plan.md`). Plan 6 (avatar gestures) is parked: `docs/plans/2026-12-08-plan-6-gestures.md`.
Tick a box when it is pushed to `master`. Put rulings, deviations and nits under Notes (one line each, with the commit).

## Plan 7: cloud LLM (spec `docs/specs/2026-12-08-cloud-llm-design.md`)
- [x] Task 1: settings + OpenAIClient (PR #49, follow-up #50)
- [x] Task 2: server routing + health (then checkpoint)
- [x] Task 3: setup screen, notice, confirm (PR #53)
- [x] Task 4: README (PR #55), provider fixes (PR #56), real-key check passed 2026-12-16 (Gemini gemini-3.6-flash, first reply 5.1 s, notice shown)
- [x] Cloud setup help on the setup screen (PR #58, spec `docs/specs/2026-12-16-cloud-setup-help-design.md`)

## Plan 6 (parked: Task 2 needs Ollama on a GPU to test; the VPS has none)
- [x] Task 1: clips, base layer and mood reactions (PR #44)
- [ ] Task 2: the model names a gesture (later, on a GPU machine)

## Next
- [ ] Review view: phrase cards overlap (top furigana sticks into the card above), and ruby splits words (友 達) when the reading is wider than its kanji
- [ ] Setup screen looks plain: visual upgrade (built in PR #63, waiting for the developer)
- [ ] Setup screen: preview of the selected avatar
- [ ] Avatar animations still look bad (developer 2026-12-16): find out which motions/poses, then fix
- [x] VOICEVOX not running = no voice: Start voice button on the setup screen (PR #59)
- [ ] Optional: let the tutor pick the place ("Surprise me")
- [ ] Bug: a Japanese own-model file name shows garbled text (wrong decoding)
- [ ] Bug: End → Skip before the review loads → empty Review page that feels frozen (fixed locally, waiting for the developer to see it)
- [ ] Bug: the first reply after a cold start can fail with an error, because loading the model can take longer than the 60 s limit (seen 2026-12-23)

## Notes
- Workflow moved off Superpowers (2026-12-08): plans are written with the `planning-and-task-breakdown` skill. Old plans and ledgers: `docs/plans/`, `.superpowers/sdd/` (local only, not committed).
- PR #45 (keep the model loaded): merged.
- Nits logged, not chased: PR #41 playEntry catch drops the glow on AbortError; `web/icons.js:2` comment mentions the removed renderRevealRuby. PR #42: fade 40px and padding 48px are separate literals.
- PR #49 was merged before its last fix (temperature 0.2, fence stripping) was pushed; carried over in PR #50.
- Nit (PR #50): `_strip_code_fences` only handles fences on their own lines; no worse than before.
- Decision 2026-12-12: the Task 4 real-key test uses a free Gemini API key (AI Studio) through Gemini's OpenAI-compatible URL `https://generativelanguage.googleapis.com/v1beta/openai/`. Subscriptions (ChatGPT Plus etc.) give no API key. Check: Gemini's default thinking may slow replies; free tier may use the text for training.
