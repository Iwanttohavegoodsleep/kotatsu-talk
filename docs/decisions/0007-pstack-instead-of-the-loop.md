# 0007: pstack instead of the Mistral and Gemini loop

- **Date:** 2026-12-30 · **Decided by:** the developer
- **Context:** in the loop from 0005, handing work between Claude, Mistral and Gemini took too long, and the results were not as good.
- **Decision:** the pstack plugin handles planning, building and review. `AGENTS.md` keeps only the rules that are special to this project.
- **Consequence:** it uses more Claude. Another AI can still help when the developer picks it. Work still goes straight to `master`, without PRs.
- **Replaces:** the loop in 0005. Its rule about no PRs stays.
