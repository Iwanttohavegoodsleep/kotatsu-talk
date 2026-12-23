# 0005: Claude does small jobs, Mistral and Gemini loop on big ones, no PRs

- **Date:** 2026-12-23 · **Decided by:** the developer
- **Context:** the workflow in 0001 had too many agents, files and PR steps for a project this size.
- **Decision:** Claude does a task itself when that is cheap. Bigger jobs go through an Orca loop in their own worktree: Mistral builds, Gemini evaluates, they repeat until PASS, then Claude checks. Work is committed straight to `master`, without PRs. The steps and commands are in `AGENTS.md`.
- **Why:** the same loop ran for about 20 tasks in the developer's portfolio-site. Its lessons are kept: small jobs cost more to hand over than to do, and builders need a clear stopping point.
- **Consequence:** GitHub runs the tests after a push instead of blocking a merge, so a failed run on `master` is fixed first. The required checks on `master` are off; force pushes and deleting the branch are still blocked.
- **Replaces:** 0001.
