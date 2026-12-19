// Looping status effects on a foe, standing on its feet at (0, 0) round a body about 24 px wide and 30 tall:
// burning (fire), frozen (ice), shocked (volt), wet (water), chilled (frost) and bogged (mud).
import { Rng, clamp, TAU, WHITE, FIRE_RAMP, hex, cycle, crystal, sparkle } from "../../core/index.js";
import { tongue, ember } from "../status/_lib.js";
import { zigzag, crackle } from "../lightning/_lib.js";
import { bead, ring } from "../water/_lib.js";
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
    // soaked: water runs off the body in drips, rings spread in a puddle at the feet, a cold sheen
    const C = ramp("water");
    p.glow(0, -12, 18, C[5], 0.22);
    p.ellipse(0, 1, 14, 3.5, C[3], 0.55);
    p.ellipse(-1, 0.5, 10, 2.2, C[4], 0.5);
    cycle(t, D, 3, o.seed + 2, D * 0.9, (age, life, r) => {
      const u = age / life;
      ring(p, r.range(-6, 6), 1, 2 + u * 9, 0.32, 1 - u, C, { n: 1 });
    });
    cycle(t, D, 9, o.seed, 0.55, (age, life, r) => {
      const x = r.range(-11, 11), y0 = -r.range(8, 30), y = y0 + age * age * 150;
      if (y < 0) bead(p, x, y, 0, 30 + age * 300, r.chance(0.4) ? 3 : 2, C);
      else for (const s of [-1, 1]) p.dot(x + s * (1 + (y / 6)), -Math.min(3, y / 4), C[6], clamp(1 - y / 14));
    });
    cycle(t, D, 4, o.seed + 5, 0.4, (age, life, r) => sparkle(p, r.range(-10, 10), -r.range(6, 26), 1, WHITE, C[6], 0.4 * Math.sin((age / life) * Math.PI)));
  } else if (k === "frost") {
    // chilled: a crust of frost at the feet, cold mist curling round the legs, big flakes drifting down
    const C = ramp("frost"), I = ramp("ice");
    p.glow(0, -8, 20, C[5], 0.25);
    cycle(t, D, 4, o.seed + 3, D, (age, life, r) => {
      const u = age / life, a = Math.sin(u * Math.PI);
      p.disc(r.range(-10, 10) + u * r.range(-6, 6), -2 - u * 10, 4 + u * 4, C[6], 0.35 * a);
    });
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * TAU, x = Math.cos(a) * 13, y = Math.sin(a) * 3.5 + 1, h = 1 + ((i * 7) % 4 === 0 ? 2 : (i * 5) % 3 === 0 ? 1 : 0);
      for (let j = 0; j < h; j++) p.px(x, y - j, j === h - 1 ? WHITE : C[5]);
    }
    p.ellipse(0, 1, 11, 2.5, C[4], 0.45);
    cycle(t, D, 7, o.seed, 1.0, (age, life, r) => {
      const u = age / life, x = r.range(-13, 13) + Math.sin(age * 5 + r.range(0, 6)) * 2.5, y = -36 + u * 36, a = Math.min(1, Math.sin(u * Math.PI) * 1.6);
      if (r.chance(0.55)) {
        p.dot(x, y, WHITE, a);
        for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) p.dot(x + dx, y + dy, I[5], a);
        for (const [dx, dy] of [[2, 0], [-2, 0], [0, 2], [0, -2]]) p.dot(x + dx, y + dy, I[4], a * 0.6);
      } else p.dot(x, y, C[6], a);
    });
    cycle(t, D, 3, o.seed + 9, 0.5, (age, life, r) => sparkle(p, r.range(-12, 12), -r.range(0, 4), Math.round(2 * Math.sin((age / life) * Math.PI)), WHITE, C[6], 0.5));
  } else if (k === "mud") {
    // bogged: a thick puddle of mud round the feet with a lit rim, bubbles that swell and pop, clods flicked up
    const C = ramp("mud");
    p.ellipse(0, 1.5, 17, 5, C[1]);
    p.ellipse(0, 1, 16, 4.4, C[3]);
    p.ellipse(-1.5, 0.5, 12, 3, C[4]);
    p.ellipse(-4, -0.5, 5, 1.2, C[5]);
    for (let i = 0; i < 9; i++) {
      const a = Math.PI + (i / 8) * Math.PI;
      p.px(Math.cos(a) * 15.5, Math.sin(a) * 4.2 + 1, i % 3 ? C[6] : C[7]);
    }
    cycle(t, D, 6, o.seed, 0.7, (age, life, r) => {
      const u = age / life, x = r.range(-11, 11), y = r.range(-1.5, 2.5), rr = 0.6 + u * 2.6;
      if (u < 0.82) {
        p.circle(x, y - rr * 0.6, rr, C[3]);
        p.circle(x - rr * 0.2, y - rr * 0.8, rr * 0.7, C[5]);
        p.dot(x - rr * 0.5, y - rr * 1.1, C[7]);
      } else for (let i = 0; i < 5; i++) p.dot(x + Math.cos(i * 1.3) * (rr + 1.5), y - Math.abs(Math.sin(i * 1.3)) * 2.5, C[6]);
    });
    cycle(t, D, 5, o.seed + 1, 0.45, (age, life, r) => {
      const x = r.range(-12, 12), vx = r.range(-14, 14), h = age * 55 - age * age * 160;
      if (h > -1) {
        p.px(x + age * vx, -h, C[4]);
        p.px(x + age * vx + 1, -h, C[2]);
      }
    });
  }
}
