// Alert sound for a new Check (PRD G-2): two short tones made with Web Audio, no sound files.
let context: AudioContext | null = null;

function audio(): AudioContext | null {
  if (typeof window === "undefined" || !("AudioContext" in window)) return null;
  context ??= new AudioContext();
  return context;
}

/** True when the browser still blocks sound until the guard clicks something. */
export function soundBlocked(): boolean {
  const ctx = audio();
  return ctx !== null && ctx.state !== "running";
}

/** Call from a click handler to allow sound for the rest of the session. */
export async function enableSound(): Promise<boolean> {
  const ctx = audio();
  if (!ctx) return false;
  await ctx.resume();
  return ctx.state === "running";
}

export function playCheckAlert(): void {
  const ctx = audio();
  if (!ctx || ctx.state !== "running") return;
  const start = ctx.currentTime;
  for (const [i, freq] of [880, 660].entries()) {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.frequency.value = freq;
    osc.type = "square";
    gain.gain.setValueAtTime(0.0001, start + i * 0.25);
    gain.gain.exponentialRampToValueAtTime(0.3, start + i * 0.25 + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, start + i * 0.25 + 0.22);
    osc.connect(gain).connect(ctx.destination);
    osc.start(start + i * 0.25);
    osc.stop(start + i * 0.25 + 0.23);
  }
}
