// The live mic level for the wave in the input box: the RMS of the incoming
// samples, scaled to 0…1 (clamped).

export function micLevel(samples) {
  if (!samples || samples.length === 0) return 0;
  let sum = 0;
  for (const s of samples) sum += s * s;
  return Math.min(1, Math.sqrt(sum / samples.length));
}
