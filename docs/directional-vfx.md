# Elemental Mayhem · Directional VFX

Local branch `mayhem-directional-vfx` starts at main `2363210`, including #40
(`de6cc3f`). Open game/project.godot in Godot 4.8. Start New Game, then Pause →
To Arena → Arena Tools → Spell Laboratory. Use F6 to pause, F7 to advance and
F8 to reopen. The sandbox covers Willowbrook and the Training Ground only.

## Rebuild

Use Python with Pillow. Keep the outer delivery and the inventory outside the project.
From the repository root, set ZIP to the original delivery path, REPORT to an
external JSON path and GODOT to the 4.8 executable. In PowerShell run

```powershell
python scripts/pack_directional.py "$ZIP" --report "$REPORT"
python scripts/directional_cues.py "$ZIP"
python scripts/import_mayhem_poses.py "$ZIP"
& $GODOT --headless --path game --import
```

The measured full pack took 7.61 seconds. The final native suite's Godot import
step took 8.6 seconds with existing caches. Fresh imports can take longer.
The inventory records counts and pages per mode. Its source code is now
the [builder](../game/tools/vfx/elemental_mayhem/README.md) for new effects. Source frames and previews stay out of the game.

## Coverage

All keys below have forward, area, sword and bow catalogs and retain their live
sigils. Every row received the same 26 captures per key, including eight headings
each for forward, sword and bow, one area and one sigil.

| Tier | Keys |
| --- | --- |
| 1 | F I L E W |
| 2 | FF FL FE FW II IL IE IW LL EE EW WW |
| 3 | FFF FFL FFE FFW FLL FEE FEW FWW III IIL IIE IIW ILL IEE IEW IWW LLL EEE EEW EWW WWW |

Of 234 nested archives, 152 supply canonical spell modes. T1_F_forward won
over T1_F after matching all 760 normalized files. The reaction archive has
14 entries including wet_loop, omitted in the count of 13. The others cover
burn, freeze, shock, charged water, combustion, conductive chain, crystal and
electric shatter, molten ground, mud, rapid freeze, steam and thermal shock.

The 7,448 parts contain 446,285 layer frames including 118,928 transparent
frames retained as timing. Cropping and deduplication produced 215,963 tiles
on 297 pages (138,816,387 PNG bytes and 24,326,888 bytes of part catalogs).
Source advisories included 484 stationary sequences, 300 larger frame changes,
144 faint ground layers and two faint shadows. Preserve those authored pixels.
Kiana uses 88 pose sequences with 134 supplied textures and 133 reused frames.

## Playback and tradeoffs

DirectionalPart restores trim offsets at 1×, caches 16 catalogs and budgets
24 million cached pixels plus live references. DirectionalCast, DirectionalArc
and DirectionalReactions handle animation, lightning links and status effects.
WeaponAura follows attack timing. The caster, waves, arrows, fields and enemy
status own gameplay contact. Fire Breath follows the moving mouth with fixed
aim while its ground art stays registered. The earlier art is retained.

Area attacks use authored damage cues where sufficient, otherwise gameplay
timing. Earth needed a timing correction to reach all four targets. Queue and
bow pose selection, north clipping, early arc cues and southern emission were
corrected. Some decorative phases and alternate residue or bolt layers are
unused. Secondary split-arrow ice lances and some fragments retain older effects.
Wall clipping approximates the boundary with rays. Narrow corners can feather,
tall effects can extend beyond the viewport and large casts can obscure enemies.
Lightning area casts with no target show little beyond the ring. See the
separate contact captures for L, LL, FFL and IIL.

## Verification

Windows Godot 4.8 passed 22 distinct sandbox suites across separate runs,
including repeat headless and rendered combat checks, startup, saves, travel,
trials and collision. Art lint and design rules passed. Asset checks traversed
all layer frames and 1,846 loops. The matrix produced 988 captures. Reviewed
contact sheets and sampled movement, transitions, corners, status effects,
day and night and weapon contacts. Gallery comparisons match recipe, mode
and aim. Animation timestamps can differ. The recording uses scripted combat.
Independent QA exercised keyboard and simulated pad events. Physical pad,
touch, listening, every animation frame and out-of-sandbox play remain unverified.

Native compatibility renderer on RTX 5080, fixed simulation step, elapsed
render frame intervals in ms. Each cycle used 864 ordinary frames with four
targets and 240 stress frames with twenty. Release is the slowest synchronous
spell release in the cycle. These measurements include loading.

| Window | Scenario | Median | p95 | Worst | Peak effects | Release ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 480 × 270 | Normal 1 | 5.75 | 8.56 | 69.25 | 28 | 48.30 |
| 480 × 270 | Stress 1 | 5.75 | 35.99 | 64.93 | 391 | 30.42 |
| 480 × 270 | Normal 2 | 5.75 | 6.59 | 31.84 | 28 | 15.73 |
| 480 × 270 | Stress 2 | 5.79 | 26.66 | 53.24 | 535 | 17.47 |
| 960 × 540 | Normal 1 | 5.75 | 7.21 | 47.34 | 28 | 17.90 |
| 960 × 540 | Stress 1 | 5.75 | 26.39 | 51.99 | 469 | 16.97 |
| 960 × 540 | Normal 2 | 5.75 | 6.61 | 31.66 | 28 | 15.66 |
| 960 × 540 | Stress 2 | 5.77 | 26.18 | 51.57 | 498 | 17.41 |

After clearing, zero live parts remained. Static memory measured 98–99 MiB
and texture memory 211–212 MiB. Peak static memory reached 107 MiB.
Normal p95 stayed inside the 16.67 ms target. Cold releases and stress exceeded it.

Local Edge at 1280 × 720 passed release and debug Web checks without reported
game console issues. Hardware exploration reached 174.9 and 174.8 FPS respectively,
debug combat 174.5. Isolated software reached 52.2 and 53.7 FPS, debug combat
55.7 with a 40 ms worst frame. Both PCKs weigh 167,543,828 bytes, up from
71,750,064 with all 114 legacy sheets still packaged. Release and debug WASM
weigh 32,012,415 and 32,196,286 bytes respectively.

**Priority** — Prefetch the queued recipe's first pages during input, then
repeat the cold-cast benchmark. This spends memory and may load canceled
casts, but targets the largest ordinary combat hitch without changing the art.
