# Elemental Mayhem · Magic Polish & Identity

Local work on magic-polish-identity from GitHub main 694bfbb. The [atlas inventory](spell-layers.md) still describes the 114 source animations. No artwork was replaced. The queue, opposing pairs, input layout and equipment gates remain in place. The project still starts in the combat sandbox.

## What to try

In the Training Ground open **Pause → Arena Tools → Spell Laboratory** outside a trial. Pick a combination and mode, then choose a direction or cycle. Use No cooldowns to remove the normal delay. F6 pauses, F7 steps one simulation tick and F8 returns to the lab. For a useful comparison, aim Inferno north, then Storm, then imbue Glacier and shoot north. Watch where the enemy reacts relative to the painted effect. The lab displays the authored frame while a clip is playing. Damage outlines show sampled hit regions. Collision and line-of-sight checks can narrow those regions.

## Audit

Each row covers eight forward casts, one area cast, eight third sword strikes, eight bow shots and one live sigil. All 988 cases passed the automated checks and were captured. The coverage is representative frames plus gameplay recordings. It does not establish exact pixel contact on every animation frame. The first and second strikes, charged spin, reactions and moving targets have separate gameplay coverage, without an exhaustive eight-way capture for each.

| Queue | Spell | Forward presentation | Sigil diameter | Cases |
| --- | --- | --- | --- | --- |
| F | Fire | Mouth offset and moving flame cone | 44 px | 26 |
| I | Ice | Directional lance, level impact | 44 px | 26 |
| L | Lightning | Arc and target sparks | 44 px | 26 |
| E | Earth | Tracked rock and contact burst | 44 px | 26 |
| W | Water | Upright spray | 44 px | 26 |
| FF | Wide flames | Mouth offset and moving flame cone | 70 px | 26 |
| II | Ice fan | Directional lance, level impact | 70 px | 26 |
| LL | Chain lightning | Arc and target sparks | 70 px | 26 |
| EE | Big rock | Tracked rock and contact burst | 70 px | 26 |
| WW | Strong jet | Upright spray | 70 px | 26 |
| FW | Steam | Upright spray | 70 px | 26 |
| IW | Frost spray | Upright spray | 70 px | 26 |
| FL | Burning arc | Arc and target sparks | 70 px | 26 |
| IL | Freezing arc | Arc and target sparks | 70 px | 26 |
| FE | Fire rock | Tracked rock and contact burst | 70 px | 26 |
| IE | Ice rock | Tracked rock and contact burst | 70 px | 26 |
| EW | Mud rock | Tracked rock and contact burst | 70 px | 26 |
| FFF | Inferno | Mouth offset and moving flame cone | 102 px | 26 |
| III | Glacier | Upright moving front | 102 px | 26 |
| LLL | Storm | Storm with separate caster rune | 102 px | 26 |
| EEE | Boulder | Tracked rock and contact burst | 102 px | 26 |
| WWW | Tidal wave | Upright moving front | 102 px | 26 |
| FWW | Scalding steam | Targeted sky impact | 102 px | 26 |
| IWW | Frost flood | Upright moving front | 102 px | 26 |
| FEE | Magma boulder | Tracked rock and contact burst | 102 px | 26 |
| IEE | Glacier rock | Tracked rock and contact burst | 102 px | 26 |
| FEW | Steam rock | Tracked rock and contact burst | 102 px | 26 |
| FFL | Blazing arc | Arc and target sparks | 102 px | 26 |
| FFE | Lava rock | Targeted sky impact | 102 px | 26 |
| FFW | Hot steam | Upright spray | 102 px | 26 |
| FLL | Fire storm | Storm with separate caster rune | 102 px | 26 |
| IIL | Frost arc | Arc and target sparks | 102 px | 26 |
| IIE | Frozen rock | Directional lance, level impact | 102 px | 26 |
| IIW | Deep frost | Upright spray | 102 px | 26 |
| ILL | Ice storm | Storm with separate caster rune | 102 px | 26 |
| IEW | Slush rock | Upright moving front | 102 px | 26 |
| EEW | Mud boulder | Tracked rock and contact burst | 102 px | 26 |
| EWW | Swamp rock | Targeted sky impact | 102 px | 26 |

