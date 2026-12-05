# Decision: Standard-tier tutor model

Date: 2026-12-06
Status: **Provisional.** The developer doesn't read Japanese yet and asked Claude to pick. Re-check once real chat works (Plan 1, Task 7), ideally with a Japanese speaker.

## What we tested

`uv run python experiments/model_test.py qwen3:8b gemma3:4b qwen2.5:7b`. Five cases each (N5 ramen opening, N5 simple order, N4 particle mistake, N3 ask for English, N2 casual speech in a job interview). Thinking off, temperature 0.7, 8 GB GPU. No candidates were swapped.

| Model | VRAM | First token | Whole reply |
|---|---|---|---|
| qwen3:8b | 5.7 GB | ~0.25 s | 0.8–2.2 s |
| gemma3:4b | 3.0 GB | ~0.13 s | 0.3–0.7 s |
| qwen2.5:7b | 5.0 GB | ~0.15 s | 0.4–1.2 s |

## Chosen: `gemma3:4b`

Why:
- **Memory:** it leaves about 5 GB free for Whisper (Plan 3) and VOICEVOX. qwen3:8b leaves only about 2.3 GB, barely the minimum.
- **Japanese quality** (judged by Claude, not a native speaker): its replies to the simple order, particle mistake and interview cases were the most natural and fit their characters best. qwen3:8b gave one meaningless line (どう して しますか) and misread the friend's-house case. qwen2.5:7b said ラーメン何碗飲みますか ("how many bowls will you drink").
- **Speed:** it was the fastest on every case.

Known risks:
- In the opening case it added romaji and English in brackets, which breaks a hard rule. Watch for this in Task 7. If it keeps happening, strengthen the prompt or switch models.

## Problems every model shared (prompt issues, not model issues)

- None recast the learner's を→に mistake.
- None answered in English when asked (case 4).

Fix later by making the prompt in `src/tutor/prompts.py` stronger, then re-run this test.
