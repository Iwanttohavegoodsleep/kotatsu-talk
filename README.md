# Japanese Tutor

A local, spoken Japanese conversation tutor. You pick a JLPT level, type a
scenario (or leave it empty for free chat), and hold a conversation with an
in-character Japanese tutor running on your own computer. Tutor replies show
furigana over the kanji and a "Show English" toggle. Everything runs locally;
nothing you say leaves your machine.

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

Then open http://127.0.0.1:8000 (the server binds to localhost only).

The tutor model stays loaded on the GPU (~6.4 GB) while Ollama runs, so replies stay fast after a pause. To free the GPU when you're done (e.g. before a game): `ollama stop qwen3.5:9b`.

The tutor is shown as an avatar that moves its mouth while speaking and shows a mood with each reply. On a slower computer, set **Avatar: Off** on the setup screen: nothing is drawn or loaded then.

To use your own avatar, choose **Avatar model → Load .vrm…** on the setup screen and pick a `.vrm` file (VRoid Studio and most VTuber tools export it; up to 100 MB). It stays in this browser only and is used every time until you pick **Default** again. A plain `.glb` won't work: it needs to be a `.vrm`.

The page check (`uv run python experiments/browser_check.py`) also needs the test avatars once: `uv run python experiments/fetch_test_avatars.py`.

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
| `TUTOR_LLM_TIMEOUT` | `60` | Seconds to wait for a tutor reply |
| `TUTOR_REVIEW_TIMEOUT` | `120` | Seconds to wait for the end-of-conversation review |
| `TUTOR_MOOD_TIMEOUT` | `5` | Seconds to wait for the avatar mood call (a failed mood call just shows a neutral face) |
| `TUTOR_ROLE_TIMEOUT` | `5` | Seconds to wait for the role-name call (a failed role call just shows "Tutor") |
| `TUTOR_VOICEVOX_URL` | `http://127.0.0.1:50021` | Where the VOICEVOX engine is listening |
| `TUTOR_VOICE` | `2` | VOICEVOX speaker ID (default: 四国めたん ノーマル) |
| `TUTOR_VOICE_TIMEOUT` | `30` | Seconds to wait for the voice engine |
| `TUTOR_ASR_MODEL_DIR` | `~/.cache/japanese-tutor/sherpa-onnx-zipformer-ja-reazonspeech-2024-08-01` | Where the speech-to-text model lives (filled by `uv run japanese-tutor-models`) |

Other voices are listed by `curl http://127.0.0.1:50021/speakers` (each style has an `id`); use your `TUTOR_VOICEVOX_URL` instead of `http://127.0.0.1:50021` if you changed it. Check that character's terms and credit before switching.

## Credits

- Voice: VOICEVOX:四国めたん (speaker 2, ノーマル; see `docs/decisions/2026-12-voice-choice.md` for the terms)
- Speech-to-text: [ReazonSpeech k2 zipformer](https://huggingface.co/reazon-research/reazonspeech-k2-v2) (Apache-2.0), run locally with [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) on the CPU
- Default avatar: VRM1_Constraint_Twist_Sample by pixiv Inc. (VRM Public License 1.0, redistribution allowed; see `docs/decisions/2026-12-avatar-choice.md`)
- Avatar motions: 17 `.vrma` clips from 長生万屋's free pack (BOOTH 9262554, CC0), in `web/motions/` (see its README for the name map)
- 3D: [three.js](https://threejs.org/) 0.187.0, [@pixiv/three-vrm](https://github.com/pixiv/three-vrm) 3.6.1 and [@pixiv/three-vrm-animation](https://github.com/pixiv/three-vrm) 3.6.1 (all MIT), vendored in `web/vendor/`
- Scene pictures: backgrounds by Uncle Mugen (mugenjohncel), [Lemma Soft forums](https://lemmasoft.renai.us/forums/viewtopic.php?f=52&t=17302) (free for any use; the Cafe Memoria pictures allow only scaling, cropping, colour changes and filters; see `docs/decisions/2026-12-scene-pictures.md`)
