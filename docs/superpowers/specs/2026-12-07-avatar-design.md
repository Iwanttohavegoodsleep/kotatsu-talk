# Avatar with lip sync and moods (design)

Build step 6 of the main spec (`2026-12-05-japanese-tutor-design.md` §7).
Status: approved by the developer (2026-12-07).

## 1. Intent and why

An anime-style 3D girl plays the tutor during the conversation. Her mouth moves in
time with the tutor's Japanese speech, she blinks and breathes, and her face reacts to
how the conversation is going (smiles when it goes well, looks surprised or puzzled
when it doesn't).

**Why (developer, 2026-12-07):** "just eye candy, and it feels like you're talking to
someone." It is about presence, not about teaching mouth shapes. So lip sync has to
look natural, not be phonetically exact.

**Who uses it first:** the developer, a complete beginner (N5), on the dev machine
(RTX 3050 8 GB, Ryzen 5 5600X).

## 2. Goals, non-goals, anti-goals

**Goals**
1. A VRM avatar shows on the chat screen while a conversation runs.
2. **Lip sync:** while the tutor speaks, her mouth opens on each syllable with the
   shape of its vowel (あ い う え お), and closes on pauses and ん.
3. **Alive when idle:** she blinks at random intervals, breathes (slight body
   movement), and looks toward the learner.
4. **Moods:** each tutor reply gets a mood (happy, surprised, sad, relaxed, angry,
   neutral) that shows on her face while she says it, then eases back to neutral.
   **Angry is only for the character inside the role-play** (a grumpy shopkeeper, a
   friend who was stood up), **never for the learner's Japanese mistakes**, and it is
   shown softly (a pout, about half strength).
5. **A default avatar ships** (an anime girl, license allows redistribution), and the
   learner can **load their own `.vrm`**, which is remembered.
6. The speed target still holds: the tutor starts speaking within ~3 s of releasing
   the button (spec). The avatar adds no wait before speech.

**Non-goals (this step)**
- ~~Body animation beyond breathing/idle~~: changed by the developer after the feel
  test, see §7 "Body motion". Still out: walking, full gestures from recordings
  (motion-capture `.vrma` animations are a later follow-up).
- Final layout and look of the page: that is build step 7 (UI). This step places the
  avatar simply and sensibly.
- An avatar on the review screen (step 7 can decide).
- Lip sync for the review screen's ▶ (no avatar there).
- Moods driven by the learner's voice tone (v3 audio analysis is later).
- Choosing among several bundled avatars (one default + load your own).

**Anti-goals (would make this a failure even if it works)**
- Replies get slower, or Qwen gets pushed partly off the GPU by the avatar's drawing.
- The tutor's Japanese gets worse because the tutor prompt or reply format was changed
  for moods.
- A broken or missing avatar breaks the conversation. The avatar is decoration: if it
  can't load, chat and voice work exactly as today.
- Anything fetched from the internet at run time (CDN scripts, remote models).

## 3. Constraints

- **Hardware budget (AGENTS.md):** Qwen3.5 9B fills the GPU. Measured 2026-12-07:
  7.05 of 8 GB used with Qwen loaded, and `ollama ps` already shows **12% CPU / 88%
  GPU** with no avatar; replies are still fast (browser check median 1.2–1.5 s from
  release to speech). The Ryzen 5 5600X has no built-in graphics, so Chrome draws the
  avatar on the same RTX 3050. A few hundred MB more could move a little more of Qwen
  to the CPU: this is **measured** in the first task (see §6).
- **Browser:** the developer uses **Chrome** (hardware acceleration on). GPU numbers
  only count when measured there; the automated browser check runs headless Chromium,
  which usually draws WebGL on the CPU, so it checks behaviour, not GPU cost.
- **Everything local:** three.js and three-vrm are vendored into `web/vendor/` (ES
  module builds), never loaded from a CDN. Their MIT licenses are credited.
- Plain-JS page, no bundler (as today: `<script type="module">`).
- **No romaji, escaping rules, plain-English errors** as in AGENTS.md hard rules. Model
  output never reaches the page as HTML (the mood is one word from a fixed list).
- VRM 0.x and 1.0 files both load (three-vrm handles both).
- **License (main spec §5):** the default avatar's own embedded VRM license must allow
  redistribution; credited in the README and in the app. Live2D stays out.
- `"think": false` stays in `llm.py`.

## 4. Approaches considered (how the mood is decided)

| | Approach | Trade-off |
|---|---|---|
| A | The tutor model returns the mood with its reply (JSON: text + mood) | No extra call, but changes the tuned and scored tutor prompt and reply format; risks the Japanese quality. |
| **B ✅ chosen** | **A second, tiny call to the same model, in parallel with speech** | Tutor prompt untouched; no added wait (the face changes when the mood arrives, the measured mood call takes ~0.75 s warm, see §6); costs a little GPU time per turn, measured. If it fails, she stays neutral. |
| C | Keyword rules in code (いいですね → happy, ？ → surprised) | Free and instant, but reacts to words, not to how the conversation is going. |

The developer picked **B** (2026-12-07).

How the avatar is drawn (three.js + three-vrm, VRM files) and lip sync driven by
VOICEVOX's per-syllable timing were already decided in the main spec (§7).

## 5. How it works

### 5.1 Flow for one tutor turn

```
reply text arrives (/api/chat, as today)
 ├─► POST /api/speak  → WAV + mouth timeline (header) → play audio, drive the mouth
 └─► POST /api/mood   → {"mood": "happy"}               → set the face when it arrives
```

Both requests start as soon as the reply text is in. Speech never waits for the mood.
If the mood arrives after the audio ended or after a newer turn started, it is dropped
(same stale-answer idea as `isStale` / `reviewSeq`).

### 5.2 Server

- **`/api/speak` keeps returning the WAV** (existing callers and tests unchanged) and
  adds a header **`X-Mouth`**: compact ASCII JSON, a list of `[start_ms, vowel]` with
  vowel in `a i u e o` or `-` (mouth closed: pause, ん, っ, end). Built from the
  `audio_query` result VOICEVOX already computes before synthesis:
  `prePhonemeLength`, each mora's `consonant_length` + `vowel_length`, `pause_mora`,
  scaled by `speedScale` (slow speed stretches the timeline the same way it stretches
  the audio). Header is exposed to the page (same origin, so no CORS step needed).
- **`POST /api/mood`**: body = level, scenario, the last few messages (same shape as
  `/api/chat`'s `messages`, capped, e.g. last 6) and the new reply text. One
  `chat_json` call with a schema whose only field is
  `mood: "happy" | "surprised" | "sad" | "relaxed" | "angry" | "neutral"`, a short mood
  prompt in `prompts.py` (English instructions; "react as the character would to how
  the conversation is going"; angry only for the character's own reasons inside the
  story, never because the learner's Japanese has mistakes), a short timeout (a few
  seconds). Response `{"mood": ...}`.
  Anything unexpected → `"neutral"`; a mood call never returns an error the learner
  sees (the page shows nothing for a failed mood).
- The tutor prompt (`build_system_prompt`) and `/api/chat` are not changed.
- **Default avatar file:** served from `web/avatars/` (static, like the page). Kept in
  the repo if it is small enough (≲ 15 MB); otherwise fetched once by a models-style
  command into `~/.cache/japanese-tutor/` like the speech model. Builder's call by size.

### 5.3 Page

- **Where:** on the chat screen, the avatar sits in a panel above the messages
  (roughly the top third of the window, head and shoulders framed). Simple; step 7
  revisits layout. Sketch:

```
┌──────────────────────────────────────┐
│          [ anime girl, head &        │
│            shoulders, ~1/3 height ]   │
├──────────────────────────────────────┤
│ tutor: いらっしゃいませ…  [Show English][Replay]
│ you:   ラーメンをください                 │
│ …                                       │
├──────────────────────────────────────┤
│ [ type here…        ] [Send] [Hold to talk] [End] │
└──────────────────────────────────────┘
```

- **New module `web/avatar.js`** (three.js + three-vrm): load a VRM (default, or the
  learner's), camera framed on the head, soft light, render loop.
  - **Frame rate capped** (e.g. 30 fps) and the canvas sized to its panel, to keep GPU
    use small; rendering pauses when the chat screen is hidden or the tab is in the
    background.
  - **Lip sync:** each frame, read the player's `audio.currentTime`, find the current
    `[start_ms, vowel]` entry, and ease the matching mouth expression (`aa ih ou ee oh`)
    toward an open weight and the others toward 0 (smooth, ~60–80 ms blend, so it looks
    natural, not snappy). Audio stops (End, talk over her, a new turn) → mouth closes.
  - **Idle:** random blinks (every ~2–6 s), a slow breathing motion of the upper body,
    eyes looking at the camera.
  - **Mood:** set the matching emotion expression (`happy surprised sad relaxed angry`)
    to a moderate weight (not 1.0, so lip sync and blinks still read; angry lower, about
    half, so it reads as a pout), hold it while she
    speaks that reply, ease back to neutral a moment after the audio ends. Happy and
    blink both close the eyes on many models: blink is reduced while happy is strong.
  - **Any VRM works (model-agnostic):** the app only uses VRM's standard expression
    and bone names, never anything specific to one character.
    - Uses only the expressions the loaded model has; a missing one is skipped.
    - The camera is framed on the model's own **head bone**, so tall, short or chibi
      characters are framed right.
    - If a model has only some mouth shapes (e.g. just `aa`), lip sync uses what it
      has for every syllable instead of staying still.
    - Other formats (Live2D, MMD, FBX, plain glTF) are not loaded; the load-your-own
      message says the file must be a `.vrm`.
    - Swapping the avatar does not change the voice or the tutor's personality.
- **Pure logic in its own module (`web/mouth.js`) with `node --test` tests:** timeline
  lookup (time → vowel), blend weights, mood → expression weights, stale-mood drop.
  WebGL itself is not unit tested.
- **Player:** gains a way for the avatar to read the current audio element/time and the
  mouth timeline for the clip that is playing (the timeline travels with the blob).
- **Load your own avatar:** on the setup screen, "Avatar: Default ▾ / Load .vrm…". The
  chosen file is stored in the browser (IndexedDB) and used next time. A file that
  fails to load → plain message ("That file couldn't be loaded as a VRM avatar. Using
  the default.") and the default is used.
- **Credits:** the default avatar's name, author and license appear in the README and
  in the app next to the existing voice credit.
- **Failure:** WebGL missing, avatar load error, vendor file missing → the panel shows
  a short plain message (or collapses) and the chat works as today.

## 6. How we know it works

**Already measured (2026-12-07, before this design was approved; `experiments/results/2026-12-07-mood-call-timing.md`):** a mood-style call
(81 prompt tokens, JSON schema) takes ~0.75 s warm, and it does **not** slow the next
tutor reply: over 5 rounds of a 20-turn conversation, tutor replies took 0.65 s median
normally and 0.55 s right after a mood call (re-reading the ~700-token conversation
costs ~0.2 s anyway). So the mood call stays as designed.

**Measure first (a throwaway spike in `experiments/`, before the page work), in Chrome
with hardware acceleration, Qwen loaded:**
- GPU memory before and while the avatar renders (`nvidia-smi`), Qwen's CPU/GPU split
  (`ollama ps`, today 12%/88%), and `/api/chat` reply time over ~10 turns with and
  without the avatar on screen.
- **Rule: the speed target wins.** If the avatar makes replies noticeably slower (the
  timing check limits: median ≤ 2000 ms, slowest < 3000 ms, release to speech), apply
  in order and stop at the first that fits: (1) smaller canvas and lower frame rate;
  (2) an **"Avatar: on/off"** setting (default on if it fits, off if not); report the
  numbers to the developer either way.

**Unit tests (pytest, fake VOICEVOX/Ollama):** mouth timeline from a recorded
`audio_query` (vowels, pauses, ん, っ, slow speed scaling); `X-Mouth` header present
and ASCII; `/api/mood` returns a listed mood, unknown/garbage → neutral, model error →
neutral without a learner-facing error; tutor prompt unchanged.

**Scored mood check (`experiments/mood_check.py`, needs Ollama, like `review_check.py`):**
fixed short conversations, 3 reps, run against the real `/api/mood` steps:
- **Learner mistakes, nothing to be angry about in the story** (several wrong particles
  or conjugations, polite friendly scene): **angry ≤ 5%** of these replies (8 conversations × 3 reps = 24 replies: at most 1 angry). This is the
  gate for allowing angry; if it fails after tuning the mood prompt (up to 3 tries, as
  in Plan 3), stop and report to the developer.
- **The character has a reason** (the learner insults the food, is very late, cancels
  plans): angry or sad appears at least sometimes (reported, not a gate).
- **Things go well** (learner orders fine, thanks her): happy or relaxed most of the
  time (reported, not a gate).
- Time per mood call (median / slowest).

**Unit tests (node --test):** `web/mouth.js` logic (lookup, blending, mood weights,
stale drop).

**Browser check (`experiments/browser_check.py`, extended):**
- The avatar canvas shows and draws (non-blank pixels) on the chat screen.
- While the tutor speaks, mouth expression weights change; after the audio ends the
  mouth is closed.
- A mood arrives and its expression weight rises; a late mood for an old turn is
  dropped.
- **Any VRM the learner brings must work (developer, 2026-12-07: "don't focus too much
  on the default, make sure it works with models given by the user").** Every avatar
  check runs on **3 different test avatars**: a VRoid VRM 0.x girl, a VRM 1.0 model, and
  one from another tool with different proportions and missing expressions (one of
  them a typical heavy VTuber model). Each loads through "Load .vrm…"; lip sync, moods,
  blinks and framing work on all three, and the choice is remembered after a reload.
  The default is simply one of them that may be redistributed.
- Failure cases: avatar file 404 / broken `.vrm` → plain message, chat still works;
  `/api/mood` error or slow → speech plays on time, face stays neutral; WebGL disabled
  → chat works.
- The existing timing checks still pass (median ≤ 2000 ms, slowest < 3000 ms) with the
  avatar on (behaviour check; the GPU cost is the spike's job, in Chrome).

**Developer:** how she looks and feels (the eye-candy test), and whether the moods fit.

## 7. Decided by the developer (2026-12-07)

- Purpose: eye candy and the feeling of talking to someone.
- Test avatar: an anime girl.
- She reacts to how the conversation is going.
- Mood approach B: a second small call to the same model, in parallel with speech.
- **Angry is allowed**, for the character inside the story only, never at the
  learner's mistakes, shown softly; checked by the scored mood check (§6).
- Build order: 6 avatar, **7 UI**, **8 setup script** (setup moved from 7 to 8).
- Browser: Chrome. GPU cost is measured there.
- Asked "are you sure the GPU is the bottleneck?": measured instead of assumed (§6);
  the mood call doesn't slow replies, the avatar's GPU cost is still to measure.

### Body motion (developer, 2026-12-07, after the Task 5 feel test)

"They are kinda boring and look like pictures, they just blink and move their mouths."
Chosen: **A now, B later**, and **lively**.
- **A (now): motion made in code** on the normalized humanoid bones, so it works on
  any `.vrm` with no new files or libraries and no extra GPU cost:
  - always: visible breathing (chest, shoulders), a sway of the upper body and hips,
    head drifts and tilts, a glance to the side every ~8–15 s;
  - while she speaks: head nods and bobs with the syllables, a lean forward, arm and
    hand movement;
  - with her mood: happy (head tilt, bounce), sad (head and shoulders down),
    surprised (lean back, head up), angry (lean in, stiff), relaxed (slower, tilted);
  - while the learner holds to talk: she leans in and tilts her head (listening).
  The pose is a pure function of time and state (`web/motion.js`, tested in node);
  `avatar.js` eases toward it each frame. VRM 0.x models get x and z mirrored, like
  the arms fix in Task 5.
- **B (later): motion-capture `.vrma` animations** (free packs, licences and
  `@pixiv/three-vrm-animation` to research first), layered under A's reactions.
- Feel test (developer, 2026-12-07, own model): "wow its soo good"; lively is right.
- **Later idea (developer):** one-off *reactions* when a mood arrives, before she
  settles into its pose: a happy hop, an angry huff/pout, a surprised jump back, a sad
  sigh ("she moves based on the convo"). Small ones can be made in code; big full-body
  ones (jumping, crossing arms) want B's `.vrma` animations, so B's research comes first.

## 8. Calls made in this design (not decided by the developer; correct any)

- Six moods: happy, surprised, sad, relaxed, angry, neutral (the standard VRM set).
- Angry's gate: ≤ 5% angry on mistake-only conversations (§6).
- Model-agnostic: head-bone framing, partial mouth-shape fallback, every avatar check
  run on 3 different test VRMs (developer said "yeah ok", then "make sure it works with
  models given by the user", 2026-12-07).
- Avatar panel above the messages, head and shoulders; layout polish left to step 7.
- Mouth timings travel as an `X-Mouth` header on the existing `/api/speak`, so its
  callers and tests stay as they are.
- Frame rate capped at ~30 fps, rendering paused when hidden.
- Load-your-own `.vrm` is included now (it is in the main spec's v1 feature list),
  stored in IndexedDB.
- Moods are held while she speaks and ease back to neutral afterwards.
- No avatar on the review screen in this step.
- If the avatar costs too much speed: smaller/slower drawing first, then an
  "Avatar: on/off" setting (§6).

## 9. Sources (research summary given to the developer, 2026-12-07)

- VRoid Studio sample models released under CC0 (OpenGameArt listing); some files'
  embedded license differs from the listing, so the embedded VRM meta must be checked:
  https://opengameart.org/content/vroid-studio-cc0-models , https://vrm.dev/en/vrm/meta/license/ ,
  https://vrm.dev/en/licenses/1.0
- Standard VRM expressions (happy, angry, sad, relaxed, surprised, neutral; aa ih ou ee
  oh; blink; look*), weights 0–1, not every model has all; happy and blink overlap:
  https://dohaicuong.github.io/three-vrm-utils/docs/hooks/use-vrm-expression-manager/ ,
  https://app.unpkg.com/sandai-react@0.1.7/files/dist/r3f-vrm/src/utils/ExpressionManager.d.ts ,
  https://dev.to/yokomachi/controlling-vrm-character-motions-for-an-ai-agent-on-the-web-3gga

## 10. Left to the builder

- Which CC0 anime-girl VRM to ship (embedded license checked and quoted in the
  credit); whether it lives in the repo or is fetched once (by size).
- three.js / three-vrm versions (current releases, researched, written down) and how
  they are vendored.
- Exact mood prompt wording, the message cap, the mood timeout.
- Exact easing times, blink timing, breathing amplitude, camera framing, mood weights.
- Exact `X-Mouth` format details (rounding, how `っ` and devoiced vowels are treated).
