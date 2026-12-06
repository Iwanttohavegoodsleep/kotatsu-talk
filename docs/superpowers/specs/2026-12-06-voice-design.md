# Voice: the tutor speaks, the learner talks (design)

Date: 2026-12-06
Status: approved by the developer 2026-12-06. Build order unchanged: voice → review screen → avatar (spec §7).
Parent spec: `docs/superpowers/specs/2026-12-05-japanese-tutor-design.md` (build steps 3 "Voice out" and 4 "Voice in"; goals 4 and 5)

## 1. Intent and why

The app's main feature is a **spoken** conversation. Today the learner can only type. This design adds:

- **Voice out:** every tutor reply is spoken aloud in Japanese.
- **Voice in:** the learner holds a button (or the space bar), speaks, and lets go. The app shows **"What I heard"** and sends it to the tutor as the learner's turn.

**What matters most to the developer:** "that it keeps up the scenario and actually talks properly." So the tutor LLM keeps the whole GPU (Qwen3.5 9B), and speech must fit around it on the CPU.

**Who uses it first:** the developer, a **complete beginner** who doesn't know Japanese yet. They copy what they hear. So hearing the tutor clearly (and again, and slower) matters as much as being understood.

## 2. Goals, non-goals, anti-goals

**Goals**
1. Tutor replies are spoken with VOICEVOX, automatically, as soon as they arrive (including the opening line).
2. Each tutor reply has a **Replay** button.
3. A **speech speed** setting (Slow / Normal), remembered like the level. Default: **Slow** at N5–N4, **Normal** at N3–N1, until the learner changes it.
4. Hold-to-talk: a **Hold to talk** button (mouse/touch) and the **space bar** (only when the cursor is not in a text field).
5. After letting go, "What I heard" shows the recognized text, and the turn is sent to the tutor automatically (as the spec's flow says).
6. If nothing was recognized: "I didn't catch that. Hold the button and try again." Nothing is sent.
7. The typing box stays, as the fallback (spec §7 calls).
8. Turn time (letting go → tutor starts speaking) is around **1.5 s** (median) on the dev machine, and the slowest of 10 measured turns (short and long replies) is under the spec's ~3 s target. It is measured, not just estimated.

**Non-goals (later steps or versions)**
- Avatar and lip sync (build step 6). But keep VOICEVOX's timing data reachable (see §6.2), because lip sync needs it.
- Automatic end-of-speech detection (spec: later).
- Choosing a voice per scenario or character. One voice for now (a setting later is fine).
- Streaming (speaking the first sentence while the rest is generated). Not needed at ~1.5 s; revisit if the measured turn time is over 3 s.
- Pronunciation scores (spec anti-goal: no false-confidence grades).
- The setup script (build step 8). For now the learner downloads VOICEVOX and the speech model by following the README.

**Anti-goals (would be a failure even if it works)**
- The learner's voice or audio leaves the computer, or is saved to disk. Audio lives in memory for one request only.
- "What I heard" quietly corrects the learner. It must show what the recognizer heard (the spike showed ReazonSpeech keeps mistakes like を for に).
- The page freezes or talks over itself: a new tutor reply, End, or Start must stop any audio that is playing; recording must not start while the tutor is still waiting for a reply.
- A voice problem breaks typing. If VOICEVOX or the microphone fails, the text chat still works, with a plain-English message saying what to do.

## 3. Constraints

- Everything local, `127.0.0.1` only (AGENTS.md hard rules). VOICEVOX runs at `http://127.0.0.1:50021`.
- **Hardware budget** (AGENTS.md, spec §5): the LLM keeps the GPU. Speech-to-text (ReazonSpeech) and VOICEVOX run on the **CPU**.
- No romaji in the UI or in tutor output. UI text in English.
- Learner text and recognized text go into the page only with `textContent` (never as HTML).
- Errors are plain English and say what to do.
- Tests never call real VOICEVOX, the real recognizer or the network (fakes, `httpx.MockTransport`, dependency overrides).
- **Licensing** (the project is public):
  - VOICEVOX engine: LGPL-3.0 (dual-licensed). We **don't ship it**; the learner downloads it. We only call its HTTP API.
  - VOICEVOX voices: each character has its own terms; most allow use with a credit line `VOICEVOX:<character name>` shown somewhere in the app. The chosen voice's terms must be checked on its official page and recorded (§7).
  - ReazonSpeech k2 models: Apache-2.0 (model card). We don't ship the model file; it's downloaded.

## 4. Approaches considered

Measured in the speech spike (`experiments/results/2026-12-06-speech-spike.md`).

| | Approach | Turn time | Trade-off |
|---|---|---|---|
| A | Whisper large-v3-turbo on the **CPU**, LLM on the GPU | ~6–7 s | Whisper on the CPU takes ~5 s per utterance. Too slow. |
| B | Whisper on the **GPU**, LLM squeezed | ~3 s | Whisper ~0.4 s, but Ollama moves ~41% of Qwen3.5 9B to the CPU (replies ~1.9 s). Or use a weaker 4B tutor. Hurts what matters most. |
| **A' ✅ chosen** | **ReazonSpeech on the CPU** (sherpa-onnx), VOICEVOX on the CPU, LLM keeps the GPU | **~1.3 s (sum of measured parts)** | ~0.1 s per utterance; as accurate as Whisper on the developer's beginner voice; keeps mistakes. Needs ~0.3 s of silence padding. Less tested on noise and other voices. |

Chosen by the developer after the spike ("go ahead"). Whisper on the GPU (B) is the documented fallback if ReazonSpeech fails in real use. SenseVoice was tested and produced garbage for Japanese.

## 5. How it works (decided)

### 5.1 Flow of one spoken turn

```
hold button/space → browser records mic (16 kHz mono)
release → POST /api/transcribe (WAV) → ReazonSpeech (CPU) → {"text": "..."}
  empty text → "I didn't catch that…" (nothing sent)
  else → show "What I heard: …" → POST /api/chat (as today)
reply arrives → show it (furigana, Show English, Replay) → POST /api/speak → play the audio
```

Typed turns use the same path from `/api/chat` on (they get spoken replies too).

### 5.2 Server (Python, `src/tutor/`)

- **`/api/speak`** `{"text": str, "speed": "slow" | "normal"}` → `audio/wav`.
  - Calls VOICEVOX `POST /audio_query` then `POST /synthesis` on `127.0.0.1:50021`.
  - Speed: Slow = `speedScale` 0.85, Normal = 1.0 (0.85 is what the listen-and-repeat test used; tune by ear).
  - Voice: one speaker ID from settings (`TUTOR_VOICE`, default chosen in §7).
  - VOICEVOX not reachable → 503 with a plain message: "Can't reach the voice engine at http://127.0.0.1:50021. Start VOICEVOX (see README)."
  - A small client module (like `llm.py`) wraps VOICEVOX, with a fake transport in tests.
- **`/api/transcribe`**: body is a WAV file (16 kHz, mono, 16-bit), max ~30 s. Returns `{"text": str}`.
  - Pads 0.3 s of silence before and after (the spike showed ReazonSpeech drops the start without it).
  - Runs ReazonSpeech (sherpa-onnx `OfflineRecognizer.from_transducer`, int8, 6 threads) in a worker thread so the server stays responsive.
  - The recognizer is loaded once (lazily, like `get_llm`) and is replaceable in tests via a dependency.
  - Model files missing → 503: "The speech model isn't downloaded yet. Run: <command> (see README)."
  - Wrong format or too long → 422 with a plain message.
  - Audio is never written to disk or logged.
- **Settings** (`config.py`, env vars like today): VOICEVOX URL, voice speaker ID, speech model folder (default in the user's cache folder, e.g. `~/.cache/japanese-tutor/`).
- **Model download:** a small command (e.g. `uv run japanese-tutor-models`) downloads and unpacks the ReazonSpeech int8 model from the sherpa-onnx release into that folder. Documented in README. (The setup script, build step 8, will call it later.)
- New dependencies: `sherpa-onnx`, `numpy` (via `uv add`).

### 5.3 Page (`web/`)

- **Hold to talk** button next to the text box, plus the space bar when focus is not in a text field. While held: a clear "Recording…" state. Released after under ~0.3 s: ignored (treated as a mis-click).
- Recording: `getUserMedia` + Web Audio, captured as 16 kHz mono PCM and encoded to WAV **in the browser** (so the server needs no audio decoder). The WAV encoder is a pure module with `node --test` tests.
- Microphone permission denied or no mic: a plain message ("The app can't use your microphone. Allow microphone access in the browser, or type instead.") and the text box keeps working.
- Playback: one audio player for the page. A new reply, Replay, End or Start stops whatever is playing. Replay re-uses the audio already fetched (no new VOICEVOX call).
- **Speed** select (Slow / Normal) on the setup view, saved in `localStorage` like the level.
- **Credit line** for the voice (e.g. "Voice: VOICEVOX:<name>") in a small footer.
- Talk and Send are disabled from the moment Talk is released until the tutor's reply arrives or fails (this covers the transcription wait too, so two turns can't overlap).
- *(From the PR review)* When the tutor helps in English (the prompt allows it when the learner is stuck), only the sentences containing Japanese are spoken; the English is shown but not read by the Japanese voice.
- *(From the PR review)* Until the learner picks a speed, the speed follows the level: changing N5 → N3 on the setup view switches Slow → Normal.
- *(Builder's call, from the design review)* Pressing Talk while a reply is **playing** stops the audio, then records. A beginner shouldn't have to sit through a slow reply, and the speakers must not feed the tutor's voice into the microphone.
- *(Builder's call)* Record at the browser's own sample rate and downsample to 16 kHz in the pure WAV module (forcing a 16 kHz audio context fails in some browsers, e.g. Firefox). Tested with `node --test` at 48 kHz and 44.1 kHz (non-whole ratio).
- *(Builder's call)* If `/api/chat` fails after a spoken turn, put the recognized text into the text box (as typed turns do today), so the learner can resend without speaking again. Stale replies from an old conversation are still dropped (existing `chat-state.js`).
- If `/api/speak` fails, the reply text still shows, with the error message; the conversation continues.

## 6. Interfaces later steps rely on

1. `/api/transcribe` and `/api/speak` as above.
2. VOICEVOX's `audio_query` result contains per-mora timing. Keep the code that fetches it separate from synthesis, so lip sync (build step 6) can return timing data alongside the audio without a redesign.
3. The recognizer sits behind one small function ("WAV bytes in → text out"), so Whisper on the GPU can replace it if ReazonSpeech proves unreliable.

## 7. Left to the builder (plan)

- **Default voice:** pick one VOICEVOX character whose official terms allow use in a free, public, open-source app with a credit line; prefer a calm, clear voice for a beginner (candidates heard in the spike: 青山龍星 (male, used for the listen-and-repeat prompts), 四国めたん, ずんだもん). Record the choice, its terms link and the credit text in `docs/decisions/` (research first, per AGENTS.md).
- Exact UI layout and styling of the talk button and speed select (keep the current simple style).
- The model download command's name and exact folder.
- How VOICEVOX is started for development (README: download the CPU build, run `./run --host 127.0.0.1`).

## 8. How we'll know it works

- Unit tests: VOICEVOX client (fake transport), `/api/speak` and `/api/transcribe` (fake engine/recognizer: padding applied, empty result, errors, size limits), WAV encoder (node), page state for recording/playing where it's pure logic.
- `experiments/model_check.py` is unaffected (no prompt change).
- **End-to-end timing on the dev machine:** measure letting go → audio starts for 10 spoken turns (short and long replies); report each, the median and the slowest in the PR. Target median ~1.5 s; slowest must be under 3 s.
- **Real browser check** (AGENTS.md "Verify", `web/` changes; the developer's browser, plus Firefox if available): hold-to-talk with the real mic, Replay, Slow/Normal, typing still works, VOICEVOX stopped (message shown, text still works), mic permission denied, End while the tutor is speaking.

## Sources

- Speech spike results: `experiments/results/2026-12-06-speech-spike.md`
- [VOICEVOX ENGINE (GitHub)](https://github.com/VOICEVOX/voicevox_engine); character terms and credit format: [VOICEVOX commercial use and credit guide](https://re-birth-ai.com/voicevox-commercial-use-credit-guide/), [VOICEVOX wiki](https://wikiwiki.jp/voicevox/%E6%9D%B1%E5%8C%97%E3%81%8D%E3%82%8A%E3%81%9F%E3%82%93)
- [ReazonSpeech k2 v2 model card (Apache-2.0)](https://huggingface.co/reazon-research/reazonspeech-k2-v2), [ReazonSpeech (GitHub)](https://github.com/reazon-research/ReazonSpeech)
- [Three Japanese ASR models compared](https://note.com/takfuj/n/n95313fe51ed3?hl=en), [VOICEVOX ENGINE CPU speed](https://note.com/techiroha/n/n254f4e34d4da?hl=en)
