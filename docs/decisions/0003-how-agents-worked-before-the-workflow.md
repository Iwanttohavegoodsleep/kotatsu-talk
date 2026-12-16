# How agents worked on this project before the shared workflow

## Status

Superseded by 0001 (2026-12-16).

## Context and Problem Statement

The project's process changed several times before it moved to the shared
planner–builder–evaluator workflow. This record keeps the earlier steps in one place.

## History

1. 2026-12-05 to 12-08: plans and reviews with the Superpowers skills; one
   agent built each task and opened its PR (PRs #1–#45).
2. PR #4 (2026-12-05): CI runs the tests on every PR.
3. PR #7: research online before choosing models or tools (kept as a hard rule).
4. PR #24: agents watch their own PR with `scripts/watch_pr.sh` until merged.
   The Grok PR bot posted a required `grok-review` check.
5. PR #39 / #48: building work goes to other agents only as Orca workers
   (Mistral Vibe, with trusted folders).
6. PR #46 (2026-12-08): moved off Superpowers to `docs/specs`, `docs/plans`,
   `tasks/` and the `planning-and-task-breakdown` skill.
7. PR #52 (2026-12-11): builders became Muse Ember instead of Mistral Vibe.

## Decision Outcome

Replaced by the shared workflow (0001): Claude plans and writes tests, Muse
Ember builds, Mistral Large 4 (Vibe) evaluates, the Orca PR Bot reviews, GitHub
auto-merges. The rules live in the machine's global CLAUDE.md; `AGENTS.md` keeps
only project facts.

### Consequences

- Dropped: `scripts/watch_pr.sh` watching, the `grok-review` check, agents
  opening their own PRs, Mistral Vibe as builder (it is now the evaluator).
- A gap it closes: PR #53's findings sat unanswered for 3.5 days because the
  watcher was not running.
