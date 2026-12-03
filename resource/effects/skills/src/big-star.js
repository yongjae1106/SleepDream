// SleepDream: one big falling star for the screen-wide Starfall skill (the game scatters several over the screen).
// Trail, landing ring and sparks follow ./star-fall.js (after Sprite Fusion's open-source rain,
// https://www.spritefusion.com/pixel-art-vfx/rain, MIT License, Copyright (c) 2026 Hugo Duprez).
import { Particles, Lights, P, Rng, fit, band, flare, clamp, ease, TAU, WHITE, hex } from "../../core/index.js";

export const meta = {
  name: "Big star",
  desc: "A big five-pointed star tumbles down a long slanted comet trail and slams into the floor: white flash, a wide ring, a burst of sparks and little stars.",
  tags: ["arcane", "star", "meteor", "big", "ground", "one-shot"],
  size: [220, 250],
  origin: [150, 226],
  duration: 1.25,
  loop: false,
  fps: 30,
  bg: "ground",
  options: {
    palette: ["#2b2350", "#5a4aa0", "#8a7ad8", "#b9aef5", "#e6e0ff", "#fff4e0", "#fffbe8", "#ffffff"],
    gold: ["#8a5a1e", "#d0902a", "#ffc94a", "#ffe98a", "#fff8d8"],
    size: 19, seed: 4,
  },
};

const FALL = 0.36, SX = -118, SY = -196;   // (the canvas leaves room for a size-19 star at the start)   // starts up and to the left, lands on the origin

// a filled five-pointed star of radius r, turned by a, shaded gold from the top-left, outlined dark
function star5(p, x, y, r, a, G, k = 1) {
  const inner = r * 0.46;
  p.shade(x - r - 2, y - r - 2, x + r + 2, y + r + 2, (px, py, out) => {
    const dx = px - x, dy = py - y, d = Math.hypot(dx, dy);
    if (d > r + 1.2) return;
    let ang = (Math.atan2(dy, dx) - a + TAU * 4) % (TAU / 5);
    ang = Math.abs(ang - TAU / 10) / (TAU / 10);                      // 0 at a point's centre line, 1 between points
    const edge = inner + (r - inner) * (1 - ang);                     // the star's outline radius in this direction
    if (d > edge + 0.6) return;
    const lit = -(dx * 0.6 + dy * 0.8) / r;                           // light from the top-left
    out.c = d > edge - 1 ? G[0] : lit > 0.35 ? G[4] : lit > -0.05 ? G[3] : lit > -0.45 ? G[2] : G[1];
    out.a = k;
  });
}

export function create(o) {
  const C = fit(o.palette, 8), G = fit(o.gold, 5).map(hex), R = new Rng(o.seed), S = o.size;
  const ps = new Particles({ rng: R, ground: () => 0, sparks: [WHITE, o.gold[4], o.gold[3], C[5]] }), lights = new Lights();
  const spin = R.range(5, 9) * R.sign();
  let t = 0, landed = false;
  const at = (tt) => {
    const q = clamp(tt / FALL), e = q * (0.3 + 0.7 * q);
    return [SX * (1 - e), SY * (1 - e), q];
  };
  return {
    update(dt) {
      t += dt;
      if (!landed && t < FALL) {
        const [x, y] = at(t);
        if (R.chance(0.7)) ps.spawn(P.STAR, x + R.range(-S * 0.5, S * 0.5), y + R.range(-S * 0.5, S * 0.5), R.range(-14, 14), R.range(-10, 6), R.range(0.3, 0.6), R.pick([WHITE, G[3], G[4], C[6]]), R.range(0.6, 1.8));
      }
      if (!landed && t >= FALL) {
        landed = true;
        lights.add(0, -16, 56, C[5], 1, 0.4);
        lights.add(0, -4, 26, WHITE, 1, 0.1);
        for (let i = 0; i < 26; i++) {
          const a = -Math.PI / 2 + R.range(-1.4, 1.4), sp = R.range(80, 230);
          ps.spawn(P.SPARK, 0, -2, Math.cos(a) * sp, Math.sin(a) * sp, R.range(0.25, 0.6));
        }
        for (let i = 0; i < 10; i++) ps.spawn(P.STAR, R.range(-10, 10), -R.range(2, 12), R.range(-40, 40), -R.range(30, 90), R.range(0.5, 0.9), R.pick([WHITE, G[3], G[4]]), R.range(1.2, 2.4));
      }
      ps.update(dt);
      lights.update(dt);
    },
    drawBack(p) {
      // light pooled on the floor as it comes in
      const k = clamp(t / FALL);
      if (t < FALL) p.glow(0, -1, 30 + 30 * k, C[4], 0.2 * k);
      const q = (t - FALL) / 0.55;
      if (q >= 0 && q < 1) band(p, 0, 0, 8 + 56 * ease.outCubic(q), 0.24, Math.max(1, 3 * (1 - q)), 1.15 - q, [C[3], C[5], G[3], WHITE], (g) => Math.sin(g) < 0, q < 0.2);
      ps.draw(p, "back");
    },
    draw(p) {
      if (t < FALL) {
        const [x, y] = at(t);
        // the comet trail: a wide tapered streak back up the path, white near the head, lilac to the tail
        const n = 26, TR = 0.22;
        for (let i = n; i >= 1; i--) {
          const ta = t - (i * TR) / n, tb = t - ((i - 1) * TR) / n;
          if (ta < 0) continue;
          const [ax, ay] = at(ta), [bx, by] = at(tb), u = i / n, w = Math.max(0.5, S * 0.95 * (1 - u));
          p.beam(ax, ay, bx, by, w, u < 0.15 ? WHITE : u < 0.4 ? G[4] : u < 0.7 ? C[5] : C[3], 1.15 - u);
          if (i % 4 === 0) p.glow(ax, ay, 10 * (1 - u) + 3, C[5], 0.3 * (1 - u));
        }
        star5(p, x, y, S, t * spin, G);
        p.glow(x, y, S * 1.6, G[3], 0.55);
        p.glow(x, y, S * 0.8, WHITE, 0.35);
      } else {
        const q = (t - FALL) / 0.55;
        if (q < 1) band(p, 0, 0, 8 + 56 * ease.outCubic(q), 0.24, Math.max(1, 3 * (1 - q)), 1.15 - q, [C[3], C[5], G[3], WHITE], (g) => Math.sin(g) >= 0, q < 0.2);
        // the star bursts: a big flare and the star shape flashing white and shrinking away
        const k = (t - FALL) / 0.25;
        if (k < 1) {
          flare(p, 0, -S * 0.5, S * 2.4 * Math.pow(1 - k, 1.4) + 3, 1 - k, C);
          star5(p, 0, -S * 0.5, S * (1 - k * 0.7), FALL * spin, [hex("#ffffff"), G[4], G[4], hex("#ffffff"), hex("#ffffff")], 1 - k);
        }
      }
      ps.draw(p, "front");
      lights.draw(p);
    },
  };
}
