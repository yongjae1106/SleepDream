// SleepDream: a star jellyfish's bullet: a small plump star spinning slowly, a soft halo pulsing round it,
// a couple of glints winking. Small and readable so a screen of them stays clear (the game moves it).
import { fit, rand, TAU } from "../../core/index.js";

export const meta = {
  name: "Star bullet",
  desc: "An enemy danmaku bullet: a small plump spinning star with a pulsing soft halo and winking glints.",
  tags: ["projectiles", "bullet", "danmaku", "star", "enemy", "loop"],
  size: [24, 24],
  origin: [12, 12],
  duration: 0.6,
  loop: true,
  fps: 20,
  bg: "dark",
  options: { palette: ["#6a3c78", "#c0607a", "#f0a868", "#ffe08a", "#fff6d8"], seed: 3 },
};

const D = meta.duration;

export function draw(p, t, o) {
  const C = fit(o.palette, 5), u = t / D, ph = u * TAU;
  // halo
  p.glow(0, 0, 10 + Math.sin(ph * 2) * 1.5, C[1], 0.45);
  // the star: five points, spinning a fifth of a turn per loop (seamless)
  const rot = ph / 5 - Math.PI / 2;
  p.shade(-9, -9, 18, 18, (x, y, out) => {
    const r = Math.hypot(x, y), a = Math.atan2(y, x) - rot;
    const k = Math.cos(((a % (TAU / 5)) + TAU / 5) % (TAU / 5) - TAU / 10);   // 1 at a point, low between
    const edge = 3.2 + 3.6 * Math.pow(Math.max(0, (k - 0.81) / 0.19), 1.6);
    if (r > edge + 0.6) return;
    out.c = r > edge - 0.6 ? C[0] : r > edge - 1.8 ? C[2] : r > 1.6 ? C[3] : C[4];
    out.a = 1;
  });
  // glints
  for (let i = 0; i < 2; i++) {
    const w = Math.max(0, Math.sin(ph + i * Math.PI));
    if (w > 0.6) p.dot(Math.round((rand(i, 1) - 0.5) * 16), Math.round((rand(i, 2) - 0.5) * 16), C[4], w);
  }
}
