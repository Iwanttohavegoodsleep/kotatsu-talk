# Mood call timing (avatar design, approach B)

Date: 2026-12-07 · `experiments/mood_cache_check.py` · qwen3.5:9b, `num_ctx` 8192, `think: false`
Conversation: N5 ramen-shop prompt + 20 turns (~680–700 prompt tokens). Mood call: 81 prompt tokens, JSON schema with 5 moods.

GPU with Qwen loaded, no avatar: **7054 / 8192 MiB** used; `ollama ps`: **12% / 88% CPU/GPU**.

| Round | Tutor reply (cache warm) | Mood call | Tutor reply right after the mood call |
|---|---|---|---|
| 1 | 0.65 s | 0.81 s | 0.53 s |
| 2 | 0.50 s | 0.75 s | 0.54 s |
| 3 | 0.65 s | 0.77 s | 0.99 s |
| 4 | 0.93 s | 0.76 s | 0.55 s |
| 5 | 0.43 s | 0.64 s | 0.66 s |
| **Median** | **0.65 s** | **0.76 s** | **0.55 s** |

Prompt evaluation of the tutor call stayed at 0.16–0.19 s with or without the mood call in between: re-reading the ~700-token conversation is cheap, so the mood call does not slow the next reply.
