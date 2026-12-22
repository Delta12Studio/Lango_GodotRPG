# Strive | Past handoffs and passes

Moved out of [PRODUCTION.md](../../PRODUCTION.md) on 2026-12-18 so threads only read the current goal.
Newest first. Asset paths and PixelLab IDs here are still valid references.

## 21 Arena First · Visual Rebirth

The [Version C courtyard](../visual-rebirth.md) opens directly with one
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

## 20 Arena First

Strive is Arena-only ([docs/arena-mode.md](../arena-mode.md)): it opens in the training ground with
everything unlocked, restarts in a fraction of a second, and has its development tools in one five-tab menu.
The original game is one setting away and its saves are untouched. Combat numbers and art did not change.

World development, including the open question about Hilda and the shrine, is suspended. It is kept
with handoffs 18 and 19 in the history file.

**Next playtest**: open the Arena menu with Back or M, fight a mixed group of 10, fall and restart, then look
at Kiana's walk, run, dash and shield in the Animation Inspector with "All eight".

## 19 Kiana animation polish

Check [weapon poses and transitions](../animation-polish.md) in Willowbrook
and the Training Ground. Use the Spell Laboratory's Animation Inspector to
step the charge walk and compare it with idle. Existing source art stays intact.

**Next playtest** — Hold attack, walk backward, strafe into a wall, then dodge.
Imbue the bow with three Fire elements, wait for the glow to clear, shoot
diagonally and check the first few pixels of flight at normal speed.
Check whether the shared front and rear poses read clearly on diagonal attacks.

## 18 Guardian Sword

Playtest [eight-direction sword combat](../guardian-sword.md) in Willowbrook
and the Training Ground. Standard and infused attacks share the supplied body
clips. The original magic sheets, weapon requirements and sandbox saves remain intact.

The follow-up fixes frame-rate-dependent contact, close side gaps and imbued
redirection. Compare a moving combo with and without infusion, then check the
near side of the target for the impact spark.

**Next playtest** — Start northeast, redirect into a backhand, then finish at
point-blank range. Hold through the blade glint and release for a spin. Compare
Steel combo and Imbued combo in the arena's Spell Laboratory. Check close hits
against small enemies and the visibility of the charged tip at native size.

### Design review waiting for the world to reopen

**Should Hilda send Kiana to prove the buried shrine exists, or should the player
discover it independently?** The director recommends independent discovery.
Let Hilda acknowledge the victory when Kiana returns to Willowbrook. This gives
players a reason to revisit her while preserving the mystery of the desert.

### Proposed world work (suspended)

These are candidates for the next milestone. No gameplay changes have been approved.

| Priority | Owner | Player outcome | Acceptance check |
| --- | --- | --- | --- |
| 1 | World and narrative | Hilda responds to Kiana's victory | Check first and repeat conversations before and after `sunscar_boss_defeated`, including after reload. Keep the original rumor before victory. |
| 2 | QA and release | Browser saves survive a refresh | Verify the primary and recovered slots in the web build after reloading the page. |

## Previous handoff | 17 Elemental Mayhem · Directional VFX

Playtest [directional magic](../directional-vfx.md) in Willowbrook and the arena.
All 38 recipes use the new collection. The 22 sandbox suites and local Web gates
passed. Check first-use stutter and readability of heavy spells on slower hardware.

**Next playtest** — Strafe while breathing fire, compare Glacier north and south,
then use Blazing Arc near a wall with two targets. Check the third sword strike
and bow impact over charged water. The Laboratory remains exclusive to the arena.

## Previous handoff | 16 Elemental Mayhem · Magic Polish & Identity

The [polish audit](../magic-polish.md) covers the 38 live sigils, direction and
contact changes, weapon effects and Training Ground Spell Laboratory. Custom
atlases and the existing controls are intact. The combat sandbox remains enabled.

**Next playtest** — Compare Inferno, Glacier and Storm facing north and south.
Check that a third sword strike and a bow shot stay readable over a charged pool.
Native suites passed. Software Web passed in isolation with little headroom. Local review only.

## Previous handoff | 15 Elemental Mayhem everywhere

Kiana can queue all 38 spells wherever normal combat is enabled. Hold RT, F, Space or
touch M, add up to three elements and release. LB selects area and LT imbues both weapons.
Combos is available from Pause. Arena Tools and free previews stay in training. Ordinary
cooldowns and imbues carry between rooms. Active attacks and hazards clear on travel.

