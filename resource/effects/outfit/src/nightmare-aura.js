// Smoke trails as ribbons of soft lit puffs that wind as they climb are adapted from this repo's status/cursed,
// itself after Sprite Fusion's open-source poison (https://www.spritefusion.com/pixel-art-vfx/poison),
// MIT License, Copyright (c) 2026 Hugo Duprez.
import { fit, rand, mix, smooth, TAU } from "../../core/index.js";

export const meta = {
  name: "Nightmare aura",
  desc: "Worn nightmare: navy shadow trails wind up off the body, a dark pool breathes at the feet, crimson motes like a red eye drift up and wink out.",
  tags: ["status", "nightmare", "shadow", "aura", "equip", "loop"],
  size: [80, 96],
  origin: [40, 88],
  duration: 2.4,
  loop: true,
  fps: 12,
  bg: "dark",
  // body: half width and height of the wearer in pixels (SleepDream hero: about 44 x 62 dots)
  // part: "all" | "back" (behind the wearer) | "front" (over the wearer)
  options: {
    palette: ["#06061f", "#140f30", "#251a4a", "#3b2b6a", "#5a4a95", "#8c79c4", "#cc9be2", "#f2dcff"],
    eye: ["#5a0e1c", "#b01e32", "#e8384a", "#ff9a9a"],
    halfWidth: 21, height: 62, part: "all", seed: 5,
  },
};

const D = meta.duration;

// a trail: puffs born at (x0, y0) every D/n seconds, climbing, swelling, cooling to the dark end and thinning out
function trail(p, C, x0, y0, j, t, side, k0, rise, life = 1.7, n = 11) {
  for (let i = n - 1; i >= 0; i--) {
    const age = (((t - (i / n) * D - j * 0.41) % D) + D) % D, tb = t - age, u = age / life;
    if (u >= 1) continue;
    const sway = Math.sin((tb / D) * TAU * 2 + j * 1.9) * 3.5 * Math.min(1, u * 1.5);
    const x = x0 + side * u * 10 + sway + (rand(i, j, 71) - 0.5) * 2 * u;
    const y = y0 - age * rise - 4 * u * u;
    const r = (1.2 + 3.2 * (1 - Math.pow(1 - u, 3))) * (0.75 + 0.5 * rand(i, j, 72));
    const k = Math.min(1, smooth(0, 0.12, u) * (1 - smooth(0.5, 1, u)) * k0 * 1.4);
    const c = mix(rand(i, j, 70) < 0.5 ? C[5] : C[4], C[2], u * 0.85);       // 밝은 남보라에서 어두운 남색으로 식는다
    p.disc(x, y, r * 1.1, c, k * 0.45);
    p.disc(x + r * 0.05, y + r * 0.1, r * 0.75, mix(c, C[0], 0.3), k * 0.6);
    p.disc(x - r * 0.25, y - r * 0.3, r * 0.45, mix(c, C[6], 0.45), k * 0.5 * (1 - u * 0.6));     // 위쪽 밝은 테
    if (i % 3 === 0) p.glow(x, y, r * 1.8, C[5], 0.1 * k);
  }
}

// crimson motes: a spark is born low on the body, drifts up with a little wobble, flickers and winks out
function motes(p, o, t, front) {
  const E = fit(o.eye, 4), W = o.halfWidth, n = 8;
  for (let i = 0; i < n; i++) {
    const per = D / (1 + (i % 2)), off = rand(i, 3) * per, age = (((t + off) % per) + per) % per, u = age / per;
    const life = 0.75;
    if (u > life || (i % 2 === 0) !== front) continue;
    const v = u / life, cycleNo = Math.floor((t + off) / per);
    const side = rand(i, cycleNo, 4) < 0.5 ? -1 : 1;                 // 몸 양옆에서만 (얼굴·몸 위에 빨간 점이 찍히지 않게)
    const x0 = side * (W * 0.75 + rand(i, cycleNo, 5) * 9), y0 = -6 - rand(i, cycleNo, 6) * 40;
    const x = Math.round(x0 + Math.sin(v * TAU + i) * 1.5), y = Math.round(y0 - v * 18);
    const fade = smooth(0, 0.15, v) * (1 - smooth(0.6, 1, v));
    const big = rand(i, cycleNo, 7) < 0.35 && v < 0.6;
    p.px(x, y, v < 0.4 ? E[3] : E[2]);
    if (big) {
      p.px(x + 1, y, E[1]); p.px(x - 1, y, E[1]); p.px(x, y + 1, E[0]);
    } else if (v > 0.5) p.px(x, y + 1, E[0]);
    p.glow(x, y, 4, E[2], 0.35 * fade);
  }
}

export function drawBack(p, t, o) {
  if (o.part === "front") return;
  const C = fit(o.palette, 8), W = o.halfWidth, H = o.height, ph = (t / D) * TAU;
  // the dark pool round the feet, breathing, its rim catching violet
  const rx = W + 5 + 2 * Math.sin(ph);
  for (let x = Math.floor(-rx - 1); x <= rx + 1; x++) {
    const q = Math.abs(x + 0.5) / rx, nz = rand(x, 31);
    if (q > 1 + nz * 0.1) continue;
    p.px(x, 0, q > 0.82 ? C[4] : nz < 0.25 ? C[2] : C[1]);
    if (q < 0.8) p.px(x, 1, C[0]);
    if (q < 0.5 && nz < 0.6) p.px(x, 2, C[0]);
  }
  p.shade(-rx - 6, -4, rx + 6, 5, (x, y, out) => {
    const d = Math.hypot(x / (rx + 6), y / 4);
    if (d < 1) (out.l = C[4]), (out.k = 0.18 * (1 - d) * (1 - d));
  });
  // shadow trails from behind the body: shoulders and hips
  trail(p, C, -W + 1, -H * 0.66, 0, t, -1, 0.8, 18, 1.8, 12);    // 왼 어깨: 가장 높이
  trail(p, C, W - 3, -H * 0.5, 1, t, 1, 0.6, 13, 1.3, 9);         // 오른 옆구리: 짧게
  trail(p, C, -W + 5, -H * 0.18, 2, t, -1, 0.45, 10, 1.0, 7);     // 왼 허리: 낮게 맴돎
  trail(p, C, W - 6, -H * 0.86, 3, t, 1, 0.5, 15, 1.2, 8);        // 머리 뒤 오른쪽: 가늘게
  motes(p, o, t, false);
  p.glow(0, -H * 0.45, 30, C[3], 0.1);
}

export function draw(p, t, o) {
  if (o.part === "back") return;
  const C = fit(o.palette, 8), W = o.halfWidth;
  // thin wisps curling up in front of the shins
  trail(p, C, -W * 0.6, -2, 4, t, -1, 0.3, 9, 0.9, 6);
  trail(p, C, W * 0.4, -2, 5, t, 1, 0.25, 8, 0.8, 5);
  motes(p, o, t, true);
}
