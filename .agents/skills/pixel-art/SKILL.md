---
name: pixel-art
description: "Make, change or review character and enemy animations, sprites, tiles, props and UI art for The Legend of Kiana with the Elemental Mayhem builder and code, matched to Version C in Arena mode and Kiana v2 elsewhere. No PixelLab."
---

In Arena mode use docs/visual-rebirth.md and compare every asset with the female mage at 960×540. Original modes retain Kiana v2 and the existing tiles. Never make sprites, animations, tiles, props or UI with PixelLab or
another image generator (Lead Designer, 2026-12-21). GPT images are allowed for concept art, kept in
`export/concepts/`, and for standalone illustrations the Lead Designer approves one by one. Effects: use the vfx skill. The rule, the
measured reference and the review table are in game/ART.md.

## Character and enemy animations

Work in `game/tools/vfx/elemental_mayhem/source` with the builder's Python environment (vfx skill, step 1).

1. Look at every frame the character already has, enlarged on a pixel grid. Reuse a pose or a part
   before you turn one: a real frame always looks better than a rotated one.
2. Copy `characters/wolf_howl.py` (parts turned at the joints) or `characters/kiana_salute.py` (parts
   borrowed from another action, plus a hand-drawn blade). `lib/puppet.py` explains the parts.
3. Give it anticipation, a fast middle, a held pose and a return. Move the neck, tail or cape along
   with the main part, and keep the feet planted.
4. `python animate.py <name>` draws the frames, a contact sheet and a GIF, and refuses soft pixels,
   colours the character doesn't have, moving feet and cut edges. Look at every frame enlarged:
   torn joints, holes, broken faces and straight cut lines are what goes wrong.
5. Draw each direction from its own sprite. Don't mirror a character that carries something on one side.
6. `python animate.py <name> install` copies the frames into the game. Then add them to the
   character's SpriteFrames and code (game/STUDIO.md), import, and check them in the game.

Large turns of a whole body, new costumes and figures that don't exist yet can't come from existing
sprites. Draw one still in code first and show it to the Lead Designer before animating it.

## Tiles, props and UI

Draw them in code from existing art, like the `game/tools/make_*_art.py` scripts do.

## Always

- Try one sample at native size before a full set, and keep candidates outside `game/assets`.
- Run `python3 game/tools/qa/art_lint.py <files>` from the repository root, then compare side by side
  with the active protagonist at the native game resolution: grounding, occlusion, outlines, loops.
- Report the verdict (ready, revise or unverified), the file paths and the script that drew them.