The designer supplied 114 animations. The [inventory](../spell-layers.md) covers the
mapping, packing process, tests and integration limits. Guardian mana upgrades remain saved
but have no effect on the queue. No story, level layouts or item gates changed.

**Next playtest** — Try an Inferno at the Willowbrook straw posts, then take an ice
imbue To Arena. Check whether the attack cues remain clear under large storms.
Native suites passed. Hardware Edge passed the web check. Software Edge exploration was
below the 50 FPS target. No publication.

## Previous handoff | 14 Elemental Mayhem (training ground)

The 38 element combos now feel different from each other. Two and three element casts add moving
fronts, growing rings, storms, meteors, boulders and tidal waves. Spells leave water, ice, mud, fire
or lava on the ground, and those react: lightning electrifies water, ice freezes it, fire turns it to
steam. Frozen foes shatter, burning foes explode, and wet packs conduct. Each combo also changes the
sword and the bow. Arena Tools gained groups of up to 20 foes, a practice dummy, a DPS readout,
infinite health and camera shake. Everything stays inside the training ground. Details:
[spells](../elemental-mayhem.md), [imbues](../mayhem-weapons.md), STUDIO.md "Element magic".

**Next playtest** — Pause and pick To Arena (or F9 in a debug build). Spawn a mixed group of 10. Try Water x3 then
Lightning x3, Ice x3 into a heavy sword hit, and Fire x2 + Earth. Are two-element casts still worth
using next to the three-element ones? Is a 20-foe fight readable?

## Previous handoff | 13 Combat sandbox mode

The Lead Designer asked for a combat sandbox for focused combat work, keeping all content.
`kiana/sandbox_mode=true` in game/project.godot: New Game starts in Willowbrook with every
weapon, item and upgrade, 8 full hearts and full ammo. Roads out of town and house doors are
closed; the pause menu travels "To Arena" / "To Town" and refills. Sandbox saves are separate.
Set it to false for the full game, which plays and saves exactly as before. While it is on,
tasks and QA check only the town and the arena (AGENTS.md "Combat sandbox mode").

**Next playtest** — New Game, walk to both closed roads, pause and pick To Arena, fight with
bombs, bow and elements, then To Town. Is anything missing from the loadout?

## Previous handoff | 12 Element magic (training ground)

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

## Previous handoff | 11 Guardian Arsenal

