// SleepDream: the floor breaking under a heavy body. "slam" for a drop that lands (a wide dent, cracks running out,
// big rocks thrown up both ways, a dust wall), "scrape" for something dragged fast along the floor (chips and grit
// kicked back, a short gouge, a low dust puff). Rocks, cracks and dust follow ../melee/hammer-smash.js (after
// Sprite Fusion's open-source explosion, https://www.spritefusion.com/pixel-art-vfx, MIT, Copyright (c) 2026 Hugo Duprez).
import { Particles, Bits, P, PF, B, Rng, clamp, smooth, ease, rand, hex } from "../../core/index.js";
import { stone, rock, cracks, along } from "../melee/_lib.js";

export const meta = {
  name: "Ground break",
  desc: "The floor breaks under a heavy body: a dent with cracks, rocks thrown up that bounce and settle, dust rolling out. Or a quick scrape of chips and grit.",
  tags: ["impacts", "ground", "debris", "rocks", "crack", "slam", "dust", "one-shot"],
  size: [300, 150],
  origin: [150, 126],
  duration: 1.6,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { stone: "#6a5a7e", dust: "#9a8fa6", mode: "slam", width: 110, seed: 3 },
};

const SOOT = hex("#1a1422");

export function create(o) {
  const R = new Rng(o.seed), st = stone(o.stone), dust = hex(o.dust), W = o.width, slam = o.mode !== "scrape";
  const floor = () => 0;
  const ps = new Particles({ rng: R, ground: floor, sparks: ["#ffffff", o.dust, o.stone, "#3a3048"] });
  const bits = new Bits({ ground: floor });
  const lines = slam ? cracks(R, 0, 7, W * 0.9, 6, 0) : [];
  let t = 0, done = false;
  return {
    update(dt) {
      t += dt;
      if (!done) {
        done = true;
        const n = slam ? 34 : 8;
        for (let i = 0; i < n; i++) {
          const s = slam ? R.sign() : -1, x = slam ? R.range(-W / 2, W / 2) : R.range(-6, 6);
          bits.add({ kind: B.CHUNK, x, y: -1, vx: s * R.range(slam ? 30 : 40, slam ? 140 : 120), vy: -R.range(slam ? 160 : 60, slam ? 380 : 170),
            g: 1, drag: 0.35, bounce: 0.35, life: R.range(slam ? 1.0 : 0.6, slam ? 1.5 : 0.9), a: R.range(0, 6.28), va: R.range(-16, 16), s: R.pick(slam ? [2, 2, 3, 3, 4, 5] : [1, 2, 2]) });
        }
        for (let i = 0; i < (slam ? 40 : 14); i++) {
          const a = -Math.PI / 2 + R.range(-1.2, 1.2) + (slam ? 0 : -0.6), sp = R.range(40, 190);
          ps.spawn(P.GRIT, R.range(-W / 2, W / 2) * (slam ? 1 : 0.2), -1, Math.cos(a) * sp, Math.sin(a) * sp, R.range(0.5, 1.0), R.pick([st.light, st.body, st.shade]), R.chance(0.4) ? 2 : 1);
        }
        for (let i = 0; i < (slam ? 26 : 6); i++) {
          const s = slam ? (i % 2 ? -1 : 1) : -1;
          ps.spawn(P.SMOKE, s * R.range(slam ? W / 3 : 0, slam ? W / 2 + 6 : 6), -R.range(2, 6), s * R.range(30, slam ? 110 : 60), -R.range(4, 18),
            R.range(slam ? 0.8 : 0.4, slam ? 1.2 : 0.6), dust, R.range(slam ? 8 : 4, slam ? 12 : 6), R.range(0.02, 0.08), PF.BIG);
        }
      }
      bits.update(dt);
      ps.update(dt);
    },
    drawBack(p) {
      // the dent: the floor's top pushed down, dark inside, chipped lips; it fades near the end
      const fade = 1 - smooth(0.9, 1.4, t), half = slam ? W / 2 + 2 : 8;
      for (let x = -Math.ceil(half); x <= Math.ceil(half); x++) {
        const u = x / half, d = Math.abs(u) > 1 ? 0 : Math.round((slam ? 4 : 2) * (1 - u * u) + (rand(x, 4) - 0.5) * 0.8);
        for (let y = 0; y < d; y++) p.dot(x, y, y === 0 ? SOOT : st.dark, fade);
        if (d > 0) p.dot(x, d, Math.abs(u) < 0.6 ? st.shade : st.body, fade);
        if (Math.abs(u) > 0.85 && rand(x, 7) < 0.7) p.dot(x, -1, st.light, fade);
      }
      ps.draw(p, "back");
    },
    draw(p) {
      const fade = 1 - smooth(0.9, 1.4, t);
      for (const c of lines) {
        const reach = W * 0.9 * ease.outCubic(clamp((t - c.at * 0.05) / 0.12)) * (c.fork ? 0.35 : 1);
        if (reach > 0)
          along(c.pts, reach, (x0, y0, x1, y1) => {
            p.line(x0, y0 + 2, x1, y1 + 2, st.shade, fade);
            p.line(x0, y0 + 1, x1, y1 + 1, t < 0.06 ? hex("#ffffff") : SOOT, fade);
          });
      }
      for (const b of bits.list) rock(p, b, st);
      ps.draw(p, "front");
    },
  };
}
