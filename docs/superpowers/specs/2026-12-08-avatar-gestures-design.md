# Avatar gestures: she moves like a person, with the conversation

Date: 2026-12-08. Status: approved by the developer (approaches A and B, §3).
Builds on: `2026-12-07-avatar-design.md` §7 "Body motion" (this is its follow-up **B**, `.vrma` animations, and the "reactions" idea).

## 1. Intent

Developer, 2026-12-08: the avatar's movement "is stiff". After seeing a free pack of recorded motions played on the avatar:
"we can make the avatar move according to the scenario of the conversation", "like a human, if she's shocked she will put her hands on her face, if she's mad she will look mad".

So: after each reply she **reacts with her body** to what is happening in the conversation, then settles back into a natural idle. Recorded motions replace the code-made sway as the base, because a person recorded them and that reads as natural; code-made motion stays for small layered touches.

**Goals**
- A reaction per tutor reply that fits it (shock → hands to face, joy → clap, greeting → wave, thanks → bow).
- Natural idle while she waits and hand gestures while she talks, from recorded clips.
- Works on any `.vrm` (default avatar, the developer's own model, the 3 test avatars), VRM 0.x and 1.0.

**Non-goals (for now)**
- Motion driven by the place/scene (sitting in the park, etc.).
- A masculine motion set (the pack is feminine; a set from Mixamo, kept off the repo for licence reasons, is a later follow-up in the same shape).
- Walking, dancing, sitting.

**Anti-goals (a failure even if it works)**
- She drifts or walks out of frame.
- A cheerful gesture while she corrects the learner, or a jarring snap between motions.
- Speech waits for any of this (spec: she starts speaking within ~3 s; motion never adds delay).
- A clip that fails to load breaks the avatar (it falls back to today's motion).

## 2. Source of the motions

BOOTH item 9262554, 長生万屋, "【無料：CC0】VRMA（VRM用モーションファイル77個詰合せ）", free, **CC0** ("CC0で個人・法人問わず商用フリーです、好きなように自己責任でご活用願います。"). Made with generative AI by its author (CC0 sets no limit on that or on use with AI). CC0 lets us commit the clips to the repo and ship them; we credit the author anyway in `web/motions/README.md`.
Checked in a throwaway spike (2026-12-08): the clips load with `@pixiv/three-vrm-animation` 3.6.1 (same version as our `three-vrm` 3.6.1) and play on the default avatar; they carry only bone rotation/translation tracks (no expression or look-at tracks), so the face stays under the app's control. Some clips move the hips across the floor (a dance walked into the camera).

Library: vendor `@pixiv/three-vrm-animation` 3.6.1 `lib/three-vrm-animation.module.min.js` into `web/vendor/three-vrm-animation/` with its LICENSE (MIT), add it to the import map, and add a row to `docs/decisions/2026-12-avatar-choice.md`.

## 3. Approaches considered

- **A. Mood picks the motion** (no prompt change). The existing `/api/mood` answer (6 moods) maps to clips; code adds a fixed moment (wave at start). Reliable; limit: only ~6 reactions, many replies are neutral.
- **B. The model also names a gesture.** The same `/api/mood` call returns `{"mood", "gesture"}`; the gesture (wave, bow, clap, …) follows the words. More human; limit: a 9B model can pick oddly, so it must be scored.
- **C. Tune code-made motion only.** Cheapest, but still reads as "stiff"; rejected.

**Chosen (developer): A and B**, built as two tasks, A first (feel test), then B on top. Nothing from A is thrown away: B's gesture, when present, takes the reaction slot; with no gesture, A's mood mapping applies.

## 4. The design

### 4.1 Clips used (Claude's pick from the pack's descriptions; the developer vetoes any in the feel test)
Copied into `web/motions/` with short ASCII names (pack folder `立ち` = standing, `待機` = idle):

| Name | Source clip (pack path, file name as in the zip) | Used for |
|---|---|---|
| `idle-shy.vrma` | 待機/Standing shyly, hands clasped behind the back, gently swayin | idle |
| `idle-clasped.vrma` | 待機/clasped arm in standing and slightly outspoken, face side to | idle |
| `idle-foot.vrma` | 立ち/Standing with one foot turned inward, holding the ends of th | idle |
| `explain-1..4.vrma` | 待機/Standing, gesture with both hands as if explaining something (, 1, 3, 4) | talking |
| `wave.vrma` | 立ち/Standing, greet happily with a large wave. | greet / gesture `wave` |
| `wave-small.vrma` | 立ち/Standing close, gently waving with both hands and smiling wa | gesture `wave` (variant) |
| `bow.vrma` | 立ち/Standing, bow politely, then raise the head with a warm smil | gesture `bow` |
| `clap.vrma` | 立ち/Standing, clap happily and make a small jump in place. | happy / gesture `clap` |
| `fist-pump.vrma` | 立ち/Standing, make a small double fist pump with a joyful expres | happy / gesture `cheer` |
| `cheeks.vrma` | 立ち/Standing with both hands near the cheeks, smiling brightly w | happy |
| `surprise.vrma` | 立ち/Standing, cover the mouth with both hands in surprise and ta | surprised / gesture `shock` |
| `shy.vrma` | 立ち/Standing, smile shyly and scratch the back of the head with | relaxed / gesture `shy` |
| `cheek-tilt.vrma` | 立ち/Standing with one hand on the cheek, tilting the head and sm | relaxed / gesture `think` |
| `heart.vrma` | 立ち/Standing with one hand making a small heart gesture near the | gesture `heart` |

**Gap:** the pack has no angry or sad clip. For `angry` and `sad` she keeps today's code-made mood poses from `motion.js` (lean in stiffly / head and shoulders down) layered on the current base clip; no reaction clip plays.

### 4.2 What plays when (one base layer + one reaction slot)
- **Base layer, looping, crossfaded ~0.5 s:** an idle clip while she waits (a different idle picked at random every few loops); an `explain-*` clip while her voice plays. Base follows the existing "speaking" state.
- **Reaction slot, plays once, then crossfades back to the base (~0.4 s in/out):**
  - (A) when the mood for a reply arrives: happy → one of clap / fist-pump / cheeks; surprised → surprise; relaxed → shy or cheek-tilt; angry, sad, neutral → no clip (angry/sad use the code pose).
  - (A) fixed moment: chat starts (her opening line) → `wave`; it wins over that reply's mood or gesture reaction (the mood still sets the face). (No bow at End: End hides the chat view and the avatar at once, so it could not be seen; she bows through B on thanks or goodbye.)
  - (B) if the reply came with a gesture other than `none`, its clip plays instead of the mood's.
  - A new reaction replaces a running one; a reaction from an older turn is dropped (same turn-number rule as moods today).
  - Same clip twice in a row is avoided when there is a variant.
- **Code layer on top (motion.js), after the mixer each frame:** the listening lean while the learner holds to talk, the angry/sad pose, and the look at the camera. The code-made breathing/sway/nods are switched off while clips drive the body, and come back if clips are unavailable.
- **She stays in place:** hips x/z translation from clips is removed (vertical bob kept), so she never drifts.
- The mood still arrives after speech has started (current behaviour), so a reaction begins ~0.5–1 s into her line. Acceptable; nothing waits for it.

### 4.3 (B) The model names a gesture
- `/api/mood` answer becomes `{"mood": ..., "gesture": ...}`; gesture is one of `none, wave, bow, clap, cheer, shock, shy, think, heart` (enum in the JSON schema). Same call, same timeout, so no extra wait.
- Prompt rule (in `build_mood_prompt`): pick a gesture only when the reply clearly does that thing (a greeting → wave, thanks/apology → bow, praise → clap or cheer, being startled → shock); otherwise `none`. Never a celebratory gesture (clap, cheer, heart) on a reply that corrects the learner.
- Bad or missing gesture → `none` (like moods → neutral). `MoodResponse` gains `gesture`, default `none`.
- Scored with `experiments/mood_check.py` (extended): a small labelled set of replies per gesture plus correction replies; report gesture accuracy and "celebration on a correction" rate. Mood pass rates must not drop by more than 15 points (AGENTS.md rule).

### 4.4 Failure and fallbacks
- Library or a clip fails to load → log it, use today's code-made motion for the whole body. The avatar never breaks; the chat never shows an error for this.
- Own models: clips retarget through the VRM humanoid, so any VRM works; VRM 0.x handled by the library.
- Leaving the chat / switching avatar: stop the mixer and dispose clips with the avatar.

## 5. Constraints
- Everything local; no new network calls; clips (~4 MB) are served by our own server.
- GPU budget unchanged: animation is CPU-side bone maths, no new GPU load beyond what the avatar already draws.
- Speed target unchanged; browser-check timing must stay within spec.
- Pure logic (which clip for which mood/gesture/state, variant picking; stale-turn dropping stays in `requestMood`'s existing turn check) goes in a node-tested module (e.g. `web/gestures.js`), like `motion.js`.

## 6. Checks (tests first, per AGENTS.md)
- node tests: mapping mood/gesture → clip, idle/explain switching on the speaking state, no repeat when a variant exists, angry/sad → no clip.
- pytest (B): schema, `pick_gesture` fallback to `none`, `/api/mood` returns gesture.
- browser check: a clip actually plays (bones change beyond the code-made range) on the 3 test avatars; a surprised mood plays the surprise clip; hips x/z stay put; a 404 on a clip falls back to code motion without errors; timing still in spec.
- (B) `mood_check.py` gesture table pasted into the PR.

## 7. Left to the builder
Exact crossfade and hold times, how often idles rotate, how the reaction clip's end blends into the base, how motion.js's offsets are added on top of the mixer, and file layout beyond the names above.

## 8. Calls made here by Claude (not decided by the developer; correct any)
- The clip picks in §4.1 (developer: "these motions are already good and there are descriptions already").
- Angry and sad keep code poses (no clip exists).
- Wave at start. (Bow at End dropped while planning: End hides the avatar at once.)
- The gesture list for B, and "no celebration on a correction". Targets for B (set in the plan): celebration on a correction ≤ 5%, gesture accuracy ≥ 60% on a labelled set.
- B rides on the existing mood call (no second request).
- Feminine set only; masculine later.
