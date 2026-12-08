# Japanese Tutor: rules for every coding agent

A local, spoken Japanese conversation tutor. Python 3.12 (FastAPI) server + plain-JS page, talking to a local LLM through Ollama.
The developer is learning to code with AI: keep explanations plain and short.

## Where things are
- Spec (the authority): `docs/specs/2026-12-05-japanese-tutor-design.md`
- Current plan: `tasks/plan.md` (Plan 7, cloud LLM option; Plan 6 is parked in `docs/plans/`). Its checklist and notes: `tasks/todo.md`.
- Finished plans: `docs/plans/`. Design docs: `docs/specs/` (new specs and spec deltas go here as `<date>-<name>-design.md`, not `SPEC.md` or `spec/`).
- Decisions: `docs/decisions/` (e.g. which LLM and why)
- Code: `src/tutor/` (`app.py` server, `prompts.py` tutor prompt, `llm.py` Ollama client, `config.py` settings, `furigana.py`)
- Tests: `tests/`. Page: `web/`. Throwaway experiments: `experiments/`. Agent helpers: `scripts/` (e.g. `watch_pr.sh`)

## Commands
- Tests: `uv run pytest -v` (always through `uv run`, never bare `python`/`pip`)
- Add a library: `uv add <name>` (dev-only: `uv add --dev <name>`)
- Run the app: `uv run japanese-tutor` → http://127.0.0.1:8000 (it never exits; don't run it in a blocking shell)
- Ollama must be running (`ollama serve`) with the tutor model pulled (`ollama pull qwen3.5:9b`) for the app, not for tests.
- Score a model or prompt change: `uv run python experiments/model_check.py [--label NAME] MODEL` (needs Ollama).
- Check the page end to end: `uv run python experiments/browser_check.py` (needs the app, Ollama and VOICEVOX).

## How we work
- A new plan: write it with the `planning-and-task-breakdown` skill into `tasks/plan.md` + `tasks/todo.md`. First move the finished plan to `docs/plans/<date>-plan-<N>-<name>.md` and start a fresh `tasks/todo.md` (carry over open items). Never overwrite a plan with unticked tasks.
- Do ONE plan task at a time. Stop after its commit and report: files changed, the failing test you saw first, the final test summary, any deviation from the plan and why.
- Tests first: write the test, run it, see it FAIL, then implement until it passes.
- Run the whole suite before every commit. Never commit with failing tests.
- Research online first when a task depends on what's current: choosing a model, library, tool or version, or checking prices and limits. Your built-in knowledge is months old and small models improve every few months. Write down what you searched and the sources (in the decision doc or PR). Never pick from memory alone.
- Follow the plan's names and interfaces exactly; later tasks depend on them. If the plan is wrong, make the smallest fix and say so.
- Tests never call the real Ollama or the network; use `httpx.MockTransport`.
- Work only on your own task branch. You may push it and open its pull request into `master` (`gh pr create`). Never merge, rebase, force-push, or touch other branches.
- Commit messages: `feat:` / `fix:` / `chore:` / `docs:` / `experiment:` + short summary.
- Handing building work to another agent (e.g. Mistral Vibe): always start it as an Orca worker, never a plain `vibe` command or a non-Orca subagent. Example: `orca orchestration worker-start --environment local --agent mistral-vibe --spec-file <brief> --worktree <selector>`. The agent id is `mistral-vibe` (`orca agent installed` lists them). Orca wakes you when it reports with `worker_done`; don't poll it. Vibe only starts in a folder listed (or with a parent listed) in `~/.vibe/trusted_folders.toml`; otherwise it waits on a "Trust this folder?" screen only a person can answer. This repo and `~/orca/workspaces/japanese-tutor/` (all Orca worktrees) are listed; on a new machine, add them before starting a worker. Briefs and worker reports go in `tasks/briefs/` (not committed).

## Workflow (every task)
1. Branch from the latest `master` (one task = one branch = one PR).
2. Build the task with tests first; tick its step checkboxes in `tasks/plan.md` as you go.
3. Run everything in "Verify" below, then commit, push the branch and open a PR into `master`. Paste the test output into the PR description.
4. CI must be ✅. The Grok PR bot and Claude review the PR; fix findings on the same branch and push again.
5. **Watch your own PR until it is merged or closed; the developer should not have to tell you a review came in.** Right after opening it, run `scripts/watch_pr.sh <N>` in the background. It wakes you on a new comment or review, a finished check (CI or grok-review), or merge/close. The PR bot may have reviewed before the watcher started: read the PR's comments once when you start. Then:
   - CI red → fix and push.
   - New review → fix every must-fix and should-fix on the same branch, run "Verify" again, push, and reply on the PR saying what changed (commit SHA). Log nits under Notes in `tasks/todo.md`; fix them only if they're small.
   - After every push and your reply comment (reply first, or your own comment wakes the watcher), start the watcher again. Stop only when the PR is merged or closed. If it exits saying `gh` keeps failing, tell the developer.
   - Ask the developer only for what is theirs to decide: scope or trade-offs, a target missed, a feel test.
6. The developer (or the PR bot after its review) merges. Then the branch is deleted.

## Verify (before calling a task done)
- Always: `uv run pytest -v && node --test web/*.test.js`.
- Changed anything in `web/`: run `uv run python experiments/browser_check.py` (app, Ollama and VOICEVOX running; first time: `uv run playwright install chromium-headless-shell`) and paste its output into the PR. It drives the page in headless Chromium with a fake mic, times 10 spoken turns against the spec, and fakes the failure cases (server unreachable, an error from each API, slow reply + End while waiting). It exits 1 if any check fails. Add a check there for anything new you build, including its failure case. Only what it can't judge (how it sounds and feels, other browsers) needs the developer.
- Changed the tutor prompt, the model or reply cleanup: run `uv run python experiments/model_check.py <model>` (needs Ollama) and paste the score table into the PR. A check's pass rate must not drop by more than 15 percentage points without a written reason (single replies are noisy).

## Hardware budget (dev machine: RTX 3050 8 GB, Ryzen 5 5600X)
- The tutor LLM gets the GPU. Speech-to-text (ReazonSpeech) and text-to-speech (VOICEVOX) run on the CPU. Don't put anything else on the GPU without measuring: Qwen3.5 9B already fills it, and any squeeze moves part of it to the CPU and slows replies.
- Keep `"think": false` in `llm.py`: thinking models take over a minute per reply, or reply with nothing.
- Speed target (spec): the tutor starts speaking within ~3 s of the learner letting go of the button.

## Hard rules (from the spec)
- Local by default: voice (speech-to-text, text-to-speech) never leaves the computer. A cloud LLM is allowed only as an opt-in the learner turns on with their own key (env var only, never in the page, logs or tests); then the conversation text goes to their provider and the page says so. Spec: `docs/specs/2026-12-08-cloud-llm-design.md`.
- The server binds to `127.0.0.1` only, never `0.0.0.0`.
- No romaji anywhere in tutor output or the UI. UI text is English; tutor replies are Japanese at the chosen JLPT level (N5–N1).
- Never put model output or user text into the page as HTML without escaping it.
- Errors shown to the learner are plain English and say what to do (see `llm.py`).
- No personal data (emails etc.) in committed files.
