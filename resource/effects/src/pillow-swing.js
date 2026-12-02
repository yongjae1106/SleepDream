// SleepDream pillow combo: a flat crescent that sweeps from behind the back, round the near side, to the front at
// chest height, the way the pillow travels in the game's attack animation (frames: pulled back behind the shoulder,
// then thrust forward at chest height). Crescent/echo/trail recipe adapted from ./sword-slash.js (after Sprite
// Fusion's open-source slash, MIT, Copyright (c) 2026 Hugo Duprez).
import { Particles, P, Rng, fit, sparkle, clamp, smooth, ease, TAU } from "../../core/index.js";

export const meta = {
  name: "Pillow swing",
  desc: "Big pillow swings that fill the hitbox: hit 1 comes down over the head, hit 2 sweeps round at chest height and sheds feathers, hit 3 crosses two swings and ends in a poof.",
  tags: ["melee", "slash", "swing", "pillow", "combo", "directional", "one-shot"],
  size: [156, 114],
  origin: [60, 94],
  duration: 0.66,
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

// game geometry (1 px here = 1 dot = 2 game px, feet at y 0, the game puts the origin 15 dots in front of the body):
// the hitbox (player.attack_bb) runs from x -8 to +52 and y -7 to -59 here, centre (22, -33); the swings fill it
const HIT = { x0: -8, x1: 52, y0: -59, y1: -7, cx: 22, cy: -33 };

// each swing: ellipse centre, radius, squash, start/end angle (direction = sign of a1 - a0), width
const SWINGS = {
  // over the head from behind, down to the front of the chest
  1: [{ cx: 10, cy: -30, R: 44, sy: 0.7, rot: 0, a0: -2.3, a1: 0.45, W: 11 }],
  // round the near side at chest height, from behind the back to well in front (the pillow's own path)
  2: [{ cx: 8, cy: -32, R: 46, sy: 0.36, rot: -0.12, a0: Math.PI + 0.3, a1: -0.4, W: 9 }],
  // a down swing and, a beat later, an up swing across it: an X
  3: [
    { cx: 10, cy: -30, R: 46, sy: 0.72, rot: 0, a0: -2.3, a1: 0.5, W: 12 },
    { cx: 16, cy: -32, R: 50, sy: 0.32, rot: -0.62, a0: Math.PI + 0.15, a1: -0.25, W: 10, dt: 0.04 },
  ],
};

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
  const T0 = 0.075, SWEEP = 0.035;     // lands at 0.11 = 0.17 s into the attack, the frame the pillow is thrust forward
  const swings = SWINGS[hit].map((w) => {
    const A = { ...w, t0: T0 + (w.dt || 0), sweep: SWEEP, hold: 0.05, trail: 0.24, ramp: C };
    const E = { ...A, R: A.R * 0.8, W: A.W * 0.45, t0: A.t0 + 0.018, hold: 0.03, trail: 0.2, ramp: C.slice(0, 6) };
    const [tx, ty] = onArc(A, A.R - A.W * 0.4, A.a1 - Math.sign(A.a1 - A.a0) * 0.1);
    return { A, E, tx, ty, land: A.t0 + A.sweep, landed: false };
  });
  let t = 0;
  return {
    update(dt) {
      t += dt;
      for (const s of swings) {
        if (s.landed || t < s.land) continue;
        s.landed = true;
        const { A, tx, ty } = s, last = s === swings[swings.length - 1];
        // sparks off the head of the swing, flung on along its direction
        const [hx, hy] = onArc(A, A.R, A.a1), [px, py] = onArc(A, A.R, A.a1 - Math.sign(A.a1 - A.a0) * 0.15);
        const fa = Math.atan2(hy - py, hx - px);
        for (let i = 0; i < (hit === 3 ? 14 : 10); i++) {
          const a = fa + Rg.range(-0.6, 0.6), sp = Rg.range(150, 420);
          ps.spawn(P.SPARK, tx, ty, Math.cos(a) * sp, Math.sin(a) * sp, Rg.range(0.12, 0.32));
        }
        // shavings thrown off the arc, outward from its centre
        for (let i = 0; i < 16; i++) {
          const a = A.a0 + (A.a1 - A.a0) * Rg.range(0.3, 1), [x, y] = onArc(A, A.R, a);
          const ox = x - A.cx, oy = y - A.cy, l = Math.hypot(ox, oy) || 1, sp = Rg.range(30, 110);
          ps.spawn(P.MOTE, x, y, (ox / l) * sp, (oy / l) * sp - 10, Rg.range(0.25, 0.55), C[4 + Rg.int(0, 2)], 0.6);
        }
        if (hit >= 2 && last) {
          // feathers knocked out of the pillow, and little stars, around the middle of the hitbox
          for (let i = 0; i < (hit === 3 ? 12 : 9); i++)
            ps.spawn(P.FLAKE, HIT.cx + Rg.range(-14, 14), HIT.cy + Rg.range(-10, 10), Rg.range(-40, 70), Rg.range(-90, -20), Rg.range(0.35, 0.55), C[5 + Rg.int(0, 1)], 1);
          for (let i = 0; i < (hit === 3 ? 7 : 4); i++)
            ps.spawn(P.STAR, HIT.cx + Rg.range(-8, 16), HIT.cy + Rg.range(-14, 8), Rg.range(20, 110), Rg.range(-110, -30), Rg.range(0.3, 0.5), S[Rg.int(0, 1)], 1);
        }
        if (hit === 3 && last) {
          // the finisher ends in a pillowy poof in the middle of the hitbox
          for (let i = 0; i < 14; i++) {
            const a = Rg.range(0, TAU), sp = Rg.range(30, 110);
            ps.spawn(P.VAPOUR, HIT.cx + 6, HIT.cy, Math.cos(a) * sp + 20, Math.sin(a) * sp * 0.7 - 10, Rg.range(0.3, 0.5), C[5], 1);
          }
        }
      }
      ps.update(dt);
    },
    draw(p) {
      for (const s of swings) {
        drawSwing(p, s.E, t);
        drawSwing(p, s.A, t);
        // a white hero frame and a glint where the swing lands
        const g = t - s.land + 0.015;
        if (g > 0 && g < 0.22) sparkle(p, s.tx, s.ty, (hit === 3 ? 13 : 10) * ease.outBack(Math.min(1, g / 0.05)) * (1 - g / 0.22), C[6], C[3], 0.6);
        const u = t - s.A.t0;
        if (u > 0 && u < 0.3) {
          const [x, y] = onArc(s.A, s.A.R - 4, s.A.a0 + (s.A.a1 - s.A.a0) * ease.outExpo(clamp(u / s.A.sweep)));
          p.glow(x, y, 40, C[3], 0.4 * (1 - u / 0.3));
        }
      }
      if (hit === 3) {
        // the cross flashes where the two swings meet
        const g = t - swings[1].land;
        if (g > 0 && g < 0.12) p.glow(HIT.cx, HIT.cy, 46, C[6], 0.7 * (1 - g / 0.12));
      }
      ps.draw(p);
    },
  };
}
