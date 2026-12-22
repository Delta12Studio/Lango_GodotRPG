# Changing how the arena looks

Where each visual lives, and what combat reads from it. `arena_visual_swap_test.gd` proves the
first four rows: it paints the tiles, Kiana, enemies and props one flat colour and the same fight plays out
tick for tick. The art rule in [game/ART.md](../game/ART.md) still applies.

| Visual | Files (under `game/`) | Safe to change | Combat depends on |
| --- | --- | --- | --- |
| Arena tiles | `assets/tiles/dungeon_tiles.tres`, shared with the dungeons: duplicate it and point `scenes/levels/training_ground.tscn` at the copy | the whole sheet, same layout | The TileSet's collision shapes and 16 px grid. New tiles need the same solid cells. |
| Kiana | `assets/characters/kiana/kiana_frames.tres`, `directional/magic_poses.tres` | every frame, same names and size | Clip names, the feet line, and the sword track (next row). Timing comes from `kiana.gd`, not from the clips. |
| Enemies | `Sprite` in `scenes/enemies/*.tscn` and its frames | every frame, same clip names | Clip names. Body, hurtbox and contact shapes are separate nodes. |
| Props | the signs, dummies and gate in the arena scene | all | Their own collision shapes. |
| Sword | `scripts/vfx/sword_steel.gd`, track in `scripts/player/sword_anchors.gd` | colour, trail, glint | **The grip and tip track is the hit area.** If a redrawn swing moves the blade, update the track and check it in the Animation Inspector. |
| Sword infusion | `scripts/player/held_flame.gd`, catalogs in `assets/vfx/mayhem/directional/*_sword.json` | anything drawn on the blade or in the arc | Keep the layer names `cast` and `cast_back` for the art on the blade: they follow the pose, the other layers follow the heading. |
| Spells | `assets/vfx/mayhem/` and the directional atlases | colour and detail inside the same silhouette | **The drawn pixels are the damage area.** A bigger flame hits further. Run `spell_matrix`, `mayhem` and `directional_assets`. |
| Combat HUD | `scenes/ui/hud.gd`, `scenes/ui/theme/` | all | Nothing. |
| Light | lights made in `scripts/vfx/vfx_plus.gd` and `fx_loop.gd`; the arena itself has none | all | Nothing. |

Enemy placement and encounters are data in `scripts/objects/combat_trials.gd` (`TRIALS`, `PRACTICE`,
`floor_rect`). A larger or smaller arena needs `floor_rect` to match.

Steps: change the art, open the arena, look at it at native size, step through the clips in the
Animation Inspector, then run `bash scripts/check.sh`.
