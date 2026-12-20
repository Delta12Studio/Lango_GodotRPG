# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 15 Elemental Mayhem everywhere

Kiana can queue all 38 spells wherever normal combat is enabled. Hold RT, F, Space or
touch M, add up to three elements and release. LB selects area and LT imbues both weapons.
Combos is available from Pause. Arena Tools and free previews stay in training. Ordinary
cooldowns and imbues carry between rooms. Active attacks and hazards clear on travel.

The designer supplied 114 animations. The [inventory](docs/spell-layers.md) covers the
mapping, packing process, tests and integration limits. Guardian mana upgrades remain saved
but have no effect on the queue. No story, level layouts or item gates changed.

**Next playtest** — Try an Inferno at the Willowbrook straw posts, then take an ice
imbue To Arena. Check whether the attack cues remain clear under large storms.
Native suites passed. Hardware Edge passed the web check. Software Edge exploration was
below the 50 FPS target. No publication.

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
