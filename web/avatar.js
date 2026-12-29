// The avatar: draws a VRM model on a canvas with three.js + three-vrm.
// Its mouth follows player.mouth while the audio plays, its face shows the mood
// set by setMood (mouth.js: rest face, mood faces, blinks, eye darts), and its
// body plays recorded clips (gestures.js: Mixamo FBX preferred, CC0 .vrma
// fallback per role; motion.js code-made pose when no clips are available).
// createAvatar throws if WebGL can't start; load() rejects if the model can't load.

import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";
import {
  vowelAt,
  mouthTargets,
  ease,
  moodTargets,
  combineFace,
  blinkScale,
  blinkShape,
  nextBlink,
  eyeDart,
  findExpression,
  FACE,
} from "./mouth.js";
import { bodyPose, poseOffsets, springTo, BONES } from "./motion.js";
import {
  ALL_MIXAMO,
  MIXAMO_IDLE,
  MIXAMO_EXPLAIN,
  MIXAMO_MOOD_REACTIONS,
  MIXAMO_GESTURE_CLIPS,
  CLAP_REPEAT,
  MAX_REACTION_S,
  SAD_STRENGTH,
  baseFor,
  basePool,
  gesturePool,
  pickClip,
  reactionFor,
  poseSuppressedByClip,
} from "./gestures.js";
import { loadMixamoAnimation } from "./loadMixamoAnimation.js";

const MAX_TEXTURE = 1024; // longer side, px: saves GPU memory for the tutor model
const MOOD_TAU_MS = FACE.MOOD_TAU_MS;
const POSE_TAU_MS = 180; // body pose easing: smooths jumps when speaking, mood or listening change
const MOOD_HOLD_MS = 1000; // after the speech ends, the mood fades back to neutral after this
const BASE_FADE_S = 0.5; // crossfade between base clips (idle/talking, idle rotation)
const REACTION_FADE_S = 0.4; // crossfade of the one-shot reaction in and out
const EYE_TAU_S = 0.04; // eye dart easing (no jitter)

// Throws if source can't be read as a VRM model. Parses only: nothing is drawn or
// uploaded to the GPU. Used to check a picked file before it is saved.
export async function checkVrm(source) {
  const loader = new GLTFLoader();
  loader.register((parser) => new VRMLoaderPlugin(parser));
  const gltf = await loader.parseAsync(source, "");
  const vrm = gltf.userData.vrm;
  if (!vrm || !vrm.humanoid) throw new Error("not a VRM model");
  VRMUtils.deepDispose(vrm.scene);
}

// The names of the Mixamo clips the server actually has (no extension). Asked
// once before loading, so a missing folder or clip is never requested: a 404
// would log a console error in the browser. Any failure means "none".
async function fetchMixamoIndex() {
  try {
    const res = await fetch("/mixamo/");
    if (!res.ok) return new Set();
    const data = await res.json();
    const list = Array.isArray(data && data.clips) ? data.clips : [];
    return new Set(list.filter((n) => typeof n === "string"));
  } catch {
    return new Set();
  }
}

