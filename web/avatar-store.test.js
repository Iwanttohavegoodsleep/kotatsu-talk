import { test } from "node:test";
import assert from "node:assert/strict";
import { checkVrmFile, DEFAULT_AVATAR_CREDIT } from "./avatar-store.js";

const MB = 1024 * 1024;

test("checkVrmFile accepts a .vrm (extension case-insensitive)", () => {
  assert.equal(checkVrmFile({ name: "Miku.VRM", size: 20 * MB }), null);
  assert.equal(checkVrmFile({ name: "girl.vrm", size: 1 }), null);
  assert.equal(checkVrmFile({ name: "big.vrm", size: 100 * MB }), null); // exactly 100 MB is fine
});

test("checkVrmFile: not a .vrm → pick a .vrm", () => {
  const msg = "Pick a .vrm file (VRoid Studio and most VTuber tools export it).";
  assert.equal(checkVrmFile({ name: "notes.txt", size: 10 }), msg);
  assert.equal(checkVrmFile({ name: "model.glb", size: 10 }), msg);
  assert.equal(checkVrmFile({ name: "vrm", size: 10 }), msg);
  assert.equal(checkVrmFile({ name: "model.vrm.zip", size: 10 }), msg);
});

test("checkVrmFile: over 100 MB → too big", () => {
  assert.equal(checkVrmFile({ name: "huge.vrm", size: 100 * MB + 1 }),
    "That file is too big (over 100 MB). Pick a smaller .vrm.");
});

test("the default avatar's credit names the model, author and license", () => {
  assert.equal(DEFAULT_AVATAR_CREDIT,
    "Avatar: VRM1_Constraint_Twist_Sample by pixiv Inc. (VRM Public License 1.0, redistribution allowed)");
});
