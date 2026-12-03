// SleepDream: the nightmare pillow's combo finisher, after the boss Nurumi who drops on you and presses you down.
// The floor ring, rolling smoke and sparks follow ./hammer-smash.js (after Sprite Fusion's open-source explosion,
// https://www.spritefusion.com/pixel-art-vfx, MIT License, Copyright (c) 2026 Hugo Duprez).
import { Particles, Lights, P, PF, Rng, fit, band, clamp, smooth, ease, rand, hex, TAU } from "../../core/index.js";

export const meta = {
  name: "Nightmare press",
  desc: "A huge shadow pillow with one red eye drops in front and presses flat on the floor: a dark ring, cracks, navy smoke rolling out, red sparks; it sinks away.",
  tags: ["melee", "press", "slam", "pillow", "nightmare", "heavy", "ground", "shockwave", "directional", "one-shot"],
  size: [260, 124],
  origin: [80, 104],
  duration: 1.0,
  loop: false,
  fps: 30,
  bg: "ground",
  options: {
    palette: ["#06061f", "#140f30", "#251a4a", "#3b2b6a", "#5a4a95", "#8c79c4", "#cc9be2", "#f2dcff"],
    eye: ["#5a0e1c", "#b01e32", "#e8384a", "#ff9a9a"],
    seed: 7,
  },
};

// same game geometry as ./pillow-swing.js, but SleepDream widens this hit: the hitbox runs from x -23 to +97 here
const X = 37, W0 = 96, H0 = 42, TOP = -92, DROP = 0.09, SINK = 0.42, GONE = 0.62;

// the shadow pillow, its bottom edge at y = by: a puffy rounded slab with frayed corners, a stitched grin, one red eye
function pillow(p, C, E, cx, by, w, h, k, seed) {
  if (k <= 0.02 || w < 2) return;
  const cy = by - h / 2, hw = w / 2, hh = h / 2;
  p.shade(cx - hw - 5, by - h - 5, cx + hw + 5, by + 1, (x, y, out) => {
    const dx = (x - cx) / hw, dy = (y - cy) / hh;
    // frayed corners: the edge reaches out in ragged wisps near the four corners
    const corner = Math.pow(Math.abs(dx * dy), 1.5), fray = corner * (0.35 + 0.5 * rand(Math.round(x), Math.round(y), seed));
    const d = Math.pow(Math.abs(dx), 2.8) + Math.pow(Math.abs(dy), 2.4) - fray;     // 퐁신하게 부푼 베개
    if (d > 1) return;
    const edge = d > 0.8, top = dy < -0.4 - 0.15 * dx, low = dy > 0.45;
    out.c = edge ? C[0] : top ? (dx < 0.2 ? C[4] : C[3]) : low ? C[1] : C[2];
    // the grin: a wide crescent stitched across the lower middle
    const gx = dx * 1.05, gy = dy - 0.05;
    if (!edge && Math.abs(gx) < 0.62 && Math.abs(gy - (0.18 + 0.32 * gx * gx)) < 0.07 && rand(Math.round(x), 9) > 0.15) out.c = C[6];
    out.a = k;
  });
  // one red eye, top right (the pillow faces the way the swing goes)
  const ex = Math.round(cx + hw * 0.36), ey = Math.round(cy - hh * 0.25);
  p.dot(ex, ey, E[2], k); p.dot(ex + 1, ey, E[2], k); p.dot(ex, ey + 1, E[1], k); p.dot(ex + 1, ey + 1, E[1], k); p.dot(ex, ey, E[3], k);
  p.glow(ex + 0.5, ey + 0.5, 7, E[2], 0.5 * k);
}

