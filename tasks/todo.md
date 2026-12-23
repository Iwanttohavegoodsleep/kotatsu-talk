# To do

## Where we are
Updated: 2026-12-23. Overwrite these lines, don't add history (skill `catchup`).

- **Now:** paused for the night (2026-12-24). Mistral built the Mixamo clips and the living face (its report: 270 pytest, 165 node, browser 243/243; not yet confirmed by anyone else). Gemini's evaluation was stopped partway, no verdict: start it again from the top.
- **Waiting on you:** nothing. The developer approved the clip list and the face in the preview: keep those values.
- **Next:** start VOICEVOX, run Gemini again with `tasks/briefs/mixamo-eval.md` (check: replies 2.6 s vs 1.2 s before, and the unlikely 2.1 ms loading block), then Claude's review, then the developer tries it in the app, then push.
- **Open jobs:** mixamo, run `run_d3ed7115fd90`, worktree `~/orca/workspaces/japanese-tutor/mixamo` (work is uncommitted there: don't remove it), builder Mistral dispatch `ctx_a03af3baa91b`, round 1. Clips: `~/.local/share/japanese-tutor/mixamo/`, never commit them.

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
- [ ] Avatar animations still look bad (developer 2026-12-16): replace them with animations from **Mixamo** (developer's choice, 2026-12-23)
  - The developer downloads the picked ones (needs their free Adobe ID): FBX, "Without Skin". Claude first gives a short shopping list: idle, listening, explaining, greeting, bow, and one per mood.
  - Licence: free to use in projects, but the raw animation files may not be passed on (Adobe forum answer; read the official FAQ, https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html, before starting). So keep the files out of git, and keep the CC0 clips in `web/motions/` as the fallback.
  - Technique to check: three-vrm's `loadMixamoAnimation` example (FBXLoader, then map the bones onto the VRM).
  - First check on the new default avatar: grey patches at the collar and cuffs, white slits at the waist. From the file or from our drawing?
- [x] VOICEVOX not running = no voice: Start voice button on the setup screen (PR #59)
- [ ] Optional: let the tutor pick the place ("Surprise me")
- [ ] Bug: a Japanese own-model file name shows garbled text (wrong decoding)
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
