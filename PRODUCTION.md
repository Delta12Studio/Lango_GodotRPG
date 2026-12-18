# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 14 Elemental Mayhem (training ground)

The 38 element combos now feel different from each other. Two and three element casts add moving
fronts, growing rings, storms, meteors, boulders and tidal waves. Spells leave water, ice, mud, fire
or lava on the ground, and those react: lightning electrifies water, ice freezes it, fire turns it to
steam. Frozen foes shatter, burning foes explode, and wet packs conduct. Each combo also changes the
sword and the bow. Arena Tools gained groups of up to 20 foes, a practice dummy, a DPS readout,
infinite health and camera shake. Everything stays inside the training ground. Details:
[spells](docs/elemental-mayhem.md), [imbues](docs/mayhem-weapons.md), STUDIO.md "Element magic".

**Next playtest** — Pause and pick To Arena (or F9 in a debug build). Spawn a mixed group of 10. Try Water x3 then
Lightning x3, Ice x3 into a heavy sword hit, and Fire x2 + Earth. Are two-element casts still worth
using next to the three-element ones? Is a 20-foe fight readable?

## Next design review

**Should Hilda send Kiana to prove the buried shrine exists, or should the player
discover it independently?** The director recommends independent discovery.
Let Hilda acknowledge the victory when Kiana returns to Willowbrook. This gives
players a reason to revisit her while preserving the mystery of the desert.

## Proposed work

These are candidates for the next milestone. No gameplay changes have been approved.

| Priority | Owner | Player outcome | Acceptance check |
| --- | --- | --- | --- |
| 1 | World and narrative | Hilda responds to Kiana's victory | Check first and repeat conversations before and after `sunscar_boss_defeated`, including after reload. Keep the original rumor before victory. |
| 2 | QA and release | Browser saves survive a refresh | Verify the primary and recovered slots in the web build after reloading the page. |
