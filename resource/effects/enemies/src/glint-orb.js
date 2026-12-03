// SleepDream: a small danmaku energy orb that shimmers in itself: a white-hot heart breathing in and out,
// a band of light swirling round inside the ball, a lit rim, a dark outline so it reads on any background,
// and a soft halo pulsing with the heart. No rays, the ball itself glows.
import { fit, TAU } from "../../core/index.js";

export const meta = {
  name: "Glint orb",
  desc: "A small enemy energy orb that shimmers in itself: breathing white-hot heart, a light band swirling inside, lit rim, dark outline, pulsing halo.",
  tags: ["projectiles", "bullet", "danmaku", "orb", "energy", "enemy", "loop"],
  size: [20, 20],
  origin: [10, 10],
  duration: 0.6,
  loop: true,
  fps: 20,
  bg: "dark",
  options: { palette: ["#3a1030", "#a8305e", "#e0568a", "#ff9ab8", "#ffd6e2", "#ffffff"], radius: 4.6, seed: 1 },
};

const D = meta.duration;

export function draw(p, t, o) {
  const C = fit(o.palette, 6), R = o.radius, ph = (t / D) * TAU;
  const beat = 0.5 + 0.5 * Math.sin(ph);                       // 0..1, one breath per loop
  p.glow(-0.5, -0.5, R + 4 + beat * 3, C[3], 0.35 + 0.3 * beat);
  p.shade(-R - 3, -R - 3, 2 * R + 6, 2 * R + 6, (x, y, out) => {
    const X = x + 0.5, Y = y + 0.5, r = Math.hypot(X, Y);     // centre between pixels: an even, round ball
    if (r > R + 0.95) return;
    if (r > R) { out.c = C[0]; out.a = 1; return; }           // dark outline
    const d = r / R, a = Math.atan2(Y, X);
    let k;
    if (d < 0.16 + 0.2 * beat) k = 5;                         // white-hot heart, breathing
    else if (d < 0.4 + 0.16 * beat) k = 4;
    else if (d > 0.82) k = 3;                                 // lit rim
    else k = 2;
    // one band of light swirling round inside the ball
    const band = Math.sin(a - ph * 2 + d * 4);
    if (band > 0.75 && d >= 0.45 && d <= 0.85) k = Math.min(5, k + 1);
    if (d > 0.82 && X + Y > 1.5) k = 2;                       // lower right of the rim in shade
    out.c = C[k];
    out.a = 1;
  });
}
