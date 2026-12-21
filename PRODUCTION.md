# Strive | The Legend of Kiana production board

Only the current handoff and open work live here. Past handoffs, art passes and their
PixelLab IDs are in [docs/history/handoffs.md](docs/history/handoffs.md).

At a milestone change, move the current handoff to the top of that file and write the new
one here: goal, approved scope, what was verified, gaps, and the next thing to playtest.

## Current handoff | 18 Guardian Sword

Playtest [eight-direction sword combat](docs/guardian-sword.md) in Willowbrook
and the Training Ground. Standard and infused attacks share the supplied body
clips. The original magic sheets, weapon requirements and sandbox saves remain intact.

The follow-up fixes frame-rate-dependent contact, close side gaps and imbued
redirection. Compare a moving combo with and without infusion, then check the
near side of the target for the impact spark.

**Next playtest** — Start northeast, redirect into a backhand, then finish at
point-blank range. Hold through the blade glint and release for a spin. Compare
Steel combo and Imbued combo in the arena's Spell Laboratory. Check close hits
against small enemies and the visibility of the charged tip at native size.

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
