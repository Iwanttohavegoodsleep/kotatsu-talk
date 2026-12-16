# Mistakes

Wrong turns and what they taught us. Add an entry when something fails in a
way the next person (or agent) could repeat. Keep each entry short:
what happened, why, and the rule it leaves behind.

## Entries

- 2026-12-13 — PR #53's review findings sat 3.5 days unanswered: the PR watcher wasn't running. Rule: PR Bot findings go straight back to the builder as a fix round (workflow, 0001).
- 2026-12-16 — PR #53 auto-merged before the PR Bot reviewed its fix commit: GitHub only waits for required checks, and the bot posts comments. Rule: require a `pr-bot` check once the bot posts one.
