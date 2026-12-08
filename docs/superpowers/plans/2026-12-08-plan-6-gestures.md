# Plan 6: Avatar gestures Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The avatar moves like a person with the conversation: recorded idle and talking clips as her base, a one-shot reaction per reply chosen from her mood (Task 1) and from a gesture the model names (Task 2).

**Architecture:** Clips (`.vrma`, CC0) play through `@pixiv/three-vrm-animation` on a `THREE.AnimationMixer` in `avatar.js`: one looping base layer (idle / explain) and one reaction slot. Which clip plays is pure logic in `web/gestures.js` (node-tested). `motion.js` keeps only small offsets on top (listening lean, angry/sad pose); its full code-made motion is the fallback. Task 2 widens the existing `/api/mood` answer to `{mood, gesture}`.

**Tech Stack:** three.js 0.187.0, @pixiv/three-vrm 3.6.1, @pixiv/three-vrm-animation 3.6.1 (new, vendored), FastAPI, node --test, pytest, Playwright browser check.

**Spec:** `docs/superpowers/specs/2026-12-08-avatar-gestures-design.md` (read it first; clip table is §4.1).

## Global Constraints

- Speech never waits for motion; browser-check timing stays within spec (median ≤ 2000 ms, slowest < 3000 ms).
- Clips are served by our own server from `web/motions/`; no network calls; no new GPU work.
- Any clip or library failure → today's code-made motion; the learner never sees an error for it.
- She stays in place: hips x/z translation from clips is removed (y kept).
- Face (expressions, look-at) stays under the app's control; clips drive bones only.
- Works on all 3 test avatars (VRM 0.x and 1.0) and the developer's own model.
- AGENTS.md rules apply: tests first (see the test FAIL), whole suite before every commit, browser check for `web/` changes, `model_check`/`mood_check` for prompt changes. Ponytail's "minimum code, one small test" never overrides these.

## Review Focus

1. Learner presses Hold to talk while a reaction plays → the reaction stops (crossfade back to base) and the listening lean shows.
2. A clip 404s or the library fails → code-made motion, no uncaught error, chat works.
3. Switching avatar or leaving the chat mid-reaction → mixer and clips disposed, no errors, the next model starts clean.
4. Ten turns in a row → hips x/z still at rest (no drift), timing still in spec.
5. Tab hidden for a while then shown → no jump (mixer gets the capped dt, ≤ 250 ms, like today).

---

### Task 1: Clips, base layer and mood reactions (spec approach A)

**Files:**
- Create: `web/motions/*.vrma` (the 17 clips of spec §4.1, copied from the pack with the short names there), `web/motions/README.md` (source, author, CC0 line in Japanese + English, name → original file map)
- Create: `web/vendor/three-vrm-animation/three-vrm-animation.module.min.js` + `LICENSE` (from npm `@pixiv/three-vrm-animation@3.6.1`, `lib/`)
- Create: `web/gestures.js`, `web/gestures.test.js`
- Modify: `web/index.html` (import map: `"@pixiv/three-vrm-animation": "/vendor/three-vrm-animation/three-vrm-animation.module.min.js"`)
- Modify: `web/motion.js` (+ `web/motion.test.js`), `web/avatar.js`, `web/app.js`
- Modify: `experiments/browser_check.py`, `docs/decisions/2026-12-avatar-choice.md` (library row), `README.md` (motion credit next to the avatar credit)

The pack zip is at `~/Downloads/VRMA.zip` (BOOTH 9262554); unpack it into a scratch folder outside the repo.

**Interfaces:**
- Produces (`web/gestures.js`):
  - `IDLE_CLIPS = ["idle-shy", "idle-clasped", "idle-foot"]`, `EXPLAIN_CLIPS = ["explain-1", "explain-2", "explain-3", "explain-4"]`
  - `MOOD_REACTIONS = { happy: ["clap", "fist-pump", "cheeks"], surprised: ["surprise"], relaxed: ["shy", "cheek-tilt"], angry: [], sad: [], neutral: [] }`
  - `GESTURE_CLIPS = { wave: ["wave", "wave-small"], bow: ["bow"], clap: ["clap"], cheer: ["fist-pump"], shock: ["surprise"], shy: ["shy"], think: ["cheek-tilt"], heart: ["heart"] }`
  - `ALL_CLIPS: string[]` — every name above once (what `avatar.js` preloads)
  - `pickClip(options: string[], last: string | null, rand: number): string | null` — `null` for an empty list; never `last` when another option exists; `rand` in [0,1) picks among the rest.
  - `reactionFor(mood: string, gesture: string, last: string | null, rand: number): string | null` — a known gesture other than `"none"` wins; else the mood's list; unknown mood/gesture → mood list / `null`.
  - `baseFor(speaking: boolean): "explain" | "idle"`
