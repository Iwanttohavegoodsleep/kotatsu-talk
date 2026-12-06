# Plan 4: Avatar with lip sync and moods Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Do ONE task at a time, each on its own branch from the latest `master`, each its own pull request (AGENTS.md "Workflow", including step 5: watch your own PR until merged). Steps use checkbox (`- [ ]`) syntax; tick them as you go. Read `AGENTS.md` first.

**Goal:** An anime-girl VRM avatar on the chat screen; **any `.vrm` the learner brings must work**, so every avatar check runs on 3 different test models, not just the default. Her mouth follows the tutor's Japanese syllable by syllable, she blinks and breathes, and her face shows a mood for each reply (happy, surprised, sad, relaxed, angry, neutral).

**Architecture:**
- **Mouth timings:** `/api/speak` keeps returning the WAV and adds an `X-Mouth` header. It holds the vowel timeline built from the `audio_query` VOICEVOX already makes.
- **Moods:** a new `POST /api/mood` makes one small `chat_json` call to Qwen. The page starts it in parallel with speech and applies the mood when it arrives.
- **Drawing:** the page draws the avatar with vendored three.js + three-vrm (`web/avatar.js`). All the logic that can be tested without WebGL lives in `web/mouth.js`.
- **Gates:** a GPU spike in Chrome gates the page work, and a scored mood check gates "angry".

**Tech Stack:** Python 3.12, FastAPI, httpx, pydantic; Ollama `qwen3.5:9b` (`"think": false`); VOICEVOX; three.js + @pixiv/three-vrm (vendored ES modules, MIT); plain JS ES modules with `node --test`; Playwright browser check.

**Spec:** `docs/superpowers/specs/2026-12-07-avatar-design.md` (parent: `docs/superpowers/specs/2026-12-05-japanese-tutor-design.md`, build step 6).

## Global Constraints

- **Everything local.** three.js and three-vrm live in `web/vendor/`, with no CDN and no run-time downloads. Their MIT licenses are credited in the README.
- **The speed target wins:** the tutor starts speaking within ~3 s of release. The browser check limits stay at median ≤ 2000 ms and slowest < 3000 ms. Speech never waits for `/api/mood`.
- **Moods:** exactly `"happy" | "surprised" | "sad" | "relaxed" | "angry" | "neutral"`. Angry is for the character inside the story only, never for the learner's mistakes.
- **Mood weights:** angry is shown at **0.3**, the other moods at **0.6**. Mouth shapes open to at most **0.8**.
- **Model-agnostic:** use only standard VRM expression names (`aa ih ou ee oh blink happy angry sad relaxed surprised neutral`) and humanoid bone names. Skip any the model lacks. VRM 0.x and 1.0 both load.
- **The avatar is decoration:** a WebGL failure, a missing file or a broken `.vrm` shows a short plain message, and chat and voice work as today.
- **Untouched:** the tutor prompt (`build_system_prompt`) and `/api/chat`. `"think": false` stays.
- **Escaping:** mood and model text never reach the page as HTML. File names and errors go in with `textContent`.
- **Tests:** they never call real Ollama or VOICEVOX. Before every commit run `uv run pytest -v && node --test web/*.test.js`. Page changes also run `uv run python experiments/browser_check.py`, with new checks added.

## Review Focus

1. **A reply whose audio is replaced mid-way:** the learner talks over her, presses End, or a new reply starts. The mouth must close at once, with no frozen open mouth and no old timeline driving the new clip. → `mouth.js` tests + browser check (Task 4).
2. **A mood that arrives after its reply finished, or after a newer turn began.** Drop it, and leave the face as it is. → `acceptMood` test (Task 4) + browser check.
3. **A loaded `.vrm` with no mouth or emotion expressions at all, or a huge file.** It still shows and still blinks if it can, with no errors in the console. A file over **100 MB** is refused with a plain message. → browser check (Task 5).
4. **Slow speed:** the timeline must stretch with the audio, so the mouth stays in sync at the end of a long reply. → `mouth_timeline` test with `speedScale` 0.8 (Task 2).
5. **The `/api/mood` answer is garbage**: not JSON, a mood outside the list, or an Ollama timeout. Return `"neutral"` with status 200, and the learner sees nothing. → API tests (Task 3).

