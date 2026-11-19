import { fit } from "../../core/index.js";

export const meta = {
  name: "Pajama twinkle",
  desc: "A small gold star on fabric: a pin swells into a plus, flashes a white core with diagonal glints for two frames, settles back. Short dark gap, so it keeps glittering.",
  tags: ["nature", "star", "twinkle", "sparkle", "costume", "loop", "small"],
  size: [11, 11],
  origin: [5, 5],
  duration: 1.6,
  loop: true,
  fps: 12,
  bg: "dark",
  // palette: tip -> arm -> inner arm -> core
  options: { palette: ["#b07a2a", "#eebe54", "#ffe896", "#ffffff"], seed: 1 },
};

// size by phase: 0 hidden, 1 dot, 2 small plus, 3 plus, 4 flash (plus + white core + diagonal glints)
const STEPS = [[0.18, 0], [0.24, 1], [0.30, 2], [0.38, 3], [0.50, 4], [0.62, 3], [0.74, 2], [0.88, 1], [1.0, 0]];

function sizeAt(ph) {
  for (const [end, s] of STEPS) if (ph < end) return s;
  return 0;
}

export function draw(p, t, o) {
  const C = fit(o.palette, 4), ph = (t / meta.duration) % 1;
  const s = sizeAt(ph);
  if (s === 0) return;
  if (s === 1) { p.px(0, 0, C[1]); p.glow(0, 0, 2, C[2], 0.15); return; }
  const arm = s === 2 ? 1 : 2;
  for (let i = 1; i <= arm; i++) {
    const c = i === arm && arm > 1 ? C[0] : C[1];
    p.px(i, 0, c); p.px(-i, 0, c); p.px(0, i, c); p.px(0, -i, c);
  }
  if (s === 4) {                                         // flash: longer arms, white core, diagonal glints
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) p.px(dx * 3, dy * 3, C[0]);
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) p.px(dx, dy, C[2]);
    for (const [dx, dy] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) p.px(dx * 2, dy * 2, C[1]);
    p.px(0, 0, C[3]);
    p.glow(0, 0, 6, C[2], 0.6);
    return;
  }
  p.px(0, 0, s === 3 ? C[2] : C[1]);
  p.glow(0, 0, 2 + arm * 1.5, C[2], 0.25 * arm);
}
