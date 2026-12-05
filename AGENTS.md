# Japanese Tutor: rules for every coding agent

A local, spoken Japanese conversation tutor. Python 3.12 (FastAPI) server + plain-JS page, talking to a local LLM through Ollama.
The developer is learning to code with AI: keep explanations plain and short.

## Where things are
- Spec (the authority): `docs/superpowers/specs/2026-12-05-japanese-tutor-design.md`
- Current plan: `docs/superpowers/plans/2026-12-05-plan-1-text-chat.md`
- Decisions: `docs/decisions/` (e.g. which LLM and why)
- Code: `src/tutor/` (`app.py` server, `prompts.py` tutor prompt, `llm.py` Ollama client, `config.py` settings, `furigana.py`)
- Tests: `tests/`. Page: `web/`. Throwaway experiments: `experiments/`

## Commands
- Tests: `uv run pytest -v` (always through `uv run`, never bare `python`/`pip`)
- Add a library: `uv add <name>` (dev-only: `uv add --dev <name>`)
- Run the app: `uv run japanese-tutor` → http://127.0.0.1:8000 (it never exits; don't run it in a blocking shell)
- Ollama must be running (`ollama serve`) for the app, not for tests.

## How we work
- Do ONE plan task at a time. Stop after its commit and report: files changed, the failing test you saw first, the final test summary, any deviation from the plan and why.
- Tests first: write the test, run it, see it FAIL, then implement until it passes.
- Run the whole suite before every commit. Never commit with failing tests.
- Follow the plan's names and interfaces exactly; later tasks depend on them. If the plan is wrong, make the smallest fix and say so.
- Tests never call the real Ollama or the network; use `httpx.MockTransport`.
- Never push, merge, rebase, or touch other branches unless the developer asks.
- Commit messages: `feat:` / `fix:` / `chore:` / `docs:` / `experiment:` + short summary.

## Hard rules (from the spec)
- Everything local: no paid or cloud APIs; nothing the learner says leaves the computer.
- The server binds to `127.0.0.1` only, never `0.0.0.0`.
- No romaji anywhere in tutor output or the UI. UI text is English; tutor replies are Japanese at the chosen JLPT level (N5–N1).
- Never put model output or user text into the page as HTML without escaping it.
- Errors shown to the learner are plain English and say what to do (see `llm.py`).
- No personal data (emails etc.) in committed files.
