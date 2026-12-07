import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import {
  PLACES,
  DEFAULT_PLACE_ID,
  PLACE_KEY,
  placeById,
  timeOfDay,
  pickImage,
} from "./places.js";

const SRC_PATTERN = /^\/scenes\/[a-z0-9-]+\.webp$/;
const TIMES = ["day", "evening", "night"];

function webPath(src) {
  return fileURLToPath(new URL("." + src, import.meta.url));
}

test("DEFAULT_PLACE_ID and PLACE_KEY have the planned values", () => {
  assert.equal(DEFAULT_PLACE_ID, "room");
  assert.equal(PLACE_KEY, "tutor-place");
});

test("DEFAULT_PLACE_ID is in PLACES", () => {
  assert.ok(PLACES.some((p) => p.id === DEFAULT_PLACE_ID));
});

test("place ids are unique", () => {
  const ids = PLACES.map((p) => p.id);
  assert.equal(new Set(ids).size, ids.length);
});

test("every image matches the /scenes/<id>.webp pattern and exists under web/", () => {
  for (const place of PLACES) {
    assert.match(place.image, SRC_PATTERN, place.id);
    assert.ok(fs.existsSync(webPath(place.image)), place.image);
  }
});

test("every credit is non-empty", () => {
  for (const place of PLACES) {
    assert.ok(typeof place.credit === "string" && place.credit.length > 0, place.id);
  }
});

test("placeById returns the matching place, else the default", () => {
  const busStop = PLACES.find((p) => p.id === "bus-stop");
  assert.equal(placeById("bus-stop"), busStop);
  const fallback = PLACES.find((p) => p.id === DEFAULT_PLACE_ID);
  assert.equal(placeById("mars"), fallback);
  assert.equal(placeById(null), fallback);
  assert.equal(placeById(42), fallback);
});

test("every place has well-formed images and they are unique across places", () => {
  const seen = new Set();
  for (const place of PLACES) {
    assert.ok(place.images.length >= 1, place.id);
    assert.equal(place.images[0].src, place.image, place.id);
    for (const img of place.images) {
      assert.match(img.src, SRC_PATTERN, place.id);
      assert.ok(fs.existsSync(webPath(img.src)), img.src);
      assert.ok(TIMES.includes(img.time), `${place.id}: ${img.time}`);
      assert.ok(!seen.has(img.src), `duplicate src ${img.src}`);
      seen.add(img.src);
    }
  }
});

test("timeOfDay maps hours to day/evening/night", () => {
  assert.equal(timeOfDay(5), "night");
  assert.equal(timeOfDay(6), "day");
  assert.equal(timeOfDay(16), "day");
  assert.equal(timeOfDay(17), "evening");
  assert.equal(timeOfDay(18), "evening");
  assert.equal(timeOfDay(19), "night");
  assert.equal(timeOfDay(0), "night");
  assert.equal(timeOfDay(NaN), "day");
  assert.equal(timeOfDay(-1), "day");
  assert.equal(timeOfDay(24), "day");
  assert.equal(timeOfDay("x"), "day");
});

test("pickImage returns only pictures of the matching time (random 0 and 0.999)", () => {
  const busStop = placeById("bus-stop");
  const byTime = (time) => busStop.images.filter((i) => i.time === time).map((i) => i.src);
  for (const hour of [12, 17, 22]) {
    const time = timeOfDay(hour);
    for (const random of [0, 0.999]) {
      const src = pickImage(busStop, hour, () => random);
      assert.ok(byTime(time).includes(src), `hour ${hour}, random ${random}: ${src}`);
    }
  }
  assert.equal(pickImage(busStop, 12, () => 0), byTime("day")[0]);
  assert.equal(pickImage(busStop, 12, () => 0.999), byTime("day")[byTime("day").length - 1]);
});

test("pickImage falls back to all images when no picture matches the time", () => {
  const library = placeById("library"); // only a day picture
  assert.equal(timeOfDay(20), "night");
  const src = pickImage(library, 20, () => 0.5);
  assert.ok(library.images.some((i) => i.src === src));
});

test("pickImage always returns one of the place's images, also for a bad place", () => {
  for (const place of PLACES) {
    for (const hour of [0, 9, 17, 23]) {
      const src = pickImage(place, hour, () => 0.42);
      assert.ok(place.images.some((i) => i.src === src), `${place.id} hour ${hour}`);
    }
  }
  const fallback = placeById(DEFAULT_PLACE_ID);
  for (const bad of [null, undefined, "mars", 42, {}]) {
    const src = pickImage(bad, 10, () => 0);
    assert.ok(fallback.images.some((i) => i.src === src), String(bad));
  }
});

test("every .webp file in web/scenes/ is listed by some place", () => {
  const listed = new Set(PLACES.flatMap((p) => p.images.map((i) => i.src)));
  const files = fs.readdirSync(webPath("/scenes/")).filter((f) => f.endsWith(".webp"));
  assert.ok(files.length > 0);
  for (const file of files) {
    assert.ok(listed.has("/scenes/" + file), `unreferenced file /scenes/${file}`);
  }
});
