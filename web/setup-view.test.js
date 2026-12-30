// Acceptance tests for the setup screen redesign (spec 2026-12-17-setup-redesign-design.md).
import { test } from "node:test";
import assert from "node:assert/strict";
import { PLACES } from "./places.js";
import {
  levelOptions,
  speedOptions,
  placeTiles,
  avatarStageLine,
  avatarToggleLabel,
} from "./setup-view.js";

test("level buttons: N5 to N1 in order, only the selected one pressed", () => {
  const opts = levelOptions("N3");
  assert.deepEqual(opts.map((o) => o.value), ["N5", "N4", "N3", "N2", "N1"]);
  assert.deepEqual(opts.map((o) => o.label), ["N5", "N4", "N3", "N2", "N1"]);
  assert.deepEqual(opts.map((o) => o.pressed), [false, false, true, false, false]);
});

test("speed buttons: Slow and Normal, only the selected one pressed", () => {
  assert.deepEqual(speedOptions("normal"), [
    { value: "slow", label: "Slow", pressed: false },
    { value: "normal", label: "Normal", pressed: true },
  ]);
});

test("place tiles: first six, selected one marked, more-count for the rest", () => {
  const { tiles, moreCount } = placeTiles(PLACES, "cafe");
  assert.equal(tiles.length, 6);
  assert.deepEqual(tiles.map((t) => t.id), PLACES.slice(0, 6).map((p) => p.id));
  assert.deepEqual(tiles.filter((t) => t.selected).map((t) => t.id), ["cafe"]);
  for (const t of tiles) {
    const p = PLACES.find((x) => x.id === t.id);
    assert.equal(t.label, p.label);
    assert.equal(t.image, p.image);
  }
  assert.equal(moreCount, PLACES.length - 6);
});

test("place tiles: a selected place beyond the first six takes the sixth tile", () => {
  const { tiles, moreCount } = placeTiles(PLACES, "beach");
  assert.equal(tiles.length, 6); // always six: two full rows on the notebook page
  assert.deepEqual(tiles.slice(0, 5).map((t) => t.id), PLACES.slice(0, 5).map((p) => p.id));
  assert.equal(tiles[5].id, "beach");
  assert.equal(tiles[5].selected, true);
  assert.equal(moreCount, PLACES.length - 6);
});

test("place tiles: expanded shows every place once and no more-tile", () => {
  const { tiles, moreCount } = placeTiles(PLACES, "beach", { expanded: true });
  assert.deepEqual(tiles.map((t) => t.id), PLACES.map((p) => p.id));
  assert.equal(moreCount, 0);
});

test("place tiles: unknown selected id falls back to nothing selected, no crash", () => {
  const { tiles } = placeTiles(PLACES, "nowhere");
  assert.equal(tiles.filter((t) => t.selected).length, 0);
  assert.equal(tiles.length, 6);
});

test("stage line: empty when the avatar shows, plain English when off or failed", () => {
  assert.equal(avatarStageLine({ on: true, failed: false }), "");
  assert.equal(avatarStageLine({ on: false, failed: false }), "Avatar off (for slower computers)");
  const failed = avatarStageLine({ on: true, failed: true });
  assert.match(failed, /couldn't load/);
  assert.match(failed, /pick another model or turn it off/);
});

test("avatar toggle button names the action it will do", () => {
  assert.equal(avatarToggleLabel(true), "Avatar off");
  assert.equal(avatarToggleLabel(false), "Avatar on");
});

test("no romaji or Japanese in any label (UI is English)", () => {
  const labels = [
    ...levelOptions("N5").map((o) => o.label),
    ...speedOptions("slow").map((o) => o.label),
    avatarStageLine({ on: false, failed: false }),
    avatarStageLine({ on: true, failed: true }),
    avatarToggleLabel(true),
    avatarToggleLabel(false),
  ];
  for (const l of labels) assert.doesNotMatch(l, /[぀-ヿ一-鿿]/, l);
});
