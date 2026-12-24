# Mixamo body clips and a living face (delta to 2026-12-08-avatar-gestures-design.md)

Date: 2026-12-24. Status: built (Mistral), pending evaluation (Gemini) and the developer's look.

## Why

Developer, 2026-12-23: of a body-only Mixamo preview, "her body looks nice but she has no facial expressions so it ends up looking creepy". The CC0 pack's body motions also read as stiff next to Mixamo's. This delta replaces the body clips with the developer's picked Mixamo FBX files and gives the face the prototype's expression logic.

## What changed

### Body: Mixamo FBX clips preferred, CC0 per-role fallback

- The developer's 26 Mixamo FBX clips live in `~/.local/share/japanese-tutor/mixamo/` (outside git; Adobe's licence forbids passing on the raw files). The server serves only `*.fbx` from that folder at `/mixamo/<name>.fbx` (`TUTOR_MIXAMO_DIR` in config.py); path tricks, other file types, and missing folder/file are a plain 404. `GET /mixamo/` lists the available clip names (an empty list when the folder is missing), so the page only requests files that exist — a 404 would log a console error in the browser.
- `web/gestures.js` maps each role to its Mixamo clips, with the CC0 `.vrma` clips as the per-role fallback. One missing Mixamo clip falls back only for that role. Without the folder, everything works as before.
- Clip mapping (Mixamo name → role): idle → idle-weight, idle-stand, idle-short, idle-female; talking → talk-general, talk-question, talk-two-hands, talk-one-hand; wave → wave-small; bow → bow-formal, bow-informal, thankful; clap → clap (1.2 s, looped ~3×); happy → happy, clap, fist-pump, excited; cheer → fist-pump, excited; shy/relaxed → bashful; think → thinking, nod; angry → angry, pout (new); sad → sad (new, softened to 40% of its movement). surprised and heart keep the CC0 clips.
- A long reaction plays at most ~6 s, then fades back to the base.
- While an angry or sad Mixamo clip plays, the code-made angry/sad pose (motion.js `poseOffsets`) is not added on top.
- Hips stay in place (x/z pinned). VRM 0.x and 1.0 both work (three-vrm's `loadMixamoAnimation` retargets through the humanoid).
- Loading: idle clips first, then one file at a time; speech never waits. Only the clips the `/mixamo/` index lists are requested. The setup stage loads only the idle clips (`clips: "idle"`); the chat loads the rest. The longest main-thread block while loading is measured with a `PerformanceObserver` long-task watch (the synchronous FBX parses happen inside promises, where a timer cannot see them) plus hand-timed post-processing steps, and reported as `motionState().longestBlockMs`. Both sets are not loaded when the Mixamo one is complete.
- FBXLoader, fflate and NURBSCurve (three.js r187, MIT) are vendored into `web/vendor/three/examples/jsm/`; `loadMixamoAnimation.js` and `mixamoVRMRigMap.js` (three-vrm's official MIT example) are in `web/`.

### Face: living expressions (web/mouth.js, pure and node-tested)

- **Case bug fixed**: the default avatar calls its expression "Surprised"; names are now matched ignoring case (`findExpression`).
- **Rest face**: a gentle smile (`relaxed` 0.5) instead of a blank stare, also while listening and thinking.
- **Moods** (values from the prototype, all in the `FACE` constants for tuning): happy = soft smile (`relaxed` 1.0 + `happy` 0.15) with a short full eyes-closed smile (`happy` 1.0, ~0.6–2.0 s); angry 1.0; sad 0.95; surprised 0.65 settling to 0.25 after 1.6 s; shy/relaxed = `relaxed` 0.9 + `happy` 0.1; think = `sad` 0.25. Moods ease in and out (τ 200 ms), never snap. The old flat happy 0.6 (half-closed eyes) is gone.
- The mood face lasts at least as long as its reaction clip.
- Lip sync still follows the X-Mouth timeline; vowel shapes are capped when a mouth-opening mood (surprised, full happy) is active, so the mouth never goes too wide (`combineFace`).
- Blinks: irregular (1.8–5 s gap), sometimes double (18% chance); none while happy has the eyes closed.
- Eyes: small irregular darts around the learner, now and then a short look away; mostly at the learner while listening; eased (no jitter).
- Models missing some expressions still work (missing shapes are skipped).

## What did not change

- The CC0 clips in `web/motions/` are untouched; they are the fallback.
- The `/api/mood` call, mood enum, and turn-staleness rule are unchanged.
- Speech timing: motion and face never delay speech.
- Server binds to 127.0.0.1 only; no new network calls; tests never call the real Ollama or the network.
