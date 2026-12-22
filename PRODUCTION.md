# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 21 Arena First · Visual Rebirth

The [Version C courtyard](docs/visual-rebirth.md) opens directly with one
unnamed female mage. Test movement and combat here. The original modes keep
their existing art, quests and saves. World work remains suspended.

**Next playtest** — Hold a charged sword facing south, strafe in both directions,
then guard facing north. Check the blade and shield silhouette. Cast a fire
infusion on the bow, fire diagonally and reset a group with R. Compare the
same poses under M → Animation → Animation Inspector at normal and slow speed.

## Proposed work

Candidates for the next combat milestone. Nothing here is approved.

| Priority | Owner | Player outcome | Acceptance check |
| --- | --- | --- | --- |
| 1 | Art | Kiana moves in eight real directions. Walk, run, dash, shield, hurt and bow have four and borrow the rest, while her sword and spells have eight. | No `~` in the Animation Inspector for those clips; `arena_controls` and `combat` pass. |
| 2 | Art | Wolf, boar, slime and bat telegraph and react as clearly as the Fury enemies. They have no wind-up or hit clips. | Each has wind-up, attack, hit and death clips, and the timing in `combat_test` is unchanged. |
| 3 | World Logic | Encounters that make enemies work together, not only side by side. | At most two attack at once, every attack is readable at native size. |
