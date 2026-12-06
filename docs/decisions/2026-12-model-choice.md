# Decision: Standard-tier tutor model

Date: 2026-12-06
Status: **Decided (2026-12-06): Qwen3.5 9B (`qwen3.5:9b`).** Chosen by the developer from Claude's scored comparison below. The developer doesn't read Japanese yet; re-check with a Japanese speaker when possible.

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

## Update 2026-12-06: switched to Qwen3.5 9B

### What went wrong with the first pick
The Plan 1 shortlist (qwen3:8b, gemma3:4b, qwen2.5:7b) was written by Claude from memory, without checking what was current. Newer and stronger small models (Qwen3.5, March 2026) were never considered. AGENTS.md now requires online research before choosing a model or tool.

### What was searched
- Nejumi Leaderboard 4 (Japanese, via [Qualiteg, Nov 23 2026](https://journal.qualiteg.com/llm-ranking-2026/)): under 10B, Qwen3.5-4B leads (0.735), then NVIDIA Nemotron Nano 9B v2 Japanese (0.711), LLM-jp 4.1 8B (0.692), Qwen3-Swallow-8B (0.655).
- [Shisa V2.1](https://blog.shisa.ai/posts/shisa-v2.1/) (3B and 8B, Japanese role-play tuned; vendor numbers only).
- 8 GB VRAM guides, e.g. [Small LLMs that fit in 8GB](https://pinggy.io/blog/small_llms_that_fit_in_8gb_memory/), [Ollama qwen3.5:4b](https://ollama.com/library/qwen3.5:4b).
Leaderboards measure knowledge and reasoning, not tutoring, so the choice rests on our own eval (`experiments/model_check.py`).

### Scores with the Task 10 prompt and cleanup (N5, 5 reps, thinking off)
| | gemma3:4b | Shisa V2.1 3B | Qwen3.5 4B | Shisa V2.1 8B | **Qwen3.5 9B** |
|---|---|---|---|---|---|
| 1. Understanding | 58/60 | 41/60 | 36/60 | 45/60 | 52/60 |
| 2. Role | 15/20 | 20/20 | 15/20 | 20/20 | 15/20 |
| 3. No romaji/English, after cleanup | 82/85 | 83/85 | 82/85 | 84/85 | 84/85 (84 before cleanup too) |
| 4. Ends with something to answer | 80/85 | 74/85 | 82/85 | 71/85 | 81/85 |
| Median reply | 0.4 s | 0.4 s | 0.4 s | 0.5 s | 0.5 s |
| VRAM at 8k context | 3.0 GB | 3.4 GB | 3.3 GB | 5.0 GB | 6.4 GB |

Read by hand (the checks are rough): Qwen3.5 9B writes the most natural Japanese with the fewest slips; its ramen "fails" include the clerk's correct 「ご注文は何ですか？」. Qwen3.5 4B understands more than its score says (「あめ、ふっていますね」 is marked as a fail) but makes grammar mistakes (「いるですか」). Shisa 8B often closes the conversation (「お大事に。他に何かありますか？」) and drifts into Kansai dialect. Shisa 3B misreads typed kana (あめ read as 飴 "candy"). gemma3:4b writes romaji outside brackets ("Ramen desu"), which the cleanup can't catch.

Transcripts: `experiments/results/2026-12-06-model-check-*-task10.md`. Task 9 baselines (old prompt): `experiments/results/2026-12-06-model-check-gemma3-4b.md`, `experiments/results/2026-12-06-model-check-shisa-v2.1-llama3.2-3b.md`.

### Why Qwen3.5 9B
- Best Japanese of the candidates, cleanest about romaji, fast (~0.5 s).
- The developer's priority: "that it keeps up the scenario and actually talks properly".
- It fits because speech runs on the CPU: a speech spike (2026-12-06) measured ReazonSpeech (sherpa-onnx zipformer) at ~0.1 s per utterance on the CPU and VOICEVOX at ~0.3–1 s on the CPU, while Whisper large-v3-turbo on the CPU took ~5 s. With Whisper on the GPU instead, the 9B model gets squeezed (41% on CPU, replies ~1.9 s). The voice design records the details.

### Known weaknesses and risks
- **6.4 GB VRAM**: little room left; anything else on the GPU pushes part of the model onto the CPU and slows replies.
- **Thinking must stay off** (`"think": false` in `llm.py`): with thinking on, Qwen3.5 4B took 80 s for one reply, and Shisa 8B returned an empty reply.
- Occasionally writes a whole line in romaji without brackets (once in 85 replies); the cleanup only removes bracketed asides.
- Both earlier models leaked romaji in brackets; `cleanup.py` handles that for all models.
- gemma3:4b often played the learner's role in the Task 9 baseline (doctor: 「先生、」).
