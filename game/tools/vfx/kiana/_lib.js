// Shared by the Kiana element magic effects (tools/vfx/element_fx.mjs copies this folder into a pixelfx
// checkout as src/fx/kiana/). Every spell is a mix of the five elements and the three blends they make
// (steam, frost, mud, lava): one "matter" system spawns each one's particles, debris and light so a spell
// such as Steam rock (FEW) is drawn from the same parts as Fire, Earth and Water. Drawn at the game's own
// scale (480 x 270, Kiana 44 px tall): nothing is shrunk afterwards.
import { Particles, Bits, Lights, P, PF, B, Rng, TAU, WHITE, hex, mix, clamp, crystal, band, sparkle, flare, FIRE_RAMP } from "../../core/index.js";
import { tongue } from "../status/_lib.js";
import { zigzag, crackle, stroke } from "../lightning/_lib.js";
import { stoneShape, drawRock, drawSpike, spikeLook } from "../nature/_lib.js";
import { bead } from "../water/_lib.js";

// Ramps, dark to bright.
export const RAMPS = {
  fire: ["#1f0b10", "#4a1118", "#8c1d1c", "#cc3a1a", "#f2701f", "#ffae35", "#ffe27a", "#fff8d6"],
  ice: ["#151a3d", "#212f6b", "#2c58aa", "#3a8bd8", "#62c8f4", "#a6ecff", "#dcfbff", "#ffffff"],
  volt: ["#24160a", "#5e3a0c", "#a8680f", "#e8a218", "#ffd23c", "#fff08a", "#fffbe0", "#ffffff"],
  earth: ["#140e0a", "#2a1e14", "#47321e", "#69492a", "#8e6638", "#b88a52", "#dcb47c", "#f2dcb0"],
  water: ["#0a1630", "#123063", "#1b5596", "#2a7fc4", "#45a9e3", "#86d3f5", "#cdf1ff", "#ffffff"],
  steam: ["#2a2a3a", "#4a4c5e", "#6e7286", "#9aa0b2", "#c4cad6", "#e2e8f0", "#f6f8fc", "#ffffff"],
  frost: ["#18304a", "#2a5274", "#4684a8", "#6cb6d4", "#9ad8ea", "#c8f0f8", "#eafcff", "#ffffff"],
  mud: ["#120c08", "#241810", "#3a2818", "#523a22", "#6c4e2e", "#8a6a40", "#a88858", "#c8aa78"],
  lava: ["#14060a", "#380a10", "#6e1210", "#ac2410", "#e8501a", "#ff8c2a", "#ffd25a", "#fff4c0"],
  stone: ["#14121a", "#24202c", "#383242", "#4e4658", "#685e70", "#857a8a", "#a89ca8", "#d0c6cc"],
};
const R8 = Object.fromEntries(Object.entries(RAMPS).map(([k, v]) => [k, v.map(hex)]));
export const ramp = (name) => R8[name] ?? R8.fire;

/** Ramp for a mix (the strongest matter), or a blend of two ramps for two-part mixes. */
export function mixRamp(mx) {
  const order = Object.entries(mx).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]);
  if (!order.length) return R8.fire;
  const a = ramp(order[0][0]);
  if (order.length < 2 || order[1][1] < order[0][1]) return a;
  const b = ramp(order[1][0]);
  return a.map((c, i) => mix(c, b[i], 0.35));
}

const SPARKS = {
  fire: ["#fff3a6", "#ffe26b", "#ff8a2a", "#f2561d"],
  lava: ["#fff4c0", "#ffd25a", "#ff8c2a", "#ac2410"],
  volt: ["#ffffff", "#fff08a", "#ffd23c", "#e8a218"],
  ice: ["#ffffff", "#dcfbff", "#a6ecff", "#62c8f4"],
  frost: ["#ffffff", "#eafcff", "#c8f0f8", "#9ad8ea"],
  water: ["#ffffff", "#cdf1ff", "#86d3f5", "#45a9e3"],
  steam: ["#ffffff", "#f6f8fc", "#e2e8f0", "#c4cad6"],
  mud: ["#c8aa78", "#a88858", "#6c4e2e", "#3a2818"],
  earth: ["#f2dcb0", "#dcb47c", "#b88a52", "#8e6638"],
};

