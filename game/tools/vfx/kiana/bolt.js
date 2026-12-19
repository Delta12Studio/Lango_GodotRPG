// The bolt of an arc spell from (0, 0) to (length, 0): a hero frame, then a crackle that flickers out. The game
// stretches and turns it to reach the foe. Fire or ice in the spell tint it.
import { Rng, clamp } from "../../core/index.js";
import { zigzag, stroke, crackle } from "../lightning/_lib.js";
import { mixRamp } from "./_lib.js";

export const meta = {
  name: "Element bolt",
  desc: "An arc spell's bolt: a white hero frame, then a crackle that flickers out.",
  tags: ["element", "lightning", "arc", "one-shot"],
  size: [120, 40],
  origin: [8, 20],
  duration: 0.3,
  loop: false,
  fps: 30,
  bg: "dark",
  options: { mix: { volt: 1 }, length: 96, seed: 4 },
};

export function draw(p, t, o) {
  const C = mixRamp(o.mix), L = o.length, f = Math.floor(t * 30), k = clamp(1 - t / 0.27);
  if (k <= 0) return;
  // a new path every other frame, so it crackles
  const b = zigzag(new Rng(o.seed * 31 + (f >> 1)), 0, 0, L, 0, 0.16, 0.45);
  if (t < 0.1) stroke(p, b, 1 - t * 2, C, 1, { hero: t < 0.035, light: 0.6 });
  else crackle(p, b, k, C, 0.5);
  p.glow(L, 0, 10, C[5], 0.5 * k);
}
