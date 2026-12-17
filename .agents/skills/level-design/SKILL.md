---
name: level-design
description: "Build or revise Strive rooms, travel routes, quest gates and dialogue progression."
---

Check WORLD.md, game/STUDIO.md's Areas section and the relevant generator.
Trace both ends of a route before editing. A generated village edit needs matching
game/tools/gen_village.py and game/scenes/levels/village.tscn changes.
Review regeneration diffs for unintended replacements.

Use 480×272 room coordinates with a 480×270 viewport. Check Entities sorting,
Spawns/start and each named return marker. Walk through both directions,
check interaction range and avoid immediate re-entry. For a quest, test first,
repeat, completion and reload against game/data/dialogue and the live flags.
Send proposed story changes and visual needs to the director.
