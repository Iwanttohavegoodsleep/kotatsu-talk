# Kotatsu Talk

Kotatsu Talk is a Japanese speaking partner that runs on your own computer. You pick a place and a JLPT level, hold a button and talk. She answers out loud, in character, in Japanese at your level.

A [kotatsu](https://en.wikipedia.org/wiki/Kotatsu) is the heated table families sit around in winter.

![The chat: the tutor plays a neighbour and explains the way to the station](docs/screenshots/chat.jpg)

## How a conversation goes

Pick one of 18 places and a level from N5 to N1. You can also type what's happening, like "Asking the way to the station", or leave it empty and just chat.

![The starting page, with places, levels and speech speed](docs/screenshots/start.jpg)

Then hold the button (or the space bar) and speak. If you're somewhere quiet, type instead. Her answer has furigana over the kanji. You can replay it, or press **English** when you're lost.

When you press **End**, your mistakes come back one at a time. First you only see that something is off, and you get to say it again. Then you see the correction.

![A correction: を crossed out in red with が written above it](docs/screenshots/fix.jpg)

After that you get the whole review: something you said well, your fixes, and a few phrases that would have fit.

![The finished review, laid out like a notebook](docs/screenshots/review.jpg)

The review is written by a language model, so it can miss a mistake or correct something that was fine.

## What you need

- Linux
- A graphics card with 8 GB of memory. It was built on an RTX 3050, where she usually starts talking about 2 seconds after you let go of the button. Without a card like that, use [a cloud model](#using-a-cloud-model-instead).
- [uv](https://docs.astral.sh/uv/), which installs the right Python for you
- [Ollama](https://ollama.com), which runs the language model
- VOICEVOX, which is her voice (next section)

## Install

```bash
git clone https://github.com/Iwanttohavegoodsleep/japanese-tutor.git
cd japanese-tutor
uv sync
ollama pull qwen3.5:9b         # the language model, 6.6 GB
uv run japanese-tutor-models   # speech recognition, about 700 MB to download
```

### VOICEVOX

Download the `linux-cpu-x64` file (`.7z.001`) from the [VOICEVOX ENGINE releases](https://github.com/VOICEVOX/voicevox_engine/releases) and unpack it so the file called `run` ends up in `~/opt/voicevox_engine`. The app looks for it there. If you put it somewhere else, set `TUTOR_VOICEVOX_DIR` to that folder.

## Run

```bash
uv run japanese-tutor
```

Open http://127.0.0.1:8000. If the voice or the language model isn't running yet, the starting page has a button that starts it. The first answer can take around 20 seconds while the model loads.

## Using a cloud model instead

```bash
./start-cloud.sh
```

It asks for a Google Gemini API key the first time, saves it outside the project and starts the app. Keys can cost money, so set a spending limit with your provider. OpenAI, OpenRouter and others work too: see [setup details](docs/setup.md#using-a-cloud-model).

## Privacy

Your voice never leaves your computer. Neither does the text, unless you choose a cloud model. Then the text of the conversation goes to that provider, and the page says so while you talk.

## Your own avatar

Click **Change tutor** on the starting page and load a `.vrm` file of up to 100 MB. [VRoid Studio](https://vroid.com/en/studio) is free and exports them. The file stays in your browser. If the avatar is too heavy for your computer, you can turn it off in the same place.

## Working on the code

The server is Python with FastAPI (`src/tutor/`). The page is plain JavaScript with no build step (`web/`). The [blueprint](docs/blueprint.md) shows how the parts connect, and `docs/decisions/` explains why things are the way they are.

```bash
uv run pytest
node --test web/*.test.js   # needs Node 22
```

There is also a check that drives the real page in a browser with a fake microphone. It needs the app, Ollama and VOICEVOX running. To test without a language model, start the app with `experiments/serve_fake.sh`, which gives canned answers, and pass its address to the check.

```bash
uv run playwright install chromium-headless-shell   # once
uv run python experiments/fetch_test_avatars.py     # once
uv run python experiments/browser_check.py          # add http://127.0.0.1:8002/ when using serve_fake.sh
```

All settings are listed in [setup details](docs/setup.md#environment-variables).

## Credits

- Voice: VOICEVOX:四国めたん (speaker 2, ノーマル; see `docs/decisions/2026-12-voice-choice.md` for the terms)
- Speech-to-text: [ReazonSpeech k2 zipformer](https://huggingface.co/reazon-research/reazonspeech-k2-v2) (Apache-2.0), run locally with [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) on the CPU
- Default avatar: "Student" by HH (VRoid Hub license: redistribution, commercial use and changes allowed, credit not required; see `docs/decisions/2026-12-avatar-choice.md`)
- Avatar motions: 17 `.vrma` clips from 長生万屋's free pack (BOOTH 9262554, CC0), in `web/motions/` (see its README for the name map); used as the fallback when the optional Mixamo FBX clips (the developer's own downloads, not in git) are absent
- 3D: [three.js](https://threejs.org/) 0.187.0, [@pixiv/three-vrm](https://github.com/pixiv/three-vrm) 3.6.1 and [@pixiv/three-vrm-animation](https://github.com/pixiv/three-vrm) 3.6.1 (all MIT), vendored in `web/vendor/`; FBXLoader and its dependencies (fflate, NURBSCurve) from three.js r187 (MIT), same folder
- Scene pictures: backgrounds by Uncle Mugen (mugenjohncel), [Lemma Soft forums](https://lemmasoft.renai.us/forums/viewtopic.php?f=52&t=17302) (free for any use; the Cafe Memoria pictures allow only scaling, cropping, colour changes and filters; see `docs/decisions/2026-12-scene-pictures.md`)

## Licence

The code is under the [MIT licence](LICENSE). The avatar, voice, motions, pictures, fonts and libraries listed above or shipped in `web/` keep their own terms.