/**
 * All the moving matter of one spell. sy squashes floor rings into the game's 3/4 view.
 * pop(kind, x, y, power, up): a burst of that matter at a point (power ~ radius in px).
 * rise(kind, x, y, power): a small eruption where a ring front passes.
 */
export class Matter {
  constructor(seed, { floor = 0, sy = 0.5 } = {}) {
    this.R = new Rng(seed);
    this.sy = sy;
    const ground = () => floor;
    this.ps = {};
    for (const k of Object.keys(SPARKS)) this.ps[k] = new Particles({ rng: this.R, ground, sparks: SPARKS[k], haze: SPARKS[k][2] });
    this.bits = new Bits({ ground });
    this.lights = new Lights();
    this.beads = [];      // water and mud droplets: [x, y, vx, vy, life, max, size, ramp]
    this.arcs = [];       // short-lived lightning: { x0, y0, x1, y1, life, max, ramp, seed }
    this.spikes = [];     // crystals and stone spikes: { x, y, h, w, lean, t, up, hold, down, kind, look }
    this.flames = [];     // tongues of flame standing on the floor: { x, y, h, w, t, life, n }
    this.t = 0;
  }

  /** A burst of matter at (x, y). dir: -1..1 bias of the spray (0 all round). */
  pop(kind, x, y, power, { dir = 0, up = 1 } = {}) {
    const R = this.R, s = power / 14, ps = this.ps;
    const out = (sp, spread = Math.PI) => {
      const a = (dir ? (dir > 0 ? 0 : Math.PI) : -Math.PI / 2) + R.range(-spread, spread);
      return [Math.cos(a) * sp, Math.sin(a) * sp * (a > 0 && a < Math.PI ? this.sy : 1)];
    };
    switch (kind) {
      case "fire":
      case "lava": {
        // a tongue of flame at the core, a fireball, then flame thrown out of it
        this.flame(x, y, power * 1.3 * up + 4, 2.5 + power * 0.18, 0.45);
        for (let i = 0; i < Math.round(3 + 2 * s); i++)
          ps.fire.spawn(P.FIRE, x + R.range(-3, 3) * s, y - 3 - R.range(0, 3) * s, R.range(-12, 12), -R.range(15, 45) * up, R.range(0.3, 0.5), 0, R.range(3, 4.5) * Math.min(1.6, 0.6 + s * 0.4), 0, i === 0 && power >= 16 ? PF.SMOKES : 0);
        for (let i = 0; i < Math.round(7 + 5 * s); i++) {
          const [vx, vy] = out(R.range(40, 110) * Math.sqrt(s));
          ps.fire.spawn(P.FIRE, x + R.range(-2, 2), y - 2, vx, vy - R.range(10, 40) * up, R.range(0.2, 0.42), 0, R.range(1.8, 3) * Math.min(1.5, 0.7 + s * 0.3), R.range(0, 0.06));
        }
        for (let i = 0; i < Math.round(4 + 3 * s); i++) {
          const [vx, vy] = out(R.range(90, 200) * Math.sqrt(s));
          ps[kind].spawn(P.SPARK, x, y - 3, vx, vy - 60, R.range(0.2, 0.45));
        }
        for (let i = 0; i < 3; i++) ps.fire.spawn(P.EMBER, x + R.range(-power, power) * 0.4, y - R.range(2, 8), R.range(-10, 10), -R.range(15, 35), R.range(0.5, 0.9), SPARKS.fire[1], 1);
        if (kind === "lava")
          for (let i = 0; i < Math.round(2 + s); i++) {
            const [vx, vy] = out(R.range(60, 120) * Math.sqrt(s), 1.2);
            ps.lava.spawn(P.BRAND, x, y - 4, vx, vy - 120, R.range(0.5, 0.8), SPARKS.lava[2], R.range(1, 1.6));
          }
        this.lights.add(x, y - 4, 10 + power, SPARKS[kind][2], 0.5, 0.35);
        break;
      }
      case "ice":
      case "frost": {
        const C = ramp(kind);
        for (let i = 0; i < Math.round(5 + 4 * s); i++) {
          const [vx, vy] = out(R.range(60, 170) * Math.sqrt(s));
          this.bits.add({ kind: B.SHARD, x: x + R.range(-2, 2), y: y - 4, vx, vy: vy - 80 * up, g: 0.6, drag: 1.4, bounce: 0.3, life: R.range(0.35, 0.6), a: R.range(0, TAU), va: R.range(-20, 20), s: R.range(1.5, 3) * Math.min(1.6, 0.8 + s * 0.25), c: R.pick([C[7], C[6], C[5]]) });
        }
        for (let i = 0; i < Math.round(3 + 2 * s); i++) {
          const [vx, vy] = out(R.range(20, 60) * s);
          ps[kind].spawn(P.FLAKE, x, y - 5, vx, vy - 20, R.range(0.4, 0.7), R.chance(0.5) ? WHITE : C[6], R.range(0.6, 1.4));
        }
        if (kind === "frost")
          for (let i = 0; i < Math.round(2 + 2 * s); i++) {
            const [vx, vy] = out(R.range(15, 45) * s);
            ps.frost.spawn(P.VAPOUR, x + R.range(-3, 3), y - 3, vx, vy - 8, R.range(0.4, 0.7), C[6], R.range(2, 3.5) * Math.min(1.4, 0.7 + s * 0.3));
          }
        ps[kind].spawn(P.STAR, x + R.range(-3, 3), y - R.range(4, 9), 0, -4, R.range(0.25, 0.4), WHITE, R.range(1.5, 2.6));
        this.lights.add(x, y - 4, 10 + power, C[5], 0.55, 0.3);
        break;
      }
      case "volt": {
        for (let i = 0; i < Math.round(2 + s); i++) {
          const a = R.range(0, TAU), L = R.range(0.6, 1.1) * (8 + power * 0.9);
          this.arcs.push({ x0: x, y0: y - 6, x1: x + Math.cos(a) * L, y1: y - 6 + Math.sin(a) * L * 0.7, life: R.range(0.1, 0.2), max: 0.2, ramp: "volt", seed: R.int(1, 1e6) });
        }
        for (let i = 0; i < Math.round(5 + 4 * s); i++) {
          const [vx, vy] = out(R.range(100, 230) * Math.sqrt(s));
          ps.volt.spawn(P.SPARK, x, y - 6, vx, vy - 40, R.range(0.15, 0.35));
        }
        this.lights.add(x, y - 6, 14 + power, SPARKS.volt[1], 0.8, 0.22);
        break;
      }
      case "earth":
      case "mud": {
        const C = ramp(kind);
        for (let i = 0; i < Math.round(4 + 3 * s); i++) {
          const [vx, vy] = out(R.range(50, 140) * Math.sqrt(s), 1.3);
          this.bits.add({ kind: B.CHUNK, x: x + R.range(-3, 3), y: y - 3, vx, vy: vy - 140 * up, g: 1, drag: 0.8, bounce: 0.35, life: R.range(0.45, 0.8), a: R.range(0, TAU), va: R.range(-14, 14), s: R.range(1, 2.2) * Math.min(1.7, 0.8 + s * 0.3), ramp: [C[1], C[3], C[4], C[5], C[6]] });
        }
        for (let i = 0; i < Math.round(3 + 2 * s); i++) {
          const [vx, vy] = out(R.range(20, 55) * s);
          ps[kind].spawn(P.DUST, x + R.range(-4, 4), y - 2, vx, vy - 10, R.range(0.4, 0.7), kind === "mud" ? C[4] : C[6], R.range(2, 3.5) * Math.min(1.5, 0.7 + s * 0.3));
        }
        if (kind === "mud") for (let i = 0; i < 6 + 3 * s; i++) this._bead(x, y - 3, ...out(R.range(50, 120) * Math.sqrt(s), 1.2), "mud", up);
        for (let i = 0; i < 4 + 2 * s; i++) ps[kind].spawn(P.GRIT, x, y - 2, ...out(R.range(40, 110)), R.range(0.3, 0.6), ramp(kind)[3]);
        break;
      }
      case "water": {
        for (let i = 0; i < 8 + 5 * s; i++) this._bead(x, y - 3, ...out(R.range(50, 150) * Math.sqrt(s), 1.3), "water", up);
        this.lights.add(x, y - 3, 8 + power, RAMPS.water[5], 0.35, 0.3);
        break;
      }
      case "steam": {
        for (let i = 0; i < Math.round(4 + 3 * s); i++) {
          const [vx, vy] = out(R.range(15, 50) * s);
          ps.steam.spawn(P.VAPOUR, x + R.range(-4, 4), y - R.range(2, 6), vx, vy - R.range(10, 30), R.range(0.5, 0.9), R.chance(0.5) ? RAMPS.steam[6] : RAMPS.steam[5], R.range(2.5, 4.5) * Math.min(1.5, 0.7 + s * 0.3));
        }
        for (let i = 0; i < 3; i++) this._bead(x, y - 3, ...out(R.range(40, 100), 1.2), "water", up);
        this.lights.add(x, y - 6, 10 + power, RAMPS.steam[6], 0.35, 0.35);
        break;
      }
    }
  }

