# Setup details

The short version is in the [README](../README.md). This page has the parts you only need once, or never.

## Using a cloud model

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

## Environment variables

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

## Mixamo body clips

The avatar's body animations come from Mixamo (FBX files the developer downloaded, kept outside git because Adobe's licence forbids passing the raw files on). Put them in `~/.local/share/japanese-tutor/mixamo/` (or set `TUTOR_MIXAMO_DIR`) and the app serves them at `/mixamo/<name>.fbx` (with a list of what exists at `/mixamo/`). Without that folder, the CC0 clips in `web/motions/` are used instead. One missing Mixamo clip falls back to the CC0 clip for that role only; nothing breaks and no error is shown.

## Freeing the GPU

The tutor model stays loaded (about 6.4 GB) while Ollama runs, so replies stay fast after a pause. Before a game, unload it with `ollama stop qwen3.5:9b`.
