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
    lastContext = this;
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

// Feed n chunks of 1600 samples (0.1 s at 16 kHz) into the current recording.
let lastContext = null;
function feed(n) {
  for (let i = 0; i < n; i++) {
    lastContext.proc.onaudioprocess({ inputBuffer: { getChannelData: () => new Float32Array(1600).fill(0.5) } });
  }
}

test("a new start() while the previous stop() is closing keeps the new mic, its audio, and stops it later", async () => {
  const rec = createRecorder();
  await rec.start();
  feed(10); // hold 1: 1 s
  const first = rec.stop(); // context.close() takes 20 ms
  await rec.start(); // second hold begins before the first stop() returns
  feed(20); // hold 2: 2 s
  const wav1 = await first;
  assert.equal(live.size, 1, "the second hold's mic is live");
  feed(5); // hold 2: 0.5 s more
  const wav2 = await rec.stop();
  assert.equal(live.size, 0, "every mic track is stopped");
  assert.equal(wav1.length, 44 + 10 * 1600 * 2, "hold 1 keeps exactly its own audio");
  assert.equal(wav2.length, 44 + 25 * 1600 * 2, "hold 2 keeps all of its audio");
});

test("stop() with nothing recording returns an empty WAV", async () => {
  const wav = await createRecorder().stop();
  assert.equal(wav.length, 44);
});

test("level is the latest mic level while recording, 0 otherwise", async () => {
  const rec = createRecorder();
  assert.equal(rec.level, 0); // not recording
  await rec.start();
  assert.equal(rec.level, 0); // recording, but no audio yet
  feed(5); // 0.5-amplitude samples
  assert.ok(rec.level > 0.4 && rec.level <= 1, `level ${rec.level}`);
  await rec.stop();
  assert.equal(rec.level, 0); // stopped
});
