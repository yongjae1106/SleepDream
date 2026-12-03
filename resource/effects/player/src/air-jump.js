// SleepDream: a jump off thin air: a flat ring of little cloud puffs bursts out under the feet and spreads,
// sinking and thinning, a white flash at the centre, a few sparkles falling away.
import { fit, rand, smooth, ease, sparkle, TAU } from "../../core/index.js";

export const meta = {
  name: "Air jump",
  desc: "A jump off thin air: a flat ring of small cloud puffs bursts out under the feet, spreads, sinks and thins; a white flash and falling sparkles.",
  tags: ["spawn", "jump", "double-jump", "cloud", "puff", "air", "one-shot"],
  size: [80, 48],
  origin: [40, 16],
  duration: 0.5,
  loop: false,
  fps: 30,
  bg: "dark",
  options: { palette: ["#5a4aa0", "#9a8cec", "#cfc4ff", "#eee8ff", "#ffffff"], seed: 4 },
};

export function draw(p, t, o) {
  const C = fit(o.palette, 5), D = meta.duration, u = t / D;
  const e = ease.outCubic(Math.min(1, u * 1.4));
  const fade = 1 - smooth(0.45, 1, u);
  if (fade <= 0) return;
  // the ring: puffs round a flat ellipse, far half thinner
  const n = 12, rx = 6 + 22 * e, ry = 2 + 5 * e, sink = 4 * u;
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU + rand(i, 1) * 0.3, x = Math.cos(a) * rx, y = Math.sin(a) * ry + sink;
    const r = (2.6 + rand(i, 2) * 1.6) * (1 - u * 0.5);
    const far = Math.sin(a) < 0;
    p.disc(x, y, r, far ? C[1] : C[2], (far ? 0.55 : 0.9) * fade);
    p.disc(x - r * 0.25, y - r * 0.3, r * 0.55, C[3], 0.8 * fade);
  }
  // the push: a white flash under the feet for the first frames
  if (u < 0.25) {
    const k = 1 - u / 0.25;
    p.ellipse(0, 1, 10 * k + 3, 2.5 * k + 1, C[4], k);
    p.glow(0, 0, 18, C[2], 0.5 * k);
  }
  // sparkles falling away
  for (let i = 0; i < 4; i++) {
    const x = (rand(i, 5) - 0.5) * 30 * e, y = 4 + u * (14 + rand(i, 6) * 10);
    if (u > 0.15) sparkle(p, x, y, 1.6 * fade + 0.4, C[4], C[2], fade);
  }
}
