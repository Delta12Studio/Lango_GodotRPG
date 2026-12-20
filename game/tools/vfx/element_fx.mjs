// Renders the training ground's element magic effects at the game's own scale (480 x 270, Kiana 44 px tall)
// with pixelfx (https://github.com/patch-gg/pixelfx, MIT), one sprite sheet per spell part:
//
//   hit-<key>      the hit of spell <key> (38 keys: F, FF, FEW ...), its size set by the spell's tier
//   area-<key>     its area cast, a ring at the spell's AREA_RADIUS; three-element spells add a finale
//   spray-<key>    the held cone of the spray spells, as long as SPRAY_LENGTH
//   arc-<key>      the bolt of the arc spells, drawn 96 px long and stretched to fit
//   status-<name>  the looping status effects on a foe (burning, frozen, shocked, wet, chilled, bogged)
//   charge-<el>    the mote that gathers on Kiana while a spell charges (fire ice volt earth water)
//   missile-<kind> a fire bolt or ice shard in flight (loops; -big for tier three)
//
// The effects themselves are in tools/vfx/kiana/ (pixelfx effect modules). Usage:
//
//   git clone https://github.com/patch-gg/pixelfx /tmp/pixelfx
//   node tools/vfx/element_fx.mjs --pixelfx /tmp/pixelfx            # writes assets/vfx/pixelfx/element/<id>/sheet.*
//   node tools/vfx/element_fx.mjs --pixelfx /tmp/pixelfx --only "hit-F*" --out /tmp/fx
//
// Each sheet is Aseprite JSON with meta.pixelfx (fps, frame size, pivot) like the downloaded pixelfx sheets,
// so VFX loads both the same way. Lead Designer approval: ART.md "Element magic effects".
import { cpSync, rmSync, mkdirSync, writeFileSync, existsSync } from "node:fs";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const GAME = resolve(HERE, "..", "..");
const args = process.argv.slice(2);
const flag = (name, def) => {
  const i = args.indexOf("--" + name);
  return i < 0 ? def : args[i + 1];
};
const PIXELFX = resolve(flag("pixelfx", process.env.PIXELFX ?? join(GAME, "..", "..", "pixelfx")));
const OUT = resolve(flag("out", join(GAME, "assets", "vfx", "pixelfx", "element")));
const ONLY = flag("only", "*");

if (!existsSync(join(PIXELFX, "tools", "lib", "fxlib.mjs"))) {
  console.error(`no pixelfx checkout at ${PIXELFX}: git clone https://github.com/patch-gg/pixelfx and pass --pixelfx <dir>`);
  process.exit(1);
}
// our effects live beside pixelfx's own so their imports of src/core and the category libs resolve
const DEST = join(PIXELFX, "src", "fx", "kiana");
rmSync(DEST, { recursive: true, force: true });
cpSync(join(HERE, "kiana"), DEST, { recursive: true });
const { loadEffect, renderFrames, spriteSheet, save, canvas } = await import(pathToFileURL(join(PIXELFX, "tools", "lib", "fxlib.mjs")).href);

// ---------------------------------------------------------------- the spells (mirrors ElementSpells)
const LETTERS = "FILEW";
const MATTER = { F: "fire", I: "ice", L: "volt", E: "earth", W: "water" };
const OPPOSITE = { F: "I", I: "F", L: "E", E: "L" };
const AREA_RADIUS = [40, 66, 104];
const SPRAY_LENGTH = [56, 86, 138];
const SPRAY_TIME = [0.8, 1.2, 1.5];

function keys() {
  const out = [];
  const rec = (k, start) => {
    if (k.length) out.push(k);
    if (k.length === 3) return;
    for (let i = start; i < 5; i++) rec(k + LETTERS[i], i);
  };
  rec("", 0);
  const valid = (k) => ![...k].some((c) => OPPOSITE[c] && k.includes(OPPOSITE[c])) && !(k.includes("W") && k.includes("L"));
  return out.filter(valid).sort((a, b) => a.length - b.length || LETTERS.indexOf(a[0]) - LETTERS.indexOf(b[0]) || a.localeCompare(b, "en", { sensitivity: "base" }));
}

const count = (k, c) => [...k].filter((x) => x === c).length;

/** Which matter a spell is made of: its elements, with fire+water as steam, ice+water as frost, earth+water as mud and fire+earth as lava. */
function mixOf(k) {
  const n = Object.fromEntries([...LETTERS].map((c) => [c, count(k, c)]));
  const mx = {};
  const blends = [["F", "W", "steam"], ["I", "W", "frost"], ["E", "W", "mud"], ["F", "E", "lava"]];
  const halve = new Set();
  for (const [a, b, name] of blends) if (n[a] && n[b]) (mx[name] = 1), halve.add(a), halve.add(b);
  for (const c of LETTERS) {
    const v = halve.has(c) ? Math.floor(n[c] / 2) : n[c];
    if (v > 0) mx[MATTER[c]] = v;
  }
  return mx;
}