- Produces (`web/motion.js`): `poseOffsets(state: { mood, moodWeight, listening }) → { [bone]: [x, y, z] }` — only the listening lean and the angry/sad pose terms of `bodyPose`, same bone names as `BONES`, zeros elsewhere.
- Produces (`web/avatar.js`, on the object `createAvatar` returns):
  - `react(name: string | null): void` — plays that clip once in the reaction slot, then back to base; no-op for `null`, unknown names, or when clips are off.
  - `motionState(): { clips: boolean, base: string | null, reaction: string | null }` — for the checks.
  - `setListening(true)` also ends a running reaction.
- Consumes in `web/app.js`: when a mood is accepted in `requestMood` → `avatar?.react(reactionFor(body.mood, "none", lastReaction, Math.random()))` and remember it in `lastReaction`; when the reply is the conversation's opening line (no learner message yet) → `avatar?.react(pickClip(GESTURE_CLIPS.wave, null, Math.random()))` once its speech starts. The opening line's wave wins: its mood still sets the face, but no mood/gesture reaction plays for that reply (it would cut the wave short).

- [x] **Step 1: Write the failing node tests** in `web/gestures.test.js` and `web/motion.test.js`:
  - `pickClip([], null, 0.5) === null`; `pickClip(["a"], "a", 0.9) === "a"`; for `["a","b"]` with `last "a"` and any rand → `"b"`.
  - `reactionFor("surprised", "none", null, 0) === "surprise"`; `reactionFor("angry", "none", null, 0) === null`; `reactionFor("sad", "none", null, 0) === null`; `reactionFor("neutral", "none", null, 0) === null`; `MOOD_REACTIONS.happy.includes(reactionFor("happy", "none", null, 0.5))`; `reactionFor("happy", "bow", null, 0) === "bow"`; `reactionFor("happy", "dance", null, 0)` is in `MOOD_REACTIONS.happy`; `reactionFor("weird", "none", null, 0) === null`.
  - `baseFor(true) === "explain"`, `baseFor(false) === "idle"`.
  - Every name in `ALL_CLIPS` has a file `web/motions/<name>.vrma` (read the directory in the test), and `ALL_CLIPS` has no duplicates.
  - `poseOffsets({ mood: "neutral", moodWeight: 0, listening: false })` is all zeros; with `listening: true` the spine x lean is > 0; with `mood: "sad", moodWeight: 1` the head x is > 0; keys equal `BONES`.
