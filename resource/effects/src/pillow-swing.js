// SleepDream pillow combo: a flat crescent that sweeps from behind the back, round the near side, to the front at
// chest height, the way the pillow travels in the game's attack animation (frames: pulled back behind the shoulder,
// then thrust forward at chest height). Crescent/echo/trail recipe adapted from ./sword-slash.js (after Sprite
// Fusion's open-source slash, MIT, Copyright (c) 2026 Hugo Duprez).
import { Particles, P, Rng, fit, sparkle, clamp, smooth, ease, TAU } from "../../core/index.js";

export const meta = {
  name: "Pillow swing",
  desc: "A soft flat crescent swept from behind the back to the front at chest height, like a swung pillow; hit 2 sheds feathers and stars, hit 3 is wider and ends in a poof.",
  tags: ["melee", "slash", "swing", "pillow", "combo", "directional", "one-shot"],
  size: [128, 80],
  origin: [52, 64],
  duration: 0.6,
  loop: false,
  fps: 30,
  bg: "ground",
  options: {
    palette: ["#6a58b8", "#7f71d8", "#9a8cec", "#b9aef5", "#ddd5fb", "#fff4e0", "#ffffff"],
    sparks: ["#fff6c8", "#ffe08a", "#ffb3d0", "#f28ab8"],
    hit: 1,
    seed: 3,
  },
};

// game geometry (1 px here = 1 dot of the game sprite, feet at 0, the game offsets the origin 15 dots forward):
// the pillow is about 27 dots above the feet, about 30 dots behind the origin when pulled back and its tip
// about 18 dots in front of the origin when thrust forward
const CY = -27;

function onArc(s, r, a) {
  const lx = Math.cos(a) * r, ly = Math.sin(a) * r * s.sy, c = Math.cos(s.rot), n = Math.sin(s.rot);
  return [s.cx + lx * c - ly * n, s.cy + lx * n + ly * c];
}

// thickest just behind the head, tapering to a hair at the tail; bright rim while young, cooling inward
function crescent(p, s, ta, L, W, age) {
  if (Math.abs(L) < 0.02 || W < 0.3) return;
  const R = s.ramp, n = R.length, dir = Math.sign(L), span = Math.abs(L), c = Math.cos(s.rot), sn = Math.sin(s.rot), B = s.R + 2;
  p.shade(s.cx - B, s.cy - B, s.cx + B, s.cy + B, (x, y, out) => {
    const dx = x - s.cx, dy = y - s.cy, lx = dx * c + dy * sn, ly = (-dx * sn + dy * c) / s.sy;
    const r = Math.hypot(lx, ly);
    if (r > s.R + 0.5 || r < s.R - W / s.sy - 1) return;
    let u = (dir * (Math.atan2(ly, lx) - ta)) % TAU;
    if (u < 0) u += TAU;
    if (u > span) return;
    const v = u / span, w = W * Math.pow(Math.sin(Math.PI * Math.pow(v, 2.0)), 0.6);
    if (w < 0.35) return;
    // W is in screen pixels on the near (lower) side: in the squashed ellipse that is W / sy radially
    const q = ((s.R - r) * s.sy) / w;
    if (q < 0 || q > 1) return;
    const ci = q < 0.25 && age < 0.5 ? 0 : Math.round(q * (n - 1) * 0.7 + age * 2.4 - v * 0.8 + 0.4);
    out.c = R[n - 1 - clamp(ci, 0, n - 1)];
    out.a = Math.min(1, v / 0.35);
  });
  for (let u = 0; u <= span; u += 0.3) {
    const [x, y] = onArc(s, s.R - 1, ta + dir * u);
    p.glow(x, y, 5 + W, R[n - 3], 0.2 * (1 - age) * (u / span));
  }
}

function drawSwing(p, s, t) {
  const u = t - s.t0;
  if (u < 0) return;
  const span = s.a1 - s.a0, head = ease.outExpo(clamp(u / s.sweep)), tail = smooth(s.sweep + s.hold, s.sweep + s.hold + s.trail, u);
  const age = clamp(u / (s.sweep + s.hold + s.trail));
  if (tail < 1) crescent(p, s, s.a0 + span * tail, span * (head - tail), s.W * (1 - tail * 0.55), age);
  const th = 0.6 * (1 - clamp((u - s.sweep - s.hold) / (s.trail + 0.2)));
  if (tail > 0.02 && th > 0)
    for (let k = 0; k <= tail; k += 0.6 / (Math.abs(span) * s.R)) {
      const [x, y] = onArc(s, s.R - 0.5, s.a0 + span * k);
      p.dot(x, y, s.ramp[2], th * (0.4 + 0.6 * k));
    }
}

