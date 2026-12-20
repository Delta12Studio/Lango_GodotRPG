// An element spell's area: a flash at the centre, a ring that races out across the floor to `reach` px and
// erupts in each element's matter as it passes (flames, crystals, stone spikes, arcs, splashes, steam), then
// settles. Three-element spells add a `finale` at the centre: inferno, storm, glacier, quake, tide, meteor or
// geyser.
import { Rng, fit, clamp, ease, TAU, WHITE, P, PF, B, hex } from "../../core/index.js";
import { Matter, flash, floorRing, mixRamp, ramp, bigBolt, RAMPS, stoneShape, drawRock } from "./_lib.js";

export const meta = {
  name: "Element nova",
  desc: "An element spell's area: a ring races out over the floor and erupts in the matter of each element it carries.",
  tags: ["element", "aoe", "nova", "magic", "one-shot"],
  size: [160, 96],
  origin: [80, 64],
  duration: 1.5,
  loop: false,
  fps: 30,
  bg: "ground",
  options: { mix: { fire: 1 }, reach: 40, sy: 0.5, finale: "", seed: 5 },
};

const OUT = 0.06, SPREAD = 0.36;

export function create(o) {
  const mx = o.mix, REACH = o.reach, sy = o.sy, C = o.palette ? fit(o.palette, 8) : mixRamp(mx);
  const m = new Matter(o.seed, { sy }), R = new Rng(o.seed + 11);
  const front = (t) => (t < OUT ? 0 : REACH * ease.outCubic(clamp((t - OUT) / SPREAD)));
  const kinds = Object.entries(mx).filter(([, n]) => n > 0).map(([k]) => k);
  // eruption sites round the ring: each erupts when the front reaches it
  const sites = [];
  const n = Math.max(6, Math.round(REACH / 6));
  for (let i = 0; i < n; i++) {
    const a = (i / n) * TAU + R.range(-0.2, 0.2), q = R.range(0.55, 1);
    sites.push({ a, d: q * REACH, kind: kinds[i % kinds.length], done: false });
  }
  // a second, inner row for bigger rings
  if (REACH > 50) for (let i = 0; i < n / 2; i++) sites.push({ a: R.range(0, TAU), d: R.range(0.25, 0.5) * REACH, kind: R.pick(kinds), done: false });
  const at = (s) => [Math.cos(s.a) * s.d, Math.sin(s.a) * s.d * sy];
  const pw = 6 + REACH * 0.12;
  const strikes = [];
  let t = 0, started = false, meteorLanded = false;
  const METEOR = 0.42, ROCK = stoneShape(new Rng(o.seed + 3), 7);
  const delay = o.finale === "meteor" ? METEOR : 0;

  return {
    update(dt) {
      t += dt;
      const tt = t - delay;
      if (!started && tt >= 0) {
        started = true;
        m.lights.add(0, -6, REACH * 1.2, C[5], 0.6, 0.4);
        for (const k of kinds) m.pop(k, 0, 0, pw * 1.2);
        if (o.finale === "meteor") {
          // a heavy landing: lava and rock thrown wide, dust rolling out, molten spikes round the crater
          meteorLanded = true;
          m.pop("lava", 0, 0, 30);
          m.pop("earth", 0, 0, 26);
          m.lights.add(0, -10, 90, WHITE, 0.9, 0.18);
          for (let i = 0; i < 7; i++) {
            const a = (i / 7) * TAU + R.range(-0.2, 0.2), d = R.range(12, 20);
            m.spike("lava", Math.cos(a) * d, Math.sin(a) * d * sy, R.range(10, 18), R.range(6, 9), { lean: Math.cos(a) * 5, hold: 0.45, back: Math.sin(a) < 0 });
          }
          for (let i = 0; i < 14; i++) {
            const a = R.range(0, TAU);
            m.ps.earth.spawn(P.DUST, Math.cos(a) * 8, Math.sin(a) * 4, Math.cos(a) * R.range(60, 110), Math.sin(a) * R.range(25, 45), R.range(0.5, 0.8), RAMPS.earth[5], R.range(3.5, 5.5));
          }
        }
        if (o.finale === "inferno") for (let i = 0; i < 5; i++) m.flame((i - 2) * 5, (i % 2) * 2, (i === 2 ? 70 : 45) * R.range(0.8, 1), 7, 0.9);
        if (o.finale === "inferno")
          for (let i = 0; i < 26; i++) m.ps.fire.spawn(P.FIRE, R.range(-6, 6), -R.range(0, 6), R.range(-14, 14), -R.range(60, 150), R.range(0.35, 0.75), 0, R.range(3, 5.5), R.range(0, 0.45), i % 8 ? 0 : PF.SMOKES);
        if (o.finale === "glacier" || o.finale === "quake")
          for (let i = 0; i < 5; i++) {
            const x = (i - 2) * 6 + R.range(-2, 2), h = (i === 2 ? 1 : 0.6) * R.range(26, 36);
            m.spike(o.finale === "glacier" ? "ice" : "earth", x, (i % 2) * 2, h, R.range(7, 10), { lean: (i - 2) * 2.5, hold: 0.55, back: i % 2 === 0 });
          }
        if (o.finale === "geyser")
          for (let i = 0; i < 40; i++) m._bead(R.range(-4, 4), -2, R.range(-25, 25), -R.range(120, 260), "water", 0.6);
        if (o.finale === "storm") for (let i = 0; i < 4; i++) strikes.push({ t: 0.05 + i * 0.14, x: i === 0 ? 0 : R.range(-0.8, 0.8) * REACH, y: i === 0 ? 0 : R.range(-0.8, 0.8) * REACH * sy, seed: R.int(1, 1e6) });
      }
      for (const s of strikes) if (!s.hit && tt >= s.t) {
        s.hit = true;
        m.pop("volt", s.x, s.y, 14);
        m.lights.add(s.x, s.y - 30, 60, WHITE, 0.9, 0.15);
      }
      if (o.finale === "inferno" && tt > 0.1 && tt < 0.7 && R.chance(0.6)) m.ps.fire.spawn(P.FIRE, R.range(-5, 5), -2, R.range(-10, 10), -R.range(80, 160), R.range(0.3, 0.6), 0, R.range(2.5, 4.5));
      if (o.finale === "geyser" && tt > 0 && tt < 0.6) for (let i = 0; i < 3; i++) m._bead(R.range(-3, 3), -2, R.range(-20, 20), -R.range(150, 260), "water", 0.6);
      if (o.finale === "geyser" && tt > 0 && tt < 0.7 && R.chance(0.5)) m.ps.steam.spawn(P.VAPOUR, R.range(-5, 5), -R.range(10, 50), R.range(-10, 10), -R.range(20, 40), R.range(0.5, 0.8), RAMPS.steam[6], R.range(3, 5));
      if (o.finale === "meteor" && t < METEOR && R.chance(0.9)) {
        const [x, y] = meteorAt(t / METEOR);
        for (let i = 0; i < 2; i++) m.ps.fire.spawn(P.FIRE, x + R.range(-4, 4), y + R.range(-4, 4), R.range(-20, 20), -R.range(5, 30), R.range(0.25, 0.45), 0, R.range(3, 5), 0, R.chance(0.25) ? PF.SMOKES : 0);
      }
      // the front erupts as it passes each site
      if (started) {
        const fr = front(tt);
        for (const s of sites) {
          if (s.done || s.d > fr) continue;
          s.done = true;
          const [x, y] = at(s);
          const dir = 0;
          if (s.kind === "ice" || s.kind === "frost") m.spike(s.kind, x, y, R.range(0.5, 1) * (8 + REACH * 0.12), R.range(4, 6), { lean: Math.cos(s.a) * 3, hold: 0.3 + R.range(0, 0.15), back: y < 0 });
          if (s.kind === "earth" || s.kind === "lava" || s.kind === "mud") m.spike(s.kind === "mud" ? "mud" : s.kind, x, y, R.range(0.5, 1) * (6 + REACH * 0.1), R.range(5, 7), { lean: Math.cos(s.a) * 2, hold: 0.25, back: y < 0 });
          if (s.kind === "volt") {
            const nb = sites[(sites.indexOf(s) + 1) % sites.length], [x1, y1] = at(nb);
            m.arc(x, y - 4, x1, y1 - 4, 0.18);
          }
          m.pop(s.kind, x, y, pw * R.range(0.6, 0.9), { dir, up: 0.8 });
        }
        if (fr < REACH && fr > 0 && (mx.water || mx.steam || mx.frost) && R.chance(0.6)) {
          const a = R.range(0, TAU);
          m._bead(Math.cos(a) * fr, Math.sin(a) * fr * sy, Math.cos(a) * 60, Math.sin(a) * 30, mx.water ? "water" : "water", 0.5);
        }
      }
      m.update(dt);
    },
    drawBack(p) {
      const tt = t - delay, u = clamp((tt - OUT) / (SPREAD + 0.1));
      if (tt > OUT && u < 1) floorRing(p, front(tt) + 1, sy, Math.max(1.5, (3 + REACH * 0.06) * Math.pow(1 - u, 0.7)), u < 0.7 ? 1 : (1 - u) / 0.3, C, true, tt - OUT < 0.08);
      m.drawBack(p);
    },
    draw(p) {
      const tt = t - delay, u = clamp((tt - OUT) / (SPREAD + 0.1));
      if (tt > OUT && u < 1) {
        floorRing(p, front(tt) + 1, sy, Math.max(1.5, (3 + REACH * 0.06) * Math.pow(1 - u, 0.7)), u < 0.7 ? 1 : (1 - u) / 0.3, C, false, tt - OUT < 0.08);
        for (const s of [-1, 1]) p.glow(s * front(tt), 0, 10 + REACH * 0.15, C[5], 0.4 * (1 - u));
      }
      for (const s of strikes) {
        const age = tt - s.t;
        if (age < 0 || age > 0.16) continue;
        bigBolt(p, new Rng(s.seed + Math.floor(age * 30)), s.x + 6, s.y - 120, s.x, s.y - 2, 1 - age / 0.16, ramp("volt"), 1.2);
      }
      if (o.finale === "meteor" && t < METEOR) {
        // a burning boulder, lit from below by its own fire, its cracks glowing
        const [x, y] = meteorAt(t / METEOR), u = t / METEOR;
        p.glow(x, y, 26, hex(RAMPS.lava[4]), 0.3);
        p.ellipse(0, 1, 8 + 10 * u, 2 + 3 * u, hex("#2a1810"), 0.25 + 0.4 * u);
        drawRock(p, x, y, 12, t * 7, ROCK, ramp("earth").slice(0, 7));
        for (let i = 0; i < 4; i++) p.dot(x - 3 + i * 2, y + 2 - (i % 2) * 3, hex(RAMPS.lava[6 - (i % 2)]));
        p.glow(x + 4, y + 5, 8, hex(RAMPS.lava[5]), 0.35);
      }
      m.draw(p);
      if (tt >= 0) flash(p, 0, -6, tt, 4 + REACH * 0.12, C, 0.12);
    },
  };
}

// a meteor drops in from high on the left
function meteorAt(u) {
  const e = u * u;
  return [-50 * (1 - e), -112 * (1 - e) - 8];
}
