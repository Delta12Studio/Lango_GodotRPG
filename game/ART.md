# Strive | Art direction for The Legend of Kiana

The Art Lead reviews all incoming visuals, including hand edits
and assets supplied by other teams. The Lead Designer decides changes in style.

## Style rule (Lead Designer, binding)

**Arena mode uses [Version C](../docs/visual-rebirth.md).** Compare all new assets
with the mage at 960×540 in Godot. Use 128×128 cells with feet at (64, 108)
for the player. Keep weapons and magic on separate layers. The character and
courtyard masters in the builder are approved design references.

**Original modes** — Only create or use art that exactly matches the current art style and fidelity of
the game: the same pixel resolution, sprite size, palette, outline style, shading
and proportions as Kiana and the existing tiles. This applies to every task unless
the Lead Designer states in that task that they want something different.

- Draw new effects, character animations and enemy animations with the
  [Elemental Mayhem builder](#new-art). Draw tiles, props and UI in code from existing art.
- Don't make game art with PixelLab or another image generator (Lead Designer, 2026-12-21).
- GPT image generation is allowed for concept art (Lead Designer, 2026-12-22). Keep the images in
  `export/concepts/` as references. Don't import them into the game: draw the final art with the
  builder or in code.
- One exception (Lead Designer, 2026-12-23): standalone illustrations (title, loading and story
  screens, store page) may use GPT images once the Lead Designer approves each one. Sprites,
  animations, effects, tiles, props and UI never do.
- Never mix in other styles, higher-resolution art or placeholder art in the final build.
- Compare each new asset side by side with existing art at native scale before using it,
  and redo anything that doesn't match. A mismatch is a **revise** verdict, never ready.

The original Kiana v2 reference style, as measured in the repo:

| Trait | Reference |
| --- | --- |
| Resolution | 480×270 viewport, nearest filtering, integer scaling. No sub-pixel or smoothed art. |
| Characters | 48×48 transparent canvas; adults about 44 px tall (Kiana's south frame spans rows 1–47, about 28 px wide), feet on row 47. |
| Tiles | 16×16 grid. PixelLab tilesets in `assets/tiles/pixellab/` are 64×64 or 64×128 sheets of 16 px tiles. |
| Palette | Limited, hand-picked colours: Kiana uses about 40 colours. Fully opaque or fully transparent pixels only, no partial alpha or anti-aliased edges. |
| Outline | Selective dark outline in near-black navy (around `#00000F` to `#0D0C20`), not pure black and not on every edge. |
| Shading | Low top-down view, compact shadow shapes, two to four ramp steps per material, small crisp highlights. No gradients, dithering noise or painterly blending. |
| Proportions | Match the [reference lineup](#reference-lineup): Kiana, Hilda and Tobi. |

## Element magic effects

The Lead Designer supplied all 114 cast sequences and approved their existing style
across the game. Use the original transparent layers and timing. Preserve the source
colors, shading and glow. See the [layer inventory](../docs/spell-layers.md).
The older PixelFX exception still applies to secondary effects without replacements.

Lead Designer decision (2026-12-18): the training ground's element magic uses pixelfx effects
exactly as downloaded, with their soft glow and partial alpha, so the magic looks flashy and
vibrant. This is an exception to the pixel-only rule above for these effects only.
`scripts/vfx/vfx_plus.gd` plays them with smooth filtering at a fraction of their size and
adds an additive glow copy for fire, lightning, ice and water. Do not recolour or redraw them.

Lead Designer decision (2026-12-20): where the designer atlases and the native-size pixelfx
set overlapped, the designer atlases win. The native-size sheets in `assets/vfx/pixelfx/element/`
(rendered by `tools/vfx/element_fx.mjs`) stay in the repo but the game does not play them.
The five HUD element icons (`assets/ui/elements/`, PixelLab pixen 16x16) follow the normal rule.

## New art

Lead Designer decision (2026-12-21): PixelLab is no longer used. What it made earlier stays in the
game as the style reference.

**Characters and enemies.** The builder's `source/lib/puppet.py` makes new animations from the
sprites a character already has: it cuts them into parts, turns the parts at the joints, borrows
parts from other frames and adds hand-placed pixels, all in the character's own colours. The
[pixel-art skill](../.claude/skills/pixel-art/SKILL.md) has the steps. It needs an existing sprite
of that direction. A figure that doesn't exist yet has to be drawn pixel by pixel in code first:
show the Lead Designer one still before animating it.

**Effects.** New effects and effect animations are drawn with the Lead
Designer's own [Elemental Mayhem builder](tools/vfx/elemental_mayhem/README.md), which drew the
directional spell set, so new work has the same palettes, outlines, light and 1x scale. Don't
take new ones from pixelfx. Its `source/GUIDE_*.md` files are the
drawing rules. Soft alpha belongs only in the light, shadow, ground-stain and mist layers, as those guides say.
The [vfx skill](../.claude/skills/vfx/SKILL.md) has the steps from script to game.

## Known art debt

These images broke the measurable rules before `art_lint.py` existed (2026-12-18). The lint warns
instead of failing on them, so a small fix isn't blocked; redraw them to the rule when they're next
touched and remove them from `KNOWN_DEBT` in the lint. Partial alpha: `props/secrets/well_light.png`,
`props/temple/sun_receiver_glow.png`, `ui/icons/lantern.png`, the four `ui/touch_*` images,
`vfx/kiana/*/sheet.png` and `vfx/particles/*`. Too many colours: `props/brazier_unlit.png` (252),
`tiles/pixellab/dungeon_sandstone.png` (187).

## Reference lineup

| Kiana v2 | Hilda | Tobi |
| --- | --- | --- |
| ![Kiana](assets/characters/kiana/rotations/south.png) | ![Hilda](assets/characters/npcs/hilda/rotations/south.png) | ![Tobi](assets/characters/npcs/tobi/rotations/south.png) |
| Style and adult scale | Adult NPC | Smaller character |

**Kiana v2** is the reference. Match the low top-down view, selective
dark outlines, compact shadow shapes and small, crisp highlights. Give each
character a distinct silhouette and palette. Reserve Kiana's costume for her.

## Before drawing

1. Check the local files and the [asset inventory](STUDIO.md). Reuse an approved asset when it fits.
2. Choose a matching in-game example and compare the result in a scene with Kiana.
3. Review one representative pose, tile patch or effect before drawing a full set. Keep
   candidates outside the game until reviewed. Preserve approved originals.

## Review before integration

| Asset | What to check |
| --- | --- |
| Humanoids | Compare at native size with the lineup. Adult figures are about 44 px tall on 48×48 transparent canvases. Grounded feet reach row 47. Pad shorter characters like Tobi. Check the south portrait in dialogue. |
| Enemies and animation | Compare against Kiana in the encounter. Inspect every requested direction and play each loop. Check consistent scale, foot contact, purposeful movement, readable anticipation, clipping and loop seams. |
| Props and terrain | Compare with local scenery such as the Willowbrook cottage. Align to the 16 px grid, inspect repeated tiles for seams and walk Kiana behind tall props to check overlap. |
| UI and effects | Compare with the HUD and nearby effects at 480×270. Verify text and silhouettes stay legible on light and dark terrain, including during motion. |

Run `python3 game/tools/qa/art_lint.py <files>` from the repo root
first: it rejects partial alpha, more than 128 colours and sprites over 128 px (CI runs it on
every changed image). Use nearest filtering and integer display scaling. Inspect the asset in Godot
at gameplay scale alongside Kiana. A magnified preview can help diagnose pixels.
If the in-game check is unavailable, mark it **unverified**.

## Handoff

Record the asset path, the script that drew it, comparison screenshot, checks and
verdict on the production task. **Ready** means it passed the relevant checks.
**Revise** includes a specific correction. **Unverified** identifies missing
evidence. The director integrates ready assets and QA checks the playable scene.
