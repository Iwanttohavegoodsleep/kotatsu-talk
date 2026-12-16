# 0004: Reply timing is a report, not a pass/fail check

- **Date:** 2026-12-16 · **Decided by:** the developer
- **Context:** `experiments/browser_check.py` failed PRs when the median voice turn was over 2000 ms or the slowest over 3000 ms. Those numbers were measured on one machine (RTX 3050, qwen3.5:9b). Three runs of an unrelated UI change (cloud setup help) failed only on timing (median 2.2–2.5 s) because of machine load.
- **Decision:** timing is printed as `INFO timing (report only)`, never a failure. Speed depends on each learner's GPU and model; with the best model this GPU can load, the speed is what it is. Still checked: every spoken turn gets a spoken reply, and a failed mood call doesn't delay speech compared with this run's normal turns (slowest normal turn + 1 s).
- **Kept:** the spec's ~3 s goal stays as a goal. Reviewers still look at the printed timing: a big jump after a change means our code got slower.
- **Reverses:** the AGENTS.md lesson "never raise a limit to pass" for timing (there is no limit any more).
