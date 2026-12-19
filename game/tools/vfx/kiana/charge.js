// The mote that gathers on Kiana while she charges a spell: streaks of the element pulled in to a point that
// swells and flashes.
import { clamp, TAU, WHITE, stream, sparkle } from "../../core/index.js";
import { ramp } from "./_lib.js";

export const meta = {
  name: "Element charge",
  desc: "Streaks of one element pulled in to a point that swells and flashes.",
  tags: ["element", "charge", "magic", "one-shot"],
  size: [48, 48],
  origin: [24, 34],
  duration: 0.45,
  loop: false,
  fps: 30,
  bg: "dark",
  options: { kind: "fire", seed: 6 },
};

const GATHER = 0.3, CY = -12;

export function draw(p, t, o) {
  const C = ramp(o.kind);
  stream(t, 0, GATHER - 0.08, 60, o.seed, 0.16, (age, life, r) => {
    const a = r.range(0, TAU), d0 = r.range(10, 18), u = age / life, d = d0 * (1 - u * u);
    const x = Math.cos(a) * d, y = CY + Math.sin(a) * d * 0.8, tx = Math.cos(a) * (d + 3), ty = CY + Math.sin(a) * (d + 3) * 0.8;
    p.line(tx, ty, x, y, (v) => (v > 0.6 ? C[6] : C[4]), 0.5 + u * 0.5);
  });
  const k = clamp(t / GATHER), out = clamp((t - GATHER) / (meta.duration - GATHER));
  const r = (1 + 2.5 * k * k) * (1 - out);
  if (r > 0.4) {
    p.circle(0, CY, r, C[5]);
    p.circle(-0.3, CY - 0.3, r * 0.6, WHITE);
    p.glow(0, CY, 6 + 8 * k, C[5], (0.4 + 0.4 * k) * (1 - out));
  }
  if (t > GATHER - 0.03 && out < 0.6) sparkle(p, 0, CY, Math.round(5 * (1 - out)), WHITE, C[6], 0.7 * (1 - out));
}
