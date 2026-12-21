# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 19 Kiana animation polish

Check [weapon poses and transitions](docs/animation-polish.md) in Willowbrook
and the Training Ground. Use the Spell Laboratory's Animation Inspector to
step the charge walk and compare it with idle. Existing source art stays intact.

**Next playtest** — Hold attack, walk backward, strafe into a wall, then dodge.
Imbue the bow with three Fire elements, wait for the glow to clear, shoot
diagonally and check the first few pixels of flight at normal speed.
Check whether the shared front and rear poses read clearly on diagonal attacks.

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
