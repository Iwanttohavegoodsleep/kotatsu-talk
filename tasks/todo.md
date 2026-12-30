# To do

## Where we are
Updated: 2026-12-30. Overwrite these lines, don't add history (skill `catchup`).

- **Now:** the notebook look for all three screens. Spec `docs/specs/2026-12-30-notebook-look-design.md`, mockups `docs/mockups/2026-12-30-notebook/` (picked by the developer: Start B, Chat B, notebook without the red flower). Three jobs: 1 review, 2 starting page, 3 chat. Show each before pushing.
- **Waiting on you:** the Gemini key's monthly spending cap is reached (2026-12-30), so Cloud answers with an error: raise it at https://aistudio.google.com/spend or wait for the new month. Page tests now use a stand-in on this PC, never the real cloud. Older: may the GitHub branch `Iwanttohavegoodsleep/setup-redesign` be deleted? Also delete the PR bot in the Orca app on the VPS, if it is still there.
- **Next:** maybe the Cloud reply time (about 4.5 s for a spoken turn, the goal is 3 s). After that: gestures that fit her words (Plan 6 Task 2).
- **Not measured:** the new review prompt on the local model (it is turned off on this PC). On Cloud: `experiments/review_check.py --cloud`.
- **Open jobs:** `notebook-review` (job 1): one commit in `~/orca/workspaces/japanese-tutor/notebook-review`, not merged. Left: run Verify, show the developer, merge.

## Plan
No active plan. Last one: Plan 7, cloud LLM option, finished (`tasks/plan.md`). Plan 6 (avatar gestures) is parked: `docs/plans/2026-12-08-plan-6-gestures.md`.
Tick a box when it is pushed to `master`. Put rulings, deviations and nits under Notes (one line each, with the commit).

## Plan 7: cloud LLM (spec `docs/specs/2026-12-08-cloud-llm-design.md`)
- [x] Task 1: settings + OpenAIClient (PR #49, follow-up #50)
- [x] Task 2: server routing + health (then checkpoint)
- [x] Task 3: setup screen, notice, confirm (PR #53)
- [x] Task 4: README (PR #55), provider fixes (PR #56), real-key check passed 2026-12-16 (Gemini gemini-3.6-flash, first reply 5.1 s, notice shown)
- [x] Cloud setup help on the setup screen (PR #58, spec `docs/specs/2026-12-16-cloud-setup-help-design.md`)

## Plan 6 (parked; Task 2 needs Ollama on a GPU, which the PC has)
- [x] Task 1: clips, base layer and mood reactions (PR #44)
- [ ] Task 2: the model names a gesture

## Next
- [x] Review view: phrase cards overlap (top furigana sticks into the card above), and ruby splits words (友 達) when the reading is wider than its kanji
- [x] Setup screen looks plain: visual upgrade (PR #63)
- [x] Setup screen: preview of the selected avatar (live on the stage, PR #63)
- [x] Avatar animations: Mixamo clips and a living face (`3e8f6fb`)
- [x] Default avatar: grey patches at the collar and cuffs (solved by the new avatar)
- [x] VOICEVOX not running = no voice: Start voice button on the setup screen (PR #59)
- [ ] Optional: let the tutor pick the place ("Surprise me")
- [x] Bug: a Japanese own-model file name shows garbled text (`cbe3113`)
- [x] Bug: End → Skip before the review loads → empty Review page that feels frozen
- [x] Bug: the first reply after a cold start can fail with an error, because loading the model can take longer than the 60 s limit (seen 2026-12-23): the limit is now 180 s
- [ ] Optional: load the local model when the page opens, so the first reply doesn't have to wait for it (usually ~20 s)

## Notes
- Old plans and ledgers: `docs/plans/`, `.superpowers/sdd/` (local only, not committed).
- PR #45 (keep the model loaded): merged.
- Nits logged, not chased: PR #41 playEntry catch drops the glow on AbortError; `web/icons.js:2` comment mentions the removed renderRevealRuby. PR #42: fade 40px and padding 48px are separate literals.
- PR #49 was merged before its last fix (temperature 0.2, fence stripping) was pushed; carried over in PR #50.
- Nit (PR #50): `_strip_code_fences` only handles fences on their own lines; no worse than before.
- Decision 2026-12-12: the Task 4 real-key test uses a free Gemini API key (AI Studio) through Gemini's OpenAI-compatible URL `https://generativelanguage.googleapis.com/v1beta/openai/`. Subscriptions (ChatGPT Plus etc.) give no API key. Check: Gemini's default thinking may slow replies; free tier may use the text for training.