export function createAvatar(canvas, { player, fps = 30, clips = "all" } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8a8a, 1.6));
  const sun = new THREE.DirectionalLight(0xffffff, 1.0);
  sun.position.set(1, 2, 3);
  scene.add(sun);
  const camera = new THREE.PerspectiveCamera(25, 1, 0.1, 20);

  let vrm = null;
  let available = new Set();
  let headBone = null;
  let bones = {}; // BONES name → normalized bone node, for the bones this model has
  let mirror = 1; // -1 for VRM 0.x: rotateVRM0 turns it 180°, which mirrors x and z
  let listening = false;
  let listenPose = { value: 0, velocity: 0 }; // how far she leans in to listen, 0..1, eased
  let poseMood = "neutral"; // the mood whose pose is showing (kept while it fades out)
  let poseMoodLevel = 0; // 0..1, eased
  const weights = {};
  let mood = "neutral";
  let moodSince = 0; // when the current mood was set (for time-dependent faces)
  let spokeSinceMood = false;
  let lastSpeakingAt = 0;
  let active = false;
  let rafId = null;
  const step = 1000 / fps;
  let lastDraw = -Infinity;
  let prevDraw = null;

  // Blink state: blinkQueue holds upcoming blink start times (ms); blinkStart is
  // when the current blink began (null when not blinking). A double blink is just
  // two entries close together in the queue.
  let blinkQueue = [];
  let blinkStart = null;

  // Eye dart state: the look-at target eases toward eyeTarget.
  const eyeTarget = new THREE.Object3D();
  scene.add(eyeTarget);
  const eyeWant = new THREE.Vector3();
  const eyeTmp = new THREE.Vector3();
  let nextEyeAt = 0;

  // Recorded clips: Mixamo FBX preferred, CC0 .vrma as per-role fallback.
  // Two stores keyed by clip name (no extension); a name in both resolves to
  // the Mixamo one. clipsOn when every base role has at least one clip.
  let mixer = null;
  let mixamoClips = {}; // name → AnimationClip (from /mixamo/<name>.fbx)
  let cc0Clips = {}; // name → AnimationClip (from /motions/<name>.vrma)
  let clipsOn = false;
  let clipsLoaded = false; // every clip has loaded or failed (clipsOn comes earlier)
  let clipToken = 0; // a newer load() discards the clips still loading
  let baseKind = null; // "idle" | "explain" | null
  let baseAction = null;
  let lastIdleClip = null;
  let reactionAction = null;
  let reactionName = null;
  let reactionMood = null; // the mood whose clip is playing (for pose suppression)
  let reactionEndAt = 0; // when the reaction will finish (clip end or MAX_REACTION_S)
  let hipsRest = null; // { x, z }: the hips stay in place, clips carry only the y bob
  let longestStepMs = 0; // longest hand-timed synchronous step while loading clips
  // Long main-thread tasks observed from page load. The synchronous FBX parses
  // block for ~100 ms each inside a promise, where a timer around the await
  // cannot see them; long-task entries can. Kept as a short list, attributed
  // to the per-clip load windows below when read (motionState().longestBlockMs).
  const longtasks = [];
  // One window per clip load: from just before its fetch to just after its
  // parse and post-processing. Only long tasks starting inside a window count
  // as clip-loading blocks, so unrelated work during the load is not blamed.
  const clipWindows = [];
  // Draw-task intervals (rAF timestamp → end of the frame's work). A long task
  // that is a draw — shader compilation when a new model first renders can
  // spill into a later frame — is a cost of showing the model, not of loading
  // clips, so these are excluded when the block is read.
  const drawWindows = [];
  if (typeof PerformanceObserver !== "undefined") {
    try {
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) {
          longtasks.push({ start: e.startTime, duration: e.duration });
          if (longtasks.length > 300) longtasks.shift();
        }
      }).observe({ entryTypes: ["longtask"] });
    } catch {
      // Long tasks not observable here: the hand-timed steps still count.
    }
  }

  // The longest main-thread block while loading clips: the observed long tasks
  // that started inside a clip-load window (the FBX parses) and the hand-timed
  // synchronous steps. Draw tasks (shader compilation) are excluded.
  function longestBlockMs() {
    let max = longestStepMs;
    for (const e of longtasks) {
      if (!clipWindows.some((w) => e.start >= w.start && e.start <= w.end)) continue;
      if (drawWindows.some((w) => e.start >= w.start - 20 && e.start <= w.end)) continue;
      max = Math.max(max, e.duration);
    }
    return max;
  }

  // The loaded name sets, for the pure pool functions in gestures.js.
  const mixamoLoaded = () => new Set(Object.keys(mixamoClips));
  const cc0Loaded = () => new Set(Object.keys(cc0Clips));

  // Resolves a clip name to its AnimationClip, Mixamo first on a name collision.
  function getClip(name) {
    return mixamoClips[name] || cc0Clips[name] || null;
  }

  // Whether a name came from the Mixamo set (for playback rules like clap repeat).
  function isMixamo(name) {
    return name in mixamoClips;
  }

  function resize() {
    const w = canvas.clientWidth || 600;
    const h = canvas.clientHeight || 400;
    if (canvas.width !== w || canvas.height !== h) {
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }
  }

  async function load(source) {
    const loader = new GLTFLoader();
    loader.register((parser) => new VRMLoaderPlugin(parser));
    const gltf = typeof source === "string" ? await loader.loadAsync(source) : await loader.parseAsync(source, "");
    const next = gltf.userData.vrm;
    if (!next) throw new Error("not a VRM model");
    capTextures(next.scene);
    if (vrm) {
      scene.remove(vrm.scene);
      VRMUtils.deepDispose(vrm.scene);
    }
    VRMUtils.rotateVRM0(next); // VRM 0.x faces the other way
    vrm = next;
    scene.add(vrm.scene);
    vrm.scene.updateMatrixWorld(true);

    available = new Set(vrm.expressionManager ? Object.keys(vrm.expressionManager.expressionMap) : []);
    for (const k of Object.keys(weights)) delete weights[k];
    mood = "neutral";
    moodSince = performance.now();
    headBone = vrm.humanoid.getNormalizedBoneNode("head");
    mirror = vrm.meta && vrm.meta.metaVersion === "0" ? -1 : 1;
    bones = {};
    for (const name of BONES) {
      const node = vrm.humanoid.getNormalizedBoneNode(name);
      if (node) bones[name] = node;
    }
    poseMood = "neutral";
    poseMoodLevel = 0;
    resetClips();
    mixer = new THREE.AnimationMixer(vrm.scene);
    mixer.addEventListener("finished", onMixerFinished);
    const hipsNode = vrm.humanoid.getNormalizedBoneNode("hips");
    hipsRest = hipsNode ? { x: hipsNode.position.x, z: hipsNode.position.z } : null;
    applyPose(performance.now() / 1000, 0); // straight into the pose: no T-pose on the first frame
    vrm.update(0);
    frameHead();
    if (vrm.lookAt) vrm.lookAt.target = eyeTarget;
    loadClips(); // not awaited: speech never waits for motion
    return new Set(available);
  }

  // Loads the recorded clips. Mixamo FBX first (idle clips first, then one file
  // at a time so the page never freezes); then the CC0 fallback for any role
  // whose Mixamo clips did not load. surprised and heart have no Mixamo clip:
  // their CC0 clips always load. Only the files the server's /mixamo/ index
  // lists are requested, so a missing folder or clip never 404s (a 404 would
  // log a console error in the browser). With clips: "idle" (the setup stage)
  // only the idle clips load. Any failure is silent (console.warn only).
  async function loadClips() {
    const token = ++clipToken;
    longestStepMs = 0;
    clipWindows.length = 0;
    const idleOnly = clips === "idle"; // the setup stage needs only the idle clips
    const hipsNode = vrm.humanoid.getNormalizedBoneNode("hips");
    const hipsTrackName = hipsNode ? `${hipsNode.name}.position` : null;

    // Pins the hips x/z so she stays in place (keeps the y bob).
    const pinHips = (clip) => {
      if (!hipsTrackName) return;
      for (const track of clip.tracks) {
        if (track.name !== hipsTrackName) continue;
        for (let i = 0; i + 2 < track.values.length; i += 3) {
          track.values[i] = track.values[0];
          track.values[i + 2] = track.values[2];
        }
      }
    };

    // Keeps only bone rotation/position tracks: the face stays under the app.
    const boneTracksOnly = (clip) => {
      clip.tracks = clip.tracks.filter(
        (t) => !t.name.startsWith("VRMLookAt") && (t.name.endsWith(".quaternion") || t.name.endsWith(".position")),
      );
      return clip;
    };

    // Softens a clip's rotations to `strength` of their movement (slerp from the
    // first keyframe). Used for sad: at full strength her face disappears and the
    // hair sticks out sideways (prototype finding).
    const soften = (clip, strength) => {
      const q0 = new THREE.Quaternion();
      const q = new THREE.Quaternion();
      for (const t of clip.tracks) {
        if (!t.name.endsWith(".quaternion")) continue;
        q0.fromArray(t.values, 0);
        for (let i = 0; i < t.values.length; i += 4) {
          q.fromArray(t.values, i);
          q0.clone().slerp(q, strength).toArray(t.values, i);
        }
      }
      return clip;
    };

    // Measures the main-thread block of a synchronous step. (The FBX parses
    // inside the awaits are caught by the long-task observer above.)
    const measure = (fn) => {
      const t0 = performance.now();
      const result = fn();
      longestStepMs = Math.max(longestStepMs, performance.now() - t0);
      return result;
    };

    // Turns the clips on as soon as both base roles have a clip (the stage: only
    // idle), while the rest is still loading: the opening wave comes about 2 s
    // after Start, and all clips together take longer than that.
    const turnOnWhenReady = () => {
      if (clipsOn) return;
      const idleOk = basePool("idle", mixamoLoaded(), cc0Loaded()).length > 0;
      const explainOk = idleOnly || basePool("explain", mixamoLoaded(), cc0Loaded()).length > 0;
      if (!idleOk || !explainOk) return;
      clipsOn = true;
      startBase("idle");
    };

    // --- Pass 1: Mixamo FBX clips, idle first, then one at a time ---
    // Only the files the server's index lists: a missing folder or clip is
    // never requested.
    const availableMx = await fetchMixamoIndex();
    if (token !== clipToken || !vrm) return;
    const mixamoOrder = (idleOnly
      ? [...MIXAMO_IDLE]
      : [
          // What the opening line needs comes first: one idle, one talking clip, the wave.
          ...new Set([
            MIXAMO_IDLE[0],
            MIXAMO_EXPLAIN[0],
            ...MIXAMO_GESTURE_CLIPS.wave,
            ...MIXAMO_IDLE,
            ...MIXAMO_EXPLAIN,
            ...ALL_MIXAMO,
          ]),
        ]
    ).filter((n) => availableMx.has(n));
    for (const name of mixamoOrder) {
      if (token !== clipToken || !vrm) return;
      const wStart = performance.now();
      try {
        const clip = await loadMixamoAnimation(`/mixamo/${name}.fbx`, vrm);
        if (token !== clipToken || !vrm) return;
        measure(() => {
          boneTracksOnly(clip);
          pinHips(clip);
          if (name === "sad") soften(clip, SAD_STRENGTH);
        });
        mixamoClips[name] = clip;
        clipWindows.push({ start: wStart, end: performance.now() });
        turnOnWhenReady();
      } catch (err) {
        // Missing or broken file: this role falls back to its CC0 clip below.
        console.warn(`mixamo clip ${name}:`, err && err.message ? err.message : err);
      }
    }
    if (token !== clipToken || !vrm) return;

    // --- Pass 2: CC0 fallback for roles whose Mixamo clips did not load ---
    // A role needs its CC0 clips when no Mixamo clip for it loaded. surprised
    // and heart have no Mixamo clip at all: their CC0 clips always load.
    const mx = mixamoLoaded();
    const needCc0 = new Set();
    const allRoles = [
      { mixamo: MIXAMO_IDLE, cc0: ["idle-shy", "idle-clasped", "idle-foot"] },
      { mixamo: ["talk-general", "talk-question", "talk-two-hands", "talk-one-hand"], cc0: ["explain-1", "explain-2", "explain-3", "explain-4"] },
      { mixamo: MIXAMO_GESTURE_CLIPS.wave, cc0: ["wave", "wave-small"] }, // early: the opening line waves
      { mixamo: MIXAMO_MOOD_REACTIONS.happy, cc0: ["clap", "fist-pump", "cheeks"] },
      { mixamo: MIXAMO_MOOD_REACTIONS.relaxed, cc0: ["shy", "cheek-tilt"] },
      { mixamo: MIXAMO_MOOD_REACTIONS.angry, cc0: [] },
      { mixamo: MIXAMO_MOOD_REACTIONS.sad, cc0: [] },
      { mixamo: [], cc0: ["surprise"] }, // surprised: always CC0
      { mixamo: MIXAMO_GESTURE_CLIPS.bow, cc0: ["bow"] },
      { mixamo: MIXAMO_GESTURE_CLIPS.clap, cc0: ["clap"] },
      { mixamo: MIXAMO_GESTURE_CLIPS.cheer, cc0: ["fist-pump"] },
      { mixamo: MIXAMO_GESTURE_CLIPS.shy, cc0: ["shy"] },
      { mixamo: MIXAMO_GESTURE_CLIPS.think, cc0: ["cheek-tilt"] },
      { mixamo: [], cc0: ["heart"] }, // heart: always CC0
    ];
    // The setup stage (clips: "idle") needs only the first role: the idle clips.
    const roles = idleOnly ? allRoles.slice(0, 1) : allRoles;
    for (const role of roles) {
      const anyMixamo = role.mixamo.some((n) => mx.has(n));
      if (!anyMixamo) for (const n of role.cc0) needCc0.add(n);
    }
    // Don't load both sets when the Mixamo one is complete: only fetch CC0 names
    // that are actually needed as a fallback.
    if (needCc0.size > 0) {
      const { VRMAnimationLoaderPlugin, createVRMAnimationClip } = await import("@pixiv/three-vrm-animation");
      const loader = new GLTFLoader();
      loader.register((parser) => new VRMAnimationLoaderPlugin(parser));
      for (const name of needCc0) {
        if (token !== clipToken || !vrm) return;
        // Skip a CC0 name that a Mixamo clip already provided (e.g. "clap").
        if (name in mixamoClips) continue;
        const wStart = performance.now();
        try {
          const gltf = await loader.loadAsync(`/motions/${name}.vrma`);
          if (token !== clipToken || !vrm) return;
          const vrmAnimation = (gltf.userData.vrmAnimations || [])[0];
          if (!vrmAnimation) throw new Error("no vrmAnimation in the file");
          const clip = measure(() => {
            const c = createVRMAnimationClip(vrmAnimation, vrm);
            boneTracksOnly(c);
            pinHips(c);
            return c;
          });
          cc0Clips[name] = clip;
          clipWindows.push({ start: wStart, end: performance.now() });
          turnOnWhenReady();
        } catch (err) {
          console.warn(`motion clip ${name}:`, err && err.message ? err.message : err);
        }
      }
    }
    if (token !== clipToken || !vrm) return;

    clipsLoaded = true;
    if (!clipsOn) console.warn("motion clips: a base clip is missing, using the code-made motion");
  }

  function resetClips() {
    clipToken += 1;
    // A new model load drops the previous clip-load measurement: its windows
    // belong to the old model's clips.
    clipWindows.length = 0;
    longestStepMs = 0;
    if (mixer) mixer.stopAllAction();
    mixamoClips = {};
    cc0Clips = {};
    clipsOn = false;
    clipsLoaded = false;
    baseKind = null;
    baseAction = null;
    lastIdleClip = null;
    reactionAction = null;
    reactionName = null;
    reactionMood = null;
    reactionEndAt = 0;
    hipsRest = null;
  }

  // Fades a clip out from the weight it has now. three.js always starts a fade-out
  // at full weight, which made the body jump when a clip was cut while fading in.
  function fadeOutFromNow(action, secs) {
    const from = action.getEffectiveWeight();
    action.stopFading();
    action.weight = from;
    action.fadeOut(secs);
  }

  // Fades the base back in once no reaction is playing.
  function fadeBaseIn() {
    if (!baseAction || reactionAction) return;
    const from = baseAction.getEffectiveWeight();
    if (from > 0.999) return;
    if (from > 0.001) {
      // Still partly showing (a reaction was cut early): rise from here, without
      // restarting the clip. three.js has no public call that fades in from a
      // weight other than 0, so this uses the one behind fadeIn (three is vendored).
      baseAction.stopFading();
      baseAction.weight = 1;
      baseAction._scheduleFading(BASE_FADE_S, from, 1);
      return;
    }
    // startBase() parked the base with setEffectiveWeight(0), which zeroes the
    // base weight that fading multiplies — restore it before fading back in.
    baseAction.weight = 1;
    baseAction.reset().fadeIn(BASE_FADE_S).play();
  }

  function fadeBaseOut(secs) {
    if (baseAction && baseAction.getEffectiveWeight() > 0.001) fadeOutFromNow(baseAction, secs);
  }

  // Starts the looping base layer of the given kind, crossfaded from the old one.
  // While a reaction plays, the new base starts at weight 0 and only fades in
  // when the reaction ends (the reaction replaces the base, not blends with it).
  function startBase(kind) {
    const pool = basePool(kind, mixamoLoaded(), cc0Loaded());
    const name = kind === "explain"
      ? pickClip(pool, null, Math.random())
      : pickClip(pool, lastIdleClip, Math.random());
    const clip = name ? getClip(name) : null;
    if (!clip || !mixer) return;
    lastIdleClip = name;
    const next = mixer.clipAction(clip);
    next.reset();
    // three.js keeps one action per clip, and reset() leaves .weight alone: a clip
    // parked earlier (setEffectiveWeight(0)) would come back invisible.
    next.weight = 1;
    next.setLoop(kind === "explain" ? THREE.LoopRepeat : THREE.LoopOnce, kind === "explain" ? Infinity : 1);
    next.clampWhenFinished = true;
    next.enabled = true;
    fadeBaseOut(BASE_FADE_S);
    if (reactionAction) {
      next.setEffectiveWeight(0);
      next.play();
    } else {
      next.fadeIn(BASE_FADE_S).play();
    }
    baseAction = next;
    baseKind = kind;
  }

  function onMixerFinished(e) {
    const action = e.action;
    if (action === reactionAction) {
      reactionAction = null;
      reactionName = null;
      reactionMood = null;
      reactionEndAt = 0;
      fadeOutFromNow(action, REACTION_FADE_S);
      fadeBaseIn();
    } else if (action === baseAction && baseKind === "idle") {
      startBase("idle"); // an idle loop ended: rotate to another idle
    }
  }

  // Plays a reaction clip once in the reaction slot, then back to the base.
  // name is a clip name (no extension); the clip must have loaded. mood is the
  // mood this reaction answers (for pose suppression and face hold), or null.
  function react(name, mood = null) {
    if (!clipsOn || !mixer || !name) return;
    const clip = getClip(name);
    if (!clip) return;
    if (reactionAction) fadeOutFromNow(reactionAction, REACTION_FADE_S);
    fadeBaseOut(REACTION_FADE_S);
    const action = mixer.clipAction(clip);
    action.reset();
    action.weight = 1; // reset() keeps the lower weight an early cut left behind
    // The Mixamo clap is 1.2 s: loop it about 3 times. Long reactions play at
    // most MAX_REACTION_S, then fade back.
    const repeats = isMixamo(name) && name === "clap" ? CLAP_REPEAT : 1;
    // LoopOnce ignores the repeat count, so repeats need LoopRepeat.
    action.setLoop(repeats > 1 ? THREE.LoopRepeat : THREE.LoopOnce, repeats);
    action.clampWhenFinished = true;
    action.enabled = true;
    action.fadeIn(REACTION_FADE_S).play();
    reactionAction = action;
    reactionName = name;
    reactionMood = mood;
    const durS = Math.min(clip.duration * repeats, MAX_REACTION_S);
    const endAt = performance.now() + durS * 1000;
    reactionEndAt = endAt;
    // A safety timer: if the mixer's "finished" event never fires (e.g. the clip
    // was cut), fade back after MAX_REACTION_S anyway.
    if (clip.duration * repeats > MAX_REACTION_S) {
      setTimeout(() => {
        // Same clip started again meanwhile (same action object): leave that one alone.
        if (reactionAction === action && reactionEndAt === endAt) endReaction();
      }, MAX_REACTION_S * 1000);
    }
  }

  function endReaction() {
    if (!reactionAction) return;
    fadeOutFromNow(reactionAction, REACTION_FADE_S);
    reactionAction = null;
    reactionName = null;
    reactionMood = null;
    reactionEndAt = 0;
    fadeBaseIn();
  }

  // Picks and plays the reaction for a mood/gesture. Returns the clip name
  // picked (for the caller's lastReaction tracking), or null.
  function reactForMood(moodName, gesture, lastReaction) {
    const name = reactionFor(moodName, gesture, lastReaction, Math.random(), mixamoLoaded(), cc0Loaded());
    if (name) react(name, moodName);
    return name;
  }

  // Picks and plays the opening wave. Returns the clip name, or null when it
  // can't play yet (the clips are still loading).
  function reactWave() {
    if (!clipsOn) return null;
    const pool = gesturePool("wave", mixamoLoaded(), cc0Loaded());
    const name = pickClip(pool, null, Math.random());
    if (name) react(name, null);
    return name;
  }

  // One frame of clips mode: base + reaction on the mixer, then the code-made
  // offsets (listening lean; angry/sad pose only when no clip covers it) on top,
  // then the hips pinned in place.
  function updateClips(dtS, speaking) {
    if (baseKind !== baseFor(speaking)) startBase(baseFor(speaking));
    mixer.update(dtS);
    const hipsNode = bones.hips;
    if (hipsNode && hipsRest) {
      hipsNode.position.x = hipsRest.x;
      hipsNode.position.z = hipsRest.z;
    }
    // The code-made angry/sad pose is not added when the mood's own Mixamo clip
    // is playing (the clip already shows it).
    const suppress = {};
    for (const m of ["angry", "sad"]) {
      suppress[m] = poseSuppressedByClip(m, reactionMood, mixamoLoaded());
    }
    const off = poseOffsets({ mood: poseMood, moodWeight: poseMoodLevel, listening: listenPose.value, suppress });
    for (const [name, node] of Object.entries(bones)) {
      const [x, y, z] = off[name];
      node.rotation.x += x * mirror;
      node.rotation.y += y;
      node.rotation.z += z * mirror;
    }
  }

  // Waist-up: the camera fits the head bone to the hips bone.
  function frameHead() {
    const hp = new THREE.Vector3();
    if (headBone) headBone.getWorldPosition(hp);
    else hp.set(0, 1.4, 0);
    const hips = vrm && vrm.humanoid.getNormalizedBoneNode("hips");
    const hipY = hips ? hips.getWorldPosition(new THREE.Vector3()).y : hp.y - 0.6;
    const body = Math.max(0.3, hp.y - hipY);
    const span = body + 0.45;
    const centerY = hipY + body / 2 + 0.075;
    const distance = span / 2 / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    resize();
    camera.position.set(hp.x, centerY, hp.z + distance);
    camera.lookAt(hp.x, centerY, hp.z);
    camera.updateMatrixWorld(true);
  }

  // Moves every bone the model has toward bodyPose (dtMs 0 = jump there at once).
  function applyPose(seconds, dtMs, speaking = false) {
    const mouth = ["aa", "ih", "ou", "ee", "oh"].reduce((sum, k) => sum + (weights[k] ?? 0), 0);
    const pose = bodyPose(seconds, { speaking, mouth, mood: poseMood, moodWeight: poseMoodLevel, listening: listenPose.value });
    for (const [name, node] of Object.entries(bones)) {
      const [x, y, z] = pose[name];
      const r = node.rotation;
      if (dtMs === 0) r.set(x * mirror, y, z * mirror);
      else r.set(ease(r.x, x * mirror, dtMs, POSE_TAU_MS), ease(r.y, y, dtMs, POSE_TAU_MS), ease(r.z, z * mirror, dtMs, POSE_TAU_MS));
    }
  }

  // Current rotations of a few bones, in the model's own directions. For the checks.
  function pose() {
    const out = {};
    for (const name of ["head", "spine", "chest"]) {
      const node = bones[name];
      if (node) out[name] = [node.rotation.x * mirror, node.rotation.y, node.rotation.z * mirror];
    }
    return out;
  }

  function setListening(on) {
    listening = on;
    if (on) endReaction(); // the learner talks: the reaction stops, the lean shows
  }

  function onCanvas(node) {
    if (!node) return null;
    const p = new THREE.Vector3();
    node.getWorldPosition(p);
    p.project(camera);
    return { x: p.x, y: p.y };
  }
  const headPosition = () => onCanvas(headBone);
  const hipsPosition = () => onCanvas(vrm && vrm.humanoid.getNormalizedBoneNode("hips"));
  function hipsWorld() {
    const hips = vrm && vrm.humanoid.getNormalizedBoneNode("hips");
    if (!hips) return null;
    const p = new THREE.Vector3();
    hips.getWorldPosition(p);
    return { x: p.x, y: p.y, z: p.z };
  }

  function setMood(next) {
    if (next !== mood) moodSince = performance.now();
    mood = next;
    spokeSinceMood = false;
  }

  function setValue(name, value) {
    weights[name] = value;
    vrm.expressionManager.setValue(name, value);
  }

  function frame(now) {
    rafId = null;
    if (!active || document.hidden) return;
    rafId = requestAnimationFrame(frame);
    if (!vrm || now - lastDraw < step - 4) return;
    const drawStart = now; // rAF timestamp ≈ this draw task's start
    lastDraw = now - lastDraw > 2 * step ? now : lastDraw + step;
    const dtMs = prevDraw === null ? 0 : Math.min(now - prevDraw, 250);
    prevDraw = now;
    const dtS = dtMs / 1000;
    resize();

    const audio = player.audio;
    const speaking = !audio.paused && !audio.ended && player.mouth.length > 0;
    if (speaking) {
      lastSpeakingAt = now;
      spokeSinceMood = true;
    }
    // The mood fades back to neutral ~1 s after the avatar's speech for it ended,
    // but never while its reaction clip is still playing (the face lasts at
    // least as long as the clip).
    const reactionPlaying = reactionAction !== null && now < reactionEndAt + REACTION_FADE_S * 1000;
    if (mood !== "neutral" && spokeSinceMood && !speaking && !reactionPlaying && now - lastSpeakingAt > MOOD_HOLD_MS) {
      mood = "neutral";
      moodSince = now;
    }

    if (vrm.expressionManager) {
      const moodElapsed = now - moodSince;
      const vowel = speaking ? vowelAt(player.mouth, audio.currentTime * 1000) : "-";
      const mTgts = mouthTargets(vowel, available);
      const moodTgts = moodTargets(mood, available, moodElapsed);
      const targets = combineFace(mTgts, moodTgts);
      for (const [k, v] of Object.entries(targets)) {
        const tau = ["aa", "ih", "ou", "ee", "oh"].some((s) => k.toLowerCase() === s) ? FACE.VOWEL_TAU_MS : MOOD_TAU_MS;
        setValue(k, ease(weights[k] ?? 0, v, dtMs, tau));
      }
      // Blinks: irregular, sometimes double; none while happy has the eyes closed.
      const blinkKey = findExpression(available, "blink");
      if (blinkKey) {
        const happyKey = findExpression(available, "happy");
        const happyW = happyKey ? weights[happyKey] ?? 0 : 0;
        if (blinkQueue.length === 0) {
          const sched = nextBlink(now, Math.random(), Math.random());
          blinkQueue.push(sched.at);
          if (sched.doubleAt !== null) blinkQueue.push(sched.doubleAt);
        }
        if (blinkStart === null && now >= blinkQueue[0]) {
          blinkStart = now;
          blinkQueue.shift();
        }
        if (blinkStart !== null && now - blinkStart >= FACE.BLINK_MS) {
          blinkStart = null;
        }
        const into = blinkStart !== null ? now - blinkStart : -1;
        const shape = blinkShape(into) * blinkScale(happyW);
        setValue(blinkKey, shape);
      }
    }

    // Eye darts: small irregular movements around the learner, now and then a
    // short look away; mostly at the learner while listening. Eased, no jitter.
    if (vrm.lookAt && now > nextEyeAt) {
      const dart = eyeDart(Math.random(), Math.random(), Math.random(), Math.random(), listening);
      eyeWant.set(dart.x, dart.y, 0);
      nextEyeAt = now + dart.durationMs;
    }
    if (vrm.lookAt) {
      const camPos = camera.position;
      eyeTmp.set(camPos.x + eyeWant.x, camPos.y + eyeWant.y, camPos.z);
      eyeTarget.position.lerp(eyeTmp, 1 - Math.exp(-dtS / EYE_TAU_S));
    }

    // The body pose follows the mood shown on the face, and fades with it.
    if (mood !== "neutral") poseMood = mood;
    poseMoodLevel = ease(poseMoodLevel, mood === "neutral" ? 0 : 1, dtMs, MOOD_TAU_MS);
    listenPose = springTo(listenPose, listening ? 1 : 0, dtS); // eased, so she never snaps into the lean
    if (clipsOn && mixer) updateClips(dtS, speaking);
    else applyPose(now / 1000, dtMs, speaking);
    vrm.update(dtS);
    renderer.render(scene, camera);
    drawWindows.push({ start: drawStart, end: performance.now() });
    if (drawWindows.length > 240) drawWindows.shift();
  }

  function setActive(on) {
    active = on;
    prevDraw = null;
    if (!on && vrm && vrm.expressionManager) {
      // Leaving the chat: close the mouth and clear the mood now, so the face
      // never freezes mid-word while drawing is paused.
      mood = "neutral";
      for (const k of Object.keys(weights)) setValue(k, 0);
      vrm.expressionManager.update();
    }
    if (!on) endReaction();
    if (on && rafId === null) rafId = requestAnimationFrame(frame);
  }

  function onVisible() {
    if (!document.hidden && active && rafId === null) {
      prevDraw = null;
      rafId = requestAnimationFrame(frame);
    }
  }
  document.addEventListener("visibilitychange", onVisible);

  function dispose() {
    document.removeEventListener("visibilitychange", onVisible);
    active = false;
    if (rafId !== null) cancelAnimationFrame(rafId);
    rafId = null;
    resetClips();
    if (mixer) {
      mixer = null;
    }
    if (vrm) VRMUtils.deepDispose(vrm.scene);
    vrm = null;
    renderer.dispose();
    renderer.forceContextLoss();
  }

  return {
    load,
    setMood,
    setActive,
    weights: () => ({ ...weights }),
    pose,
    setListening,
    react,
    reactForMood,
    reactWave,
    motionState: () => ({
      clips: clipsOn,
      loaded: clipsLoaded,
      base: clipsOn ? baseKind : null,
      reaction: reactionName,
      baseWeight: clipsOn && baseAction ? baseAction.getEffectiveWeight() : null,
      mixamo: Object.keys(mixamoClips),
      cc0: Object.keys(cc0Clips),
      longestBlockMs: longestBlockMs(),
    }),
    expressions: () => [...available],
    headPosition,
    hipsPosition,
    hipsWorld,
    dispose,
  };
}

// Every texture larger than MAX_TEXTURE on its longer side is redrawn smaller
// before it is uploaded to the GPU.
function capTextures(root) {
  const seen = new Set();
  const resized = new Map();
  root.traverse((obj) => {
    const materials = obj.material ? (Array.isArray(obj.material) ? obj.material : [obj.material]) : [];
    for (const m of materials) {
      const candidates = [...Object.values(m)];
      if (m.uniforms) for (const u of Object.values(m.uniforms)) candidates.push(u && u.value);
      for (const t of candidates) {
        if (t && t.isTexture && !seen.has(t)) {
          seen.add(t);
          shrink(t, resized);
        }
      }
    }
  });
}

function shrink(texture, resized) {
  const img = texture.image;
  if (resized.has(img)) {
    texture.image = resized.get(img);
    texture.needsUpdate = true;
    return;
  }
  if (!img || !img.width || !img.height) return;
  const longer = Math.max(img.width, img.height);
  if (longer <= MAX_TEXTURE) return;
  const scale = MAX_TEXTURE / longer;
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(img.width * scale));
  canvas.height = Math.max(1, Math.round(img.height * scale));
  canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
  resized.set(img, canvas);
  texture.image = canvas;
  texture.needsUpdate = true;
}
