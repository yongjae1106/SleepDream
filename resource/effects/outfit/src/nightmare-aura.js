// SleepDream: what the nightmare pillow brings with it, drawn round the wearer (not baked into the sprite).
// Shadow tongues use ./_lib.js tongue (after Sprite Fusion's open-source fire, https://www.spritefusion.com/pixel-art-vfx/fire,
// MIT License, Copyright (c) 2026 Hugo Duprez), turned inside out like ../shadow/shadow-flames.js.
import { fit, rand, smooth, TAU } from "../../core/index.js";
import { tongue } from "./_lib.js";

export const meta = {
  name: "Nightmare aura",
  desc: "Worn nightmare: red eyes open in the dark round the wearer and blink, inside-out shadow flames lick off the shoulders, crimson motes drift up.",
  tags: ["status", "nightmare", "shadow", "aura", "equip", "eyes", "loop"],
  size: [96, 100],
  origin: [48, 92],
  duration: 2.4,
  loop: true,
  fps: 12,
  bg: "dark",
  // halfWidth, height: the wearer in pixels (SleepDream hero: about 44 x 62 dots)
  // style: "eyes" | "flames" | "both";  part: "all" | "back" (behind the wearer) | "front" (over the wearer)
  options: {
    palette: ["#06061f", "#140f30", "#251a4a", "#3b2b6a", "#5a4a95", "#8c79c4", "#cc9be2", "#f2dcff"],
    eye: ["#5a0e1c", "#b01e32", "#e8384a", "#ff9a9a"],
    halfWidth: 21, height: 62, style: "both", part: "all", seed: 5,
  },
};

const D = meta.duration;
const wrap = (v) => ((v % D) + D) % D;

// the eyes: spots round the body where the dark gathers, a red eye opens, looks, blinks once, shuts, the dark thins away.
// [x share of half width, y share of height, start, life, size, behind?]
const EYES = [
  [-1.25, 0.78, 0.0, 1.5, 1.0, true],
  [1.3, 0.55, 0.55, 1.3, 0.85, true],
  [-1.05, 0.3, 1.2, 1.2, 0.75, false],
  [1.15, 0.95, 1.7, 1.4, 0.9, true],
  [0.95, 0.18, 0.9, 1.0, 0.7, false],
];

function eye(p, C, E, x, y, u, s, j) {
  // the dark it opens in: a blot that swells in and thins out
  const dark = smooth(0, 0.2, u) * (1 - smooth(0.8, 1, u));
  if (dark <= 0) return;
  const R = 5.5 * s;
  p.disc(x, y, R * 1.3, C[1], 0.55 * dark);
  p.disc(x, y, R, C[0], 0.85 * dark);
  // the lid: opens 0.2 -> 0.35, a blink at 0.6, shuts 0.75 -> 0.85
  let open = smooth(0.2, 0.35, u) * (1 - smooth(0.75, 0.85, u));
  if (u > 0.57 && u < 0.63) open *= 0.15;
  const hw = Math.round(3.5 * s + 0.5), hh = 2.2 * s * open;
  if (hh < 0.4) {
    if (open > 0) p.line(x - hw + 1, y, x + hw - 1, y, E[1], dark);        // a red slit
    return;
  }
  for (let dx = -hw; dx <= hw; dx++) {
    const h = Math.round(hh * Math.sqrt(1 - (dx / (hw + 0.5)) ** 2));
    for (let dy = -h; dy <= h; dy++) p.px(x + dx, y + dy, Math.abs(dy) === h ? E[1] : E[2]);
  }
  // the pupil: a black slit that drifts as it looks about
  const look = Math.round(Math.sin(u * TAU * 1.5 + j) * (hw - 2));
  for (let dy = -Math.floor(hh); dy <= Math.floor(hh); dy++) p.px(x + look, y + dy, C[0]);
  p.px(x + look - 1, y - Math.max(0, Math.floor(hh) - 1), E[3]);
  p.glow(x, y, 8 * s, E[2], 0.45 * open * dark);
}

function eyes(p, o, t, back) {
  const C = fit(o.palette, 8), E = fit(o.eye, 4), W = o.halfWidth, H = o.height;
  EYES.forEach(([xs, ys, start, life, s, behind], j) => {
    if (behind !== back) return;
    const age = wrap(t - start);
    if (age > life) return;
    const drift = Math.sin((age / life) * Math.PI) * 2;
    eye(p, C, E, Math.round(xs * W), Math.round(-ys * H - drift), age / life, s, j);
  });
}

// inside-out shadow flames licking up off the shoulders and the back: a pale violet skin round a black heart
// [x share of half width, y share of height, height, width, seed]
const TONGUES = [[-0.85, 0.72, 15, 3.6, 1], [-0.55, 0.9, 11, 2.8, 2], [0.75, 0.78, 13, 3.2, 3], [0.35, 0.98, 9, 2.4, 4], [-1.0, 0.35, 10, 2.8, 5], [0.95, 0.3, 9, 2.6, 6]];

function flames(p, o, t) {
  const C = fit(o.palette, 8), W = o.halfWidth, H = o.height;
  for (const [xs, ys, h0, w, n] of TONGUES) {
    const ph = (t / D) * TAU, h = h0 * (0.7 + 0.3 * Math.sin(ph * 2 + n * 1.7)), sx = Math.sin(ph + n) * 3;
    tongue(p, Math.round(xs * W), Math.round(-ys * H), h, w, sx, C, t, D, n);
  }
  // licks of shadow breaking off the tips and fading as they climb
  for (let i = 0; i < 10; i++) {
    const per = D / 2, age = wrap(t + rand(i, 3) * per) % per, u = age / per;
    const [xs, ys] = TONGUES[i % TONGUES.length];
    const x = Math.round(xs * W + Math.sin(u * 5 + i) * 2), y = Math.round(-ys * H - 10 - u * 22);
    const k = smooth(0, 0.15, u) * (1 - smooth(0.5, 1, u));
    if (k > 0.05) p.dot(x, y, u < 0.4 ? C[5] : C[3], k);
  }
}

// crimson motes, like the red eye's light, drifting up off the sides
function motes(p, o, t, front) {
  const E = fit(o.eye, 4), W = o.halfWidth;
  for (let i = 0; i < 8; i++) {
    if ((i % 2 === 0) !== front) continue;
    const per = D / (1 + (i % 2)), off = rand(i, 3) * per, age = wrap(t + off) % per, u = age / per, life = 0.75;
    if (u > life) continue;
    const v = u / life, n = Math.floor((t + off) / per), side = rand(i, n, 4) < 0.5 ? -1 : 1;
    const x = Math.round(side * (W * 0.8 + rand(i, n, 5) * 9) + Math.sin(v * TAU + i) * 1.5), y = Math.round(-6 - rand(i, n, 6) * 40 - v * 18);
    const fade = smooth(0, 0.15, v) * (1 - smooth(0.6, 1, v));
    p.px(x, y, v < 0.4 ? E[3] : E[2]);
    if (v > 0.5) p.px(x, y + 1, E[0]);
    p.glow(x, y, 4, E[2], 0.35 * fade);
  }
}

export function drawBack(p, t, o) {
  if (o.part === "front") return;
  if (o.style !== "eyes") flames(p, o, t);
  if (o.style !== "flames") eyes(p, o, t, true);
  motes(p, o, t, false);
}

export function draw(p, t, o) {
  if (o.part === "back") return;
  if (o.style !== "flames") eyes(p, o, t, false);
  motes(p, o, t, true);
}
