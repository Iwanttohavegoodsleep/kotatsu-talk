import { test } from "node:test";
import assert from "node:assert/strict";
import { checkVrmFile, DEFAULT_AVATAR_CREDIT, readableName } from "./avatar-store.js";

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

test("the default avatar's credit names its title, author and license", () => {
  assert.equal(DEFAULT_AVATAR_CREDIT,
    "Avatar: schoolgirly by mug (VRoid Hub license)");
});

test("readableName repairs a Japanese name that was unzipped with the wrong alphabet", () => {
  assert.equal(readableName("öNûûì╒2022 ÅùÉ½C  v1.0.2.vrm"), "年末祭2022 女性C  v1.0.2.vrm");
  assert.equal(readableName("öNûûì╒.vrm".normalize("NFD")), "年末祭.vrm"); // accents stored as separate characters
});

test("readableName leaves every other name alone", () => {
  for (const name of ["girl.vrm", "沙耶子 (チラ見).vrm", "Noël.vrm", "Zoé.vrm", "Jürgen Müller.vrm", "Señorita.vrm",
    "50°.vrm", "öNûûì╒2022Å", "Привет.vrm", "🎀.vrm", ""]) { // the 8th is cut off halfway through a character
    assert.equal(readableName(name), name);
  }
});
