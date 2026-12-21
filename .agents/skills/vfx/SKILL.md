---
name: vfx
description: "Make or change any visual effect or effect animation (spells, hits, auras, status effects, explosions, trails) with the Lead Designer's Elemental Mayhem builder, so it matches the existing magic."
---

Goal: every new effect looks like it came from the same hand as the 38 spells. Draw it with the
builder in `game/tools/vfx/elemental_mayhem`, not with PixelLab, pixelfx or a new script. Kiana,
enemies, tiles, props and UI are not effects: use the pixel-art skill for those.

1. **Set up** (once per machine): make a Python 3.12+ virtual environment outside the repository and
   install the builder's `requirements.txt` in it.
2. **Reuse first**: `python build.py` lists the 38 spells and 14 reactions. If one fits, play or
   adjust it.
3. **Read the rules**: `source/GUIDE_DIRECTIONAL.md`, plus `GUIDE_AREA.md` for areas and reactions or
   `GUIDE_WEAPONS.md` for sword and bow. They hold what the Lead Designer sent back before.
4. **Draw**: copy the closest script in `source/spells/` (the README says which) and take colours and
   materials from `source/lib/` (`mats.py`, `fire8.py`, `sim.py`, `arc.py`). Scripts share code: before
   you edit an existing one or `lib/`, grep who imports it, because every spell that does changes too.
5. **Look**: `look.py` (run it in `source/`) for single frames, then `python build.py <name>`. Read the contact sheet at 1x
   and enlarged, in every direction, over all frames. The export must print no `!!` line. Rework it
   until it sits beside its nearest approved spell.
6. **Into the game**: `python scripts/pack_builder.py reactions/<name>` from the repository root
   (`--replace` to overwrite a shipped catalog; all its parts must be drawn first), then play it with
   `DirectionalPart` at scale 1, never rotated, flipped or tinted. `integration_notes.md` explains
   origins, layers and phases.
7. **Check** with the verify skill, and show the Lead Designer the GIF or a capture next to Kiana.

Drawing everything takes hours, so draw only what changed. What the builder draws is ignored by git;
commit the script and the packed catalog.
