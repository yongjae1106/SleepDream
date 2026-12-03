// SleepDream: a small danmaku orb that twinkles as a whole: the entire ball flares up to near-white with a
// burst of halo, then settles back to pink, over and over. Tiny, with a dark outline so it reads on any background.
import { fit, TAU } from "../../core/index.js";

export const meta = {
  name: "Glint orb",
  desc: "A tiny enemy orb that twinkles as a whole: the entire ball flares near-white with a halo burst, then settles back to pink.",
  tags: ["projectiles", "bullet", "danmaku", "orb", "twinkle", "enemy", "loop"],
  size: [14, 14],
  origin: [7, 7],
  duration: 1.2,
  loop: true,
  fps: 20,
  bg: "dark",
  options: { palette: ["#3a1030", "#a8305e", "#e0568a", "#ff9ab8", "#ffd6e2", "#ffffff"], radius: 2.6, seed: 1 },
};

const D = meta.duration;

export function draw(p, t, o) {
  const C = fit(o.palette, 6), R = o.radius, u = t / D;
  // twinkle: a quick flare at the start of each loop, easing back down
  const f = Math.pow(0.5 + 0.5 * Math.cos(u * TAU), 8);        // 1 at the flash (about 0.25s), ~0 the rest of the loop
  const lift = Math.round(f * 2);                              // whole ball goes up to 2 shades brighter
  p.glow(-0.5, -0.5, R + 2 + f * 4, f > 0.3 ? C[4] : C[2], 0.25 + 0.55 * f);
  p.shade(-R - 2, -R - 2, 2 * R + 4, 2 * R + 4, (x, y, out) => {
    const X = x + 0.5, Y = y + 0.5, r = Math.hypot(X, Y);
    if (r > R + 0.95) return;
    if (r > R) { out.c = f > 0.6 ? C[2] : C[0]; out.a = 1; return; }   // outline (lights up on the flash)
    const d = r / R;
    let k = d < 0.45 ? 4 : 3;                                  // bright heart, pink body
    if (d > 0.6 && X + Y > 0.8) k = 2;                         // lower right in shade
    out.c = C[Math.min(5, k + lift)];
    out.a = 1;
  });
}