  _bead(x, y, vx, vy, kind, up = 1) {
    const R = this.R;
    this.beads.push([x + R.range(-2, 2), y, vx, vy - R.range(60, 150) * up, R.range(0.35, 0.6), 0.6, R.chance(0.3) ? 2 : 1, kind]);
  }

  /** A spike that pops up out of the floor at (x, y), holds, then sinks. kind: ice, frost, earth, lava, mud. */
  spike(kind, x, y, h, w, { lean = 0, hold = 0.35, back = false } = {}) {
    this.spikes.push({ kind, x, y, h, w, lean, t: 0, hold, back, look: spikeLook(this.R), white: true });
  }

  /** A tongue of flame that leaps up at (x, y), h tall, and dies down over `life` seconds. */
  flame(x, y, h, w, life = 0.5) {
    this.flames.push({ x, y, h, w, t: 0, life, n: this.R.int(1, 999), sx: this.R.range(-0.25, 0.25) * h });
  }

  /** A crackling arc between two points. */
  arc(x0, y0, x1, y1, life = 0.16, r = "volt") {
    this.arcs.push({ x0, y0, x1, y1, life, max: life, ramp: r, seed: this.R.int(1, 1e6) });
  }

  update(dt) {
    this.t += dt;
    for (const k in this.ps) this.ps[k].update(dt);
    this.bits.update(dt);
    this.lights.update(dt);
    for (let i = this.beads.length - 1; i >= 0; i--) {
      const b = this.beads[i];
      b[4] -= dt;
      b[3] += 600 * dt;
      b[2] -= b[2] * 1.2 * dt;
      b[0] += b[2] * dt;
      b[1] += b[3] * dt;
      if (b[4] <= 0 || (b[3] > 0 && b[1] >= 0)) this.beads.splice(i, 1);
    }
    for (let i = this.arcs.length - 1; i >= 0; i--) if ((this.arcs[i].life -= dt) <= 0) this.arcs.splice(i, 1);
    for (let i = this.flames.length - 1; i >= 0; i--) if ((this.flames[i].t += dt) >= this.flames[i].life) this.flames.splice(i, 1);
    for (let i = this.spikes.length - 1; i >= 0; i--) {
      const s = this.spikes[i];
      s.t += dt;
      if (s.t > 0.04) s.white = false;
      if (s.t > 0.12 + s.hold + 0.25) this.spikes.splice(i, 1);
    }
  }

