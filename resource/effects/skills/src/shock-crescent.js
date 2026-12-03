// SleepDream: a ground shockwave that rushes forward (the game moves it): a tall crescent of force standing on the
// floor, bright at its leading edge, cooling back into lilac, kicking dust and grit at its foot, sparks peeling off.
import { fit, rand, smooth, TAU } from "../../core/index.js";

export const meta = {
  name: "Shock crescent",
  desc: "A forward-rushing ground shockwave: a tall crescent of force on the floor, white at its front, lilac behind, dust and grit kicked up at its foot.",
  tags: ["projectiles", "shockwave", "wave", "ground", "melee", "directional", "loop"],
  size: [96, 80],
  origin: [64, 72],
  duration: 0.4,
  loop: true,
  fps: 30,
  bg: "ground",
  options: { palette: ["#3a2c66", "#6a58b8", "#9a8cec", "#cfc4ff", "#fff1e6", "#ffffff"], height: 54, seed: 2 },
};

const D = meta.duration;

export function draw(p, t, o) {
  const C = fit(o.palette, 6), Hh = o.height, ph = (t / D) * TAU;
  // the crescent: an arc bulging forward, thick at the floor, thin at the top
  p.shade(-40, -Hh - 4, 10, 2, (x, y, out) => {
    const v = -y / Hh;                                          // 0 at floor, 1 at top
    if (v < 0 || v > 1) return;
    const bulge = 9 * Math.sin(Math.PI * Math.min(1, v * 0.9 + 0.1));
    const front = bulge - 2 * v + Math.sin(ph * 2 + v * 9) * 0.8;   // leading edge
    const w = 11 * (1 - v) ** 0.7 + 2;                          // thickness behind the front
    const d = front - x;
    if (d < 0 || d > w) return;
    const k = d / w;
    out.c = k < 0.12 ? C[5] : k < 0.3 ? C[4] : k < 0.55 ? C[3] : k < 0.8 ? C[2] : C[1];
    out.a = k > 0.8 ? 0.6 : 1;
  });
  p.glow(4, -Hh * 0.4, Hh * 0.6, C[3], 0.35);
  // dust and grit at the foot, thrown back
  for (let i = 0; i < 9; i++) {
    const u = ((t / D + i / 9) % 1), x = 2 - u * 34 - rand(i, 3) * 6, y = -1 - u * (6 + rand(i, 4) * 10) + u * u * 14;
    const a = 1 - smooth(0.5, 1, u);
    if (i % 3 === 0) p.disc(x, y - 2, 2.5 + u * 3, C[2], 0.35 * a);
    else p.dot(Math.round(x), Math.round(y), i % 2 ? C[3] : C[1], a);
  }
  // sparks peeling off the top
  for (let i = 0; i < 4; i++) {
    const u = ((t / D + i / 4 + 0.13) % 1);
    p.dot(Math.round(2 - u * 22), Math.round(-Hh * (0.55 + 0.4 * rand(i, 7)) - u * 6), C[5], 1 - u);
  }
}