The local checkout includes the previous combat fixes and eight weapon
infusions. Both the sword and bow inherit the last successful cast for
five seconds. The training ground tablet explains the meter. Full effects
and starting balance values are in [Guardian Arsenal](../../game/STUDIO.md#guardian-arsenal).

Godot 4.8 import, 300 startup frames, scene loading, the UI capture pass
and 21 isolated test scripts passed. Infusions passed both headless and
rendered. A connected controller sent continuous movement during early
rendered tests, so the final automated runs disabled hardware input for
their processes only. The world map test intentionally skips two missing fixtures.

**Next playtest** — Take the Starwood Bow to the training ground. Try Fire
Breath into a shot at a pack, two Ice cuts into a shatter and a Radiance
shot at two targets. Check whether the time to switch weapons feels fair
and whether the extra healing makes Verdant too forgiving.

F9 opens the training ground in a debug build. Physical controller feel,
encounter balance and exported builds still need hands-on playtesting.
Element-to-element reactions and additional weapon classes remain future work.

## Previous handoff | 10 Combat and arena fixes

Local main was fast-forwarded to 9b93c4b. The pre-sync stash matches the
already merged PR #22. Keep it as a backup. The fixes are local.

The training ground restores unclaimed trial pieces on entry, including
older wins. Trial 8 waits for both smaller slimes. Rolls have two vulnerable
frames, five perfect frames and five more protected frames. Fury bosses
share the attack limit with summons. Reentering a room resets enemy moves.

Older forest checkpoints use the village entrance. Mira's journal points
to the hens' nest. Ghost Girl is easier to see on sand. Menus hide the HUD
and defer notifications. The shop restores focus after stock refreshes.
Removed unused guard break and stamina sounds from the game and generator.

Godot 4.8 import, 300 startup frames, scene loading and all 20 test scripts
passed with isolated profiles. The map test deliberately skips two missing
fixture scenes. Reviewed native-size UI and ghost captures. Boss tests use
assisted combat. Physical controls, exports and manual balance remain open.

**Next playtest** — Try trials 1 and 8. Leave a piece behind and return,
then check whether the new dodge timing feels fair against a pack.

## Previous handoff | 09 Minimal UI and world map

The Lead Designer asked for a modern, minimalist UI with much more readable text and
approved the mockups. Every screen is restyled: HUD (one stats card, a spell chip and a
framed item slot), dialogue (inline teal speaker name, framed portrait), pause (menu plus a
run summary: active quest, heart pieces, play time), quests, collection, settings, shop,
item get, heart-piece popup, boss bar, title, file select and controls. Fonts are new
PixelLab fonts: Kiana Clean 12 for text, Kiana Round 16 for titles. Panels are flat navy
with a 1 px line at 90% opacity. The world map (M / Back) is now an illustrated PixelLab
map of the woods, Willowbrook, the pass, the desert and the temple, with dimmed unvisited
screens, area chips and a "you are here" pin. A/B navigation is unchanged. All test suites
pass; the web build was checked at 1280x720 and 640x360. Details in game/STUDIO.md
("UI look", "World map").

**Next playtest** — Read a few dialogues and the shop on a laptop and in the browser. Is
the text comfortable at your usual window size? Does the map make it clear where you are?

## Previous handoff | 08 Fury monsters

Every enemy of the Lead Designer's other game, fury-survivors (MIT, credited in
game/CREDITS.md), is remade for Kiana: 8 enemies and 4 bosses with new
PixelLab art in our style (48 px, bosses 80 px; outfits kept as in the
original) and 4-direction idle, move, wind-up, attack, hit and death clips.
Each has its own pattern on the combat contract: Harpy, Slime Girl, Cat Girl,
Ghost Girl, Fox Girl, Dusk Imp (the Succubus, renamed), Bunny Girl, Lamia, and
the Kitsune Empress, Harpy Queen, Dryad Queen and Banshee Reaper. The 8
enemies are placed in the woods, Dunegate Pass, the desert and the Sunscar
Temple; the bosses are fought in the training ground for now. Table and
placements in game/STUDIO.md ("Fury monsters").

**Next playtest** — Training ground, trial board, "Monster sparring": fight
each monster. Is every wind-up readable? Are the bosses too long or too
short? Which boss should get a world arena first?

## Change | Stamina removed (2026-12-17)

The Lead Designer removed the stamina system: it was too restrictive and did
not make the game more fun. Attacks, dodges, blocks, the bow and sprinting no
longer cost anything, the HUD stamina bar is gone and a perfect dodge gives
mana and the counter window only. The shield now only parries melee (the
8-frame window) and blocks projectiles (bolts, thrown rocks); holding it no
longer stops a melee hit, and there is no guard break. Recovery frames, the
input buffer and red attacks are unchanged. Godot 4.8 import and 300 startup
frames are clean; combat, items, spin-run, magic, polish, fury, temple and
desert tests pass. The unused sounds were retired in pass 10.

**Next playtest** — Run trials 1 to 3 in the training ground. Does combat
still feel demanding without stamina? Is the 8-frame parry window fair now
that it is the only way to stop a melee hit with the shield?

## Previous handoff | 07 Combat overhaul

The Lead Designer removed every overworld puzzle and secret in Willowbrook and
Sunleaf Woods (dungeons unchanged) and set combat as the focus: very demanding
but fair (DECISIONS.md). The shield is in the memorial chest, the bow in
Mossroot Shrine and the first 5 bombs in the woodcutters' camp chest; the
rockslide is open. Mossy Hollow, the well cistern and the watchtower interior
are gone; saves made inside them load nearby. The six heart pieces moved to
the six trials of the Guardian Training Ground arena.

Combat introduced startup and recovery on every move, a 9-frame input
buffer, perfect parry (8 frames, 0.5 s recharge), perfect dodge with slow
motion and a double-damage counter, and spell links. Enemies wind up
before every attack (white = parry, red = dodge), at most two attack at once,
and each has its own pattern; HP, damage and the two bosses were retuned.
Hitstop, shake, knockback, sparks and sound on every hit. The full contract
and table are in game/STUDIO.md ("Combat"). New sounds from tools/make_sfx.py.
The trial board reuses the signpost.

