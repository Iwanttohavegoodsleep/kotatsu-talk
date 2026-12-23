# Mistakes

History only. New lessons go under "Lessons" in `AGENTS.md`. The rules below are about
the PR Bot and PRs, which are gone (decision 0005), so don't follow them.

## Entries

- 2026-12-13 — PR #53's review findings sat 3.5 days unanswered: the PR watcher wasn't running. Rule: PR Bot findings go straight back to the builder as a fix round (workflow, 0001).
- 2026-12-16 — PR #53 auto-merged before the PR Bot reviewed its fix commit: GitHub only waits for required checks, and the bot posts comments. Rule: require a `pr-bot` check once the bot posts one.
- 2026-12-17 — PR #59 stalled after its merge-fix push (Orca ignores pushes made as the owner's account, so PR Bot never woke), then merged before the user checked it because Claude removed `hold: user check` after the bot's first `ready`. Rule: after each push to an open PR, run the bot's sweep once CI passes; only the user lifts a hold (global CLAUDE.md, dotfiles #7).
