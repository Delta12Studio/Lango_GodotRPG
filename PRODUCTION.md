# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 16 Elemental Mayhem · Magic Polish & Identity

The [polish audit](docs/magic-polish.md) covers the 38 live sigils, direction and
contact changes, weapon effects and Training Ground Spell Laboratory. Custom
atlases and the existing controls are intact. The combat sandbox remains enabled.

**Next playtest** — Compare Inferno, Glacier and Storm facing north and south.
Check that a third sword strike and a bow shot stay readable over a charged pool.
Native suites passed. Software Web passed in isolation with little headroom. Local review only.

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
