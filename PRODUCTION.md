# Strive | The Legend of Kiana production board

## Studio setup complete

**Art direction** — Kiana v2 is the approved reference. Assign `strive_art`
to every visual change and record its [review](game/ART.md) with the task.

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
