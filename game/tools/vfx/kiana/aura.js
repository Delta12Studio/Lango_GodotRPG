// Looping status effects on a foe, standing on its feet at (0, 0) round a body about 24 px wide and 30 tall:
// burning (fire), frozen (ice), shocked (volt), wet (water), chilled (frost) and bogged (mud).
import { Rng, clamp, TAU, WHITE, FIRE_RAMP, hex, cycle, crystal, sparkle } from "../../core/index.js";
import { tongue, ember } from "../status/_lib.js";
import { zigzag, crackle } from "../lightning/_lib.js";
import { bead } from "../water/_lib.js";
import { ramp, RAMPS } from "./_lib.js";

export const meta = {
  name: "Element status",
  desc: "A foe's element status as a seamless loop: burning, frozen, shocked, wet, chilled or bogged.",
  tags: ["element", "status", "loop"],
  size: [56, 64],
  origin: [28, 52],
  duration: 1.2,
  loop: true,
  fps: 20,
  bg: "dark",
  options: { kind: "fire", seed: 4 },
};

const D = 1.2, EMBER = [hex("#fff3a6"), hex("#ff8a2a"), hex("#8a1f17")];

function floorPool(p, rx, ry, c, a) {
  p.shade(-rx - 1, -ry - 1, rx + 1, ry + 1, (x, y, out) => {
    const d = (x / rx) ** 2 + (y / ry) ** 2;
    if (d > 1) return;
    out.c = c;
    out.a = a * (d > 0.7 ? 0.6 : 1);
  });
}

export function draw(p, t, o) {
  const k = o.kind, ph = t / D;
  if (k === "fire") {
    p.glow(0, -8, 22, FIRE_RAMP[4], 0.35);
    const T = [[-7, 10, 3], [7, 12, 3], [0, 17, 4], [-3, 8, 2.5], [4, 9, 2.5]];
    T.forEach(([x, h, w], i) => tongue(p, x, i % 2, h * (0.85 + 0.15 * Math.sin((ph + i * 0.37) * TAU * 2)), w, Math.sin((ph + i * 0.21) * TAU) * 2, FIRE_RAMP, t, D, o.seed + i));
    cycle(t, D, 8, o.seed, 0.9, (age, life, r) => {
      const u = age / life, x = r.range(-9, 9) + Math.sin(age * 6 + r.range(0, 6)) * 2, y = -r.range(4, 12) - u * 26;
      ember(p, x, y, u, EMBER, age);
    });
  } else if (k === "ice") {
    const C = ramp("ice");
    floorPool(p, 15, 4, C[5], 0.45);
    p.glow(0, -6, 20, C[5], 0.3);
    const S = [[-10, 7, 4, -3], [-4, 13, 5, -1], [3, 16, 5, 1], [9, 9, 4, 3], [0, 6, 4, 0]];
    for (const [x, h, w, lean] of S) crystal(p, x, 0, h, w, lean, C, { glint: (ph * 1.6 + x * 0.02) % 1.3 <= 1 ? (ph * 1.6 + x * 0.02) % 1.3 : -1 });
    cycle(t, D, 3, o.seed, 0.5, (age, life, r) => sparkle(p, r.range(-9, 9), -r.range(4, 14), Math.round(2 * Math.sin((age / life) * Math.PI)), WHITE, C[6], 0.5));
  } else if (k === "volt") {
    const C = ramp("volt"), f = Math.floor(t * 20) % Math.round(D * 20);
    p.glow(0, -14, 20, C[5], 0.3 + 0.2 * (f % 2));
    if (f % 3 !== 2) {
      const R = new Rng(o.seed * 97 + f);
      for (let i = 0; i < 2; i++) {
        const a0 = R.range(0, TAU), a1 = a0 + R.range(1.2, 2.4);
        crackle(p, zigzag(R, Math.cos(a0) * 12, -14 + Math.sin(a0) * 15, Math.cos(a1) * 12, -14 + Math.sin(a1) * 15, 0.35, 0.3), 0.8, C, 0.5);
      }
    }
    cycle(t, D, 6, o.seed, 0.25, (age, life, r) => {
      const a = r.range(0, TAU), d = 10 + (age / life) * 8;
      p.dot(Math.cos(a) * d, -14 + Math.sin(a) * d, age < life / 2 ? WHITE : C[5]);
    });
  } else if (k === "water") {
    const C = ramp("water");
    cycle(t, D, 7, o.seed, 0.5, (age, life, r) => {
      const x = r.range(-10, 10), y0 = -r.range(10, 26), y = y0 + age * age * 160;
      if (y < 0) bead(p, x, y, 0, 40 + age * 320, r.chance(0.3) ? 2 : 1, C);
      else {
        const u = clamp((y - 0) / 12);
        p.ellipse(x, 1, 1 + u * 4, 0.6 + u, C[5], 0.7 * (1 - u));
      }
    });
    floorPool(p, 13, 3, C[4], 0.35);
  } else if (k === "frost") {
    const C = ramp("frost");
    floorPool(p, 14, 4, C[6], 0.4);
    p.glow(0, -10, 18, C[5], 0.2);
    cycle(t, D, 10, o.seed, 1.1, (age, life, r) => {
      const u = age / life, x = r.range(-12, 12) + Math.sin(age * 4 + r.range(0, 6)) * 2, y = -32 + u * 32;
      const a = Math.sin(u * Math.PI);
      p.dot(x, y, r.chance(0.5) ? WHITE : C[6], a);
      if (r.chance(0.35)) for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) p.dot(x + dx, y + dy, C[5], a * 0.7);
    });
  } else if (k === "mud") {
    const C = ramp("mud");
    floorPool(p, 15, 5, C[3], 0.9);
    floorPool(p, 11, 3, C[4], 0.8);
    cycle(t, D, 5, o.seed, 0.6, (age, life, r) => {
      const u = age / life, x = r.range(-10, 10), y = r.range(-2, 2), rr = 0.8 + u * 2;
      if (u < 0.85) p.circle(x, y - rr * 0.5, rr, C[5]), p.dot(x - rr * 0.4, y - rr, C[7]);
      else p.ring?.(x, y, rr + 1, 1, C[6]);
    });
    cycle(t, D, 4, o.seed + 1, 0.5, (age, life, r) => {
      const x = r.range(-11, 11), h = age * 40 - age * age * 120;
      if (h > 0) p.dot(x + age * r.range(-8, 8), -h, C[4]);
    });
  }
}