All `*_test.gd` suites pass under xvfb, plus the new `combat_test.gd`
(buffer, parry and recharge, red attacks, perfect and
late dodge, counter, linked spell, wind-up before every enemy attack, the
two-attacker token, an old save from the removed cistern, the trial board).

**Next playtest** — Press F9 in a debug build (or walk to the training ground
south-west of the memorial) and run trials 1 to 3. Can you read every wind-up?
Does any hit feel unavoidable? Is the parry window too tight or too loose?
Then fight Gorrak: parry his white smash, dodge the red charge and leap.

## Previous handoff | 06 Deeper Willowbrook and Sunleaf Woods

(Superseded by 07: its overworld puzzles and secrets were removed.)

Rebuilt both starting areas from the approved world-logic audit. Eye switches
now live only in dungeons and spells no longer touch puzzles (DECISIONS.md).
Sunleaf Woods is six screens: Mirewater, Old Grove, Guardian's Rest, Shrine
Clearing with the watchtower, and the Woodcutters' Camp. Each has a landmark,
its own enemy mix and a multi-step puzzle using the bow, bombs, shield or
pushing. Willowbrook has a guardian-post backstory, day/night routines, the
archery drills, Bram's rams, the pattern-page trail, the hidden garden and a
cistern loop from the old well to the culvert. Bombs now come from the
watchtower; Pip only stocks them once Kiana has some. New interiors: the
training ground and the watchtower; Mossy Hollow and the well were rebuilt.
Change from the audit: the well uses a push-block plate instead of "push
blocks bridge a gap".

Reviewed with `.claude/agents/world-logic.md` (pass with fixes, all fixed:
camp log-store puzzle, rams pause during drills, enemies moved off puzzle
spots, scorch marks on the dead tree, Mossy Hollow rumour, text fixes).
All `*_test.gd` pass under xvfb, plus the new `world_puzzles_test.gd`,
`scene_load_check.gd` and `world_capture.gd` (20 shots of the new screens).
PixelLab: about 120 generations (ids in STUDIO.md).

**Next playtest** — New slot. Take the shield at the memorial, try the dart
lanes, get the bow in the shrine, then drop the watchtower ladder with an
arrow. Is each puzzle's hint visible before you need it? Try the drills and
the rams in Willowbrook, then visit the den at night.

## Previous handoff | 05 The Living World

The first playable pass is local in the main checkout. The director owns
integration. World Logic reviewed the route, Art reviewed the captures and
QA checked regressions. This pass leaves desert content alone.

Willowbrook has practice posts, clearer quest landmarks and two plants
that respond to Healing Bloom. Sunleaf Woods has a safe return road,
an optional bomb shortcut, separated encounters and three spell secrets.
The Leaf Shield remains at the crossroads. The Starwood Bow is just
inside Mossroot Shrine. Two archery puzzles lead to the sanctum.

Godot 4.8 isolated checks passed for village, woods, frost crossing,
forest items, local secrets, shrine bow, interiors, save, save picker,
collision, magic and audio shutdown. The route test uses damage immunity.
Puzzle checks stage positions and remove enemies. Combat balance, a full
boss run, hardware controls and exports remain unverified.

**World map and menu buttons** — M or controller Back opens a paused world
map built from `data/world_map.json` plus the level scenes, so new Sunleaf
Woods screens appear without data edits (new area scenes need one line).
Visited screens are saved. Controller A confirms and B backs out of menus;
a held A or B no longer swings, dodges or sprints as a menu closes. Godot
4.8 checks passed for the new world map test and the magic, items, village,
interiors, save, save picker, collision, audio, woods, shrine bow, frost,
secrets, item get, desert, temple, spin run and boss suites. The ui_capture
dialogue-close checks fail before and after this change. Real gamepads and
touch devices remain unverified.

**Next playtest** — Start a new slot, leave Willowbrook west and follow
the shield route to the shrine. Can you find the north turn without a
marker? Check whether the west eye teaches the shot clearly and whether
the statues make the second room satisfying to solve. Return with the bow
to try the pond caches. Existing slots keep previously collected bows.

## Previous handoff | 04 Spellblade Guardian

