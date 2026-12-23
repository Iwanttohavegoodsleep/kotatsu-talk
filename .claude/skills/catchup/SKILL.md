---
name: catchup
description: Use after /clear or at the start of a new session to pick the japanese-tutor work back up cheaply, from tasks/todo.md instead of the old conversation. Also use to save state before /clear ("save status", "update status").
---

# Catchup

Goal: resume with as little reading as possible. **The "Where we are" block at the top of `tasks/todo.md` is the memory.**

## Catching up (after /clear)

1. Read the "Where we are" block: `sed -n '/^## Where we are/,/^## Plan/p' tasks/todo.md`. AGENTS.md is already loaded. Read nothing else yet.
2. Check what is really true now. Run these together:
   - `git status -sb | head -20`, `git log --oneline -5`, `git worktree list`
   - `gh run list --branch master --limit 1` (did the tests pass on the last push?)
   - Only if the block lists an open job: `$ORCA_CLI_COMMAND orchestration worker-list --environment local --run <run id>`
3. If the block and reality disagree, trust reality and correct the block.
4. Tell the user in 5 lines or less: what's done, what's waiting on them, what's running, and the next step. Then wait for their go-ahead.
5. Read other files (specs, plans, code) only when the next task needs them.

**Open job from before the /clear:** take it over with `$ORCA_CLI_COMMAND orchestration run-use --id <run id>`, read what you missed with `$ORCA_CLI_COMMAND orchestration inbox --terminal run:<run id> --limit 10`, then carry on with the loop in AGENTS.md.

## Saving (after every finished step or decision, or when asked)

Update the "Where we are" block in place:

- Overwrite outdated lines. Never add a history log: git has the history.
- **Now:** what just finished or is in progress. **Waiting on you:** questions and things to look at. **Next:** always rewritten. **Open jobs:** task, run id, worktree path, who has it (Mistral or Gemini), round number; "none" if none.
- Keep it under 15 lines. Details go in specs and decisions; point to them.

If the user asked for the save, end with "Saved, safe to /clear."
