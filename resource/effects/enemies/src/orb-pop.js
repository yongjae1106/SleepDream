// SleepDream: a tiny danmaku orb popping when it hits a wall or the ground (or is swatted): a white flash,
// a thin pink ring spreading and thinning, and a few sparks flicking out and fading. Short and small.
import { fit, rand, ease, TAU } from "../../core/index.js";

export const meta = {
  name: "Orb pop",
  desc: "A tiny bullet popping on a wall: white flash, a thin pink ring spreading and thinning, a few sparks flicking out.",
  tags: ["impacts", "bullet", "pop", "danmaku", "orb", "one-shot"],
  size: [32, 32],
  origin: [16, 16],
  duration: 0.3,
  loop: false,
  fps: 30,
  bg: "dark",
  options: { palette: ["#3a1030", "#a8305e", "#e0568a", "#ff9ab8", "#ffd6e2", "#ffffff"], seed: 2 },
};

export function draw(p, t, o) {
  const C = fit(o.palette, 6), u = t / meta.duration, e = ease.outCubic(u);
  // flash: the orb bursting white, shrinking away over the first frames (solid, no fade to grey)
  if (u < 0.35) {
    const k = 1 - u / 0.35;
    p.disc(-0.5, -0.5, 1 + 3 * k, k > 0.5 ? C[5] : C[4], 1);
  }
  // the ring: spreads, its colour stepping down as it goes, then breaks up
  if (u > 0.05 && u < 0.8) {
    const R = 2.5 + 6.5 * e, col = u < 0.3 ? C[5] : u < 0.55 ? C[4] : C[3];
    const n = Math.ceil(R * TAU * 1.4);
    for (let i = 0; i < n; i++) {
      const g = (i / n) * TAU;
      if (u > 0.6 && (i % 3 === 0)) continue;                 // breaking up at the end
      p.dot(Math.round(Math.cos(g) * R - 0.5), Math.round(Math.sin(g) * R - 0.5), col, 1);
    }
  }
  // sparks: five short flicks outward, a step past the ring
  for (let i = 0; i < 5; i++) {
    const g = (i / 5) * TAU + rand(i, 1) * 0.8, d = 4 + (8 + rand(i, 2) * 3) * e;
    if (u > 0.1 && u < 0.9) p.dot(Math.round(Math.cos(g) * d - 0.5), Math.round(Math.sin(g) * d - 0.5), u < 0.5 ? C[5] : C[3], 1);
  }
}