All [five native agents](../../AGENTS.md#staffing) are verified across two Strive threads.
[World Logic](../../.codex/agents/strive_world_logic.toml) is fully registered
and owns room layouts, placements, puzzles and secrets. It traced the pond
eye puzzle from generator to scene in a fresh thread. The rendered items
test passed with an isolated save.

The four starter spells are available immediately on new and existing slots
for playtesting. No new quest steps or story commitments. Tap F to cast, or
hold F and steer to choose a spell. Release to equip. RT and touch M use
the same gestures. Tap B to dodge or keep B held to sprint afterward.
Each blue segment is one cast.

**Next playtest** — Walk from Willowbrook into the forest. Cast Fire Breath
east, then strafe north and back up while keeping the flame aimed east.
Try Ice Spikes along a diagonal and straight up or down. Let a slime break
Divine Shield and check whether the bounce gives enough room to escape.
Return home to refill mana at the bed. Check the wheel speed and whether
the sword follow-up feels rewarding. Unlock pacing remains open.

## Previous handoff | 03 Willowbrook

**Next playtest** — Start a new slot at Kiana's cottage, read the desk,
walk into town, re-enter and rest. Check whether the westward hint is clear.
The designer's playtest verdict is pending. The main checkout contains Pass 1.
The earlier isolated tests passed for interiors, saves, slot selection, collision,
audio shutdown, village and secrets. See Willowbrook interiors below for art IDs.

**Open decisions** — The desk hint, room variety and Hilda's post-victory
dialogue await feedback. Opening Adventure, Combat Polish and First Dungeon
are candidate thread topics. Confirm priorities before starting new content.

**Studio 2.0** — Use the [charter](../../AGENTS.md), [ticket](../../studio/TICKET.md)
and [usage log](../../studio/USAGE.md). On a milestone change, move this handoff
into history and replace it with the current goal, approved scope, owner,
working tree state, evidence, gaps and next playable check. Start a fresh
project thread with the milestone name and a link to this section.

## History

### Original studio setup

**Art direction** — Kiana v2 is the approved reference. Assign `strive_art`
to every visual change and record its [review](../../game/ART.md) with the task.

Baseline `main` at `9e31573`. Godot 4.8 imported the project and ran 300
startup frames without script errors. The pickup test timed out at accelerated
speed and passed at normal speed with screenshot capture disabled. Visual review
and a full playthrough remain open.

## Visual Consistency Pass 1 · Priority 1

Art Lead verdict **Ready** for local playtest. PixelLab Pro Flash sources below
were palette-matched to the game. The gate uses repeated bars at native scale.

| Asset under `game/assets/` | PixelLab object | Comparison |
| --- | --- | --- |
| `props/shutter_door.png` | `1c157557-89a9-41f4-8a4d-f0ee2cc0b89c` | Sunscar Temple, Dunegate Pass and Mossy Hollow |
| `ui/icons/shield.png` | `eca95b42-04df-4731-99e0-4264a5bb39f5` | Kiana guarding in Willowbrook |
| `items/satchel.png` | `5d728b61-e5b1-4852-a525-2d6b8bc96018` | Blue bag with stitched star by the well |

Godot 4.8 passed startup, the village bot and targeted checks in five shutter
areas. Reclosing now restores the original height after the 10 px opening
movement. Guarding, satchel collection and quest advancement passed. The
temporary capture harness reported live resources at shutdown before and
after the change. See the local companion report `Strive-Pass-1.html`.

## Visual Consistency Pass 2 · Priority 2

Art Lead verdict **Ready** for local playtest. See the accompanying
`Strive-Pass-2.html` for frame comparisons and Godot captures. All 28
replacements preserve the original canvas sizes and playback timings.

| Asset under `game/assets/` | PixelLab reference | Review |
| --- | --- | --- |
| `characters/npcs/pip/rotations/` | Object `0d47d122-8c55-53eb-b37d-854497f17b28` | Both profiles face sideways. Five generations for one edit. |
| `characters/npcs/hilda/rotations/` | Workbenches `492480c7-72bc-46be-b550-4ade86cc6530`, `094c712b-b2d1-420d-8fd8-6e062f174a28` | Both profiles retain the pole and grip. |
| `props/chest_lid/`, `props/chest_open.png` | Workbench `6e372409-96b4-4da4-8b5a-0014da5bbd92` | Matched four frames to the closed chest. Slight edge movement remains at high zoom. |
| `characters/kiana/animations/spin/` | Workbench `0f4c4614-6e8c-433b-834e-e926b857a3e9` | Corrected 12 poses. Left PixelFX trails and gameplay masks intact. |
| `characters/kiana/animations/hook/` | Workbench `50a1ef69-c90b-44da-a49f-4fbbd87383ec` | Cleared stray props from eight north and south poses. |

Godot captured 48 distinct action frames before and after the changes.
Startup, village, item pickup, spin/run and temple checks passed. Several
test harnesses reported resources in use at shutdown.

**Engineering follow-up** — Resolved in the stability pass below.

## Visual Consistency Pass 3 · Priority 3

Art Lead verdict **Ready** for local playtest. See `Strive-Pass-3.html`
for the gameplay comparisons and villager baselines. All three edits used
PixelLab Workbench without paid generations.

| Asset under `game/assets/` | Workbench | Change |
| --- | --- | --- |
| `props/secrets/cave_mouth.png` | `e4b21fb5-b711-48dd-9fe4-d0bd57dccafb` | Chipped sandstone rim matched to the desert cliff. |
| `tiles/pixellab/temple_quicksand.png` | `c63b5280-5743-476e-bf12-6766c8552fb6` | Amber spirals and deeper shadows on the hazard. |
| `characters/npcs/` | `af1ada11-c42c-45b2-b472-8a8cf42d02c5` | Grounded Bram's three south idle frames, Mira east/north/west and Tobi north. |

Verified all 41 NPC images against the previous artwork. Only the seven
listed frames shifted by one pixel. The NPC importer now aligns individual
frames to the bottom row. Godot startup, secrets, village, grotto entry,
quicksand movement and drainage passed. The drained gameplay captures
were byte-identical. The shutdown warnings were addressed in the stability pass.

## Engineering stability · verified locally

Godot 4.8 on Windows passed startup and 12 checks with clean final error logs.
The eight gameplay runs covered items, treasure pickups, secrets, the village,
the desert, spin/run, Mossroot Shrine and Sunscar Temple. The four focused
tests cover save recovery, the file picker, collision monitoring and audio shutdown.

- Save files keep the existing version 1 JSON format. A verified temporary
  write replaces the current file, with a previous checkpoint retained as
  `.bak`. The picker identifies recovered, unreadable and newer-version slots.
  New Game keeps the old file until the replacement saves successfully.
  Browser storage and physical power loss remain untested.
- Skarrak's underground phase now skips overlap queries while monitoring
  is disabled. The temple bot beat the boss with zero overlap errors, down
  from 169 in the art review.
- Audio shutdown stops the players and waits up to 100 ms for the mixer.
  Verified clean exit using Dummy and Windows WASAPI with overlapping tracks
  and active effects. Inspect verbose shutdown logs after the pass message.

## Willowbrook interiors · Pass 1

**Ready for local playtest.** New games start by Kiana's bed in the eastern
cottage. Rest restores all hearts and saves at the bed when autosave is on.
Existing saves retain their checkpoints. Mira, Bram and Rowan stay outdoors.

| Owner | Acceptance check | Result |
| --- | --- | --- |
| World | Walk out, approach each of four doors, enter and return to the matching doorstep | Passed |
| Gameplay | Rest on first spawn and after returning, retain wallet, regain control | Passed |
| QA | Reload Mira's cottage and an existing forest checkpoint in isolated slots | Passed |
| Art | Compare Kiana v2 with four rooms and the village at 480 × 270 | Ready for playtest |

PixelLab objects in `game/assets/props/interiors/` used 30 generation units.

| Asset | Object |
| --- | --- |
| bed | 9607f648-ff52-4a12-b5da-6b425f82b6a7 |
| bookshelf | e14f763d-1147-4bdb-835b-c277bfb1ae9a |
| desk | ed448da2-663f-4b3c-ae5f-248920c58dac |
| hearth | 3309a373-beea-480e-aa9d-dcdc5ca57f6c |
| rug | 939fe4ad-ccd5-49f6-b110-bedf5c388735 |
| window | 16e43070-8898-413e-87d9-c016c4b1d0e4 |

**Open for design review** — Try the desk note as an optional lead to Rowan.
It gives direction without adding a mandatory conversation. All four interiors
share a floor plan and central rug. Distinct layouts can follow playtest feedback.
