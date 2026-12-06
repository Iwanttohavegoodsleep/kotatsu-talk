import { test } from "node:test";
import assert from "node:assert/strict";

// Fake browser audio: a mic whose tracks we can count, and an AudioContext
// whose close() is slow, so a new start() can happen while stop() is waiting.
const live = new Set();
function fakeStream() {
  const track = { stop: () => live.delete(track) };
  live.add(track);
  return { getTracks: () => [track] };
}
class FakeContext {
  sampleRate = 16000;
  createMediaStreamSource() { return { connect() {}, disconnect() {} }; }
  createScriptProcessor() {
    const p = { connect() {}, disconnect() {}, onaudioprocess: null };
    this.proc = p;
    return p;
  }
  createGain() { return { gain: { value: 1 }, connect() {} }; }
  get destination() { return {}; }
  close() { return new Promise((r) => setTimeout(r, 20)); }
}
Object.defineProperty(globalThis, "navigator", {
  value: { mediaDevices: { getUserMedia: async () => fakeStream() } },
  configurable: true,
});
globalThis.AudioContext = FakeContext;
const { createRecorder } = await import("./recorder.js");

test("a new start() while the previous stop() is closing keeps the new mic and stops it later", async () => {
  const rec = createRecorder();
  await rec.start();
  const first = rec.stop(); // context.close() takes 20 ms
  await rec.start(); // second hold begins before the first stop() returns
  await first;
  assert.equal(live.size, 1, "the second hold's mic is live");
  const wav = await rec.stop();
  assert.equal(live.size, 0, "every mic track is stopped");
  assert.ok(wav.length >= 44);
});

test("stop() with nothing recording returns an empty WAV", async () => {
  const wav = await createRecorder().stop();
  assert.equal(wav.length, 44);
});
