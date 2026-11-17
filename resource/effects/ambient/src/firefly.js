import { fit, TAU } from "../../core/index.js";

export const meta = {
  name: "Firefly",
  desc: "A firefly drifting over still water at night: it wanders a slow lazy loop, its tail light swelling to a warm glow and dimming to a dark speck as it goes.",
  tags: ["critters", "firefly", "night", "glow", "ambient", "background", "loop"],
  size: [32, 24],
  origin: [16, 12],
  duration: 4,
  loop: true,
  fps: 12,
  bg: "dark",
  // palette: dark body -> dim light -> warm light -> hot core
  options: { palette: ["#3a3550", "#c9a53c", "#ffe08a", "#fff8d8"], rx: 9, ry: 4, seed: 1 },
};

export function draw(p, t, o) {
  const C = fit(o.palette, 4), ph = t / meta.duration;
  // a lazy figure-eight with a little wobble, so it never sits still
  const x = Math.round(Math.sin(TAU * ph) * o.rx + Math.sin(TAU * ph * 3) * 1.2);
  const y = Math.round(Math.sin(TAU * ph * 2) * o.ry - Math.cos(TAU * ph) * 1.5);
  // two pulses per loop, the second brighter
  const pulse = Math.max(0, Math.sin(TAU * ph * 2 - 0.6)) ** 1.5 * (ph < 0.5 ? 0.75 : 1);
  if (pulse < 0.15) { p.px(x, y, C[0]); return; }
  p.px(x, y, pulse > 0.6 ? C[3] : C[2]);
  if (pulse > 0.45) { p.px(x + 1, y, C[1]); p.px(x - 1, y, C[1]); p.px(x, y + 1, C[1]); p.px(x, y - 1, C[1]); }
  p.glow(x, y, 3 + pulse * 3, C[2], 0.6 * pulse);
}
