// SleepDream: traces of the final boss (the great eye at the top of the dream tower) seen in each floor's far sky,
// growing floor by floor (option stage 1..8). Never the eye itself:
//   1-3  a hairline crack in the sky, light seeping out, a growing arc of pale gold star runes
//   4-5  the crack parts into a lens of starry void, shadowy tentacles start to hang from its lips
//   6-8  the rift gapes wide, more and longer tentacles sway, the rune ring closes round the sky
import { fit, rng, rand, TAU, bolt } from "../../core/index.js";

export const meta = {
  name: "Sky rift",
  desc: "Far-sky traces of a cosmic boss that grow by stage: a hairline crack and star runes, then a starry rift with hanging tentacle shadows.",
  tags: ["arcane", "sky", "rift", "background", "cosmic", "horror", "loop"],
  size: [380, 290],
  origin: [190, 100],
  duration: 3,
  loop: true,
  fps: 8,
  bg: "dark",
  options: { palette: ["#0a0618", "#3a2c66", "#7a68c8", "#cdbfff", "#ffe6a8", "#ffffff"], stage: 4, seed: 7 },
};

export function draw(p, t, o) {
  const C = fit(o.palette, 6), s = Math.max(1, Math.min(8, o.stage)), ph = (t / meta.duration) * TAU;
  const A = 0.55 + 0.06 * s;                                  // the whole thing gets bolder floor by floor
  const L = 46 + 16 * s;                                      // half length of the crack
  const path = bolt(rng(o.seed, 1), -L, 0, L, 0, { jag: 0.16, depth: 5 }).sort((a, b) => a[0] - b[0]);
  const yc = (x) => {                                         // the crack's centre line at column x
    for (let i = 1; i < path.length; i++) {
      const [x0, y0] = path[i - 1], [x1, y1] = path[i];
      if (x <= x1) return x1 === x0 ? y1 : y0 + ((y1 - y0) * (x - x0)) / (x1 - x0);
    }
    return path[path.length - 1][1];
  };
  const open = s < 4 ? 0.5 : (s - 3) * 6;                     // half height of the opened rift at its middle
  const half = (x) => Math.max(0.5, open * Math.sin((Math.PI * (x + L)) / (2 * L)));
  const pulse = 0.85 + 0.15 * Math.sin(ph);
  // soft light leaking round the crack
  p.glow(0, 0, L * 0.8, C[3], 0.1 * A * pulse);
  // the crack / rift, filled pixel by pixel: void inside, lit lips, a faint glow band outside
  p.shade(-L - 1, -open - 0.4 * L - 4, L + 1, open + 0.4 * L + 4, (x, y, out) => {
    if (x < -L || x > L) return;
    const d = Math.abs(y - yc(x)), h = half(x);
    if (s < 4) {                                              // hairline crack: one bright line, glow beside it
      if (d < 0.75) { out.c = C[4] ; out.a = A * pulse; return; }
      if (d < 2.2) { out.c = C[3]; out.a = A * 0.45 * pulse; return; }
      return;
    }
    if (d < h) { out.c = C[0]; out.a = Math.min(1, A + 0.2); return; }
    if (d < h + 1.2) { out.c = C[3]; out.a = A * pulse; return; }
    if (d < h + 3) { out.c = C[2]; out.a = A * 0.45 * pulse; return; }
  });
  // stars twinkling inside the void
  if (s >= 4) {
    for (let k = 0; k < 7 * s; k++) {
      const x = Math.round((rand(k, 3) * 2 - 1) * L * 0.9), h = half(x) * 0.85;
      const y = Math.round(yc(x) + (rand(k, 5) * 2 - 1) * h);
      const tw = 0.5 + 0.5 * Math.sin(ph * 2 + k * 1.7);
      p.dot(x, y, tw > 0.6 ? C[5] : C[3], Math.min(1, A + 0.2) * tw);
    }
  }
  // tentacle shadows hanging from the lower lip (stage 4+)
  const nT = Math.max(0, s - 3) * 2;
  for (let k = 0; k < nT; k++) {
    const x0 = (0.15 + 0.7 * rand(k, 7)) * 2 * L - L, y0 = yc(x0) + half(x0);
    const len = 26 + 9 * s + rand(k, 8) * 20, sway = Math.sin(ph + k * 1.3);
    for (let j = 0; j < len; j++) {
      const u = j / len, x = x0 + sway * 7 * u * u + Math.sin(u * 5 + k) * 2, y = y0 + j;
      p.disc(x, y, 3.2 * (1 - u) + 0.6, C[0], A * 0.75 * (1 - u * 0.5));
    }
  }
  // rune ring: an arc of pale gold star runes round the rift, closing as the stage rises
  const n = 4 + 3 * s, arc = Math.min(1, 0.25 + s / 8), Rx = L + 24, Ry = 36 + 6 * s;
  for (let i = 0; i < n; i++) {
    const a = -Math.PI / 2 - arc * Math.PI + (2 * arc * Math.PI * (i + 0.5)) / n + ph / n;
    const x = Math.round(Math.cos(a) * Rx), y = Math.round(Math.sin(a) * Ry);
    const tw = 0.55 + 0.45 * Math.sin(ph * 2 + i * 2.1), arm = tw > 0.8 ? 2 : 1;
    p.dot(x, y, C[5], A * tw);
    for (let d = 1; d <= arm; d++) for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) p.dot(x + dx * d, y + dy * d, C[4], A * tw * (d === 1 ? 0.9 : 0.5));
  }
}
