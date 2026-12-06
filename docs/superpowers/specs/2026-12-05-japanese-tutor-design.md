# Japanese Tutor: v1 Design

Date: 2026-12-05
Status: approved 2026-12-05

## 1. Intent

A personal Japanese conversation tutor that you **talk to out loud**. You type a
situation ("ordering at a ramen shop", "visiting a friend's house"), an anime
avatar plays a character in that situation, and you hold a spoken conversation
with it in Japanese. When the conversation ends, the tutor reviews what you got
wrong and teaches you the fixes.

**Why:** speaking practice is the hardest part of learning Japanese alone,
because there's no one to talk to. This app gives a solo learner a patient
conversation partner that adjusts to their level.

**Who it's for:** one learner, on their own computer. It's free and open
source: people download it from GitHub and run it themselves. No accounts, no
subscriptions, no hosted server.

**Secondary purpose:** the developer is learning to code with AI on this
project. The build should go in small steps that each produce something
working and understandable.

## 2. Goals (v1)

1. **Scenario box.** The learner types any situation in free text. Leaving it
   empty means free chat (no situation).
2. **Avatar.** A 3D anime-style avatar (VRM format) plays the tutor. The app
   ships with at least one default avatar. The learner can load their own
   `.vrm` file.
3. **Lip sync.** The avatar's mouth moves in time with the tutor's speech.
4. **Voice conversation.** The learner holds a button (or the space bar) to
   speak. The tutor replies with Japanese speech.
