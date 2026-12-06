// Pure WAV helpers: no DOM here, so node --test can cover them.

// Average the input samples that fall into each output step. fromRate must be
// >= toRate; the same rate returns a copy.
export function downsample(samples, fromRate, toRate = 16000) {
  if (fromRate === toRate) return Float32Array.from(samples);
  const step = fromRate / toRate;
  const out = new Float32Array(Math.floor(samples.length / step));
  for (let i = 0; i < out.length; i++) {
    const start = Math.floor(i * step);
    const end = Math.floor((i + 1) * step);
    let sum = 0;
    for (let j = start; j < end; j++) sum += samples[j];
    out[i] = sum / (end - start);
  }
  return out;
}

// 44-byte RIFF/WAVE header, PCM 16-bit mono little-endian, samples clipped to [-1, 1].
export function encodeWav(samples, rate = 16000) {
  const dataLen = samples.length * 2;
  const view = new DataView(new ArrayBuffer(44 + dataLen));
  const tag = (offset, str) => {
    for (let i = 0; i < str.length; i++) view.setUint8(offset + i, str.charCodeAt(i));
  };
  tag(0, "RIFF");
  view.setUint32(4, 36 + dataLen, true);
  tag(8, "WAVE");
  tag(12, "fmt ");
  view.setUint32(16, 16, true); // PCM chunk size
  view.setUint16(20, 1, true); // PCM format
  view.setUint16(22, 1, true); // mono
  view.setUint32(24, rate, true);
  view.setUint32(28, rate * 2, true); // byte rate
  view.setUint16(32, 2, true); // block align
  view.setUint16(34, 16, true); // bits per sample
  tag(36, "data");
  view.setUint32(40, dataLen, true);
  let offset = 44;
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(offset, s < 0 ? s * 32768 : s * 32767, true);
    offset += 2;
  }
  return new Uint8Array(view.buffer);
}
