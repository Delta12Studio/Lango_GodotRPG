# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 20 Arena First

Strive is Arena-only ([docs/arena-mode.md](docs/arena-mode.md)): it opens in the training ground with
everything unlocked, restarts in a fraction of a second, and has its development tools in one five-tab menu.
The original game is one setting away and its saves are untouched. Combat numbers and art did not change.

World development, including the open question about Hilda and the shrine, is suspended. It is kept
with handoffs 18 and 19 in the history file.

**Next playtest**: open the Arena menu with Back or M, fight a mixed group of 10, fall and restart, then look
at Kiana's walk, run, dash and shield in the Animation Inspector with "All eight".

## Proposed work

Candidates for the next combat milestone. Nothing here is approved.

| Priority | Owner | Player outcome | Acceptance check |
| --- | --- | --- | --- |
| 1 | Art | Kiana moves in eight real directions. Walk, run, dash, shield, hurt and bow have four and borrow the rest, while her sword and spells have eight. | No `~` in the Animation Inspector for those clips; `arena_controls` and `combat` pass. |
| 2 | Art | Wolf, boar, slime and bat telegraph and react as clearly as the Fury enemies. They have no wind-up or hit clips. | Each has wind-up, attack, hit and death clips, and the timing in `combat_test` is unchanged. |
| 3 | World Logic | Encounters that make enemies work together, not only side by side. | At most two attack at once, every attack is readable at native size. |
