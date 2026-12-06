import { test } from "node:test";
import assert from "node:assert/strict";
import { downsample, encodeWav } from "./wav.js";

test("encodeWav writes a 44-byte RIFF/WAVE header with 16-bit mono PCM", () => {
  const wav = encodeWav(new Float32Array([0, 1, -1, 2]));
  assert.equal(wav.length, 44 + 8);
  const ascii = (from, len) => String.fromCharCode(...wav.slice(from, from + len));
  assert.equal(ascii(0, 4), "RIFF");
  assert.equal(ascii(8, 4), "WAVE");
  assert.equal(ascii(12, 4), "fmt ");
  assert.equal(ascii(36, 4), "data");
  const view = new DataView(wav.buffer);
  assert.equal(view.getUint16(22, true), 1); // 1 channel
  assert.equal(view.getUint32(24, true), 16000); // sample rate
  assert.equal(view.getUint16(34, true), 16); // bits per sample
});

test("encodeWav clips samples to [-1, 1] and writes little-endian int16", () => {
  const wav = encodeWav(new Float32Array([0, 1, -1, 2]));
  const view = new DataView(wav.buffer);
  assert.equal(view.getInt16(44, true), 0);
  assert.equal(view.getInt16(46, true), 32767);
  assert.equal(view.getInt16(48, true), -32768);
  assert.equal(view.getInt16(50, true), 32767); // clipped
});

test("downsample 48 kHz -> 16 kHz gives exactly 16000 samples", () => {
  const out = downsample(new Float32Array(48000).fill(0.5), 48000);
  assert.equal(out.length, 16000);
  assert.ok(out.every((s) => s === 0.5));
});

test("downsample 44.1 kHz -> 16 kHz has no off-by-one and keeps a constant", () => {
  const out = downsample(new Float32Array(44100).fill(0.5), 44100);
  assert.equal(out.length, 16000);
  assert.equal(out[0], 0.5);
  assert.equal(out[out.length - 1], 0.5);
  assert.ok(out.every((s) => s === 0.5));
});

test("downsample averages the samples in each output step", () => {
  // 48 kHz -> 16 kHz: each output sample averages 3 input samples.
  const input = new Float32Array(6);
  input.set([1, 0, 0, 0, 1, 0]);
  const out = downsample(input, 48000, 16000);
  assert.equal(out.length, 2);
  assert.ok(Math.abs(out[0] - 1 / 3) < 1e-7);
  assert.ok(Math.abs(out[1] - 1 / 3) < 1e-7);
});

test("downsample at the same rate returns an equal but distinct copy", () => {
  const input = new Float32Array([0.1, 0.2]);
  const out = downsample(input, 16000, 16000);
  assert.notEqual(out, input);
  assert.deepEqual(out, Float32Array.from([0.1, 0.2]));
});