export function create(o) {
  const C = fit(o.palette, 7), S = fit(o.sparks, 4), Rg = new Rng(o.seed), hit = clamp(Math.round(o.hit), 1, 3);
  const ps = new Particles({ rng: Rg, ground: () => 0, sparks: o.sparks });
  // behind the back (angle ~ pi, upper left) round the near side (bottom) to past the front (upper right)
  const big = hit === 3 ? 1.18 : 1;
  const A = {
    cx: -6, cy: CY, R: 25 * big, sy: 0.34, rot: hit === 2 ? -0.1 : 0.06,
    a0: Math.PI + 0.35, a1: -0.45, W: (hit === 3 ? 7 : 5.5), t0: 0.08, sweep: 0.045, hold: 0.04, trail: 0.22, ramp: C,
  };
  const E = { ...A, R: A.R * 0.8, W: A.W * 0.55, a0: A.a0 - 0.3, a1: A.a1 + 0.15, t0: A.t0 + 0.02, hold: 0.02, trail: 0.18, ramp: C.slice(0, 6) };
  const tipA = A.a1 + 0.12;
  const [tx, ty] = onArc(A, A.R - 2, tipA);
  const land = A.t0 + A.sweep;
  let t = 0, landed = false;
  return {
    update(dt) {
      t += dt;
      if (!landed && t >= land) {
        landed = true;
        const n = hit === 3 ? 14 : 8;
        for (let i = 0; i < n; i++) {
          const a = Rg.range(-0.7, 0.5), sp = Rg.range(120, hit === 3 ? 380 : 280);
          ps.spawn(P.SPARK, tx, ty, Math.cos(a) * sp, Math.sin(a) * sp - 20, Rg.range(0.1, 0.3));
        }
        // soft motes thrown off the arc, outward from its centre
        for (let i = 0; i < 12; i++) {
          const a = A.a0 + (A.a1 - A.a0) * Rg.range(0.35, 1), [x, y] = onArc(A, A.R, a);
          const ox = x - A.cx, oy = (y - A.cy) * 2.5, l = Math.hypot(ox, oy) || 1, sp = Rg.range(25, 80);
          ps.spawn(P.MOTE, x, y, (ox / l) * sp, (oy / l) * sp - 12, Rg.range(0.25, 0.5), C[4 + Rg.int(0, 2)], 0.6);
        }
        if (hit >= 2) {
          // feathers knocked out of the pillow: slow, drifting flakes, and a few little stars
          for (let i = 0; i < (hit === 3 ? 10 : 7); i++)
            ps.spawn(P.FLAKE, tx + Rg.range(-8, 4), ty + Rg.range(-5, 5), Rg.range(-20, 50), Rg.range(-70, -20), Rg.range(0.35, 0.5), C[5 + Rg.int(0, 1)], 1);
          for (let i = 0; i < (hit === 3 ? 6 : 3); i++)
            ps.spawn(P.STAR, tx + Rg.range(-4, 8), ty + Rg.range(-8, 6), Rg.range(10, 80), Rg.range(-90, -30), Rg.range(0.3, 0.45), S[Rg.int(0, 1)], 1);
        }
        if (hit === 3) {
          // the finisher ends in a pillowy poof at the tip
          for (let i = 0; i < 9; i++) {
            const a = Rg.range(0, TAU), sp = Rg.range(20, 70);
            ps.spawn(P.VAPOUR, tx + 4, ty, Math.cos(a) * sp + 25, Math.sin(a) * sp * 0.6 - 10, Rg.range(0.3, 0.45), C[5], 1);
          }
        }
      }
      ps.update(dt);
    },
    draw(p) {
      drawSwing(p, E, t);
      drawSwing(p, A, t);
      if (hit === 3) {
        const D = { ...A, R: A.R * 0.62, W: A.W * 0.45, t0: A.t0 + 0.035, trail: 0.16 };
        drawSwing(p, D, t);
      }
      // the tip glints as the pillow arrives in front
      const g = t - land + 0.02;
      if (g > 0 && g < 0.2) sparkle(p, tx, ty, (hit === 3 ? 11 : 8) * ease.outBack(Math.min(1, g / 0.05)) * (1 - g / 0.2), C[6], C[3], 0.6);
      if (t < 0.3 && t > A.t0) {
        const [x, y] = onArc(A, A.R - 3, A.a0 + (A.a1 - A.a0) * ease.outExpo(clamp((t - A.t0) / A.sweep)));
        p.glow(x, y, 30, C[3], 0.35 * (1 - t / 0.3));
      }
      ps.draw(p);
    },
  };
}
