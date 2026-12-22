# Visual Rebirth · Arena art direction

Version C is the Arena reference. Only the unnamed female elemental mage is
playable here. Open `game/project.godot` with Godot 4.8 and play the main scene.
Use **M** or **Back** for the Arena menu, **R** to replay the encounter. Select
**Animation → Animation Inspector** to step, slow down, compare transitions
or view all eight directions. Use **Magic → Spell Laboratory** for infusions.

## Acceptance at gameplay size

Compare every proposed asset beside the actual mage in the courtyard at
960×540. Inspect idle and moving silhouettes against the light paving, shaded
edges and a fully layered spell. Keep the dark ink outline, warm metal edges,
violet shadows and limited highlight clusters. Match the silhouette at normal
speed before reviewing individual pixels. Keep her high navy ponytail,
copper fringe, violet eyes, red scarf, gold sun clasp, indigo coat, leather boots
and gauntlets readable. Never bake a weapon into her idle or movement art.

## How the pieces fit

- The camera and UI render at two pixels per gameplay unit. The 480×270 world
  coordinate system, room bounds, physics and hit windows stay intact. Touch
  targets use viewport coordinates. Their parent scales independently.
- Player cells are 128×128, roughly 92 pixels tall, with feet at (64, 108).
  Columns are exposures. Rows run E, SE, S, SW, W, NW, N, NE. Use binary
  alpha, nearest sampling and up to 128 colours per page.
- The original player script and scene remain the simulation owner. In Arena
  mode `arena_hero.gd` reads timing from the existing libraries, constructs
  the new private atlas clips and equips `arena_gear.gd`. Bow infusion reuses
  draw frames. Per-frame hand sockets position steel, shield and bow in
  gameplay and both preview tools. The original effect sheets, damage geometry
  and projectile collision lines remain independent of the visible gear.
- The builder reuses the supplied turnaround, with articulated arms, stepped
  leg poses, scarf and hair motion. These are rigged variations of eight
  approved base views. Sprint uses the run cycle. Several transitional poses
  use existing state timing. Shield gameplay retains its cardinal guard rule.
- The courtyard uses separate paving, compass, borders, architecture, animated
  fire, foliage, posts, signs and shadows. The original ground layer supplies
  collision and navigation. Enemy sprites retain their authored poses and
  colours, with an Arena-only edge reconstruction shader at 2×. This is a
  density adaptation. Individual enemies have not been redrawn from scratch.
- The existing five tool tabs remain available. Arena badges, equipment icons,
  hearts, cooldown readouts and diagnostics share the scaled layout.

## Rebuild visual assets

With Pillow installed, from `game/tools/vfx/elemental_mayhem/source` run

```sh
python characters/rebirth.py
python courtyard.py courtyard_master.png ../../../../assets/rebirth/courtyard
```

The editable sources include `characters/rebirth_base.png` and
`courtyard_master.png`. Both stay in the builder outside exports. Reimport
the game and check the new sheets, sockets and all eight views together.
The repository builder includes the character tools added by PR 44.

## Verification and limits

The Windows runs covered all 30 suites selected by the Arena scope across
split runs and reruns. This includes the runner's legacy compatibility modes.
The live QA route stayed in the Arena. Automated checks covered 38 spell
recipes, 304 directional sword cases and 304 directional bow cases. Art lint
passed 66 PNGs. The 35 mage sheets contain 1,856 nonempty cells. The inspector
checked 1,008 hero and enemy clip directions. Visual review sampled poses.
No physical controller or mobile device was tested.

A replay initially diverged because audio pitch consumed gameplay randomness.
Pitch now has an independent generator. The 480-tick replay and texture swap
passed. Controls passed after separating touch layout from the HUD scale.
An early headless memory run grew by 4.4 MiB. Isolated and rendered repeat
runs passed. The rendered 20-enemy workload averaged 6.26 ms per frame,
with 0.1 MiB growth after five additional waves and no residual projectiles.

Both hardware Web builds passed. Software Web missed the 50 FPS check
at 46–48 FPS. The north guard is largely behind the ponytail, the south
charge blade is strongly foreshortened and the bowstring can cross the face.
Prioritize a hand-authored guard and bow draw pass before adding weapons.

## Restore the original game

Set `game_mode="full"` under `[kiana]` in `game/project.godot` and restart
the project. Set it back to `"arena"` to resume the prototype. An environment
override `KIANA_MODE` wins over this setting. Arena saves use
`user://saves_arena`, separate from `user://saves` and `user://saves_sandbox`.
A packaged snapshot keeps the mode from export time. Launch it with
`KIANA_MODE=full` for a single original-mode run.