## Findings and changes

- **Performance risk** — The software browser benchmark missed 50 FPS during parallel tests. The final isolated runs reached 50.7 FPS release and 50.8 FPS debug exploration, with 55.9 FPS in debug combat. No native gameplay blocker reproduced. The initial headless attempt could not save screenshots and stalled on Windows. The affected suites passed with a renderer.
- **Major** — Rotating entire sheets tipped the ground and sky. Upright overlapping bands now follow inclined fronts. Sky strikes keep their vertical and split off the caster rune. The storm column can extend above the floor boundary. Flight rotates the ice lance separately from its ground pass. Fire begins near the face. The outdoor tint darkened the painted glow at midnight. The spell shader now preserves the atlas brightness without extra dynamic lights. In matched noon and midnight runs Kiana moved 24 pixels north while casting east. The cast retained its heading and tracked her position.
- **Major** — Missiles could detach from impacts. The central projectile now drives the flight position and selects its contact frame. Removed the extra ricochet sprite and capped spray pulses at the intended count. The directional layers use a 48-ray obstacle mask. Persistent fields use clipped geometry and the same reach checks for reactions.
- **Major** — Weapon aim could collapse to a cardinal direction. Imbued sword, arrow and crescent follow eight-way aim. Blade rotation uses a grip pivot. Finishers use the active layer bounds to avoid drifting east. Bow draws no longer play a phantom slash. Hand marks transfer into elemental trails. Spin uses the corresponding area art.
- **Major** — Practice could carry unlimited casts into a trial. Starting a trial clears the override. The lab belongs to the combat systems folder to keep it outside world-object logic.
- **Minor** — Queued elements lacked a distinct grounded cue. Each combination now has a recipe, animated rim and emblem. Adding a third element contracts the rings and deepens the tone. Selection and release use family-specific sounds and the existing accessibility controls. Existing Kiana poses cover preparation, release and recovery.
- **Minor** — Improved feedback for wet shock, freeze, thermal shock, shatter, electrical fragmentation, steam and charged pools. Existing combustion, lava and mud rules remain. Secondary hits are bounded. The lab adds playback speeds, target controls, collision overlays, lighting, shake and sigil toggles.

## Evidence and limits

The Windows equivalents of scripts/check.sh passed across renderer runs. Bash was unavailable. Art lint, design rules, import, startup, 21 sandbox suites and 12 additional suites passed across isolated profiles, including the scripted playthrough, boss and puzzle protections. Retests after the Storm adjustment covered the 988 cases, element magic, Mayhem and weapon imbues. The final night shader passed the rendered world tour, all 3,024 atlas frame checks, the matrix, laboratory, environment, Mayhem and weapon suites. The full game runs used temporary environment overrides. No normal save was used.

On an RTX 5080, 20 enemies and 240 fixed-step frames measured 5.77 ms median and 8.57 ms p95 at 480 × 270. At 960 × 540 they measured 5.75 and 8.09 ms. Peak effect counts were 157 and 158. These are local samples. Hardware Edge release exploration averaged 174.9 FPS. Debug exploration and combat averaged 174.9 and 174.8 FPS. Edge logged WebGL ReadPixels performance warnings during capture. The harness reported no game errors. The first software run measured 43.0 FPS in release exploration and 48.2 FPS in debug combat.

The original previews are side views. Vertical fronts can still show seams or foreshortening. Some close casts overlap Kiana or leave the viewport. The wall mask approximates silhouettes and cannot depth-sort individual pixels around scenery. Minor arcs resolve immediately while their painted afterglow continues. Multiple projectiles can share one authored pass. The automated boss and travel checks do not prove every combination against every enemy, lighting condition or terrain. No physical gamepad, touch-device or listening-session sign-off. The live lab controls support keyboard and mouse, with configuration available from the pause menu on a controller.

**Next recommendation** — After the performance gate, build a practice grimoire from these same sigil recipes and authored clips. Load only the selected entry to bound texture memory. This gives players a way to learn combinations at the cost of additional UI and navigation work.