5. **"What I heard."** Each learner turn is shown as text, so the learner can
   see whether they were understood (pronunciation check #1).
6. **Tutor subtitles.** Each tutor reply is shown as Japanese text with
   furigana over the kanji, plus a "show English" toggle per reply. No romaji
   (it becomes a crutch).
7. **Level picker.** The learner chooses their JLPT level (N5–N1). The tutor
   keeps its Japanese at that level.
8. **Tutor behavior during the conversation:**
   - stays in character for the scenario
   - speaks Japanese at the chosen level
   - switches to English when the learner asks or is clearly stuck
   - corrects mistakes by naturally repeating the correct form (recasting),
     **without** stopping to lecture
9. **Review afterwards.** When the learner ends the conversation, the tutor
   lists what went wrong, gives the correct version, and explains why in
   English. It also suggests a few useful phrases for that scenario.
10. **Setup script (Linux).** One terminal command that:
   - detects GPU, VRAM and RAM
   - recommends a model tier (Light / Standard / High) and explains why
   - lets the user accept the recommendation, pick another tier, or choose
     each model (Custom)
   - installs Python dependencies, the chosen models and the voice engine
   - prints how to start the app

## 3. Non-goals (v1): planned for later versions

| Version | Feature |
|---|---|
| v2 | Structured lessons |
| v3 | Pitch-accent graph (learner's pitch vs. the tutor's) + vowel/consonant length check (おばさん vs おばあさん) |
| v4 | Placement test + memory of the learner's mistakes across sessions |
| later, optional setting | Individual sound checking (e.g. つ vs す) |
| later | Windows and Mac support, automatic detection of when the learner stops speaking, desktop-app packaging |

v1 should not block these. In particular, the Python backend must be able to
handle audio analysis later (v3).

## 4. Anti-goals: things that would make v1 a failure even if it works

- **Requires a paid or cloud API.** Everything must run locally with
  open-source models.
- **Sends the learner's voice or conversations off their computer.**
- **Lectures mid-conversation.** Corrections during the conversation must be
  light. Explanations belong in the review.
- **Gives false-confidence pronunciation grades.** v1 only shows what it heard.
  No accent scores.
- **The conversation feels sluggish.** If replies regularly take too long, the
  "real person" feeling is lost. (Target: the tutor starts speaking within
  roughly 3 seconds of the learner releasing the button on the Standard tier.
  This is a goal to measure against, not a hard guarantee.)

## 5. Constraints

- **Open-source models only**, running locally.
- **Linux only** for v1.
- **Developer's machine:** NVIDIA RTX 3050 (8 GB VRAM), 16 GB RAM, Ollama
  already installed, Python 3.14, Node 22. The Standard tier must run well on
  this machine. Hardware split (decided 2026-12-06): the tutor LLM gets the
  8 GB of VRAM; speech-to-text and TTS run on the CPU (Ryzen 5 5600X).
- **Licensing:** the project is public on GitHub, so every bundled asset must
  allow redistribution.
  - VOICEVOX voices each have their own terms (usually "credit the voice").
    List the credits in the README and in the app.
  - The default avatar must have a license that allows redistribution.
  - Live2D is avoided because its SDK license is awkward for a free
    open-source app.

## 6. Approaches considered

| | Approach | Trade-off |
|---|---|---|
| **A ✅ chosen** | **Python backend + web page.** A local Python server runs the models. The browser shows the avatar and handles the microphone. | Full GPU use and the whole Python speech ecosystem. Supports v3 audio analysis. Users must install Python and models (handled by the setup script). |
| B | Everything in the browser (WebGPU models) | Nothing to install, but browser models are smaller and slower, Japanese quality suffers most, and the v3 pitch analysis would be very hard. |
| C | Desktop app | Feels polished, but packaging AI models is a lot of work and makes debugging harder. Not a dead end: A can be wrapped into a desktop app later. |

**Why A:** it is the only option that gives good Japanese quality on modest
hardware and leaves room for v3's audio analysis.

## 7. Decided parts of the how

### Pipeline
```
🎤 hold-to-talk → [speech-to-text] → text → [tutor LLM] → reply text → [TTS] → 🔊 + 👄 avatar lip sync
```

| Piece | Choice | Notes |
|---|---|---|
| Backend | Python, local web server | Serves the web page and talks to the models |
| Speech-to-text | ReazonSpeech (k2 zipformer, via sherpa-onnx) **on the CPU** | Chosen 2026-12-06 by a speech spike: ~0.1 s per utterance on the CPU, as accurate as Whisper large-v3-turbo on the developer's beginner voice, keeps learner mistakes (を for に). Fallback: Whisper large-v3-turbo on the GPU (~0.4 s, but squeezes the LLM). Whisper on the CPU (~5 s) is too slow. See `experiments/results/2026-12-06-speech-spike.md`. |
| Tutor LLM | Local model via Ollama, **on the GPU** | Standard tier on the dev machine: `qwen3.5:9b` (6.4 GB VRAM, thinking off). See `docs/decisions/2026-12-model-choice.md`. |
| Text-to-speech | VOICEVOX engine, running locally **on the CPU** (~0.3–1 s per reply) | Anime-style Japanese voices. Its per-syllable (mora) timing drives lip sync. |
| Avatar | three.js + three-vrm in the browser | Loads `.vrm` files |
| Turn-taking | Hold-to-talk (button or space bar) | Automatic end-of-speech detection is later |

### Conversation flow
1. Learner picks a level, picks or loads an avatar, and types a scenario
   (or leaves it empty for free chat).
2. The tutor opens the conversation in character.
3. Learner holds to talk → "what I heard" text appears → tutor replies in
   speech while the avatar's mouth moves.
4. Learner presses "End conversation" → the review screen shows mistakes,
   corrections, explanations and useful phrases.

### Build order (each step ends with something working)
1. **Model test (throwaway experiment):** compare 2–3 local LLMs for Japanese
   tutoring quality and speed on the dev machine. Pick the Standard tier
   models.
2. **Text chat** with the tutor in the browser (typing only): scenario,
   level and in-character behavior.
3. **Voice out:** tutor replies are spoken with VOICEVOX.
4. **Voice in:** hold-to-talk with speech-to-text and "what I heard."
5. **Review** after the conversation.
6. **Avatar** with lip sync (design: `2026-12-07-avatar-design.md`).
7. **UI:** layout and look of the whole page (added by the developer, 2026-12-07).
8. **Setup script** with hardware detection and tiers.

### Calls made during design (not explicitly decided by the learner)
- The app's interface (buttons, menus, review explanations) is in English.
- A text box stays available next to hold-to-talk, as a fallback when the
  microphone fails and as a help for debugging.
- v1 does not save conversations between sessions. Only settings (level,
  avatar, models) are remembered. Saving history belongs with v4's memory.

## 8. Left to the builder

- Exact models for each tier (decided by the model test)
- Web framework choices (backend framework, whether the frontend uses a
  framework or plain JS)
- UI layout and styling
- Exact wording of the tutor's instructions (prompts)
- Which default VOICEVOX voice and default avatar to ship (license
  permitting), and whether avatar and voice are chosen separately
- Tier thresholds (how much VRAM counts as Light / Standard / High)
- Python version management (some ML libraries may not support Python 3.14
  yet; the setup script may need to create an environment with an older
  version)
- Testing approach, following the project's test-first lessons