const FINALE = {
  FFF: "inferno", FFL: "inferno", FFE: "meteor", FEE: "meteor", III: "glacier", IIL: "glacier", IIE: "glacier",
  IEE: "glacier", IIW: "glacier", IWW: "glacier", LLL: "storm", FLL: "storm", ILL: "storm", EEE: "quake",
  IEW: "quake", EEW: "quake", WWW: "geyser", FWW: "geyser", FFW: "geyser", FEW: "geyser", EWW: "geyser",
};

// spray-kind keys that cast as a spray (WWW, FWW and IWW cast a wave or blast instead)
const isSpray = (k) => !k.includes("E") && !k.includes("L") && !(k.includes("I") && !k.includes("W")) && !["WWW", "FWW", "IWW"].includes(k);

const recipes = [];
for (const k of keys()) {
  const tier = k.length, mix = mixOf(k), seed = 3 + keys().indexOf(k) * 7;
  const r = [10, 15, 22][tier - 1];
  recipes.push({ id: `hit-${k}`, fx: "kiana/burst", size: [r * 6 + 24, r * 4 + 36], origin: [r * 3 + 12, r * 2.4 + 26], duration: 1.0, fps: 30, options: { mix, r, seed } });
  const reach = AREA_RADIUS[tier - 1], finale = FINALE[k] ?? "", top = finale ? 128 : 26 + reach * 0.3;
  const w = Math.round(reach * 2 + 44), h = Math.round(top + reach * 0.5 * 2 + 18);
  recipes.push({ id: `area-${k}`, fx: "kiana/nova", size: [w, h], origin: [w / 2, Math.round(top + reach * 0.5 + 6)], duration: finale === "meteor" ? 1.8 : 1.3, fps: 20, options: { mix, reach, finale, seed: seed + 1 } });
  if (isSpray(k)) {
    const L = SPRAY_LENGTH[tier - 1];
    recipes.push({ id: `spray-${k}`, fx: "kiana/spray", size: [L + 40, Math.round(28 + L * 0.5)], origin: [10, Math.round(14 + L * 0.25)], duration: SPRAY_TIME[tier - 1] + 0.45, fps: 24, options: { mix, length: L, time: SPRAY_TIME[tier - 1], seed: seed + 2 } });
  }
  if (k.includes("L")) recipes.push({ id: `arc-${k}`, fx: "kiana/bolt", size: [120, 40], origin: [8, 20], duration: 0.3, fps: 30, options: { mix, length: 96, seed: seed + 3 } });
}
for (const [name, kind] of [["burning", "fire"], ["frozen", "ice"], ["shocked", "volt"], ["wet", "water"], ["chilled", "frost"], ["bogged", "mud"]])
  recipes.push({ id: `status-${name}`, fx: "kiana/aura", size: [56, 64], origin: [28, 52], fps: 20, options: { kind, seed: 4 } });
for (const [name, kind, size] of [["missile-fire", "fire", 1], ["missile-fire-big", "fire", 1.6], ["missile-ice", "ice", 1], ["missile-ice-big", "ice", 2]])
  recipes.push({ id: name, fx: "kiana/missile", size: [Math.round(44 * size), Math.round(18 * size)], origin: [Math.round(32 * size), Math.round(9 * size)], fps: 20, options: { kind, size, seed: 7 } });
for (const kind of ["fire", "ice", "volt", "earth", "water"])
  recipes.push({ id: `charge-${kind}`, fx: "kiana/charge", size: [48, 48], origin: [24, 34], fps: 30, options: { kind, seed: 6 } });

// ---------------------------------------------------------------- render
const match = (id) => new RegExp("^" + ONLY.split(",").map((s) => s.replace(/[.+^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*")).join("$|^") + "$").test(id);
let made = 0;
for (const rc of recipes.filter((r) => match(r.id))) {
  const fx = await loadEffect(rc.fx);
  fx.meta = fx.mod.meta = { ...fx.meta, size: rc.size.map(Math.round), origin: rc.origin.map(Math.round), ...(rc.duration ? { duration: rc.duration } : {}) };
  fx.id = "kiana/" + rc.id;
  const r = renderFrames(fx, { fps: rc.fps, bg: "none", actor: false, options: rc.options });
  const s = spriteSheet(fx, r, "sheet");
  // copy the frames in straight: spriteSheet() blends them onto black, which darkens soft steam and glow
  const img = canvas(s.json.meta.size.w, s.json.meta.size.h, [0, 0, 0, 0]);
  r.frames.forEach((f, i) => {
    const { x, y } = s.json.frames[i].frame;
    for (let row = 0; row < r.h; row++) img.data.set(f.clear.subarray(row * r.w * 4, (row + 1) * r.w * 4), ((y + row) * img.w + x) * 4);
  });
  s.png = img.png();
  s.json.meta.pixelfx.recipe = { fx: rc.fx, options: rc.options };
  const dir = join(OUT, rc.id);
  mkdirSync(dir, { recursive: true });
  save(join(dir, "sheet.png"), s.png);
  writeFileSync(join(dir, "sheet.json"), JSON.stringify(s.json));
  made++;
  if (args.includes("--verbose")) console.log(`${rc.id}  ${r.n} frames ${r.w}x${r.h}`);
}
rmSync(DEST, { recursive: true, force: true });
console.log(`${made} sheets -> ${OUT}`);