  get busy() {
    let n = this.flames.length + this.beads.length + this.arcs.length + this.spikes.length + this.bits.count + this.lights.list.length;
    for (const k in this.ps) n += this.ps[k].count;
    return n > 0;
  }

  _spikes(p, back) {
    for (const s of this.spikes) {
      if (s.back !== back) continue;
      const g = clamp(s.t / 0.08), up = 1 - (g < 1 ? Math.pow(1 - g, 3) : 0), down = clamp((s.t - 0.12 - s.hold) / 0.25);
      const h = s.h * up * (1 - down), C = ramp(s.kind), a = 1 - down * 0.4;
      if (h < 1.5) continue;
      if (s.kind === "ice" || s.kind === "frost") crystal(p, s.x, s.y, h, s.w, s.lean * up, back ? [C[0], C[0], C[1], C[2], C[3], C[4], C[5], C[6]] : C, { white: s.white, a, glint: (s.t * 2.5) % 1.4 <= 1 ? (s.t * 2.5) % 1.4 : -1 });
      else drawSpike(p, s.x, s.y, h, s.w, s.lean * up, s.look, s.kind === "lava" ? ramp("stone") : C, { a, white: s.white, heat: s.kind === "lava" ? 1 - down : 0, glowRamp: RAMPS.lava, cracks: [] });
      if (s.kind === "lava" && h > 3) p.glow(s.x, s.y - h * 0.4, h, hex(RAMPS.lava[5]), 0.3 * (1 - down));
    }
  }

