# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 17 Elemental Mayhem · Directional VFX

Playtest [directional magic](docs/directional-vfx.md) in Willowbrook and the arena.
All 38 recipes use the new collection. The 22 sandbox suites and local Web gates
passed. Check first-use stutter and readability of heavy spells on slower hardware.

**Next playtest** — Strafe while breathing fire, compare Glacier north and south,
then use Blazing Arc near a wall with two targets. Check the third sword strike
and bow impact over charged water. The Laboratory remains exclusive to the arena.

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