export function create(o) {
  const C = fit(o.palette, 8), E = fit(o.eye, 4).map(hex), R = new Rng(o.seed), floor = () => 0;
  const ps = new Particles({ rng: R, ground: floor, sparks: [o.eye[3], o.eye[2], o.eye[1], o.eye[0]] }), lights = new Lights();
  const cracks = [];
  for (let i = 0; i < 8; i++) {
    const s = i % 2 ? 1 : -1, pts = [[X + s * R.range(14, 34), 0]];
    let x = pts[0][0], y = 0;
    const L = R.range(36, 60);
    while (Math.abs(x - X) < L && y < 5) (x += s * R.range(2, 4)), (y += R.range(0, 1.4)), pts.push([x, y]);
    cracks.push(pts);
  }
  let t = 0, hit = false, sunk = false;

  // where the pillow is: falling (stretched, a smear above it), then squashed flat and pressing, then sinking away
  const shape = () => {
    if (t < DROP) {
      const f = ease.inCubic(clamp(t / DROP));
      const h = H0 * (1 + 0.25 * f), w = W0 * (0.92 - 0.06 * f);
      return { by: TOP + H0 + (0 - (TOP + H0)) * f, w, h, k: smooth(0, 0.03, t), fall: f };
    }
    const q = t - DROP, sq = Math.exp(-q / 0.07);                // squash at contact, settling a little
    const wob = Math.sin(q * 38) * Math.exp(-q / 0.08) * 0.08;
    const w = W0 * (1.18 - 0.1 * (1 - sq) + wob), h = H0 * (0.6 + 0.14 * (1 - sq) - wob);
    const sink = smooth(SINK - DROP, GONE - DROP, q);           // it melts into the floor
    return { by: 0 + sink * 4, w: w * (1 + 0.1 * sink), h: h * (1 - 0.75 * sink), k: 1 - sink, fall: 0 };
  };

  return {
    update(dt) {
      t += dt;
      if (!hit && t >= DROP) {
        hit = true;
        lights.add(X, -6, 60, C[5], 0.5, 0.35);
        lights.add(X, -3, 18, C[7], 0.35, 0.08);
        // navy smoke squeezed out from under the pillow, rolling both ways along the floor
        for (let i = 0; i < 26; i++) {
          const s = i % 2 ? -1 : 1;
          ps.spawn(P.SMOKE, X + s * R.range(40, 54), -R.range(1, 6), s * R.range(40, 110), -R.range(4, 18), R.range(0.35, 0.55), R.pick([C[2], C[3], C[3], C[4]]), R.range(4, 7), R.range(0.02, 0.06), PF.BIG);
        }
        // red sparks struck off the floor at both ends of the pillow
        for (let i = 0; i < 24; i++) {
          const s = i % 2 ? -1 : 1, a = -Math.PI / 2 + s * R.range(0.5, 1.3), sp = R.range(120, 280);
          ps.spawn(P.SPARK, X + s * R.range(42, 54), -2, Math.cos(a) * sp, Math.sin(a) * sp, R.range(0.12, 0.32), 0, 1, R.range(0.03, 0.06));
        }
        // a few red motes, like the eye's light, drift up
        for (let i = 0; i < 10; i++) ps.spawn(P.MOTE, X + R.range(-40, 40), -R.range(4, 14), R.range(-20, 20), -R.range(30, 70), R.range(0.3, 0.6), R.pick([E[2], E[3]]), 0.8, R.range(0.02, 0.05));
      }
      if (!sunk && t >= SINK) {
        sunk = true;
        // as it sinks, it breathes out a last puff of shadow
        for (let i = 0; i < 14; i++) ps.spawn(P.SMOKE, X + R.range(-38, 38), -R.range(2, 8), R.range(-25, 25), -R.range(20, 50), R.range(0.25, 0.35), R.pick([C[2], C[3]]), R.range(3.5, 6), R.range(0.05, 0.12), PF.BIG);
      }
      ps.update(dt);
      lights.update(dt);
    },
    drawBack(p) {
      const q = t - DROP;
      if (q >= 0) {
        // a dark stain pressed into the floor
        const fade = 1 - smooth(0.55, 0.8, q);
        for (let x = -58; x <= 58; x++) {
          const u = Math.abs(x) / 58;
          if (u > 0.95 + rand(x, 3) * 0.08) continue;
          p.dot(X + x, 0, u > 0.85 ? C[4] : C[1], fade);
          if (u < 0.8) p.dot(X + x, 1, C[0], fade);
        }
        const k = q / 0.4;
        if (k < 1) band(p, X, 0.5, 52 + 36 * ease.outCubic(k), 0.14, Math.max(1, 2.5 * (1 - k)), 1.1 - k, [C[2], C[3], C[5], C[6]], (g) => Math.sin(g) < 0);
      }
      ps.draw(p, "back");
    },
    draw(p) {
      const s = shape(), q = t - DROP;
      // falling: a dark smear of speed lines above the pillow
      if (s.fall > 0.15)
        for (let i = 0; i < 7; i++) {
          const lx = X - s.w / 2 + 4 + (i / 6) * (s.w - 8), L = 8 + 18 * s.fall * (0.6 + 0.4 * rand(i, 2));
          p.line(lx, s.by - s.h - L, lx, s.by - s.h - 1, (u) => (u < 0.4 ? C[2] : u < 0.8 ? C[4] : C[5]), 0.8 * s.fall);
        }
      pillow(p, C, E, X, s.by, s.w, s.h, s.k, o.seed);
      if (q >= 0) {
        // the press: cracks run out from under it, and pressure lines skid along the floor
        const fade = 1 - smooth(0.5, 0.75, q);
        for (const c of cracks) {
          let d = 0;
          const reach = 50 * ease.outCubic(clamp(q / 0.1));
          for (let i = 1; i < c.length && d < reach; i++) {
            const [x0, y0] = c[i - 1], [x1, y1] = c[i];
            p.line(x0, y0 + 1, x1, y1 + 1, q < 0.05 ? C[6] : C[0], fade);
            d += Math.hypot(x1 - x0, y1 - y0);
          }
        }
        if (q < 0.18)
          for (const sd of [-1, 1])
            for (let j = 0; j < 3; j++) {
              const x0 = X + sd * (s.w / 2 + 2 + q * 90 * (0.6 + 0.2 * j)), y = -2 - j * 3;
              p.line(x0, y, x0 + sd * (10 - j * 2), y, (u) => (u < 0.5 ? C[6] : C[5]), 1 - q / 0.18);
            }
        const k = q / 0.4;
        if (k < 1) band(p, X, 0.5, 52 + 36 * ease.outCubic(k), 0.14, Math.max(1, 2.5 * (1 - k)), 1.1 - k, [C[2], C[3], C[5], C[6]], (g) => Math.sin(g) >= 0);
        // the hit: a flat flash under the pillow for two frames
        if (q < 0.06) p.ellipse(X, 0, s.w / 2 + 4, 2, q < 0.03 ? C[7] : C[6]);
        p.glow(X, -6, 54, C[4], 0.35 * Math.exp(-q / 0.12));
      }
      ps.draw(p, "front");
      lights.draw(p);
    },
  };
}
