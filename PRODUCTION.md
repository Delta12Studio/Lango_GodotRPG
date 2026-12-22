# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 22 Visual Rebirth II · The Conjured Arsenal

The [Mage and five weapons](docs/conjured-arsenal.md) are ready for a local Arena playtest.
Start unarmed. Hold Space, tap L then H and release Space to equip the Inferno Greatsword.
Use M for Combat Lab and the Animation Inspector. The [elemental guide](docs/arena-elements.md)
lists the 38 spell recipes, self casts and reactions.

All 13 Arena suites passed on Godot 4.8. The rendered checks included all 168 attack
cases, 20 switches and a separate 64-check input route. Memory stayed flat across five
extra groups after releasing recipe textures at practice reset. Native Windows and
hardware-accelerated Web booted correctly. The standard software Web export fell
below the 50 FPS check. No other mode was played.

**Next playtest** — Wet a target, freeze it and switch into a hammer slam. Try the
same opening with daggers. Compare input timing, knockback and the clarity of each
reaction before expanding the arsenal. Review north-facing grips and sprint readability.
The remaining enemy roster, full VFX review and physical-device tests are open.
