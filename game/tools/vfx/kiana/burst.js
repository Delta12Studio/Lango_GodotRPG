// The hit of an element spell: a white hero frame, a ring kicked across the floor and each element's matter
// thrown out of the point of impact. `mix` says how much of each matter (fire ice volt earth water steam frost
// mud lava), `r` how big the hit is in px.
import { Rng, fit, clamp, ease } from "../../core/index.js";
import { Matter, flash, floorRing, mixRamp, ramp } from "./_lib.js";

export const meta = {
  name: "Element burst",
  desc: "The hit of an element spell: a flash, a floor ring and the matter of each element in the mix thrown out of the impact.",
  tags: ["element", "impact", "magic", "one-shot"],
  size: [96, 72],
  origin: [48, 52],
  duration: 0.9,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { mix: { fire: 1 }, r: 14, sy: 0.5, seed: 3 },
};

export function create(o) {
  const mx = o.mix, r = o.r, C = o.palette ? fit(o.palette, 8) : mixRamp(mx), sy = o.sy;
  const m = new Matter(o.seed, { sy });
  const R = new Rng(o.seed + 7);
  let t = 0, popped = false;
  const ringEnd = 0.28;
  return {
    update(dt) {
      t += dt;
      if (!popped) {
        popped = true;
        for (const [k, n] of Object.entries(mx)) for (let i = 0; i < n; i++) m.pop(k, R.range(-2, 2) * i, 0, r * (1 - i * 0.15));
        if (mx.ice || mx.frost)
          for (let i = 0; i < 2 + (mx.ice ?? 0) + (mx.frost ?? 0); i++) {
            const a = R.range(0, Math.PI * 2), d = R.range(0.3, 0.7) * r;
            m.spike(mx.ice ? "ice" : "frost", Math.cos(a) * d, Math.sin(a) * d * sy, R.range(0.35, 0.6) * r, R.range(3, 5), { lean: Math.cos(a) * 3, hold: 0.18, back: Math.sin(a) < 0 });
          }
        if (mx.earth || mx.lava)
          for (let i = 0; i < 1 + (mx.earth ?? 0) + (mx.lava ?? 0); i++) {
            const a = R.range(0, Math.PI * 2), d = R.range(0.3, 0.6) * r;
            m.spike(mx.lava ? "lava" : "earth", Math.cos(a) * d, Math.sin(a) * d * sy, R.range(0.3, 0.55) * r, R.range(4, 6), { lean: Math.cos(a) * 2, hold: 0.16, back: Math.sin(a) < 0 });
          }
      }
      m.update(dt);
    },
    drawBack(p) {
      const u = clamp(t / ringEnd);
      if (u < 1) floorRing(p, 3 + r * ease.outCubic(u), sy, Math.max(1, 4 * (1 - u)), 1 - u * u, C, true, t < 0.05);
      m.drawBack(p);
    },
    draw(p) {
      const u = clamp(t / ringEnd);
      if (u < 1) floorRing(p, 3 + r * ease.outCubic(u), sy, Math.max(1, 4 * (1 - u)), 1 - u * u, C, false, t < 0.05);
      m.draw(p);
      flash(p, 0, -6, t, 3 + r * 0.35, C, 0.1);
    },
  };
}
export { ramp };
