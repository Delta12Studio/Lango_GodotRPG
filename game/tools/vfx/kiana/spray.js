// A spray held in front of the caster for `time` seconds, `length` px long, facing right: flame, a water jet,
// steam or a frosty mist, mixed as the spell is. Nothing here falls with gravity, because the game turns the
// spray to face any way.
import { Rng, clamp, TAU, WHITE, FIRE_RAMP, hex, mix } from "../../core/index.js";
import { flame } from "../status/_lib.js";
import { bead } from "../water/_lib.js";
import { RAMPS, ramp } from "./_lib.js";

export const meta = {
  name: "Element spray",
  desc: "A cone of flame, water, steam or frost held in front of the caster, as long as the spell's reach.",
  tags: ["element", "spray", "breath", "magic", "one-shot"],
  size: [100, 56],
  origin: [10, 28],
  duration: 1.25,
  loop: false,
  fps: 24,
  bg: "dark",
  options: { mix: { fire: 1 }, length: 56, time: 0.8, seed: 2 },
};

const SPREAD = 0.3;

export function create(o) {
  const L = o.length, T = o.time, R = new Rng(o.seed);
  const kinds = [];
  for (const [k, n] of Object.entries(o.mix)) for (let i = 0; i < n; i++) kinds.push(k);
  // a jet needs this speed to reach the end of the cone within its life
  const life = 0.38, speed = (L * 1.25) / life;
  const list = [];
  let t = 0, acc = 0;
  const rate = 70 + L * 0.7;

  const emit = (k) => {
    const a = R.range(-SPREAD, SPREAD) * (k === "water" ? 0.55 : 1), sp = speed * R.range(0.75, 1.1);
    list.push({ k, x: R.range(0, 3), y: R.range(-1.5, 1.5), vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, life: life * R.range(0.8, 1.15), age: 0, s: R.range(0.8, 1.3), seed: R.next() });
  };

  return {
    update(dt) {
      t += dt;
      if (t < T) {
        acc += dt * rate;
        while (acc >= 1) {
          acc -= 1;
          emit(R.pick(kinds));
        }
      }
      for (let i = list.length - 1; i >= 0; i--) {
        const q = list[i];
        q.age += dt;
        if (q.age >= q.life) {
          list.splice(i, 1);
          continue;
        }
        const drag = q.k === "water" ? 1.2 : 2.6;
        q.vx -= q.vx * drag * dt;
        q.vy -= q.vy * drag * dt;
        q.x += q.vx * dt;
        q.y += q.vy * dt;
      }
    },
    draw(p) {
      const on = t < T ? clamp(t / 0.06) : clamp(1 - (t - T) / 0.15);
      // the mouth of the spray
      if (on > 0) {
        const c = kinds.includes("fire") ? hex(RAMPS.fire[5]) : kinds.includes("water") ? hex(RAMPS.water[5]) : hex(RAMPS.frost[6]);
        p.glow(2, 0, 10, c, 0.6 * on);
        p.glow(L * 0.5, 0, L * 0.45, c, 0.12 * on);
        // a water jet has a solid core that wavers
        if (kinds.includes("water")) {
          const W = ramp("water"), reach = L * 0.8 * Math.min(1, t / 0.12);
          p.line(0, 0, reach, 0, (v) => (v < 0.6 ? W[6] : W[5]), on);
          p.line(0, -1, reach * 0.8, Math.sin(t * 40) * 0.8 - 1, W[4], on);
          p.line(0, 1, reach * 0.75, Math.cos(t * 37) * 0.8 + 1, W[3], on);
          p.dot(1, 0, WHITE, on);
        }
      }
      // soft ones first so the bright cores sit on top
      for (const q of list) {
        const u = q.age / q.life, grow = 1 + u * (L / 22);
        if (q.k === "steam" || q.k === "frost") {
          const r = (2 + 3 * u) * q.s * Math.min(2.4, 0.6 + L / 60), a = Math.min(1, u * 8) * (1 - u) * 0.75, C = ramp(q.k);
          p.disc(q.x, q.y, r, C[5], a * 0.6);
          p.disc(q.x - r * 0.2, q.y - r * 0.25, r * 0.6, C[6], a * 0.7);
        }
      }
      for (const q of list) {
        const u = q.age / q.life;
        if (q.k === "fire" || q.k === "lava") {
          const size = (1.2 + 2.4 * u) * q.s * Math.min(1.5, 0.7 + L / 140);
          if (u < 0.8 || q.seed > (u - 0.8) * 5) flame(p, q.x, q.y, size, u * 0.7, FIRE_RAMP, q.seed);
        } else if (q.k === "water") {
          bead(p, q.x, q.y, q.vx, q.vy, q.seed < 0.3 ? 3 : u < 0.6 ? 2 : 1, ramp("water"), 1 - u * u);
          if (q.seed < 0.25) p.dot(q.x + 1, q.y - 1, WHITE, 1 - u);
        } else if (q.k === "frost" && q.seed < 0.35) {
          p.dot(q.x, q.y, q.seed < 0.12 ? WHITE : hex(RAMPS.ice[5]), 1 - u);
          if (q.seed < 0.08) for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) p.dot(q.x + dx, q.y + dy, hex(RAMPS.ice[6]), 0.7 * (1 - u));
        } else if (q.k === "steam" && q.seed < 0.2) p.dot(q.x, q.y, WHITE, 0.6 * (1 - u));
      }
    },
  };
}
