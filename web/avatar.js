// The avatar: draws a VRM model on a canvas with three.js + three-vrm.
// Its mouth follows player.mouth while the audio plays, it blinks, moves its body
// (motion.js: breathing, sway, glances, nods while speaking, mood poses, leaning in
// while listening), looks at the camera, and shows the mood set by setMood.
// createAvatar throws if WebGL can't start; load() rejects if the model can't load.

import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";
import { vowelAt, mouthTargets, ease, moodTargets, blinkScale } from "./mouth.js";
import { bodyPose, BONES } from "./motion.js";

const MAX_TEXTURE = 1024; // longer side, px: saves GPU memory for the tutor model
const MOOD_TAU_MS = 250;
const POSE_TAU_MS = 180; // body pose easing: smooths jumps when speaking, mood or listening change
const MOUTH_SHAPES = ["aa", "ih", "ou", "ee", "oh"];
const MOOD_HOLD_MS = 1000; // after the speech ends, the mood fades back to neutral after this
const BLINK_MS = 150;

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

export function createAvatar(canvas, { player, fps = 30 } = {}) {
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
  let poseMood = "neutral"; // the mood whose pose is showing (kept while it fades out)
  let poseMoodLevel = 0; // 0..1, eased
  const weights = {};
  let mood = "neutral";
  let spokeSinceMood = false;
  let lastSpeakingAt = 0;
  let nextBlinkAt = 0;
  let active = false;
  let rafId = null;
  const step = 1000 / fps;
  let lastDraw = -Infinity;
  let prevDraw = null;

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
    headBone = vrm.humanoid.getNormalizedBoneNode("head");
    mirror = vrm.meta && vrm.meta.metaVersion === "0" ? -1 : 1;
    bones = {};
    for (const name of BONES) {
      const node = vrm.humanoid.getNormalizedBoneNode(name);
      if (node) bones[name] = node;
    }
    poseMood = "neutral";
    poseMoodLevel = 0;
    applyPose(performance.now() / 1000, 0); // straight into the pose: no T-pose on the first frame
    vrm.update(0);
    frameHead();
    if (vrm.lookAt) vrm.lookAt.target = camera;
    return new Set(available);
  }

  // Waist-up: the camera fits the head bone to the hips bone (plus room for the hair
  // above and a little below the hips), so the scene picture shows around the avatar.
  // The view's height sets the distance, so it works for tall and short models.
  function frameHead() {
    const hp = new THREE.Vector3();
    if (headBone) headBone.getWorldPosition(hp);
    else hp.set(0, 1.4, 0);
    const hips = vrm && vrm.humanoid.getNormalizedBoneNode("hips");
    const hipY = hips ? hips.getWorldPosition(new THREE.Vector3()).y : hp.y - 0.6;
    const body = Math.max(0.3, hp.y - hipY);
    const span = body + 0.45; // 0.3 above the head bone, 0.15 below the hips
    const centerY = hipY + body / 2 + 0.075;
    const distance = span / 2 / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    resize();
    camera.position.set(hp.x, centerY, hp.z + distance);
    camera.lookAt(hp.x, centerY, hp.z);
    camera.updateMatrixWorld(true);
  }

  // Moves every bone the model has toward bodyPose (dtMs 0 = jump there at once).
  function applyPose(seconds, dtMs, speaking = false) {
    const mouth = MOUTH_SHAPES.reduce((sum, k) => sum + (weights[k] ?? 0), 0);
    const pose = bodyPose(seconds, { speaking, mouth, mood: poseMood, moodWeight: poseMoodLevel, listening });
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
  }

  // Where a bone is on the canvas, in clip space (-1..1; y > 0 is the upper half). For the checks.
  function onCanvas(node) {
    if (!node) return null;
    const p = new THREE.Vector3();
    node.getWorldPosition(p);
    p.project(camera);
    return { x: p.x, y: p.y };
  }
  const headPosition = () => onCanvas(headBone);
  const hipsPosition = () => onCanvas(vrm && vrm.humanoid.getNormalizedBoneNode("hips"));

  function setMood(next) {
    mood = next;
    spokeSinceMood = false;
  }

  function setValue(name, value) {
    weights[name] = value;
    vrm.expressionManager.setValue(name, value);
  }

  function frame(now) {
    rafId = null;
    if (!active || document.hidden) return; // visibilitychange restarts it
    rafId = requestAnimationFrame(frame);
    if (!vrm || now - lastDraw < step - 4) return;
    lastDraw = now - lastDraw > 2 * step ? now : lastDraw + step;
    const dtMs = prevDraw === null ? 0 : Math.min(now - prevDraw, 250);
    prevDraw = now;
    resize();

    const audio = player.audio;
    const speaking = !audio.paused && !audio.ended && player.mouth.length > 0;
    if (speaking) {
      lastSpeakingAt = now;
      spokeSinceMood = true;
    }
    // The mood fades back to neutral ~1 s after the avatar's speech for it ended.
    if (mood !== "neutral" && spokeSinceMood && !speaking && now - lastSpeakingAt > MOOD_HOLD_MS) mood = "neutral";

    if (vrm.expressionManager) {
      const vowel = speaking ? vowelAt(player.mouth, audio.currentTime * 1000) : "-";
      for (const [k, v] of Object.entries(mouthTargets(vowel, available))) setValue(k, ease(weights[k] ?? 0, v, dtMs));
      for (const [k, v] of Object.entries(moodTargets(mood, available))) {
        setValue(k, ease(weights[k] ?? 0, v, dtMs, MOOD_TAU_MS));
      }
      if (available.has("blink")) {
        if (nextBlinkAt === 0 || now > nextBlinkAt + BLINK_MS) nextBlinkAt = now + 2000 + Math.random() * 4000;
        const into = now - nextBlinkAt;
        const shape = into >= 0 && into < BLINK_MS ? 1 - Math.abs(into / BLINK_MS * 2 - 1) : 0;
        setValue("blink", shape * blinkScale(weights.happy ?? 0));
      }
    }
    // The body pose follows the mood shown on the face, and fades with it.
    if (mood !== "neutral") poseMood = mood;
    poseMoodLevel = ease(poseMoodLevel, mood === "neutral" ? 0 : 1, dtMs, MOOD_TAU_MS);
    applyPose(now / 1000, dtMs, speaking);
    vrm.update(dtMs / 1000);
    renderer.render(scene, camera);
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
    expressions: () => [...available],
    headPosition,
    hipsPosition,
    dispose,
  };
}

// Every texture larger than MAX_TEXTURE on its longer side is redrawn smaller
// before it is uploaded to the GPU.
function capTextures(root) {
  const seen = new Set();
  const resized = new Map(); // original image → its smaller copy (textures can share one image)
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
