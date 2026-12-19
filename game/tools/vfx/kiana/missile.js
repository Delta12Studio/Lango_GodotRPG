// A spell in flight, facing right, as a seamless loop the game moves: a fire bolt (a white-hot head
// with flame and embers streaming back) or an ice shard (a faceted spike with frost trailing).
import { WHITE, FIRE_RAMP, cycle } from "../../core/index.js";
import { flame } from "../status/_lib.js";
import { ramp } from "./_lib.js";

export const meta = {
  name: "Element missile",
  desc: "A fire bolt or ice shard in flight, looping, facing right.",
  tags: ["element", "projectile", "loop"],
  size: [40, 20],
  origin: [30, 10],
  duration: 0.6,
  loop: true,
  fps: 20,
  bg: "dark",
  options: { kind: "fire", size: 1, seed: 7 },
};

export function draw(p, t, o) {
  const k = o.size, D = meta.duration;
  if (o.kind === "fire") {
    cycle(t, D, 10, o.seed, 0.3, (age, life, r) => {
      const u = age / life;
      flame(p, -u * 22 * k + r.range(-1, 1), r.range(-2, 2) * k * u, (1.2 + 1.8 * (1 - u)) * k, u * 0.85, FIRE_RAMP, r.next());
    });
    cycle(t, D, 5, o.seed + 1, 0.4, (age, life, r) => p.dot(-age * 40 * k, r.range(-4, 4) * k * (age / life), FIRE_RAMP[2]));
    p.circle(0, 0, 3 * k, FIRE_RAMP[3]);
    p.circle(0.5, -0.5, 2 * k, FIRE_RAMP[1]);
    p.circle(1, -0.5, 1 * k, WHITE);
    p.glow(0, 0, 10 * k, FIRE_RAMP[4], 0.5);
  } else {
    const C = ramp("ice");
    cycle(t, D, 8, o.seed, 0.35, (age, life, r) => {
      const u = age / life;
      p.dot(-4 * k - u * 18 * k, r.range(-2, 2) * k * (0.4 + u), u < 0.5 ? WHITE : C[5], 1 - u);
    });
    p.disc(-6 * k, 0, 3 * k, C[6], 0.3);
    // the shard lies along +x: draw a crystal standing up, turned to point forward
    for (let x = -6 * k; x <= 6 * k; x += 0.5) {
      const u = (x + 6 * k) / (12 * k), half = Math.max(0.4, (1 - Math.abs(u - 0.35) / 0.65) * 2.2 * k);
      for (let y = -half; y <= half; y += 0.5) p.dot(x, y, y < -half + 0.8 ? WHITE : y < 0 ? C[6] : y < half - 0.8 ? C[4] : C[2]);
    }
    p.px(6 * k, 0, WHITE);
    p.glow(0, 0, 9 * k, C[5], 0.4);
  }
}
