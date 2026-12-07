// Microphone recorder (browser only): records at the browser's own sample rate
// and encodes a 16 kHz mono WAV in the browser, so the server needs no decoder.
// The mic track is stopped after every turn; audio never leaves memory.

import { downsample, encodeWav } from "./wav.js";
import { micLevel } from "./wave.js";

export function createRecorder() {
  let stream = null;
  let context = null;
  let source = null;
  let processor = null;
  let chunks = [];
  let sampleRate = 16000;
  let level = 0; // the latest micLevel of the incoming audio while recording

  // start() rejects with the browser's error when there's no permission or no mic.
  async function start() {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    context = new AudioContext();
    sampleRate = context.sampleRate;
    source = context.createMediaStreamSource(stream);
    // ScriptProcessor is deprecated but works in every browser; the zero-gain
    // node keeps the mic from playing back through the speakers.
    processor = context.createScriptProcessor(4096, 1, 1);
    const mute = context.createGain();
    mute.gain.value = 0;
    chunks = [];
    level = 0;
    processor.onaudioprocess = (e) => {
      const data = e.inputBuffer.getChannelData(0);
      chunks.push(new Float32Array(data));
      level = micLevel(data);
    };
    source.connect(processor);
    processor.connect(mute);
    mute.connect(context.destination);
  }

  // Safe to call when nothing is recording (never started, or already
  // stopped): returns an empty WAV instead of throwing.
  async function stop() {
    if (!stream && !context) return encodeWav(new Float32Array(0));
    // Take this recording's pieces and clear the shared state before any await,
    // so a start() that runs while close() is pending keeps its own mic.
    const mine = { processor, source, stream, context, chunks, rate: sampleRate };
    processor = null;
    source = null;
    stream = null;
    context = null;
    chunks = [];
    level = 0;
    mine.processor?.disconnect();
    mine.source?.disconnect();
    mine.stream?.getTracks().forEach((t) => t.stop()); // mic off after each turn
    await mine.context?.close();
    const total = mine.chunks.reduce((n, c) => n + c.length, 0);
    const all = new Float32Array(total);
    let offset = 0;
    for (const c of mine.chunks) {
      all.set(c, offset);
      offset += c.length;
    }
    return encodeWav(downsample(all, mine.rate, 16000));
  }

  return {
    start,
    stop,
    get level() {
      return stream ? level : 0;
    },
  };
}
