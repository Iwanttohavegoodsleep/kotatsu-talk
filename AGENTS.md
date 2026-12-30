# Kotatsu Talk

A local, spoken Japanese conversation tutor. Python 3.12 (FastAPI) server + plain-JS page, talking to a local LLM through Ollama.
The developer is learning to code with AI: keep explanations plain and short.
`CLAUDE.md` imports this file.

The app was called Japanese Tutor until 2026-12-29. The command, folder, GitHub repo, cache folder and browser database keep the name `japanese-tutor`: renaming them would lose saved avatars and downloaded models.

## Workflow

No PRs: finished work is committed and pushed straight to `master`. Claude is the orchestrator and the only one who commits. This is the developer's standing OK to commit and push here, so it overrides "ask before committing" in their global CLAUDE.md. Deleting still needs asking, except a finished job's own worktree and branch.

**Claude picks the route** and says which in one line:
- **Does it itself** when that is cheap: the cause or the edit is clear, in a few files, and one or two test runs settle it. If it grows, stop and hand it to the loop with what was learned.
- **Uses the loop** for a new feature, many files, long or repetitive work, or lots of trial and error.

**The loop** (Orca workers; each job gets its own worktree):
1. Claude writes a short task in `tasks/briefs/<task>.md` (not committed): goal, limits, "done when", and that the worker is the builder or the evaluator.
2. **Mistral builds** in a new worktree and runs Verify.
3. **Gemini evaluates** in the same worktree: runs it for real and replies `PASS`, or `FAIL` with a numbered fix list.
4. On FAIL, Claude passes the list on unchanged, Mistral fixes, Gemini checks again. Workers can't wake each other, so Claude relays, without asking the developer in between.
5. On PASS, Claude reads the diff and reruns Verify. Not good: back to 2. Good: commit in the worktree, merge into `master`, push, remove the worktree.

```bash
# $ORCA_CLI_COMMAND is the orca command in an Orca chat. After a start, end the turn: Orca wakes you.
$ORCA_CLI_COMMAND orchestration worker-start --environment local --spec-file tasks/briefs/<task>.md --worktree new-child --name <task> --base-branch master --agent mistral-vibe
$ORCA_CLI_COMMAND orchestration worker-start --environment local --spec-file tasks/briefs/<task>-eval.md --worktree path:<worktree> --agent antigravity --model gemini-4-hydrogen
$ORCA_CLI_COMMAND orchestration send --to dispatch:<id> --subject '<title>' --body-file <file>   # next round, same worker
$ORCA_CLI_COMMAND worktree rm --worktree path:<worktree> --delete-branch                         # after the merge, never --force
# the app from a worktree, on its own port:
uv run uvicorn tutor.app:app --host 127.0.0.1 --port 8001
uv run python experiments/browser_check.py http://127.0.0.1:8001/
```

**Rules**
- Builder: change only what the task covers. Never commit or push. Report real test output.
- Evaluator: never edit project files. Say what you ran and what you saw.
- Evaluator: don't only test the normal case. Also try odd input, something cut off halfway, a service that fails, and buttons pressed too early: our past bugs were all of this kind.
- Builder and evaluator never work in a worktree at the same moment. Two jobs at once only if they touch different files, and only one browser or model check at a time (one GPU).
- The same problem fails 3 times: Claude finds the cause and rewrites the task. If that fails too, ask the developer.
- Changed how something looks or sounds: show the developer (screenshot or the running app) before pushing.
- After a push, check that GitHub's `test` run passed. If it failed, fix that first.
- After every finished step, update "Where we are" in `tasks/todo.md` (skill `catchup`), so a `/clear` is always safe.

## Verify

Run this before reporting a job done and before committing; it must pass:

```bash
uv run pytest -v && node --test web/*.test.js
```

- Changed anything in `web/`: also run `uv run python experiments/browser_check.py` (app, Ollama and VOICEVOX running; first time: `uv run playwright install chromium-headless-shell`) and put its result in your report. It drives the page in headless Chromium with a fake mic, runs 10 spoken turns (it prints their timing as a report only: speed depends on the GPU and model, decision 0004), and fakes the failure cases. It exits 1 if any check fails. Add a check there for anything new you build, including its failure case. Only what it can't judge (how it sounds and feels, other browsers) needs the developer.
- Changed the tutor prompt, the model or reply cleanup: run `uv run python experiments/model_check.py <model>` (needs Ollama) and put the score table in your report. A check's pass rate must not drop by more than 15 percentage points without a written reason (single replies are noisy).