  drawBack(p) {
    for (const k in this.ps) this.ps[k].draw(p, "back");
    this._spikes(p, true);
  }

  draw(p) {
    this._spikes(p, false);
    for (const f of this.flames) {
      const u = f.t / f.life, g = Math.min(1, u / 0.12), k = g * (1 - Math.pow(u, 1.6));
      tongue(p, f.x, f.y, f.h * k, f.w * (0.6 + 0.4 * k), f.sx, FIRE_RAMP, this.t, 1, f.n);
      p.glow(f.x, f.y - f.h * 0.4 * k, f.h * 0.9 + 4, FIRE_RAMP[3], 0.35 * k);
    }
    this.bits.draw(p);
    for (const b of this.beads) bead(p, b[0], b[1], b[2], b[3], b[6], ramp(b[7]), Math.min(1, b[4] / 0.15));
    for (const a of this.arcs) {
      const R = new Rng(a.seed + Math.floor(this.t * 30)), path = zigzag(R, a.x0, a.y0, a.x1, a.y1, 0.3, 0.5);
      crackle(p, path, a.life / a.max, ramp(a.ramp), 0.5);
    }
    for (const k in this.ps) this.ps[k].draw(p, "front");
    this.lights.draw(p);
  }
}

/** The opening hero frame: a white star and a flare in the spell's ramp, fading over `life` seconds. */
export function flash(p, x, y, t, size, C, life = 0.12) {
  if (t >= life) return;
  const k = 1 - t / life;
  sparkle(p, x, y, Math.round(size * (0.5 + 0.5 * k)), WHITE, C[6], 0.7 * k);
  flare(p, x, y, size * 1.4 * k, k, C);
  p.glow(x, y, size * 2.5, C[5], 0.6 * k);
}

/** A ring on the floor: the far half (back) or near half. */
export function floorRing(p, r, sy, th, k, C, back, hot = false) {
  band(p, 0, 0, r, sy, th, k, C, (g) => (Math.sin(g) < 0) === back, hot);
}

/** A big lightning bolt from (x0, y0) to (x1, y1). */
export function bigBolt(p, R, x0, y0, x1, y1, k, C, s = 1) {
  stroke(p, zigzag(R, x0, y0, x1, y1, 0.22, 0.4), k, C, s, { hero: k > 0.92, light: 0.6 });
}

export { stoneShape, drawRock };
