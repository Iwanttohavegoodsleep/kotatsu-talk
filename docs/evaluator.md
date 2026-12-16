# Evaluator profile: japanese-tutor

How an evaluator runs and looks at this project (work type: `web`).
Judge the work against the spec's scenarios in `docs/specs/`, then run:

```bash
uv run pytest -v && node --test web/*.test.js
```

## For this project

- Start what the page needs (on the developer's PC; the VPS has none of these):
  `ollama serve` (model `qwen3.5:9b`), VOICEVOX on `127.0.0.1:50021`
  (`~/opt/voicevox_engine/run --host 127.0.0.1 --port 50021`), then the app with
  `uv run japanese-tutor` (http://127.0.0.1:8000; it never exits, run it in the background).
  Check: `curl http://127.0.0.1:8000/api/health`.
- Changed `web/`: run `uv run python experiments/browser_check.py` and read its PASS/FAIL lines
  and the final `N/N checks passed`. It drives the page with a fake mic, 10 spoken turns,
  and the failure cases. If only timing checks fail while the GPU is busy, rerun once and
  report both runs.
- Changed the prompt, model or reply cleanup: `uv run python experiments/model_check.py <model>`
  and compare the score table with the last one in the PR history (no check may drop more
  than 15 points without a reason).
- Look at the spec's flows yourself in the browser too: setup screen, talking, review screen,
  error states. Check the hard rules in AGENTS.md on fallback paths (no romaji, text escaped,
  voice stays local, plain-English errors).
- What only a person can judge (how it sounds and feels) goes in the report as "needs the developer".

Report pass/fail per scenario with the failing step named. A fail loops
back to the builder with those gaps; do not fix the work yourself.