## Where things are
- Spec (the authority): `docs/specs/2026-12-05-japanese-tutor-design.md`. New specs and spec deltas: `docs/specs/<date>-<name>-design.md` (template: `docs/specs/_template.md`).
- Status, to-do list and notes: `tasks/todo.md`. Plan: `tasks/plan.md` (Plan 7, finished; no active plan). Plan 6 is parked in `docs/plans/`. Finished plans: `docs/plans/<date>-plan-<N>-<name>.md`.
- Decisions: `docs/decisions/` (older records are named `2026-12-<topic>.md`, new ones `NNNN-<topic>.md`). `docs/blueprint.md`: parts and data flow. `docs/logbook.md`: decisions over time. `docs/mistakes.md`: old mistakes, history only (new lessons go under "Lessons" below).
- Code: `src/tutor/` (`app.py` server, `prompts.py` tutor prompt, `llm.py` LLM client (Ollama or cloud), `config.py` settings, `furigana.py`). Tests: `tests/`. Page: `web/`. `experiments/`: the browser and model checks from Verify, plus throwaway experiments.
- Project skills: `.claude/skills/` (`catchup` after a `/clear`, `mockup` before any visual change, `frontend-design` for the look, `web-design-guidelines` to review `web/` before committing; sources in `SOURCES.md`). Workers without skill support read the `SKILL.md` files directly. This file wins over any skill.

## Commands
- Always through `uv run`, never bare `python`/`pip`. Add a library: `uv add <name>` (dev-only: `uv add --dev <name>`).
- Run the app: `uv run japanese-tutor` → http://127.0.0.1:8000 (it never exits; don't run it in a blocking shell).
- Ollama must be running (`ollama serve`) with the tutor model pulled (`ollama pull qwen3.5:9b`) for the app, not for tests.
- Commit messages: `feat:` / `fix:` / `chore:` / `docs:` / `experiment:` + short summary.

## Hardware budget (dev machine: RTX 3050 8 GB, Ryzen 5 5600X)
- The tutor LLM gets the GPU. Speech-to-text (ReazonSpeech) and text-to-speech (VOICEVOX) run on the CPU. Don't put anything else on the GPU without measuring: Qwen3.5 9B already fills it.
- Keep `"think": false` in `llm.py`: thinking models take over a minute per reply, or reply with nothing.
- Speed target (spec): the tutor starts speaking within ~3 s of the learner letting go of the button.
- Ollama, VOICEVOX and the GPU are only on the developer's PC, not the VPS: run browser and model checks there.

## Hard rules
- Local by default: voice (speech-to-text, text-to-speech) never leaves the computer. A cloud LLM is allowed only as an opt-in: setting up their own key is the learner's OK, and the app then starts on Cloud (decision 0006). The key reaches the app as an env var only, never in the page, logs or tests; `start-cloud.sh` keeps it in `~/.config/japanese-tutor/cloud.env`, never read that file out. The conversation text then goes to their provider and the page says so. Spec: `docs/specs/2026-12-08-cloud-llm-design.md`.
- The developer's cloud key costs real money. Never run tests, browser checks or measurements on it without asking first, with a rough number of calls. Use a local stand-in for the cloud instead (2026-12-30: about 1,200 calls, mostly tests, went to the real key and it hit its monthly spending cap).
- The server binds to `127.0.0.1` only, never `0.0.0.0`.
- No romaji anywhere in tutor output or the UI, except the app's own name. UI text is English; tutor replies are Japanese at the chosen JLPT level (N5–N1).
- Never put model output or user text into the page as HTML without escaping it.
- Errors shown to the learner are plain English and say what to do (see `llm.py`).
- No personal data (emails etc.) in committed files.
- Tests never call the real Ollama or the network; use `httpx.MockTransport`.
- Never weaken, skip, or delete existing tests to make something pass.
- Research online first when a task depends on what's current (a model, library, tool, version, price or limit) and write down the sources in the decision doc or commit message. Never pick from memory alone.

## Lessons
- A browser check that reads the page right after load races async writes: wait for the text, then assert (PR #53, avatar credit).
- Timing is a report, not a pass/fail check (decision 0004). Still look at it: a big jump after a change means our code got slower.
