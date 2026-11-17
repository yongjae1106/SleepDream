import { fit, TAU } from "../../core/index.js";

export const meta = {
  name: "Twinkle star",
  desc: "A distant star in a night or dream sky: dark for a while, then a pin of light swells into a plus with a white core, holds a beat with a faint glow, and shrinks back to nothing.",
  tags: ["nature", "sky", "star", "twinkle", "sparkle", "ambient", "background", "loop"],
  size: [15, 15],
  origin: [7, 7],
  duration: 2.4,
  loop: true,
  fps: 12,
  bg: "dark",
  // palette: tip -> arm -> inner arm -> core
  options: { palette: ["#7f71d8", "#b9aef5", "#fff4e0", "#ffffff"], arm: 3, seed: 1 },
};

// one twinkle per loop: size by phase, 0 = hidden. Fast in, short hold, slower out.
const STEPS = [[0.40, 0], [0.46, 1], [0.52, 2], [0.58, 3], [0.70, 4], [0.76, 3], [0.82, 2], [0.88, 1], [1.0, 0]];

function sizeAt(ph) {
  for (const [end, s] of STEPS) if (ph < end) return s;
  return 0;
}

export function draw(p, t, o) {
  const C = fit(o.palette, 4), ph = (t / meta.duration) % 1;
  const s = Math.min(sizeAt(ph), o.arm + 1);
  if (s === 0) return;
  if (s === 1) { p.px(0, 0, C[2]); return; }
  const arm = s - 1;                                           // 1..arm
  for (let i = 1; i <= arm; i++) {
    const c = i === arm ? C[0] : i === 1 ? C[2] : C[1];
    p.px(i, 0, c); p.px(-i, 0, c); p.px(0, i, c); p.px(0, -i, c);
  }
  if (arm >= 3) { p.px(1, 1, C[0]); p.px(-1, 1, C[0]); p.px(1, -1, C[0]); p.px(-1, -1, C[0]); }
  p.px(0, 0, C[3]);
  p.glow(0, 0, 2 + arm * 1.5, C[2], 0.35 * arm / 3);
}
