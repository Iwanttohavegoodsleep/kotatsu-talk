# Kotatsu Talk

A local, spoken Japanese conversation tutor. You pick a JLPT level, type a
scenario (or leave it empty for free chat), and hold a conversation with an
in-character Japanese tutor running on your own computer. Tutor replies show
furigana over the kanji and a "Show English" toggle. By default everything runs
locally and nothing you say leaves your machine. You can optionally switch the
tutor's brain to a cloud LLM with your own API key (see "Cloud LLM (optional)").

## Requirements

- Linux
- [Ollama](https://ollama.com) installed and running (`ollama serve`)
- [VOICEVOX ENGINE](https://github.com/VOICEVOX/voicevox_engine/releases) (CPU build, see below)
- [uv](https://docs.astral.sh/uv/) (manages the pinned Python 3.12)
- Node 22 (only to run the JavaScript tests)

## Setup

```bash
ollama pull qwen3.5:9b   # the default tutor model (6.6 GB)
uv sync

# VOICEVOX ENGINE (the voice), CPU build: download the linux-cpu-x64 .7z.001
# file from the GitHub releases page linked above, unpack it somewhere
# permanent outside the project (e.g. ~/opt/voicevox_engine; not /tmp, which
# is wiped on reboot), then run:
#   ./run --host 127.0.0.1 --port 50021
# Keep it running while you use the app.

uv run japanese-tutor-models   # the speech-to-text model (~700 MB download, ~150 MB kept; once, into ~/.cache/japanese-tutor/)
```

## Run

```bash
uv run japanese-tutor
```

Then open http://127.0.0.1:8000 (the server binds to localhost only). The setup screen checks VOICEVOX and Ollama and offers **Start voice** / **Start local model** buttons when one is off but installed; a service the app starts itself stops again when the app exits, and one that was already running is left alone.

The tutor model stays loaded on the GPU (~6.4 GB) while Ollama runs, so replies stay fast after a pause. To free the GPU when you're done (e.g. before a game): `ollama stop qwen3.5:9b`.

The tutor is shown as an avatar that moves its mouth while speaking and shows a mood with each reply. On a slower computer, set **Avatar: Off** on the setup screen: nothing is drawn or loaded then.

**Optional: Mixamo body clips.** The avatar's body animations come from Mixamo (FBX files the developer downloaded, kept outside git because Adobe's licence forbids passing the raw files on). Put them in `~/.local/share/japanese-tutor/mixamo/` (or set `TUTOR_MIXAMO_DIR`) and the app serves them at `/mixamo/<name>.fbx` (with a list of what exists at `/mixamo/`). Without that folder, the CC0 clips in `web/motions/` are used instead, exactly as before. One missing Mixamo clip falls back to the CC0 clip for that role only; nothing breaks and no error is shown.

To use your own avatar, choose **Avatar model → Load .vrm…** on the setup screen and pick a `.vrm` file (VRoid Studio and most VTuber tools export it; up to 100 MB). It stays in this browser only and is used every time until you pick **Default** again. A plain `.glb` won't work: it needs to be a `.vrm`.

The page check (`uv run python experiments/browser_check.py`) also needs the test avatars once: `uv run python experiments/fetch_test_avatars.py`.

## Cloud LLM (optional)

The setup screen has a **Local / Cloud** choice. Without a cloud key, the app uses Local (Ollama on your PC). Once you set up a key, it starts on Cloud. Cloud sends the tutor's thinking to an LLM provider you pick, with your own API key, which helps on a computer without a strong GPU.

**What is sent:** in Cloud mode, the *text* of the conversation (your transcribed words, the tutor prompt, your level and scenario) goes to your provider. **Your voice never leaves the computer**: speech-to-text and the tutor's voice stay local. While Cloud is on, the page shows which host gets the text. Nothing is sent to a provider unless you set up a key. With a key, every page load starts on Cloud; choose **Local** to keep the text on your computer.

**The easy way (Google Gemini):** run `./start-cloud.sh`. It asks for your key once, saves it outside the project and starts the app.

**By hand:** set three environment variables before starting the app. Any provider with an OpenAI-style chat API works. Example with a free Google Gemini key (create one in [Google AI Studio](https://aistudio.google.com/apikey)):

```bash
export TUTOR_CLOUD_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"
export TUTOR_CLOUD_API_KEY="your-key-here"
export TUTOR_CLOUD_MODEL="gemini-3.6-flash"   # check the current model names in AI Studio
uv run japanese-tutor
```

Other providers, same three variables:

| Provider | `TUTOR_CLOUD_BASE_URL` | `TUTOR_CLOUD_MODEL` (example) | Key from |
|---|---|---|---|
| Google Gemini | `https://generativelanguage.googleapis.com/v1beta/openai/` | `gemini-3.6-flash` | [AI Studio](https://aistudio.google.com/apikey) (free tier) |
| OpenAI (ChatGPT models) | `https://api.openai.com/v1` (the default) | a chat model listed on [OpenAI's models page](https://platform.openai.com/docs/models) | [platform.openai.com](https://platform.openai.com/api-keys) (paid API; a ChatGPT Plus subscription gives no API key) |
| OpenRouter (many models, one key) | `https://openrouter.ai/api/v1` | the model's id on [openrouter.ai/models](https://openrouter.ai/models), e.g. `provider/model-name` | [openrouter.ai/keys](https://openrouter.ai/keys) |

Then pick **Cloud** on the setup screen. The key stays in that environment variable: it is never sent to the page, written to disk or logged. Don't commit it or paste it into the page.

Good to know:
- **Speed is best effort.** The ~3 s reply target is for Local; a cloud reply depends on the provider and your internet.
- **Free tiers have limits and terms.** Free keys can hit rate limits, and some providers (Gemini's free tier included) may use what you send to improve their models. Read your provider's terms.
- If Cloud isn't set up, the Cloud choice says so; Local keeps working either way.

## Tests

```bash
uv run pytest          # Python API tests (no Ollama needed)
node --test web/*.test.js   # JavaScript ruby-rendering tests
```

## Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `TUTOR_OLLAMA_URL` | `http://127.0.0.1:11434` | Where Ollama is listening |
| `TUTOR_MODEL` | `qwen3.5:9b` | The tutor model (`ollama pull <name>` first) |
| `TUTOR_LLM_TIMEOUT` | `180` | Seconds to wait for a tutor reply (the first one also waits for the model to load) |
| `TUTOR_REVIEW_TIMEOUT` | `120` | Seconds to wait for the end-of-conversation review |
| `TUTOR_MOOD_TIMEOUT` | `5` | Seconds to wait for the avatar mood call (a failed mood call just shows a neutral face) |
| `TUTOR_ROLE_TIMEOUT` | `5` | Seconds to wait for the role-name call (a failed role call just shows "Tutor") |
| `TUTOR_VOICEVOX_URL` | `http://127.0.0.1:50021` | Where the VOICEVOX engine is listening |
| `TUTOR_VOICEVOX_DIR` | `~/opt/voicevox_engine` | Where VOICEVOX ENGINE lives (the folder with the `run` file); the setup screen's Start voice button launches it from here |
| `TUTOR_VOICE` | `2` | VOICEVOX speaker ID (default: 四国めたん ノーマル) |
| `TUTOR_VOICE_TIMEOUT` | `30` | Seconds to wait for the voice engine |
| `TUTOR_CLOUD_BASE_URL` | `https://api.openai.com/v1` | Cloud mode only: your provider's OpenAI-style API address |
| `TUTOR_CLOUD_API_KEY` | (none) | Cloud mode only: your API key. Unset = Cloud is unavailable |
| `TUTOR_CLOUD_MODEL` | (none) | Cloud mode only: the model name at your provider (required with a key) |
| `TUTOR_ASR_MODEL_DIR` | `~/.cache/japanese-tutor/sherpa-onnx-zipformer-ja-reazonspeech-2024-08-01` | Where the speech-to-text model lives (filled by `uv run japanese-tutor-models`) |
| `TUTOR_MIXAMO_DIR` | `~/.local/share/japanese-tutor/mixamo` | Optional: folder with the developer's Mixamo FBX clips (never committed). Missing = the CC0 clips in `web/motions/` are used |

Other voices are listed by `curl http://127.0.0.1:50021/speakers` (each style has an `id`); use your `TUTOR_VOICEVOX_URL` instead of `http://127.0.0.1:50021` if you changed it. Check that character's terms and credit before switching.

## Credits

- Voice: VOICEVOX:四国めたん (speaker 2, ノーマル; see `docs/decisions/2026-12-voice-choice.md` for the terms)
- Speech-to-text: [ReazonSpeech k2 zipformer](https://huggingface.co/reazon-research/reazonspeech-k2-v2) (Apache-2.0), run locally with [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) on the CPU
- Default avatar: "schoolgirly" by mug (VRoid Hub license: redistribution and commercial use allowed, credit required, changing the file not allowed; see `docs/decisions/2026-12-avatar-choice.md`)
- Avatar motions: 17 `.vrma` clips from 長生万屋's free pack (BOOTH 9262554, CC0), in `web/motions/` (see its README for the name map); used as the fallback when the optional Mixamo FBX clips (the developer's own downloads, not in git) are absent
- 3D: [three.js](https://threejs.org/) 0.187.0, [@pixiv/three-vrm](https://github.com/pixiv/three-vrm) 3.6.1 and [@pixiv/three-vrm-animation](https://github.com/pixiv/three-vrm) 3.6.1 (all MIT), vendored in `web/vendor/`; FBXLoader and its dependencies (fflate, NURBSCurve) from three.js r187 (MIT), same folder
- Scene pictures: backgrounds by Uncle Mugen (mugenjohncel), [Lemma Soft forums](https://lemmasoft.renai.us/forums/viewtopic.php?f=52&t=17302) (free for any use; the Cafe Memoria pictures allow only scaling, cropping, colour changes and filters; see `docs/decisions/2026-12-scene-pictures.md`)
