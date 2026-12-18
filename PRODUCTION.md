# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 12 Element magic (training ground)

The Lead Designer asked for a Magicka-style element queue in place of Guardian magic, in
the training ground only until the combat feel is approved. Hold Space, F or RT, tap Fire (L/B),
Ice (O/RB), Lightning (I/Y), Earth (K/A) or Water (J/X), release to cast. U/LB casts around
Kiana, H/LT imbues sword and bow. 38 combos, per-combo cooldowns, no mana, statuses with
reactions and a boss freeze immunity. The pause menu has Combos and Arena Tools pages.
Effects are the pixelfx originals with their glow (Lead Designer exception, ART.md).
Outside the arena, magic, mana, HUD and controls are unchanged. Details: STUDIO.md
"Element magic". Approved proposal: the "Element magic: audit and design proposal" doc.

**Next playtest** — F9 to the training ground. Pause, Arena Tools, spawn a few Wolves and a
boss. Try Water then Lightning on a pack, Ice + Water to freeze, Earth x3 around you. Does
queuing while moving feel quick? Are the cooldowns too long?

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
