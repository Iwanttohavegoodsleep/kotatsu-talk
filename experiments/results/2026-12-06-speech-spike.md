# Speech spike (2026-12-06)

Question: can speech run on the CPU so the tutor LLM (Qwen3.5 9B, 6.4 GB) keeps the whole 8 GB GPU, and still meet the ~3 s target?
Machine: RTX 3050 8 GB, Ryzen 5 5600X (6 cores), 16 GB RAM. VOICEVOX engine 0.26.2 (CPU build). Scripts: `experiments/speech_spike.py`, `experiments/asr_cpu_spike.py`.

## 1. Whisper large-v3-turbo + Qwen3.5 9B + VOICEVOX (one turn = recognize → reply → speak the reply)
VOICEVOX audio of learner lines as input; tutor at N5, free chat.

| Whisper on | Whisper | LLM | VOICEVOX (reply) | Turn |
|---|---|---|---|---|
| CPU (int8, 6 threads) | ~5.0 s (same for 1–3 s clips) | ~0.5 s | ~0.4–1.2 s | **~6–7 s** ❌ |
| GPU (int8_float16) | ~0.37 s | ~1.9 s (Ollama moved 41% of the LLM to the CPU) | ~0.7–0.9 s | **~2.9–3.3 s** borderline |

Whisper on the GPU can't even load while Qwen3.5 9B is loaded first (CUDA out of memory).

## 2. CPU recognizers on VOICEVOX audio (2 voices × 7 lines)
- **SenseVoice** (int8): unusable for Japanese (頭が痛いです → 「温痛」).
- **ReazonSpeech** (k2 zipformer, int8): 0.04–0.09 s. Without padding it drops the start of longer utterances; with 0.3 s of silence before and after: **14/14 correct**.

## 3. The developer's own voice (a beginner, listen-and-repeat, USB headset)
| # | Copying | ReazonSpeech CPU (0.07–0.23 s) | Whisper turbo CPU (~5 s) |
|---|---|---|---|
| 1 | 雨が降っています | 雨が降ってます ✅ | アメガフューティワス ❌ |
| 2 | 頭が痛いです | 頭痛です 🟡 | 頭ないたいです 🟡 |
| 3 | 東京駅はどこですか | あ東京はどこですか 🟡 | 東京はどこですか? 🟡 |
| 4 | ラーメンを一つください。水もほしいです。 | ラメの一つください水も星です ❌ | ラーメンを一つください。水もほしです。 🟡 |
| 5 | ともだちの家を行きました (を on purpose) | 友達の家を行きました ✅ | 友達の家を行きました。 ✅ |
| 6 | きのう、がっこうで ともだちと あそびました。 | きのう学校で友達と遊びました ✅ | 昨日、学校で友達と遊びました。 ✅ |
| 7 | わたしは すしが すきじゃないです。 | 私はすしが好きじゃないです ✅ | 私は寿司が好きじゃないです。 ✅ |
| 8 | えっと… ラーメンは… おいしい、です。 | えとラーメンはおいしいです ✅ | えっと、ラーメンは美味しいです。 ✅ |

About equally accurate on a beginner's voice; both write what was actually said (ほし, not ほしい), and neither corrected the を mistake.

## Conclusion
Speech-to-text: **ReazonSpeech on the CPU** (pad 0.3 s of silence). Text-to-speech: **VOICEVOX on the CPU**. The LLM keeps the GPU. Estimated turn: ~0.1 + ~0.5 + ~0.7 ≈ **1.3 s** (sum of measured parts, not yet measured end to end). Fallback: Whisper turbo on the GPU with a smaller tutor model. Not yet tested: background noise, other microphones, other voices.
