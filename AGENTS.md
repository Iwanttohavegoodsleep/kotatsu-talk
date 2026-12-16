# Japanese Tutor

A local, spoken Japanese conversation tutor. Python 3.12 (FastAPI) server + plain-JS page, talking to a local LLM through Ollama.
The developer is learning to code with AI: keep explanations plain and short.
`CLAUDE.md` imports this file. The workflow (who plans, builds, reviews, merges) lives in the machine's global CLAUDE.md, not here.

## Verify

Run this before opening a PR; it must pass:

```bash
uv run pytest -v && node --test web/*.test.js
```

- Changed anything in `web/`: also run `uv run python experiments/browser_check.py` (app, Ollama and VOICEVOX running; first time: `uv run playwright install chromium-headless-shell`) and paste its output into the PR. It drives the page in headless Chromium with a fake mic, runs 10 spoken turns (it prints their timing as a report only: speed depends on the GPU and model, decision 0004), and fakes the failure cases. It exits 1 if any check fails. Add a check there for anything new you build, including its failure case. Only what it can't judge (how it sounds and feels, other browsers) needs the developer.
- Changed the tutor prompt, the model or reply cleanup: run `uv run python experiments/model_check.py <model>` (needs Ollama) and paste the score table into the PR. A check's pass rate must not drop by more than 15 percentage points without a written reason (single replies are noisy).

## Where things are
- Spec (the authority): `docs/specs/2026-12-05-japanese-tutor-design.md`. New specs and spec deltas: `docs/specs/<date>-<name>-design.md` (template: `docs/specs/_template.md`).
- Current plan: `tasks/plan.md` (Plan 7, cloud LLM option; Plan 6 is parked in `docs/plans/`), checklist and notes in `tasks/todo.md`. Finished plans: `docs/plans/<date>-plan-<N>-<name>.md`.
- Decisions: `docs/decisions/` (older records are named `2026-12-<topic>.md`, new ones `NNNN-<topic>.md`). `docs/blueprint.md`: parts and data flow. `docs/logbook.md`: decisions over time. `docs/mistakes.md`: lessons. `docs/evaluator.md`: how to run and judge the work.
- Code: `src/tutor/` (`app.py` server, `prompts.py` tutor prompt, `llm.py` LLM client (Ollama or cloud), `config.py` settings, `furigana.py`). Tests: `tests/`. Page: `web/`. Throwaway experiments: `experiments/`.
- Briefs and worker reports: `tasks/briefs/` (not committed).
- Project skills: `.claude/skills/` (`mockup` before any visual change, `frontend-design` for the look, `web-design-guidelines` to review `web/` before a PR; sources in `SOURCES.md`). Workers without skill support read the `SKILL.md` files directly. This file wins over any skill.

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
- Local by default: voice (speech-to-text, text-to-speech) never leaves the computer. A cloud LLM is allowed only as an opt-in the learner turns on with their own key (env var only, never in the page, logs or tests); then the conversation text goes to their provider and the page says so. Spec: `docs/specs/2026-12-08-cloud-llm-design.md`.
- The server binds to `127.0.0.1` only, never `0.0.0.0`.
- No romaji anywhere in tutor output or the UI. UI text is English; tutor replies are Japanese at the chosen JLPT level (N5–N1).
- Never put model output or user text into the page as HTML without escaping it.
- Errors shown to the learner are plain English and say what to do (see `llm.py`).
- No personal data (emails etc.) in committed files.
- Tests never call the real Ollama or the network; use `httpx.MockTransport`.
- Never weaken, skip, or delete existing tests to make something pass.
- Research online first when a task depends on what's current (a model, library, tool, version, price or limit) and write down the sources in the decision doc or PR. Never pick from memory alone.

## Lessons
- A browser check that reads the page right after load races async writes: wait for the text, then assert (PR #53, avatar credit).
- Timing is a report, not a pass/fail check (decision 0004). Still look at it: a big jump after a change means our code got slower.
