# VFX

Everything visual that isn't a character or a tile. Code: `scripts/vfx/`, scenes: `scenes/vfx/`.
Try it all in **`scenes/vfx/vfx_gallery.tscn`** (F6): arrows pick an effect, Space plays it, 1-9 switch weather,
T moves the clock, F flash, K shake + hitstop, D dash trail, A auto-showcase.

## API (autoload `VFX`)
```gdscript
VFX.spawn(&"sword-slash", pos, facing.angle())   # one-shot, frees itself; returns the node
VFX.spawn_dir(&"sword-slash", pos, facing)        # mirrored when facing left so it never plays upside down
VFX.attach(&"stunned", enemy, Vector2(0, -40))    # follows the node; loops stay until you free them
VFX.duration(&"sword-slash")                       # seconds, e.g. to time a hitbox
VFX.flash(sprite)                                  # white hit flash (shader), restores the old material
VFX.shake(3.0, 0.2)                                # uses RoomCamera.shake() when present
VFX.hitstop(0.06)                                  # short freeze on big hits
VFX.afterimage(sprite)                             # dash trail ghost; call every ~0.03 s while dashing
```
Placed loops: instance `scenes/vfx/fx_loop.tscn`, set `effect` (torch, brazier, campfire, candle, heart-pickup,
key-glint, ripples...). Fire gets a PointLight2D that only shows at night. `set_lit(false)` for torch puzzles.

Weather: instance `scenes/vfx/weather.tscn`, set `mode` (CLEAR, RAIN, STORM, LEAVES, PETALS, SNOW, SAND, DUST,
FIREFLIES), `wind`, `auto_fireflies`, `density` (lower on mobile). Signal `thunder` on storm flashes.

Day/night: instance `scenes/vfx/day_night.tscn` in outdoor areas only (a CanvasModulate).
`time_of_day` (0-24, save it), `day_length_sec`, `running`; signals `hour_changed`, `night_started`, `day_started`.

## Effects
Sheets (`assets/vfx/pixelfx/<name>/`, pixelfx.io, MIT) play at 1x, except explosions at exactly 0.5x.
Tuning (speed, scale, light, z) lives in `VFX.TUNING`.

| Use | Effects |
|---|---|
| Sword (Kiana-sized, our own) | `kiana-slash` (reach 34 px), `kiana-spin` (ring 64x40 px), `sword-wave` (24x16 loop, move it in code), `charge-glow` (loop at her feet). In `assets/vfx/kiana/`, made by `tools/make_kiana_vfx.py`. Active frames are alpha 255, leftover sparkles alpha < 128, so opaque pixels = hit area |
| Spin attack visual | `spin-slash-kiana`: pixelfx spin-slash fitted onto the `kiana-spin` hit ring (`tools/make_spin_from_pixelfx.py`). Kiana's spin uses `EffectHitbox.visual` so it shows this while the damage area stays `kiana-spin` |
| Sword (pixelfx, big) | `sword-slash`, `spin-slash`, `double-slash` (drawn facing right) |
| Hits | `hit-spark`, `crit-hit`, `blunt-hit`, `parry`, `shield-block` |
| Death / spawn | `poof`, `smoke-bomb` |
| Bombs | `small-explosion`, `dirt-explosion` |
| Fire & light | `torch`, `brazier`, `campfire`, `candle`, `fireball` |
| Magic | `spell-charge`, `mana-burst`, `magic-missile`, `divine-shield`, `lightning-strike` |
| Bow | `arrow` (loop, drawn facing right) |
| Plant enemy / boss | `vine-whip`, `thorns`, `poison-cloud`, `leaf-storm` |
| Water | `splash`, `ripples` |
| Status | `stunned` |
| Element magic (native size) | `assets/vfx/pixelfx/element/`: `hit-<combo>`, `area-<combo>`, `spray-<combo>`, `arc-<combo>`, `status-<name>`, `charge-<element>`, `missile-*`, rendered by `tools/vfx/element_fx.mjs` from `tools/vfx/kiana/` (see ART.md). Not played by the game since the designer atlases replaced them (2026-12-20, ART.md); `VfxPlus.native()` was removed |
| Pickups / UI | `heart-pickup`, `key-glint`, `coin-spin`, `collect-burst`, `chest-open`, `heart-lost`, `exclamation`, `level-up`, `quest-complete` |
| `hit-flash` | has a red dummy body baked in: don't overlay it on characters, use `VFX.flash()` |

Particle presets (our own 1x textures in `assets/vfx/particles/`), spawned the same way:
`dust` (dash/landing), `sparks`, `grass-cut`, `goo` (slime death), `water-drops`, `sparkle`, `heal-sparkle`,
and loops `embers`, `burn`, `poison-bubbles`.

Not used: pixelfx effects with a baked dummy body (blink, burning, poisoned, heal, shatter-death, soul-rise)
and the weather sheets (baked dark background).