- [x] **Step 2: Run** `node --test web/*.test.js` → the new tests FAIL (module/export missing).
- [x] **Step 3: Copy the clips and vendor the library** (names per spec §4.1, README with credit, import map entry, decision-doc row).
- [x] **Step 4: Implement `web/gestures.js` and `poseOffsets`** (`bodyPose` may reuse it; its output must not change — the existing motion tests stay green).
- [x] **Step 5: Run** `node --test web/*.test.js` → all PASS.
- [x] **Step 6: Wire `avatar.js`.** After a model loads, load every `ALL_CLIPS` file with `GLTFLoader` + `VRMAnimationLoaderPlugin` and make an `AnimationClip` per name with `createVRMAnimationClip(vrmAnimation, vrm)`; drop the hips position track's x/z (or reset hips x/z after each `mixer.update`). Clips mode is on only when all idle and explain clips loaded; a missing reaction clip is just skipped. Each frame in clips mode: `mixer.update(dt)` (dt capped like today), base crossfade (~0.5 s) when `baseFor(speaking)` changes or an idle loop ends (rotate idles with `pickClip`), reaction crossfade in/out (~0.4 s), then add `poseOffsets` on the normalized bones (mirror x/z for VRM 0.x as `applyPose` does), then `vrm.update`. Clips mode off → `applyPose` exactly as today. Dispose the mixer and clips on reload/dispose. Load failures are logged with `console.warn`, never thrown.
- [x] **Step 7: Wire `app.js`** as in Interfaces.
- [x] **Step 8: Add browser checks** in `experiments/browser_check.py` (run on the 3 test avatars where the existing avatar checks do):
  - clips on: `motionState().clips === true` after load; base is `"idle"` before the first reply and `"explain"` while the voice plays.
  - a faked `/api/mood` answer `{"mood": "surprised"}` → `motionState().reaction === "surprise"` within 2 s; `{"mood": "angry"}` → no reaction.
  - opening line with a faked `{"mood": "happy"}` → reaction `wave` or `wave-small`, still the same clip 1.5 s after the mood answer (not replaced by a happy clip).
  - Hold to talk during a reaction → `reaction` becomes `null` within 1 s.
  - hips x/z within 0.02 of rest after 10 turns.
  - all `/motions/*` routes faked to 404 → `clips === false`, idle body still moves (existing idle-motion check passes), no page errors.
  - screenshots (numbers can't judge hands passing through a face or body on a different body shape): for each of the 3 test avatars, save a PNG mid-clip of `surprise`, `cheeks`, `heart`, `bow` and one `explain` to `experiments/results/gestures-<avatar>-<clip>.png` (gitignored); list the paths in the report so the reviewer can look at them.
- [x] **Step 9: Verify** (AGENTS.md): `uv run pytest -v && node --test web/*.test.js`, then the app from this worktree + `uv run python experiments/browser_check.py` → all PASS, timing in spec. Close other GPU users (e.g. a browser tab drawing an avatar) before the timing run.
- [x] **Step 10: Commit, push, PR** `feat: avatar gestures from recorded clips (Plan 6 Task 1)`, browser-check output in the description. Developer feel test with their own model.

### Task 2: The model names a gesture (spec approach B)

**Files:**
- Modify: `src/tutor/mood.py`, `src/tutor/prompts.py` (`build_mood_prompt`), `src/tutor/schemas.py` (`MoodResponse`), `src/tutor/app.py` (`/api/mood`)
- Modify: `tests/test_mood.py`, `tests/test_api.py`
- Modify: `web/app.js` (pass `body.gesture`), `experiments/mood_check.py`, `experiments/browser_check.py`

**Interfaces:**
- Consumes: `reactionFor`, `GESTURE_CLIPS` (Task 1).
- Produces (`src/tutor/mood.py`): `GESTURES = ("none", "wave", "bow", "clap", "cheer", "shock", "shy", "think", "heart")`; `MOOD_SCHEMA` gets `"gesture": {"type": "string", "enum": list(GESTURES)}` and `required: ["mood", "gesture"]`; `pick_gesture(raw: object) -> str` (`"none"` for anything not in `GESTURES`).
- Produces (`/api/mood`): `{"mood": str, "gesture": str}`; any error → `{"mood": "neutral", "gesture": "none"}`.

- [ ] **Step 1: Baseline.** On master, run `uv run python experiments/mood_check.py` (needs Ollama) and keep its table: the mood pass rates to compare against.
- [ ] **Step 2: Write the failing pytest tests:** `pick_gesture({"gesture": "bow"}) == "bow"`; `pick_gesture({"gesture": "dance"}) == "none"`; `pick_gesture(None) == "none"`; schema enum equals `GESTURES` and both keys are required; `/api/mood` with a mocked LLM answer `{"mood": "happy", "gesture": "clap"}` returns both; with a broken answer returns `neutral`/`none` (use `httpx.MockTransport`, as the existing mood tests do).
- [ ] **Step 3: Run** `uv run pytest -v` → the new tests FAIL.
- [ ] **Step 4: Implement** `GESTURES`, schema, `pick_gesture`, `MoodResponse.gesture = "none"`, and the prompt: pick a gesture only when the reply clearly does that thing (greeting or goodbye → wave, thanks or apology → bow, praise → clap or cheer, being startled → shock, embarrassed → shy, wondering → think, warm affection → heart), else `none`; never `clap`, `cheer` or `heart` on a reply that corrects the learner; answer shape `{"mood": ..., "gesture": ...}`.
- [ ] **Step 5: Run** `uv run pytest -v` → all PASS.
- [ ] **Step 6: `app.js`:** pass `body.gesture ?? "none"` to `reactionFor`.
- [ ] **Step 7: Extend `mood_check.py`:** record the gesture per reply; add a `GESTURES_SET` of short conversations whose last tutor reply clearly calls for one gesture (at least 2 each for wave, bow, clap/cheer, shock, plus 4 plain replies expecting `none`); report gesture accuracy on it and the "celebration on a correction" rate on `MISTAKES` (clap, cheer or heart there). Targets (Claude's call, see spec §8): celebration on a correction ≤ 5%, gesture accuracy ≥ 60%, every mood pass rate within 15 points of the Step 1 baseline.
- [ ] **Step 8: Browser check:** faked `/api/mood` `{"mood": "happy", "gesture": "bow"}` → reaction `bow`; `{"mood": "surprised", "gesture": "none"}` → `surprise`.
- [ ] **Step 9: Verify:** pytest + node tests, browser check, `uv run python experiments/mood_check.py` → targets met; paste both tables (baseline and new) into the PR. If a target is missed after 2 prompt tries, stop and report the numbers (the developer decides).
- [ ] **Step 10: Commit, push, PR** `feat: tutor names a gesture with her mood (Plan 6 Task 2)`. Developer feel test.
