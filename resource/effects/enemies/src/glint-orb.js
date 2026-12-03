// SleepDream: a small danmaku orb: a round bright bead with a dark rim, a white hot core, a soft halo breathing
// round it and a tiny four-point twinkle crossing it now and then. Kept small so a ring of them stays readable.
import { fit, TAU } from "../../core/index.js";

export const meta = {
  name: "Glint orb",
  desc: "A small enemy bullet: a round glowing bead with a dark rim, white core, breathing halo and a winking four-point twinkle.",
  tags: ["projectiles", "bullet", "danmaku", "orb", "enemy", "sparkle", "loop"],
  size: [16, 16],
  origin: [8, 8],
  duration: 0.5,
  loop: true,
  fps: 20,
  bg: "dark",
  options: { palette: ["#4a1a3c", "#d04a7a", "#f4789a", "#ffc2d0", "#fff2f6"], radius: 3.5, seed: 1 },
};

const D = meta.duration;

export function draw(p, t, o) {
  const C = fit(o.palette, 5), R = o.radius, ph = (t / D) * TAU;
  p.glow(0, 0, R + 4 + Math.sin(ph) * 1, C[1], 0.4);
  p.disc(0, 0, R + 0.9, C[0], 1);          // dark rim
  p.disc(0, 0, R, C[2], 1);
  p.disc(-0.6, -0.6, R * 0.62, C[3], 1);
  p.disc(-0.8, -0.8, R * 0.3, C[4], 1);    // hot core
  // twinkle: four short rays poking out past the rim, flaring once per loop
  const w = Math.max(0, Math.sin(ph));
  const L = Math.round(w * 3);
  for (let d = 1; d <= L; d++) {
    const r = Math.ceil(R + 1) + d - 1, c = d === L ? C[3] : C[4];
    p.dot(r, 0, c, 1); p.dot(-r - 1, 0, c, 1); p.dot(0, r, c, 1); p.dot(0, -r - 1, c, 1);
  }
}