---

### Task 1: Spike: GPU cost in Chrome, vendored libraries, test avatars

**Files:**
- Create: `experiments/avatar_timing.py`, `web/vendor/` (three.js + three-vrm ES module builds and their LICENSE files), `web/avatars/` (default `.vrm`, or the fetch command; see Step 2), `experiments/avatars.json` (the test avatars; see Step 2), `experiments/avatar_spike.html`, `experiments/results/2026-12-avatar-gpu.md`, `docs/decisions/2026-12-avatar-choice.md`
- Modify: `README.md` (credits), `.gitignore` if needed

**Interfaces:**
- Produces:
  - Import map names `three`, `three/addons/`, `@pixiv/three-vrm`, all resolving under `/vendor/` (later tasks put the same map in `web/index.html`);
  - **3 test avatars**, listed in `experiments/avatars.json` as `[{"name", "url", "file", "vrm_version", "license", "notes"}]`. The browser check fetches any missing ones once into `~/.cache/japanese-tutor/test-avatars/`; they are committed only if their license allows;
  - `web/avatars/default.vrm`, served at `/avatars/default.vrm` (one of the test avatars that may be redistributed);
  - `DEFAULT_AVATAR_CREDIT`: a one-line credit string (name, author, license), recorded in the decision doc. Task 5 puts it in the app.

- [x] **Step 1: Research and vendor.**
  - Find the current three.js and @pixiv/three-vrm releases that work together (three-vrm states its supported three range). Write down the versions, sources and dates in the decision doc (AGENTS.md: research first).
  - Copy their ES module builds into `web/vendor/`, including `GLTFLoader` from three's addons and the LICENSE files.
