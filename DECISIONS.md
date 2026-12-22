# Decisions | The Legend of Kiana

| Approved direction | Implication |
| --- | --- |
| Strive develops a compact 5–10 hour adventure | Estimate the time a new mandatory objective adds. |
| Strive is developed Arena-only (2026-12-21, replaces the Willowbrook combat sandbox) | The training ground is the only place in the game until the Lead Designer reopens the world. Combat, animation and enemy quality come before new content. Everything else is kept and comes back with `game_mode="full"`. Arena balancing now follows Visual Rebirth II. |
| Visual Rebirth II makes the Arena Mage a conjurer | Start unarmed. One element plus Imbue summons one of five persistent weapons. Replace physical item slots, ammunition, guard and timed infusions in Arena only. Casting keeps the weapon. Equipment, progression and saves outside Arena stay separate. |
| Arena elemental roles and reactions | Fire burns, Ice controls, Lightning chains, Earth staggers and protects, Water heals and primes. Double Area targets self. Keep the 38 spell recipes. Combination weapons are deferred. |
| Arena First uses Version C and one unnamed female mage | Replace the Arena visual reference with the 960×540 courtyard and 128×128 mage cells. Review each new asset beside her at gameplay scale. No story change. |
| Kiana v2 sets the visual style outside Arena mode | The Art Lead reviews all changed visuals in context. |
| Kiana begins at her Willowbrook home and can return to rest | New games start there. Keep existing checkpoints playable. |
| Kiana begins as an apprentice training to become a village guardian (Option B) | No mentor or plot details have been approved yet. |
| Kiana carries her sword in her right hand during sword actions | Replace visible blades in idle, movement and unrelated poses. Keep steps visible while charging and stow the bow glow between uses. |
| Guardian Sword uses eight directions for standard and imbued combat | Replace cardinal standard swings with the shared authored poses. Steel keeps metallic trails and a tip glint. Reserve elemental overlays for infusions. Keep attack values and recovery windows. |
| Elemental Mayhem uses the supplied eight-direction collection | Replace scaled primary spell visuals with native-size directional art. Keep live sigils and mouth-origin Fire Breath with locked aim while moving. Preserve the earlier artwork. |
| All new art comes from the Elemental Mayhem builder and our own code; PixelLab is no longer used (2026-12-21) | Effects, character animations and enemy animations are drawn with `game/tools/vfx/elemental_mayhem`. Tiles, props and UI are drawn in code from existing art. No PixelLab, no pixelfx for anything new. Art already in the game stays until it is redrawn. |
| GPT image generation is allowed for concept art (2026-12-22, narrows the ban on image generators of 2026-12-21) | Any agent may generate concept images, kept in `export/concepts/` as references. Art in the game is still drawn with the Elemental Mayhem builder or in code. |
| Standalone illustrations may use GPT images, approved one by one (2026-12-23, extends the concept art decision of 2026-12-22) | Covers title, loading and story screens and the store page. The Lead Designer approves each image before it goes in. No new sprites, animations, effects, tiles, props or UI are AI-generated. |
| Kiana is a Spellblade Guardian | Swordplay and magic share the spotlight. Her magic is the element combo system (Elemental Mayhem), which replaced the four starter spells Healing Bloom, Fire Breath, Ice Spikes and Divine Shield. |
| Secrets reward careful observation (desert and dungeons only since 2026-12-17) | Use subtle environmental clues that players can discover without explicit directions. |
| The Living World begins in Willowbrook and Sunleaf Woods | Leave the desert for a later pass. |
| Kiana finds the Starwood Bow inside Mossroot Shrine | Keep the forest route open with the Leaf Shield alone. Teach archery with puzzles inside the shrine. |
| Elemental Mayhem retains the designer's spell art and queue (2026-12-20) | Directional layers and 38 evolving sigils replace whole-sheet rotation and generic queue visuals. The Spell Laboratory is exclusive to the Training Ground. |
| Spells are combat-only for now (replaces "Magic plays a growing role in puzzles", 2026-12-17) | No puzzle, secret, plant, brazier or crossing reacts to a spell. Overworld puzzles use the sword, shield, bow, bombs, pushing, timing and observation. |
| Eye-switches appear only inside dungeons (2026-12-17) | Remove them from the woods, village and fields. Inside a dungeon, set them into architecture. |
| Every puzzle and secret has a reason to exist in the world | Review layouts with `.claude/agents/world-logic.md` before and after building. |
| No overworld puzzles or secrets in Willowbrook and Sunleaf Woods (2026-12-17, replaces the 06 puzzle pass) | Dungeons keep theirs. Shield (memorial chest), bow (Mossroot Shrine) and bombs (camp chest) are found directly. The six forest and village heart pieces are training-ground trial rewards. |
| Combat is the focus: very demanding but fair (2026-12-17) | Every enemy attack has a wind-up (white = block or parry, red = dodge only). No unavoidable hits. At most two enemies attack at once. Every action commits Kiana to a recovery. No stamina (removed 2026-12-17: too restrictive, not more fun). The shield parries melee (timed) and blocks projectiles; holding it does not stop a melee hit. Frame data and the contract live in game/STUDIO.md ("Combat"). |
| Peaceful exploration alternates with danger | Leave room between encounters to explore, notice clues and recover. |
| Studio 2.0 uses focused assignments and milestone handoffs | Keep the current brief on the board and use specialist workflows on demand. |

Record future design decisions with their scope and the decision they replace.
Track unresolved ideas on [the board](PRODUCTION.md).
