# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 13 Combat sandbox mode

The Lead Designer asked for a combat sandbox for focused combat work, keeping all content.
`kiana/sandbox_mode=true` in game/project.godot: New Game starts in Willowbrook with every
weapon, item and upgrade, 8 full hearts and full ammo. Roads out of town and house doors are
closed; the pause menu travels "To Arena" / "To Town" and refills. Sandbox saves are separate.
Set it to false for the full game, which plays and saves exactly as before. While it is on,
tasks and QA check only the town and the arena (AGENTS.md "Combat sandbox mode").

**Next playtest** — New Game, walk to both closed roads, pause and pick To Arena, fight with
bombs, bow and elements, then To Town. Is anything missing from the loadout?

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
