# Use a planner–builder–evaluator workflow

## Status

Dropped (2026-12-23): too many steps and agents for a project this size. Nothing replaces it.

## Context and Problem Statement

Projects here are built by coding agents from short briefs. One agent doing
everything tends to grade its own work leniently, skip verification, and
lose the thread over long sessions. We need a split that keeps briefs
small, work checkable, and lessons written down.

## Considered Options

- Planner–builder–evaluator split: separate roles on a fixed loop
  (spec → build → evaluate against the spec → fix).
- Single agent end-to-end: one agent plans, builds, and judges its own work.
- No structured workflow: ad-hoc prompts, no spec or eval step.

## Decision Outcome

Chosen option: **planner–builder–evaluator split**, because the builder
cannot quietly lower the bar: the evaluator checks the work against the
spec and the Verify command, and failures loop back with the gaps named.

### Consequences

- Positive: work is checked against a written spec; mistakes and decisions
  are recorded in `docs/mistakes.md` and `docs/logbook.md`.
- Negative: more rounds and more files to keep current; trivial changes
  pay ceremony they do not need — scale the loop to the change.