- [x] **Step 2: Pick 3 test avatars (the point is that any VRM the learner brings works).**
  - They must differ:
    - (a) a VRoid Studio girl in VRM **0.x**;
    - (b) a model in VRM **1.0**;
    - (c) one from a different tool or style, with different proportions (chibi or tall) and **missing some standard expressions** (e.g. no `surprised`, or only `aa` for the mouth).
  - List them in `experiments/avatars.json` with their source, VRM version, license and what makes each different. Note each one's file size and texture size; at least one should be a typical heavy VTuber model (≥ 20 MB).
  - **Default:** the simplest of them whose **embedded** VRM license allows redistribution (read the file's meta, quote it in the decision doc). Don't spend more time on the default than that. Up to ~15 MB it is committed as `web/avatars/default.vrm`; over that, the models command fetches it once into `~/.cache/japanese-tutor/`. Record which.
- [x] **Step 3: Spike page.** `experiments/avatar_spike.html` (throwaway, no tests) loads a test avatar chosen by `?avatar=` (default: the heaviest) with the vendored libraries. It frames the head bone, renders at 30 fps in a ~600×400 canvas, and cycles blink + `aa`/`oh`.
- [x] **Step 4: Measure in Chrome** (hardware acceleration on; check `chrome://gpu` says WebGL is hardware accelerated). Load Qwen with one `/api/chat` call first.
  - Record `nvidia-smi` memory and the CPU/GPU split from `ollama ps`, with the spike page closed, then open with **each** test avatar.
  - Time 10 `/api/chat` replies on a 20-turn conversation with a small script `experiments/avatar_timing.py`, spike page closed, then open with the **heaviest** test avatar.
  - Write the table into `experiments/results/2026-12-avatar-gpu.md`.
- [x] **Step 5: Decide by the rule.** Outcome: it doesn't fit the +15% rule for the heavy VroiD model, even at 400×300 and 20 fps. The developer chose option 1: avatar on by default, an on/off switch, a 1024 px texture cap, and the real speed limits gated in Task 4 Step 6 (see `docs/decisions/2026-12-avatar-choice.md`).
  - If the median reply with the avatar open is within **+15%** of the median without it, and Qwen's GPU share drops by **≤ 5 points**, it fits. Note "fits" in the results file.
  - Otherwise, retry at 400×300 and 20 fps. If it still doesn't fit, write "needs Avatar on/off, default off". Task 4 then builds the switch (Task 4, Step 6).
  - Either way, report the numbers to the developer in the PR.
- [x] **Step 6: Verify and commit.** The full suite is green (no code changed). Commit `experiment: avatar GPU spike; vendor three.js + three-vrm; default avatar`.

### Task 2: Mouth timeline on `/api/speak`

**Files:**
- Modify: `src/tutor/voice.py`, `src/tutor/app.py`, `tests/test_voice.py`, `tests/test_api.py`

**Interfaces:**
- Produces:
  - `voice.mouth_timeline(query: dict) -> list[tuple[int, str]]`: a list of `(start_ms, vowel)` with vowel in `a i u e o -`, sorted, ending with `(end_ms, "-")`.
    - Times: start at `prePhonemeLength`. For each mora, add `consonant_length` (when not null), emit the vowel, then add `vowel_length`. A non-null `pause_mora` emits `-` and adds its `vowel_length` × `pauseLengthScale` (default 1). Everything is divided by `speedScale` and rounded to ms.
    - Vowel mapping: `a i u e o` stay as they are; devoiced capitals `A I U E O` become lower case; `N`, `cl` and `pau` become `-`.
    - Neighbouring entries with the same vowel are kept, because each syllable reopens the mouth.
  - `VoicevoxClient.speak_with_mouth(text: str, speed: Literal["slow","normal"]) -> tuple[bytes, list[tuple[int, str]]]`: one `audio_query` and one `synthesis`, as `speak` does today. `speak` stays.
  - `/api/speak` response: the WAV body as today, plus the header `X-Mouth` = compact JSON of `[[ms, "v"], …]` (ASCII only).

- [x] **Step 1: Tests first** (`tests/test_voice.py`, using a fixed `audio_query` dict shaped like VOICEVOX's for 「こんにちは、ラーメン。」):
  - `test_mouth_timeline_vowels_and_times`: exact list for a hand-built query (prePhonemeLength 0.1, two moras `ko`/`N`, a pause_mora 0.3, speedScale 1). Expected `[(100, "o"), (…, "-"), …, (end, "-")]`, with times written out in the test;
  - `test_mouth_timeline_slow_speed_stretches`: the same query with `speedScale` 0.8 → every time is the 1.0 time ÷ 0.8 (±1 ms);
  - `test_mouth_timeline_devoiced_and_cl`: `U` → `u`, and `cl` → `-`;
  - `test_mouth_timeline_empty_query`: no accent_phrases → `[(round(pre/speed), "-")]`.

  In `tests/test_api.py`:
  - `test_speak_sends_mouth_header`: the fake VOICEVOX returns a query and a WAV. The response is a 200 WAV, `json.loads(headers["x-mouth"])` is a non-empty list of `[int, str]`, and the header is ASCII.

  Run: `uv run pytest -v`. Expected: the new tests FAIL.
- [x] **Step 2: Implement** `mouth_timeline`, `speak_with_mouth` and the header. Run `uv run pytest -v`. Expected: PASS.
- [x] **Step 3: Real check** (VOICEVOX running): `curl -si -X POST 127.0.0.1:8000/api/speak -H 'Content-Type: application/json' -d '{"text":"こんにちは。ラーメンをください。","speed":"normal"}' -o /dev/null -D -`. Its `X-Mouth` last time must be within ±150 ms of the WAV's length. Paste both numbers into the PR.
- [x] **Step 4: Verify and commit.** Full suite green. Commit `feat: mouth timeline from VOICEVOX on /api/speak`.

### Task 3: `POST /api/mood` and the scored mood check (gate)

**Files:**
- Create: `src/tutor/mood.py`, `tests/test_mood.py`, `experiments/mood_check.py`, `experiments/results/<date>-mood-check[-label].md`
- Modify: `src/tutor/prompts.py`, `src/tutor/schemas.py`, `src/tutor/config.py`, `src/tutor/app.py`, `tests/test_api.py`, `README.md` (env table)

**Interfaces:**
- Consumes: `OllamaClient.chat_json` (Plan 3), `schemas.Message`, `Level`.
- Produces:
  - `mood.MOODS = ("happy", "surprised", "sad", "relaxed", "angry", "neutral")`, and `mood.MOOD_SCHEMA`: a JSON schema whose only required field is `mood`, an enum of MOODS;
  - `mood.pick_mood(raw: object) -> str`: returns `raw["mood"]` if it is in MOODS, else `"neutral"`;
  - `mood.format_mood_input(messages: list[Message], reply: str) -> str`: the last **6** messages as `Tutor: …` / `Learner: …` lines, then `Tutor's new reply: …`;
  - `prompts.build_mood_prompt(level: Level, scenario: str) -> str`: English instructions. Pick the face the character shows while saying the new reply, reacting to how the conversation is going. **Angry only when the character has a reason inside the story; never because the learner's Japanese has mistakes.** Mistakes are normal for a learner, and the character stays kind about them;
  - `schemas.MoodRequest(level: Level, scenario: str = "", messages: list[Message] (max 400), reply: str (1–2000 chars))` and `schemas.MoodResponse(mood: Literal[...MOODS])`;
  - `Settings.mood_timeout_s: float` (env `TUTOR_MOOD_TIMEOUT`, default `5`);
  - `POST /api/mood` (`MoodRequest` → `MoodResponse`): one `chat_json(build_mood_prompt(...), [{"role":"user","content": format_mood_input(...)}], MOOD_SCHEMA, settings.mood_timeout_s)`. Any `LLMError` or bad answer → `{"mood": "neutral"}` with status 200.

- [x] **Step 1: Tests first.**
  - `tests/test_mood.py`:
    - `pick_mood({"mood": "angry"}) == "angry"`;
    - `pick_mood({"mood": "furious"}) == "neutral"`;
    - `pick_mood("x") == "neutral"`;
    - `pick_mood({}) == "neutral"`;
    - `format_mood_input` with 10 messages contains only the last 6 and ends with the reply line;
    - `build_mood_prompt("N5", "ramen shop")` contains every mood name and the words `"never"` and `"mistakes"`.
  - `tests/test_api.py` (fake Ollama):
    - `test_mood_returns_model_mood` (`{"mood":"happy"}` → happy);
    - `test_mood_garbage_is_neutral` (content `"not json"` → 200 neutral);
    - `test_mood_ollama_down_is_neutral` (connection error → 200 neutral, not 503);
    - `test_mood_sends_schema_and_last_6`;
    - `test_chat_prompt_unchanged`: `build_system_prompt` output equals a snapshot taken before this task.

  Run: `uv run pytest -v`. Expected: the new tests FAIL.
- [x] **Step 2: Implement** the pieces and the README env row. Run `uv run pytest -v`. Expected: PASS.
- [x] **Step 3: Scored check.** `experiments/mood_check.py [--label] [--reps 3] [MODEL]` runs the same steps as `/api/mood` on fixed N5 conversations, in the style of `review_check.py` (a results file with the time in its name, and every answer listed).
  - **Mistakes, nothing upsetting in the story** (8 conversations; the learner makes particle and conjugation slips in a friendly scene): **angry ≤ 5%** of replies (24 replies: at most 1 angry). This is the gate.
  - **The character has a reason** (4: the learner insults the food, is an hour late, cancels plans, is rude): report how often angry or sad comes up.
  - **Going well** (4): report how often happy or relaxed comes up.
  - Also report the seconds per mood call (median / slowest) and errors.
- [x] **Step 4: Run** `uv run python experiments/mood_check.py --label baseline`. If the gate fails, tune only `build_mood_prompt` (keep a `--label` per try). After 3 tries, stop, commit the results, and report to the developer in the PR. Don't ship angry without the developer's go-ahead.
- [x] **Step 5: Verify and commit.** Full suite green. Commit `feat: /api/mood with a scored mood check`, and paste the final table into the PR.

### Task 4: The avatar on the chat screen: lip sync, idle, moods

**Files:**
- Create: `web/mouth.js`, `web/mouth.test.js`, `web/avatar.js`
- Modify: `web/index.html` (import map, `<canvas id="avatar-canvas">` in an `#avatar-panel` above `#messages`, `<p id="avatar-status">`), `web/style.css`, `web/player.js`, `web/app.js`, `experiments/browser_check.py`

**Interfaces:**
- Consumes: Task 1's vendor paths and `/avatars/default.vrm`; Task 2's `X-Mouth`; Task 3's `/api/mood`.
- Produces:
  - `mouth.js` (pure, no DOM):
    - `parseMouth(header: string | null) -> Array<[number, string]>`: bad, missing or non-ASCII input → `[]`;
    - `vowelAt(timeline, ms) -> "a"|"i"|"u"|"e"|"o"|"-"`: the last entry with start ≤ ms. Before the first entry, after the end, or on an empty timeline → `"-"`;
    - `mouthTargets(vowel, available: Set<string>) -> {aa, ih, ou, ee, oh}` (only keys the model has): the vowel's shape at **0.8** and the others at 0. If its shape is missing, use `aa`, then the first available mouth shape. `"-"` → all 0. No mouth shapes at all → `{}`;
    - `ease(current, target, dtMs, tauMs = 70) -> number`;
    - `moodTargets(mood, available) -> {happy, angry, sad, relaxed, surprised}` (only keys the model has): the mood at **0.6** (angry **0.3**) if the model has it, the rest 0. None of them → `{}`;
    - `blinkScale(happyWeight) -> number` = `max(0, 1 - happyWeight / 0.6)`, so blinks fade while happy is strong;
    - `acceptMood(answerTurn, currentTurn, turnFinished) -> boolean` = `answerTurn === currentTurn && !turnFinished`. `turnFinished` becomes true when that turn's audio ends or is stopped (End, talk over her). A mood that arrives **before** the audio starts is accepted, and her face shows it right away.
  - `player.js`: `play(blob, mouth = [])`, plus read-only `player.audio` (the element) and `player.mouth` (the current clip's timeline; `[]` after `stop()` or when a new `play` starts).
  - `avatar.js`: `createAvatar(canvas, { player, fps = 30 }) -> { load(source: string | ArrayBuffer) -> Promise<Set<string>>, setMood(mood: string), setActive(on: boolean), weights() -> object }`.
    - `load` returns the model's available expression names.
    - `setActive(false)` pauses rendering.
    - `weights()` returns the current expression weights, which the browser check reads through `window.__avatar`.

- [x] **Step 1: Tests first** (`web/mouth.test.js`), one test per export above, with the exact numbers from the Interfaces block. Also include:
  - `vowelAt` across a timeline's boundaries (exact start time, between entries, past the end);
  - `mouthTargets("i", new Set(["aa"]))` → `aa` at 0.8 (only-one-shape fallback);
  - `mouthTargets("a", new Set())` and `moodTargets("happy", new Set())` → `{}`, so nothing is written to a model with no expressions (Review Focus 3);
  - `moodTargets("angry", all)` → angry 0.3;
  - `acceptMood(4, 4, false) === true` (arrived before or during speech), `acceptMood(4, 4, true) === false` (that reply already finished) and `acceptMood(3, 4, false) === false` (a newer turn started).

  Run: `node --test web/*.test.js`. Expected: the new tests FAIL.
- [x] **Step 2: Implement `mouth.js`.** `node --test web/*.test.js` → PASS.
- [x] **Step 3: Page.**
  - **Avatar code (`avatar.js`):**
    - Load with GLTFLoader + `VRMLoaderPlugin`.
    - Frame the camera on the humanoid `head` bone (head and shoulders), with soft light.
    - Render at most `fps` frames per second. requestAnimationFrame pauses while `setActive(false)` and while `document.hidden`.
    - Each frame:
      - mouth targets from `vowelAt(player.mouth, player.audio.currentTime * 1000)` while audio plays, else all 0, eased;
      - blink every 2–6 s, scaled by `blinkScale`;
      - a slow breathing sway on the `chest`/`spine` bone if present;
      - eyes looking at the camera (`vrm.lookAt.target` = the camera), if the model has lookAt;
      - the mood weights eased.
    - Once the audio ends, the mood eases back to neutral after ~1 s.
  - **Page wiring (`app.js`):**
    - Every tutor turn gets a turn number. When the reply text arrives, `/api/speak` and `/api/mood` start together. The speak path passes `parseMouth(res.headers.get("X-Mouth"))` to `player.play`. The mood answer goes through `acceptMood` before `setMood`.
    - The avatar is active only while the chat screen shows.
    - On any load or WebGL error, `#avatar-status` gets "The avatar couldn't be shown. The conversation works as usual." and the panel collapses.
  - **Import map:** the same as Task 1's, in `index.html`.
- [x] **Step 4: Browser checks** in `experiments/browser_check.py`. The page exposes `window.__avatar = { weights, expressions, load }` (load = `createAvatar().load`, for the check only). **Run the avatar checks for each of the 3 test avatars** (load each through `window.__avatar.load`), not just the default. For each one, also check that the head is in the canvas's upper half (framing by the head bone) and that only the expressions it has get weights.
  - The canvas draws (some non-background pixels) on the chat screen.
  - While the tutor speaks, the sum of the mouth weights goes above 0.2 at some point. Within 300 ms of the audio ending, it is below 0.05.
  - End, or talking over her, closes the mouth within 300 ms (Review Focus 1).
  - `/api/mood` faked as `{"mood":"happy"}` answering at once (before the speech starts): happy rises above 0.3 while she speaks. Faked with a 4 s delay: the answer for the old turn is dropped after a new turn starts (Review Focus 2).
  - `/api/mood` faked as 503 or garbage: the speech timing is unchanged and no error is shown.
  - The avatar file returns 404: `#avatar-status` shows the message, and the chat works.
  - A separate browser context with WebGL disabled: the chat works and the status shows.
  - The existing timing checks still pass.
- [x] **Step 5: Verify:** `uv run pytest -v && node --test web/*.test.js`, plus the browser check. Paste its output into the PR.
- [x] **Step 6: Avatar on/off and texture cap** (developer's decision after Task 1, 2026-12-07: option 1).
  - A setup-screen "Avatar: on/off" select (`#avatar-toggle`), remembered like `#speed`, **on by default**. When off, no canvas is created and nothing is loaded.
  - When a model loads, every texture larger than **1024** px on its longer side is redrawn at 1024 before upload, to save GPU memory.
  - Browser checks: with it off, no WebGL context is created; with it on, a test avatar's largest uploaded texture is ≤ 1024 px.
  - **The gate:** the existing timing checks (median ≤ 2000 ms, slowest < 3000 ms) must pass with the avatar drawn on the real GPU. Launch the check's Chromium with `--ignore-gpu-blocklist --enable-gpu --use-angle=gl-egl` (Task 1 showed this draws on the RTX 3050), and load the heaviest test avatar. If it fails, stop and report to the developer.
- [x] **Step 7: Commit** `feat: avatar on the chat screen with lip sync, idle and moods`.

### Task 5: Load your own `.vrm`, credits, swap check

**Files:**
- Create: `web/avatar-store.js`, `web/avatar-store.test.js`
- Modify: `web/index.html` (setup screen: `<select id="avatar-select">` with `Default` / `Load .vrm…`, a hidden `<input type="file" id="avatar-file" accept=".vrm">`, `<span id="avatar-name">`), `web/app.js`, `README.md`, `experiments/browser_check.py`

**Interfaces:**
- Consumes: Task 4's `createAvatar().load`, Task 1's `DEFAULT_AVATAR_CREDIT`.
- Produces:
  - `avatar-store.js`:
    - `checkVrmFile(file: {name: string, size: number}) -> string | null`. It returns an error message, or null if the file is fine:
      - not `.vrm` → "Pick a .vrm file (VRoid Studio and most VTuber tools export it).";
      - larger than **100 MB** → "That file is too big (over 100 MB). Pick a smaller .vrm.";
    - `saveAvatar(blob, name) -> Promise<void>`, `loadSavedAvatar() -> Promise<{blob, name} | null>`, `clearAvatar() -> Promise<void>`, using IndexedDB database `japanese-tutor` with store `avatar`.

- [x] **Step 1: Tests first** (`web/avatar-store.test.js`): `checkVrmFile` covers each message and a valid case (`name: "Miku.VRM"` is valid; extensions are case-insensitive). The IndexedDB functions are covered by the browser check, not by node. Run → FAIL. Implement → PASS.
- [x] **Step 2: Page.**
  - Choosing `Load .vrm…` opens the file picker. A file that passes `checkVrmFile` is loaded into the avatar. On success it is saved and its name shown (`textContent`).
  - On a load failure: "That file couldn't be loaded as a VRM avatar. Using the default.", then fall back to the default and clear the stored file.
  - On start, a saved avatar is used if there is one.
  - The default avatar's credit is shown next to the existing voice credit. The README credits the default avatar and three.js / three-vrm.
- [x] **Step 3: Browser checks:**
  - **Swap through the real file picker:** load each non-default test avatar through `#avatar-file`. Lip sync and a faked mood move its weights. After a reload, the same avatar is still in use.
  - A `.txt` file and a fake 101 MB file each show their plain messages.
  - A broken `.vrm` (random bytes) shows the fallback message, and the default is back.
  - Test avatar (c), with missing expressions, causes no page errors.
  - **A VRM with no expressions at all** (the check makes one by deleting the expressions block from a test avatar's JSON chunk): it shows, nothing throws, there are no page errors, and the chat works (Review Focus 3).
- [x] **Step 4: Wrap up.**
  - Tick this plan's boxes, and point AGENTS.md "Current plan" at the next plan only if one exists.
  - Full suite + browser check green; paste the output into the PR.
  - Commit `feat: load your own .vrm avatar; credits`.
- [ ] **Step 5: Developer feel test:** have a conversation and watch her talk and react; try loading your own `.vrm`.

### Task 6: Body motion (developer, 2026-12-07: "A now, B later", lively; design §7 "Body motion")

**Files:**
- Create: `web/motion.js`, `web/motion.test.js`
- Modify: `web/avatar.js` (apply the pose each frame; `setListening(on)`), `web/app.js` (listening while Hold to talk), `experiments/browser_check.py`

**Interfaces:**
- `motion.js` (pure, no DOM): `bodyPose(t, { speaking, mouth, mood, moodWeight, listening }) -> { [bone]: [x, y, z] }` in radians, VRM 1.0 directions (+x on head/spine = forward/down). Bones: `hips spine chest neck head leftShoulder rightShoulder leftUpperArm rightUpperArm leftLowerArm rightLowerArm`. Every angle stays within ±1.4 (upper arms include their ±1.2 "arms down" base).
- `avatar.js`: `setListening(on)`; each frame eases every bone the model has toward `bodyPose(...)`, mirroring x and z for VRM 0.x; `pose()` (current head/spine/chest rotations, for the browser check).

- [x] **Step 1: Tests first** (`web/motion.test.js`): bounded and finite over a 60 s sweep in every state; deterministic; idle head and spine really move (range > 0.02 rad over 10 s); speaking moves the head more than idle; listening leans the spine forward on average; sad lowers the head, surprised leans back on average; a glance happens within any 15 s. Run → FAIL.
- [x] **Step 2: Implement `motion.js`.** → PASS.
- [x] **Step 3: Page.** `avatar.js` applies the pose (replaces the static arms and the chest-only breathing); `app.js` calls `setListening` while Hold to talk records.
- [x] **Step 4: Browser checks:** on each of the 3 test avatars the head and spine move while idle; while speaking the head moves more; holding Talk leans her in; the timing gate still passes. Screenshots of a VRM 1.0 and a VRM 0.x model checked by hand (nod direction).
- [x] **Step 5: Verify and commit** `feat: avatar body motion (breathing, sway, nods, mood poses, listening)`.
- [x] **Step 6: Developer feel test:** does she look alive, not like a picture? Lively enough, not too much?
