# Strive | The Legend of Kiana studio handbook

Godot **4.8** project (this `game/` folder). The repo root still holds the old Godot 3
"Lango" base; `game/.gdignore` keeps that old project from importing our files. Open
`game/project.godot` in Godot 4.8.

## Arena presentation

Use [Visual Rebirth](../docs/visual-rebirth.md) for all Arena art and screen
measurements. Gameplay coordinates in this document remain 480×270. Arena
renders at 960×540, with two presentation pixels per world unit.

## Branches
- Branch from `main` and keep PRs focused. "Done", the QA gate and the boundaries are in
  [AGENTS.md](../AGENTS.md); `bash scripts/check.sh` runs every check.

## Display & scale

The [Art Lead](ART.md) checks all incoming art against Kiana v2.
- Viewport **480x270**, stretch mode `viewport`, integer scaling (x4 = 1080p, x8 = 4K).
- Tiles **16 px**. One room = one screen = **30 x 17 tiles = 480 x 272 px**.
  Room (x, y) covers pixels `[x*480, (x+1)*480) x [y*272, (y+1)*272)`.
- Characters ~44 px tall on 48 px canvases, **feet at the node origin** (sprite offset up).
- Texture filter: nearest (project default). Never scale pixel art by non-integers.

## Folders (all under `game/`)

`assets/` (art; PixelLab layout `rotations/<dir>.png`, `animations/<action>/<dir>/frame_NNN.png`;
pixelfx sheets untouched with their LICENSE), `scenes/` and `scripts/` by system (core, player,
enemies, props, objects, levels, ui, systems, vfx), `data/` (dialogue, quests, world map; formats in
`data/README.md`), `tools/` (generators `gen_*.py`, art scripts `make_*.py`, tests `*_test.gd`,
QA runner in `tools/qa/`). Levels are generated: edit `tools/gen_<area>.py` together with its scene.

## Contracts between areas

### Autoloads
- `GameState` (`scripts/systems/game_state.gd`, Engineering): health in **half hearts**
  (`max_health = 6` = 3 hearts), `keys`, `flags` dictionary, `spawn_area/spawn_point`.
  Signals: `health_changed(health, max)`, `keys_changed(keys)`, `flag_changed`,
  `player_died`, `message(text)`. Save system: `to_dict()` / `from_dict()`.
  Input actions are registered in code: `move_up/down/left/right, attack, dash, run, interact, pause, world_map`.
  `run` (hold Shift or keep B held after a dodge, tap to toggle on touch) moves Kiana at 1.6x walking
  speed with the `run` animation and `run-dust` puffs; not while guarding or charging. Dash is K/X/B.
  The title screen's Controls panel lists every binding.
  Touch controls should call `Input.action_press/release` with these names.
- `VFX` (`scripts/vfx/vfx.gd`, Engineering): `VFX.spawn(name, pos, rotation := 0.0, parent := null)`,
  `VFX.flash(canvas_item)`. Gameplay code calls it via `get_node_or_null("/root/VFX")` so the game runs without it.
  Effects used by gameplay today: `sword-slash`, `spin-slash`, `hit-spark`, `poof`, `collect-burst`, `chest-open`,
  `arrow`, `parry`, `shield-block`, `small-explosion`, `dirt-explosion`.

### UI plug-in points
`scenes/core/main.tscn` instances, **if the file exists**, into its `UI` CanvasLayer (layer 10):
`res://scenes/ui/hud.tscn`, `res://scenes/ui/dialogue.tscn`, `res://scenes/ui/touch_controls.tscn`.
Dialogue: listen to `GameState.message`; while a box is open, lock the player with
`get_tree().get_first_node_in_group("player").lock(true)`.

### UI & systems
- Autoloads: `SaveManager` (3 JSON slots in `user://saves/`, settings in `user://settings.cfg`)
  and `DialogueManager` (branching dialogue from `data/dialogue/*.json`). `GameState` also holds
  Glimmers (the currency), items, quests and play time; all of it is in `to_dict()`.
- Flow: `run/main_scene` is `scenes/core/boot.tscn` ("Game modes" below). Outside arena mode it opens the
  title screen (`scenes/ui/title_screen.tscn`); New Game / Continue
  set up `GameState` and change to `scenes/core/main.tscn`. Running `main.tscn` directly still works.
- Autosave: every `GameArea.room_changed` writes the current slot (on by default, rate-limited).
  Continue puts Kiana at `GameState.spawn_area/spawn_point`. Nodes in group `persist` with
  `save_data()/load_data()` are saved too; other systems can `SaveManager.register_provider()`.
- Dialogue: `GameState.say(text)` shows a one-page box; `DialogueManager.start("mira")` runs a file.
  NPCs: `scripts/systems/dialogue_npc.gd` with `dialogue_id`. The game is paused and Kiana locked
  while a box is open. Data formats: `data/README.md`.
- Extra input actions: `use_item` (L/Q, X button) and `item_cycle` (Tab, RB). The HUD shows the
  equipped item; using it is gameplay code (`GameState.equipped_item`, `consume_item`).
- Menus: controller A confirms (`ui_accept`) and B goes back (`ui_cancel`); `_setup_input()` adds those
  joypad buttons to Godot's key defaults. A and B are also attack and dash/run, so every menu that resumes
  the game calls `GameState.guard_menu_input()` on close, and Kiana reads `GameState.action_pressed()` /
  `action_just_pressed()`: a menu button still held is ignored until released (no dodge, sprint or swing).
- Pause menu (`pause` action): Resume, Quests, Settings, Save, Title. Touch controls appear on
  touchscreens (setting: Auto/On/Off) and press the same input actions.
- UI look (minimal, Dec 2026): `scenes/ui/theme/kiana_theme.tres` plus `scenes/ui/ui_style.gd`
  (`UIStyle`: palette, fonts, panel boxes, code drawing helpers). Body text is Kiana Clean 12 at 12 px,
  titles Kiana Round 16 at 16 px (both PixelLab). Use only these sizes or exact multiples (the title
  logo is Round 16 at 32), never anything in between, or the pixels blur. Panels are flat navy with a
  1 px line (`assets/ui/min/`, `tools/make_minimal_ui_art.py`) and 90% opacity set in the theme, never
  in the art. Text has a 1 px ink shadow instead of an outline. Selected = lighter face with a gold
  line, pressed = ink face, disabled = `DisabledButton`. Theme variations: `TitleLabel`, `NameLabel`,
  `MutedLabel`, `RaisedPanel`, `DimPanel`. Icons and hearts still come from `tools/make_ui_art.py`.
  Screens: `tools/ui_audit_capture.gd -- <dir>` shoots every screen (title, controls, files, HUD,
  dialogue, item get, pause pages, shop, world map); `tools/ui_capture.gd` is the older save/load run.
- Web export: preset "Web" in `export_presets.cfg` (no threads, so it runs on any static host).
  Deploy with `tools/deploy_web.sh <gh-pages checkout>`: no PWA service worker (keep it off),
  the .pck gets a per-commit name, and `tools/web/index.service.worker.js` must stay on gh-pages
  for good, since it retires the caching worker one Dec 2026 deploy installed.
- Kiana's bow (north/south) and Leaf Shield frames come from `tools/make_bow_shield_frames.py`
  (one 14 px shield in every direction); check them in game with `tools/bow_shield_capture.gd`.

### World map

- `world_map` action (M, controller Back/Select, touch "Map") opens `scenes/ui/world_map.tscn`, which
  pauses like the pause menu. M/Back again, Esc/Start or B close it; left/right flips between visited pages.
- Data: `data/world_map.json` lists only which level scenes go on which page and how they join
  (`pos`, `east_of`/`west_of`/`north_of`/`south_of`, or `inside` for a home, cave or dungeon door).
  `scripts/systems/world_map_data.gd` reads the rest from the scenes, once per session: screens are rooms
  with at least one collision-free tile, the name is `area_name`, and neighbours line up on the Warp
  (`target_area`/`target_spawn`) or door (`interior`) that joins them. A level that grows screens shows
  them with no data change; a new area scene needs one JSON line. Missing scenes are skipped, and an
  unlisted area gets a page of its own.
- Visits: `GameArea` calls `GameState.visit_room()` on every room change; `visited_rooms` is in the save.
  Unvisited screens are dim, unvisited areas are "?", and home/cave entrances appear once entered.
- Look: the overworld page is an illustrated PixelLab map (`assets/ui/map/overworld.png`, 44x72 px per
  screen, set by the region's `art` in the JSON); visited screens show it in colour, the rest the dimmed
  copy from `tools/make_world_map_art.py`. Pages without art (dungeons) draw flat frames. Area names are
  chips under the map; "you are here" is a gold frame around the screen and a red pin (`map_pin.png`).
- Test: `godot --headless --path game --fixed-fps 60 --quit-after 6000 --script res://tools/world_map_test.gd`
  (isolated save folder; prints WORLD MAP TEST PASS). Run under xvfb with `-- <dir>` for captures.

### Kiana animations
`assets/characters/kiana/kiana_frames.tres` is built by `tools/build_sprite_frames.gd`
(`godot --headless --path game --script res://tools/build_sprite_frames.gd`).
Animation names `<action>_<dir>`; actions used: `idle, walk, run, attack, dash, hurt, push`;
dirs `south, south_east, east, north_east, north, north_west, west, south_west`.
Any missing direction falls back to the nearest one, any missing action to `idle`,
so 4-direction animations are fine. Frame rates/looping per action are in the tool.
Element casting poses (training ground, 4 directions, PixelLab Kiana v2 cleaned by
`tools/make_cast_frames.py`): `cast_raise`, `cast_charge` (loop while the hold is down),
`cast_queue` (each element tap), `cast_forward`, `cast_hold` (loop while a spray channels),
`cast_area`, `imbue_sword`, `imbue_bow` (when the bow is equipped) and `self_shock`.
`Kiana.cast_pose()` plays one for its own length; poses show only while she stands still
(walking plays `walk`, a roll ends them) and never lock her: the 6-frame `CAST` state of
3-element casts is the only stop, as before.

### Enemies
Extend `Enemy` (`scripts/enemies/enemy.gd`), override `_ai(delta)` and set `velocity`.
Scene needs `Sprite` (AnimatedSprite2D, anim `idle`), `Hurtbox`, `Contact` (Hitbox), body shape.
Sword damage: tap = 2, spin = 4; `max_hp` is in those units. Contact damage is in half hearts.

### Game modes (2026-12-21)

`kiana/game_mode` in `project.godot` is `arena` (on now), `sandbox` or `full`; `GameMode` reads it
and `KIANA_MODE` overrides it for one process. Playing guide and restore steps:
[docs/arena-mode.md](../docs/arena-mode.md). Contracts for code:
- `scenes/core/boot.tscn` is the main scene. Arena: straight to `main.tscn`. Otherwise: title screen.
- `Main` in arena mode builds only the HUD, touch controls and pause menu, and `change_area` always
  loads the training ground, so no other level, NPC, map or weather resource is loaded.
- `Main.restart_arena()` reloads the arena, then `CombatTrials.replay(ArenaMode.encounter)`.
  `CombatTrials.TOOLS` are the tool settings a restart keeps.
- Global switches: `Enemy.ai_frozen` (set through `Enemy.freeze_ai()`), `CombatTrials.damage_dealt` /
  `damage_taken` (1.0 = the real game) and `infinite_ammo`. A new enemy that overrides
  `_state_chase` must hold still while `ai_frozen`.
- Groups used for clean-up and counters: `enemy_projectile`, `pickup`, `vfx_effect`. New
  projectiles and effects must join theirs.
- `DialogueManager` is inert in arena mode: it only emits `dialogue_ended`.
- Menu rows are `OptionRow`s in `scenes/ui/arena_menu.gd`; a new tool goes there, on one of the five tabs.

#### Sandbox mode (2026-12-18, `game_mode="sandbox"`)

Willowbrook and the arena with everything unlocked; `scripts/systems/sandbox.gd` holds it.
- New Game (`SaveManager.new_game` -> `Sandbox.start_run`): Willowbrook spawn `sandbox` on the
  main road, every weapon/tool/upgrade in `Sandbox.LOADOUT` (no quest items or keys), all 8
  hearts, Big Wallet and Big Quiver, the four mana secrets marked found, everything full.
  Element magic needs no unlock (all five elements in the training ground).
- `Main.change_area` calls `Sandbox.prepare_area` before an area enters the tree: in
  Willowbrook the warps to the woods and the desert pass are switched off behind a column of
  village crates, barrels and hay with a sign, and house doors stay shut; in the training
  ground the exit leads back to town. No scene file is changed.
- Pause menu: "To Arena" / "To Town" travels and refills hearts, mana and ammo.
- Saves go to `user://saves_sandbox`, so real slots are never shown or overwritten.
- The title screen subtitle reads "~ combat sandbox ~".

### Combat (2026-12-17 overhaul: demanding but fair)
Frame data at 60 fps lives in `scripts/player/kiana.gd` (`SLASHES`, `SPIN`, `DODGE`) and the
enemy contract in `scripts/enemies/enemy.gd`. Test: `tools/combat_test.gd` (COMBAT TEST PASS).

| Move | Startup | Active | Recovery | Damage | Cancels |
| --- | --- | --- | --- | --- | --- |
| Slash 1 | 5 | 4 | 12 | 2 | slash 2 from rec 6, dodge from rec 8 |
| Slash 2 (backhand) | 5 | 4 | 14 | 2 | slash 3 from rec 6, dodge from rec 10, linked spell from rec 6 |
| Slash 3 (lunge finisher) | 9 | 5 | 22 | 4 | linked spell from rec 12 (nothing else) |
| Charged spin | 4 | 10 | 24 | 4 | none |
| Dodge roll | 2 | 10 i-frames | 8 | - | slash from rec 4 |
| Bow shot | | | | 2 | |
| Unlinked spell | 12 standing frames | | | | |

- **Input buffer**: attack and dodge pressed up to 9 frames (0.15 s) early still come out at the
  first legal frame. A press during a swing's startup expires before the chain opens: mashing fails.
- **No stamina** (removed 2026-12-17 by the Lead Designer: too restrictive). Attacks, dodges, blocks,
  the bow and sprinting are free; the cost of an action is its recovery.
- **Shield**: a hit within 8 frames of raising it is a **perfect parry** (free, the attacker reels via
  `parried(by)`, projectiles fly back, a 0.6 s counter window opens). Lowering it starts a 0.5 s recharge:
  re-raising at once cannot parry. **Past the parry window the shield blocks projectiles only**
  (`Kiana.is_projectile`: `EnemyBolt`, `BossRock`), hit after hit with no guard break; a late melee hit gets
  through and does full damage (readout "Parry: N frames late"). Red attacks (`Hitbox.unblockable`) ignore the shield.
- **Perfect dodge** triggers on roll frames 3–7 after two vulnerable startup frames. It slows time to
  0.4x for 0.5 s and gives +5 mana and the counter window. A later evade still avoids the hit.
  A swing evaded during the i-frames cannot hit after them while it keeps overlapping (`Hurtbox._evaded`).
- **Counter**: the first hit inside the counter window deals double damage.
- **Spells in the combo**: pressing magic in slash 2's or 3's link window casts a linked spell (7 mana,
  no standing cast; linked fire breath is wider and hits for 2, linked ward bursts and staggers nearby
  enemies, Bloom heals more inside a counter window). Unlinked casts stand still for 12 frames.
- **Enemy contract** (`Enemy`): `Contact` is only active during an attack (`strike(on, dmg, knock)`).
  Every attack starts with `windup(red, time, sound)`: the sprite pulses white (block or parry) or red
  (dodge only, plays `danger`). `request_attack()` / `release_attack()`: at most 2 enemies attack at
  once. `poise` = hits absorbed without flinching. `parried(by)` staggers for `parry_stagger` s.
  Mana +1 per sword hit. Heart drops 15 %.
- **Enemies**: slime (wind-up 0.45 s squash + gurgle, pounce at the locked spot, stuck 0.6 s), bat (circles,
  hovers 0.4 s, dives; a parry grounds it 1.5 s), wolf (6 HP, snarl 0.45 s, lunge, skid, flanks behind Kiana),
  boar (10 HP, poise 2, red charge 0.6 s for 3, white tusk toss up close), scarab (6 HP, rattle 0.5 s, rush;
  a parry, a heavy hit (finisher, spin) or a bomb flips it; light slashes clang off the shell).
- **Feel**: every hit given or taken has hitstop (0.05 / 0.1 s heavy, 0.08 s taken, 0.13 s parry), screen
  shake on heavy hits, knockback, a spark and a sound. VFX owns time scale (`hitstop`, `slowmo`).
- **Arena**: `scenes/levels/training_ground.tscn` (`tools/gen_caves.py`). The trial board
  (`scripts/objects/trial_board.gd`, dialogue `trial_board`) runs six trials in `CombatTrials`
  (`scripts/objects/combat_trials.gd`): the gate shuts, waves spawn, the first win of each pays a Piece of
  Heart. The win flag and pickup flag are independent. Unclaimed rewards return on entry.
  Slime Girl's two children count toward wave completion. Run `tools/trial_rewards_test.gd`
  for missed pickups, save recovery, duplicate prevention and the split encounter.
  A readout over Kiana names parries, perfect dodges and how many frames a block or dodge missed by.
  Debug builds: **F9** warps there.

### Sword combat (effects are the hitbox)
- `EffectHitbox` (`scripts/core/effect_hitbox.gd`) plays an effect sheet and traces each frame's
  opaque pixels (alpha >= 0.5) into collision polygons. The drawn effect IS the damage area, frame by frame.
  Frames with no solid pixels deal no damage. Every hitbox hits a given hurtbox once.
- Kiana's effects live in `assets/vfx/kiana/` (`kiana-slash`, `kiana-spin`, `sword-wave`, `charge-glow`).
  The charged spin shows `pixelfx/spin-slash-kiana` and hits with `kiana/spin-hit-kiana`, traced from that
  visual by `tools/make_spin_from_pixelfx.py`: a filled disc from Kiana out to the ring's outer edge, so enemies
  hugging her are hit too. Test: `xvfb-run godot --path game --script res://tools/spin_run_test.gd -- /tmp/spinrun`
  (spin at close/mid/edge range vs slime, bat, boar, wolf; running speed, animation and dust).
  Draw them facing **east** with `meta.pixelfx.pivot` at Kiana's feet; code rotates them per direction.
  Change the art and the hitbox changes with it. No code edit needed.
- Timing: see "Combat" above (3-hit combo, 2nd hit is the backhand, 3rd lunges further).
  Hold attack 0.55 s for full charge, release for the spin (damage 4, knockback 320).
  At full health the finisher also fires a sword wave (120 px range).
- Hit feedback: spark at the contact side, hitstop (0.05 s, 0.09 s on kills or spin), knockback away
  from Kiana. Slashes clang off pushables (layer 32) with a spark and no damage.
- Debug: **F3** toggles the hitbox view (red = attack, green = hurtbox). On web, add `?hitboxes` to the URL.
- Optional Kiana animations the code picks up when present: `charge`, `spin`.

### Guardian magic (replaced, not playable)

The element combo system took over wherever Kiana is present (`ElementMagic.world_active`), so these
four spells and their charges can no longer be cast. The code is still in the project. Below is how they worked.

Tap `magic` (F, RT, touch M) to cast. Hold for 0.23 s to slow time and
select with movement or right stick. Release equips without casting.
Up, right, down and left are saved as indices 0 through 3 respectively.
Standalone casts cost 10 mana and linked casts cost 7. Capacity starts at 60.
GameState.mana_capacity() preserves +10 per legacy mana secret on older slots.
Restore flags before clamping saved mana. Rest refills it. Old saves default to full
mana and Healing Bloom. VFX owns time scaling for both focus and hitstop.

- Healing Bloom grows in front of Kiana and restores one heart.
- Fire Breath holds its cast direction for 3 s. Strafe at shield speed (45%).
  A dodge, sword attack or bow draw with ammunition ends the channel early.
- Ice Spikes rises upright along the cast direction in all eight directions.
  It deals 1 damage and freezes vulnerable targets for 2 s. A sword
  hit or wave breaks the freeze for 2 additional damage.
- Divine Shield absorbs one hit within 5 s and pushes the attacker away
  using its own knockback resistance. Active effects are transient.

### Guardian Arsenal

A successful cast starts five seconds of game time for both weapons.
The element and remaining time appear under the selected spell. Changing
selection leaves the current charge intact. A new cast replaces it. Pausing
suspends it. The charge lives on Kiana and is intentionally absent from saves.

| Spell | Sword and spin | Bow |
| --- | --- | --- |
| Healing Bloom | Restore one half-heart on a damaging strike, once per cast | +1 damage and pin ordinary enemies for 0.85 s |
| Fire Breath | One non-stacking burn tick for 1 damage after 0.6 s | +1 direct damage and 2 splash damage within 40 px |
| Ice Spikes | Two cuts within 2 s freeze the target. A blade hit shatters ice for +2 | Freeze on hit for 2 s |
| Divine Shield | Slashes launch a wave even below full health, one wave in flight | Bounce once toward the nearest eligible foe within 100 px |

`guardian_magic.gd` grants a shared charge from `items/weapon_infusion.gd`.
Kiana stamps the swing or shot when released. Enemies resolve it after
armour checks. Secondary effects cannot activate eye switches. Direct arrows
retain normal puzzle behavior. Run `tools/infusion_test.gd` at 60 fixed fps.
Pass a capture directory after `--` with a renderer to inspect the weapon
shader, meter, spell selection, impacts and spin at native resolution.

Use `tools/magic_test.gd` with an isolated profile. For captures, run with
a renderer and pass an existing output directory after `--`. Check for
`MAGIC TEST PASS`. PixelFX sheets are reused under the existing MIT notices.

### Element magic

Kiana uses the element queue in all areas. `ElementMagic.world_active()` requires a player.
`ElementMagic.arena_active()` additionally requires an `element_arena` node for practice tools.
Guardian regression tests set `ElementMagic.disabled = true`. Mana upgrades remain in saves.

- Controls: hold `element_hold` (Space / F, RT), tap `element_fire` (L, B), `element_ice`
  (O, RB), `element_lightning` (I, Y), `element_earth` (K, A), `element_water` (J, X), release to
  cast forward. While holding, `element_area` (U, LB) casts around Kiana and `element_imbue`
  (H, LT) imbues sword and bow; `element_clear` (N, R3) empties the queue. While the hold is
  down Kiana walks but never swings, dodges, uses items or cycles them; buttons still down
  after the release are guarded (`GameState.guard_actions`). The right stick aims.
- Queue (`scripts/player/element_magic.gd`): up to 3. Fire/Ice and Lightning/Earth cancel;
  Water with Lightning zaps Kiana for half a heart. No mana: each combo key (sorted F I L E W,
  e.g. "FEW") has its own cooldown, shared by its three cast types.
- Table (`scripts/items/element_spells.gd`): 38 combos, names, damage, cooldowns. Shape by
  rule: Earth = thrown rock, else Lightning = instant arc that jumps, else Ice without Water =
  shards, else a spray cone (fire, water, steam, frost). Casting: `scripts/player/element_caster.gd`.
- Statuses (`scripts/enemies/element_status.gd`, one node per enemy, made on first hit; payload
  `scripts/items/element_hit.gd` resolved in `Enemy._spell_damage`): wet 6 s (lightning x2 and
  dries it, chill freezes at once, fire dries it), burning 1 dmg/s, chilled 3 s (40 % slower,
  a second chill freezes), frozen 2 s (bosses 1.2 s, then 5 s freeze immunity), shocked 0.4 s
  stun (bosses only flinch). Fire thaws ice and ignites; water or ice put out burning.
- HUD: `scenes/ui/element_hud.gd` (3 slots, combo name, cooldown chips, imbue meter) replaces
  the mana bar, spell chip and infusion meter. Icons: `assets/ui/elements/`.
- Pause menu has Combos everywhere and Arena Tools in training (reset cooldowns, no
  cooldowns, damage numbers, spawn any of 19 foes and bosses via `CombatTrials.PRACTICE`,
  clear the arena). Damage numbers: `scripts/vfx/damage_numbers.gd`.
- Designer casts use `scripts/vfx/spell_layers.gd` and the [layer inventory](../docs/spell-layers.md).
  PixelFX remains for secondary effects. See ART.md "Element magic effects".
- New character and enemy animations: `tools/vfx/elemental_mayhem/source/animate.py` (ART.md "New art").
- New effects: `tools/vfx/elemental_mayhem` draws them and `../scripts/pack_builder.py` packs them into
  `assets/vfx/mayhem/directional/<name>.json` for `DirectionalPart`. See ART.md "New art".
- Elemental Mayhem (what each combo does, reactions, limits: [spells](../docs/elemental-mayhem.md),
  [imbues](../docs/mayhem-weapons.md)):
  `scripts/player/mayhem_wave.gd` (fronts, rings, blasts), `scripts/items/mayhem_field.gd` (ground
  pools, reactions, chain bursts), `scripts/items/mayhem_weapon.gd` (imbued sword and bow),
  `scripts/vfx/mayhem_fx.gd` (sound, shake and accents), `scripts/objects/practice_dummy.gd`.
  Everything they spawn joins `mayhem_effect`, so clearing the arena removes it.
- Ground pools: `assets/vfx/mayhem/ground.png` holds five 16 px tiles (water, ice, mud, scorched earth,
  lava), cut to a ragged ellipse by `assets/vfx/shaders/mayhem_ground.gdshader`. No partial alpha: they
  grow and shrink. They draw at z -7 (rim) and -6 (surface), under boss telegraphs.
- Tests: `tools/element_magic_test.gd`, `tools/mayhem_test.gd` (all 38 spells, reactions, 20-foe stress),
  `tools/mayhem_imbue_test.gd` and `tools/arena_tools_test.gd`. `tools/mayhem_showcase.gd` is a demo.

### Bosses
- `BossArena` (`scripts/objects/boss_arena.gd`) runs a fight in one room: Kiana crosses `trigger_line`,
  the `gate` (a SHUTTER door) slams shut, the boss drops in and `BossBar` (`scenes/ui/boss_bar.gd`)
  slides up. On victory: gate opens, `reveal_on_victory` nodes appear, Glimmers + quest stage, autosave.
  `flag` keeps the boss beaten. If Kiana falls, the area reloads and the fight starts fresh.
- Mossroot Shrine sanctum: **Gorrak the Goblin Chief** (`scenes/enemies/goblin_boss.tscn`, 72 HP in sword units).
  Club smash (red circle), charge (red lane; hitting a wall or statue dazes him, +1 damage taken),
  and from half health a leap slam (shadow hunts Kiana, 8 rocks fly out) plus two bats. Every attack
  shows a `BossTelegraph` on the floor first. Damage (half hearts): smash 3, charge 3, slam 4, rocks 2.
  Smash is white (parry it: he is stunned 1.2 s; phase 2 adds a follow-up with a random 0.45-0.85 s wind-up),
  charge and leap are red. A parried rock flies back for 4. The Sand Scorpion (56 HP): white snap (a parry flips
  it), red sting (3) and an unblockable eruption.
- Test: `xvfb-run godot --path game --script res://tools/boss_test.gd -- /tmp/boss god [hitboxes]`
  (a bot plays the fight and saves screenshots; drop `god` to check that losing restarts it).

### Fury monsters (remade from fury-survivors, MIT)
Eight enemies and four bosses, designed after the enemies of FouLu22/fury-survivors (credit in
`CREDITS.md`). New PixelLab art only (Kiana v2 as style reference, 48 px canvas, bosses 80 px,
one shared 48-colour palette per character, no partial alpha), imported by
`tools/import_fury_enemies.py` to `assets/characters/enemies/fury/<name>/`. Every character has
`idle`, `move`, `windup`, `attack`, `hit`, `death` in S/E/N/W (west mirrored from east), built into
`<name>_frames.tres` by `tools/build_sprite_frames.gd`. Scenes come from `tools/gen_fury_scenes.py`.
- `FuryFoe` (`scripts/enemies/fury_foe.gd`, extends `Beast`): `_play(action)`, `begin_windup()`,
  hit and death clips. `EnemyBolt` (`scripts/enemies/enemy_bolt.gd`): enemy projectile; parry sends it
  back for 4, the shield breaks it, optional homing.
- Regular enemies (HP in sword units / damage in half hearts; white = parry, red = dodge):
  Harpy 2/2 (white wing flare 0.4 s, swoop; parried she staggers 1.5 s), Slime Girl 6/2 (white rear-up,
  grab; leaves slowing goo, splits into 2 slimes), Cat Girl 6/2 (feints, two swipes 0.35 then 0.22 s),
  Ghost Girl 4/2 (untouchable while faded; red lock-on 0.6 s, rush, then solid 1.1 s), Fox Girl 8/2
  (homing foxfire, red pounce), Dusk Imp 6/2 (heart bolts, every third cast a fan of 3; blinks away
  after 2 hits), Bunny Girl 6/2 (two hops, red crouch 0.45 s, drop kick, then sits 0.8 s),
  Lamia 14/3 (slow; white bite, unblockable red tail sweep ring).
- Bosses (`FuryBoss`, `scripts/enemies/fury_boss.gd`: attack table, rage at `rage_at` with a roar,
  `tell`/`bolt_fan`/`bolt_ring`/`summon`/`dash`/`slams`/`blink` helpers, `BossTelegraph` on the floor):
  Kitsune Empress 64, Harpy Queen 64, Dryad Queen 80, Banshee Reaper 60. For now they are fought only
  in the training ground; world arenas are follow-up work.
- World: Harpies on the Dunegate Pass cliffs, Slime Girl in the Mirewater bog, Ghost Girl by the
  scorched tree in Old Grove, Cat Girl at the woodcutters' camp, Fox Girl in the Shrine Clearing,
  Lamia on the Sunscar oasis shore, Bunny Girl at the Dune Gate, Dusk Imp in the Sunscar Temple Sun Court.
- Training ground: the trial board's "Monster sparring" menu runs trials 7-18 (one per monster,
  no heart pieces). Test: `xvfb-run -a godot --path game --fixed-fps 60 --script res://tools/fury_test.gd -- 7 18`
  (checks all 24 clips, a wind-up before every hit, and that each trial can be cleared).

### Items: shield, bow, bombs
- **Shield** (`shield` item, not equippable): hold the `shield` action (U / V, LB or left trigger, touch "S").
  Kiana strafes at 45 % speed with her facing locked, playing `shield_walk_<dir>` (the raised shield
  pose on top, walking legs below; same shield size and spot as the idle block); melee hits from the front are
  only stopped by a parry (see "Combat"); projectiles whose source is in front of her (dot > 0.25) are blocked: no damage, `parry` + `hit-spark` (+ `shield-block` dome east/west),
  she slides back a little and the attacker gets `knock_back(dir, force)` (added to `Enemy`).
  A hitbox with a `blocked(by)` method is told (arrows use it; enemy projectiles can too).
  `Kiana.is_shielding()` for other code.
- **Use item** (`use_item`): `Kiana._use_item()` dispatches on `GameState.equipped_item`:
  `bow` -> 0.36 s draw, arrow on 0.2 s; `bomb` -> sets one down (max 2 out). Add new items there.
- **Arrow** (`scripts/items/arrow.gd`, a `Hitbox` built in code): damage 2, 260 px/s, 230 px range,
  layer player_attack. Flies over water tiles, stops on trees/rocks/walls, calls `arrow_hit(arrow)` on
  whatever it stops on (or an Area2D on the trigger layer). Group `arrow` (braziers ignore it).
- **Bomb** (`scripts/items/bomb.gd`): 20 x 22 lit bomb with a sparking fuse, 1.7 s fuse; the last 0.6 s it
  flashes, swells and shows its blast ellipse on the ground. Damage 4 in a 45 x 34 px ellipse, calls
  `bomb_blast(bomb)` on group `bombable` within 56 px. Visual: `bomb-explosion` (pixelfx small-explosion
  pre-scaled to 0.75; its shock ring matches the damage ellipse). Art: `tools/make_bomb_art.py`.
- **Ammo art**: arrows (shop, HUD, drops) are one bundle icon, `assets/ui/icons/arrows.png` from
  `tools/make_ui_art.py`; ground bombs use the HUD bomb icon. Enemies drop 5 arrows
  (`Enemy.arrow_drop_chance`, 15 %) once Kiana has the bow.
- **Props**: `scenes/props/eye_target.tscn` (`EyeTarget`: arrow-only switch, `targets` -> open(), `flag`,
  optional `resets_after`), `cracked_rock.tscn` (`CrackedRock`: bombable, swords clang, `flag`),
  `item_pickup.tscn` (`ItemPickup`: `item_id`, `count`, `flag`, `lifetime`). Bushes drop arrows/bombs
  once Kiana owns the bow/bombs. Chests: `contents = ITEM` (3) with `item_id`/`item_count`; a bow
  from a chest comes with 15 arrows.
- The Leaf Shield is in the chest at the guardians' memorial. The first bombs are in the
  woodcutters' camp chest (`chest_bombs`, 5). The rockslide is open on foot.
- Mossroot Shrine's entrance chest retains `chest_bow` and grants 15 arrows
  with the Starwood Bow. Press the west plate and shoot the revealed eye
  for the key. Each hall eye lights the opposite brazier. Both open the
  sanctum. Puzzle signs replenish an empty quiver and the west sign can
  reset a misplaced block before the plate activates.
- Run `woods_test.gd`, `frost_crossing_test.gd` and `shrine_bow_test.gd`
  from `res://tools/` with isolated saves. For rendered local checks pass
  `-- <capture-directory> forest_only` to items and secrets tests and
  `-- <capture-directory> --village-only` to the village test.
- **HUD/touch**: the item slot shows arrows/bombs left; a shield badge sits left of the slot.
  Touch: "S" (shield) and "B" (use) appear once there is something to use, "<>" cycles items.
- Kiana animations `shield_<dir>` and `bow_<dir>` (PixelLab v3 on Kiana v2; bow west is east mirrored).
- Test: `xvfb-run godot --path game --script res://tools/items_test.gd -- /tmp/items` (prints ITEMS TEST PASS).
  Shield walk, spin ring and bomb blast vs slime/bat/boar/wolf, with screenshots:
  `xvfb-run godot --path game --script res://tools/polish_capture.gd -- /tmp/polish` (prints POLISH TEST PASS).

### Willowbrook (first village)
- `scenes/levels/village.tscn`, built by `tools/gen_village.py` (re-running overwrites hand edits). 2x2 screens
  between Sunleaf Woods (west road, spawn `from_forest`) and Dunegate Pass (east road, spawn `from_dunegate`).
  Forest `ToDunegate` -> village `from_forest`; Dunegate `ToForest` -> village `from_dunegate`.
- Villagers: `scenes/npcs/villager.tscn` (`Villager`, extends `DialogueNPC`): `character` = folder in
  `assets/characters/npcs/` (rotations + optional `animations/idle/south` loop), `dialogue_id`, `facing`,
  `marker_if` (a dialogue condition that shows a gold "!" over the head). They turn to Kiana while talking.
  Pip (shop), Mira, Elder Rowan, Farmer Bram, Tobi, Guard Hilda; dialogue in `data/dialogue/<id>.json`.
- Decorations: `scenes/props/village_prop.tscn` (`VillageProp`: `texture`, solid `footprint` at the base, optional
  `text` on interact). Art in `assets/props/village/`.
- **Shop**: `scenes/ui/shop.tscn` opens on `DialogueManager.shop_requested` (dialogue action `{"open_shop": id}`),
  stock from `data/shops.json`. Pip's Pantry: Recovery Hearts 10 (3 hearts), Arrows x10 15 (needs the bow), Bombs x5 30.
  Pauses the game; Esc / dash / pause closes it.
- **Glimmers** now drop from enemies (`Enemy.glimmer_drop_chance`, 1 or 5) and bushes (`Bush.glimmer_chance`):
  `GlimmerPickup.drop(parent, pos, value)`.
- **Side quests**: `lost_satchel` (Mira; `QuestPickup` by the hens' nest; reward Big Wallet = 250 max Glimmers + 30) and
  `cabbage_slimes` (Bram; `QuestKillGroup` brings 4 slimes into his field while the quest is on; reward Heart
  Container + 40). Elder Rowan gives / pays out `goblin_king` (50 Glimmers once `shrine_boss_defeated`).
  New dialogue actions: `set_max_glimmers`, `add_heart_container`, `take_item`.
- Test: `xvfb-run godot --path game --script res://tools/village_test.gd -- /tmp/village` (prints VILLAGE TEST PASS).

### Sunscar Desert
- `scenes/levels/desert.tscn`, 3x2 screens east of Dunegate Pass (its east gap, spawn `from_pass`;
  Dunegate Pass gets `from_desert`). Built by `tools/gen_desert.py` (also writes
  `assets/tiles/desert_tiles.tres`; the temple inside is `gen_temple.py`); re-running overwrites hand edits.
  Screens: (0,1) Dune Gate (wolves), (0,0) Boar Flats (bomb nook), (1,0) Oasis (palms, sun eye 1),
  (1,1) Quicksand Sea (wolves), (2,0) Scorched Flats (heat, boars, sun eye 2), (2,1) Temple Court.
- Tiles: sand/clay, quicksand/sand, oasis water/sand (water blocks, arrows fly over it), sand/mesa cliffs
  (second `Cliffs` TileMapLayer, picked by pattern_4x4 like the dungeon walls). All chained on one sand tile.
- **Boar** (`scenes/enemies/boar.tscn`, 8 HP): wanders; when Kiana is in its row/column within 170 px it paws
  (0.5 s) and charges at 185 px/s. A charge ending in a wall, rock or Kiana's shield dazes it (1.4 s, +2 damage taken).
- **Wolf** (`scenes/enemies/wolf.tscn`, 4 HP): circles Kiana at ~64 px, one wolf of a pack lunges at a time, then backs off.
  Both extend `Beast` (`scripts/enemies/beast.gd`: 4/8-direction animations, `face()`, `blocked_ahead()`).
  `Enemy.auto_flip` (new, default true) turns off the left/right sprite mirroring for directional art.
- **Quicksand** (`scripts/objects/quicksand.gd`, one Area2D with a shape per run of pit cells): slows anything
  with `speed`/`walk_speed`/`run_speed`/`charge_speed` to 42 %; Kiana sinks over 2.4 s (dashing does not sink),
  then loses 1 heart and is put back on firm ground. **Heat** (`scripts/objects/heat_zone.gd`): the eastern screens;
  a sun gauge under the Glimmers fills in 7 s of sun (half a heart), Area2Ds in group `shade` cool it
  (`DesertProp.shade_radius`: palms, pillar stumps).
- `scenes/props/desert_prop.tscn` (`DesertProp`): texture + `foot` + optional collision and shade, for all desert decor
  (`assets/props/desert/`). `scenes/objects/temple_entrance.tscn`: temple door with a stone slab (`Door` SHUTTER)
  and a `SealLock` (`scripts/objects/seal_lock.gd`, needs N `open()` calls, sets `sunscar_temple_open`).
  The two sun eyes call it; the warp needs that flag. `sunscar_temple.tscn` is the second dungeon (see below)
- Test: `xvfb-run godot --path game --script res://tools/desert_test.gd -- /tmp/desert` (prints DESERT TEST PASS).

### Sunscar Temple (second dungeon)
- `scenes/levels/sunscar_temple.tscn`, 3x4 screens, built by `tools/gen_temple.py` (re-running overwrites hand edits;
  `gen_desert.py` no longer writes it). Tiles: `assets/tiles/temple_tiles.tres` = the shrine's sandstone walls (source 0)
  + deep quicksand on the same floor (source 1, PixelLab pro set chained on the shrine floor tile).
- Rooms: (1,3) Foyer (turn the mirror, the crystal opens the inner shutter, flag `sunscar_inner_door`), (1,2) Sun Court hub
  (wolves, Big Key door north), (0,2) Sand Hall (push the block onto the sluice switch: the pool drains, small key 1),
  (2,2) Scarab Hall (locked door), (2,1) Mirror Gallery (two mirrors -> Sunhook chest; hook posts over the trench -> small key 2),
  (0,1) Sun Well (hook the stranded mirror two tiles into the beam -> Big Key), (1,1) Antechamber, (1,0) Sanctum (boss).
- **Sunhook** (`hook` item, `scripts/items/sun_hook.gd`): `use_item` fires a chain 170 px straight ahead (330 px/s). It sweeps
  rays each frame (chest height, feet height for sideways shots) and asks what it hit: `hook_hit(hook)` returns `SunHook.LATCH`
  (HookPost: Kiana is reeled to it, collision off, i-frames, quicksand ignores her via `Kiana.pulled`), `DRAG` (SunMirror moves a tile
  toward her), `STUN` (scarab flips, boss) or `CLANK`. Other enemies are stunned 1.6 s; pickups ride back on the head; walls clank.
  Kiana state `HOOK` holds her dedicated `hook_<dir>` pose until the hook is done.
  Keep the corrected Sunhook frames independent of the push animation.
- **Light**: `SunBeam` (`scripts/objects/sun_beam.gd`, a Node2D at the floor under a roof slot) traces a ray through layers
  world + pushable; `SunMirror` (`scenes/objects/sun_mirror.tscn`, a PushBlock) turns it 90 degrees (`slash` "/" or "\"), a sword hit
  turns the mirror (`rotatable`), the hook drags it (`hookable`); `SunReceiver` (`sun_receiver.tscn`) wakes after 0.5 s of light,
  calls `open()` on `targets`, keeps `flag`. Drawn additive with drifting motes.
- **Sand**: `Quicksand.dash_safe = false` + `sink_time 0.45` = deep temple sand (only the hook crosses it). `SandDrain`
  (`scripts/objects/sand_drain.gd`) empties a pool on `open()`: frees its Quicksand area, swaps the sand tiles in `rect` for floor.
- **Doors**: `Door.Kind.BIG_KEY` (`scenes/props/big_key_door.tscn`) opens once Kiana owns `big_key` (item `sunscar_big_key`);
  the HUD shows the Big Key next to the small keys until that dungeon's boss flag is set (`hud.gd` `BIG_KEYS`).
- **Sand Scarab** (`scenes/enemies/scarab.tscn`, 4 HP): top-down art turned in 90 degree steps. Shell clangs swords and arrows;
  rushes when Kiana lines up. Flip it (parry during the rush, Sunhook, spin or bomb) and hit the belly for 3 s.
- **Skarrak, the Sunscar Stinger** (`scenes/enemies/sand_scorpion.tscn`, 48 HP): armour turns everything until it is flipped.
  Claw snap (close, red circle), tail strike (red circle in front, then the stinger is stuck 1.7 s: hook it -> on its back 2.6 s),
  phase 2 at half: burrows, a dust mound hunts Kiana, erupts with a ring of sand clods; BossArena sends 2 scarabs.
  `BossArena` now takes any boss with the same signals and has `victory_text`; reward Heart Container + 60 Glimmers.
- Art: `tools/make_temple_art.py` builds frames/props from the PixelLab downloads in the `src/` folders. Sounds: `hook_*`, `land`,
  `mirror_turn`, `sun_hum`, `sand_drain`, `scarab_*`, `scorpion_hiss`, `burrow` in `tools/make_sfx.py`.
- Test: `xvfb-run godot --path game --script res://tools/temple_test.gd -- /tmp/temple` (prints TEMPLE TEST PASS):
  a bot solves every room in order with the real sword/shield/hook inputs and beats Skarrak.

### Overworld rewards: Pieces of Heart and secrets
- **Data**: `data/secrets.json` lists every Piece of Heart (`heart_pieces`) and secret (`secrets`) with its area.
  Found ones are flags `heart_piece_<id>` / `secret_<id>`; `GameState.heart_pieces` counts pieces (in the save).
  API: `GameState.collect_heart_piece(id)` (every 4th adds a heart), `find_secret(id)`, `has_heart_piece`,
  `is_secret_found`, `heart_piece_progress()` (0..3 quarters), `collection_count("secrets")`.
  Signals `heart_piece_found(total)`, `secret_found(id)`. Pause menu **Collection** page: next heart's quarters,
  totals and per-area counts.
- **Props**: `scenes/props/heart_piece.tscn` (`HeartPiece`, `piece_id`; shows `HeartPiecePopup`, autosaves),
  `scenes/props/secret_entrance.tscn` (`SecretEntrance` extends `Warp`: hidden until its `cover` is cut (a Bush's
  Hurtbox) or bombed (a CrackedRock's `broken`); once found the cover is gone for good), `SecretMarker`
  (`scripts/props/secret_marker.gd`: counts a secret when opened by a switch/eye or when `watch` breaks),
  `ClearRoomTrigger` (`scripts/objects/clear_room_trigger.gd`: open `targets` when all `enemies` die),
  Chests: `contents = GLIMMERS` (4),
  `item_count` = amount.
- **Where**: Willowbrook and Sunleaf Woods have no overworld secrets since 2026-12-17. Their six heart
  pieces (ids kept for old saves) are the training ground's trial rewards. Sunscar Desert: a sand isle in the
  middle quicksand pit (piece); bomb the cracked boulder at the Scorched Flats' north cliff -> **Sandstone Grotto**
  (beat the den, the bars open: piece + 50 Glimmers). Old saves inside a removed interior (well cistern,
  Mossy Hollow, watchtower) load at the old well or in Sunleaf Woods (`SaveManager.REMOVED_AREAS`).
- Caves: `tools/gen_caves.py` (dungeon tiles, one screen each); the overworld spots live in `gen_levels.py`,
  `gen_village.py` and `gen_desert.py`. Art: `tools/make_secret_art.py` (heart piece, popup hearts, well rope/light);
  `assets/props/secrets/hidden_stairs.png` (PixelLab object 018fe8f5…) and `cave_mouth.png` (PixelLab map object
  d5846320…, rim added by hand).
- Test: `xvfb-run godot --path game --script res://tools/secrets_test.gd -- /tmp/secrets` (prints SECRETS TEST PASS).

### Audio
- `Audio` autoload (`scripts/systems/audio.gd`). Gameplay calls `Audio.sfx(&"name")`
  (file `assets/audio/sfx/<name>.wav`; optional pitch, extra dB). Per-sound volume, random pitch and
  anti-stacking gap live in `Audio.MIX`. `Audio.jingle(&"name")` ducks the music while it plays.
- Music: `Audio.music(&"track")` cross-fades (`assets/audio/music/<track>.ogg`, looped).
  Areas: `main.gd` calls `Audio.enter_area(area)`. Track = the area's `music` export, else
  `Audio.AREA_MUSIC` by scene file name (overworld -> forest, dungeon -> shrine, village -> village,
  desert -> desert). `room_music` on an area (`{Vector2i(x, y): &"village"}`) switches per room.
  Fights: `Audio.push_music(&"boss")` / `Audio.pop_music()`.
- Automatic cues: every Button ticks on focus and clicks on press (meta `silent` opts out);
  GameState signals play the heart, key, Glimmer (and `buy` when Glimmers are spent), quest,
  heart container and fall sounds; a soft beep repeats on the last heart.
- Buses `Music` and `SFX` (`default_bus_layout.tres`), driven by the pause menu's volume sliders.
- Ready for the village and desert: `village`/`desert` tracks, `buy`, `ui_error`, `boar_grunt`,
  `wolf_howl`, `wolf_snarl`, `splash`, `bat_screech`, `slime_squish`, `warp`.
- Make or change sounds: `python3 tools/make_sfx.py [names]`, `python3 tools/make_music.py [tracks]`
  (numpy, scipy, ffmpeg). Everything is generated (CC0). Headless runs skip music.

### Item get (polish pass)
- `ItemGet` (`scripts/systems/item_get.gd`): `ItemGet.play(from, icon, text, {jingle, step_from, popup})` pauses the world,
  Kiana turns to the camera and plays `item_get_south` (both hands over her head; frames from `tools/make_item_get_frames.py`,
  48x80, drawn 16 px higher: `Kiana.ITEM_GET_OFFSET`), the icon floats above her hands on a soft halo, the jingle plays,
  then a text box (or `popup`, e.g. the Piece of Heart card) names it. Closing it lowers the item and unlocks her.
  `await ig.finished`. `ItemGet.is_active()`; group `item_get` for tools. While it runs `Kiana.lock(false)` is ignored.
- Used by: every chest (`Chest`: the lid opens over 5 frames `assets/props/chest_lid/`, `ChestLight` rays + sparkle, then
  the item; Kiana steps back 14 px from the chest when there is room), small keys and Heart Containers on the floor
  (`Pickup`), Pieces of Heart (`HeartPiece`, the card is the text box), and dialogue rewards via the action
  `{"item_get": {"icon", "text", "jingle"}}` (Bram's Heart Container, Mira's Big Wallet), played after the box closes.
  Glimmers, arrows, bombs and recovery hearts on the ground skip it.
- Held icons: `ItemGet.icon_for(item_id)` (items.json icon; Big Keys use `assets/ui/item_get/big_key.png`), plus
  `assets/ui/item_get/` (small key, Heart Container, Glimmers, Piece of Heart: HUD art at 2x; Big Wallet).
  Key and Heart Container cues are muted at the moment of pickup (`Audio.quiet_for`) so the jingle plays while she holds it.
- Test: `xvfb-run godot --path game --script res://tools/item_get_test.gd -- /tmp/itemget` (prints ITEM GET TEST PASS).

### Villager proportions
- The six villagers were redrawn to Kiana's proportions (PixelLab pro with `style_character_id` = Kiana v2; Tobi v3 at
  36 px so he stands about 3/4 of her height). `tools/make_npc_art.py <downloads>` puts them on the 48x48 canvas with the
  feet on the bottom row (Tobi padded, never scaled) and keeps only the idle frames that don't drift.
  Dialogue portraits are the `rotations/south.png` sprites, so they update with them.
- Lineup and portraits, old vs new: `xvfb-run godot --path game --script res://tools/npc_capture.gd -- /tmp/npcs`.

### Physics layers
1 world · 2 player · 3 enemy · 4 player_attack · 5 enemy_attack · 6 pushable · 7 trigger.
TileSet collision for walls/water goes on layer 1.

### Areas (levels)
Root `Node2D` with `scripts/core/area.gd`; children: tile layers, `Entities` (Node2D,
**y_sort_enabled**, holds props/enemies; the player is added here), `Spawns` (Marker2D,
one named `start`). Doors between areas: `scenes/props/warp.tscn` (`target_area`, `target_spawn`).
Enemies (group `room_entity`) only run while their room is on screen and reset when you leave it.
Puzzle wiring: `FloorSwitch.targets` -> nodes with `open()/close()` (Door SHUTTER, Chest `reveal`).
Persistent state goes in `GameState.flags` (switch/door/chest/pickup `flag` exports).

## PixelLab assets generated before 2026-12-21 (a record of where art came from; PixelLab is no longer used)
| Asset | id |
|---|---|
| Kiana v2 (blue/cream, red scarf) — **use this** | 2747829d-ba3f-42ad-8429-956ad6e83f3a |
| Kiana v1 (green; too close to a famous hero, not used) | 4358ee4d-9112-48f2-af1e-3b868d80cb6d |
| Slime object (+ bounce anim) | f6cf94b8-df4b-4e57-8679-1b78e2c77d3f |
| Bat object (+ flap anim) | 9c61d1fc-06c5-448e-bbe4-8d2f1b22c29d |
| Tileset grass/dirt (pro 16px) | 52a99a1e-8b48-453b-92fd-88f5a210a6a2 |
| Tileset water/grass (pro 16px, chained) | b27c37f0-04f7-4ff7-ac49-f4af6d767ca6 |
| Tileset dungeon sandstone floor / tall dark wall (pro, 25 tiles) | 4977a845-97eb-4fc0-82a2-c3b1870c2625 |
| Tileset dungeon (older, weak look) | f169d29e-09a1-41ee-92b8-aa9c1573bb66 |
| Tree / bush / push block / floor switch / locked door / dungeon entrance | 7703adb5…, 35eb7879…, dd263a6c…, 9738136f…, 27db2e50…, 4a0365dd… |
| Kiana anims `shield` / `bow` (+ `bow_south`, `bow_north` retries) | groups 42e41c08…, e9c0add5…, 1a6e705a…, 84257e83… |
| Desert tiles: sand/clay, quicksand, mesa cliffs, oasis water (pro 16px, chained on sand base 566c0db6…) | 3b3dff43…, 91e6d69e…, 91800f62…, 7167154b… |
| Desert props (tag `kiana-desert`), palm, temple entrance | 284af920… and 13 more, 50613a92…, c52d8cf8… |
| Items: cracked rock, eye open/shut, bomb, arrows, shield (tag `kiana-items`) | 71adc30e…, d64708cc…, 892f2e5d…, f2853633…, 23948fa1…, 15c68455… |
| Villagers (v3 48px + south idle): Pip, Mira, Elder Rowan, Bram, Tobi, Hilda (old chibi look, not used) | b62c3422…, 6537fb65…, 0262cde2…, bba0bba7…, 1682b53a…, d8dff2ac… |
| Villagers on Kiana's proportions (pro + Kiana style; Tobi v3 36px) — **use these**: Pip, Mira, Elder Rowan, Bram, Tobi, Hilda | 25688313…, 9067f0c5…, d6c90ae9…, 52998595…, 868503f2…, 18805411… |
| Kiana `item_get_v4` (south, hands raised; the source of `item_get`) | group cfff3965… |
| Chest lid opening (animate_image between the closed and open chest) | job a4ce8268… |
| Village buildings: cottage, shop stall, elder house, farmhouse | 01a9198f…, 003ca3fa…, 657279e8…, 9d09f578… |
| Sunscar Temple: quicksand tiles (pro, on shrine floor 4cf1a4a5…) | b0cb39e0-e61a-4cb7-ab84-53dff98e5519 |
| Temple: sand scarab (+ walk), scorpion boss (+ walk, sting), flipped scorpion, mirror disc, sun crystal, hook post, big key door | 2e145d16…, 5adc9156…, 9e4a6cbe…, b8052ef6…, 0d255475…, f7dfe6ea…, 69e5dedd… |
| Village props (well, fence, barrel, crates, cabbage, satchel, hay, pots, lamp, bench, crops, cart, hen, pumpkin, scarecrow) | 9911ff3a… … 49cd4c26… (16 objects) |
| Sunleaf Woods rework: watchtower, dart statue (4 directions), dead tree, log bridge, hunter's lean-to, guardian archway | 09940674…, 02c5717a…, bef95fce…, b07c3785…, e5980552…, 6fb80d96… |
| Woodcutters' log store (full / `empty` state) | 39bdd7ef…, 216bec28… |
| Willowbrook rework: straw target, guardian banner, culvert grate | 20041a03…, 33c9320d…, 10be4bad… |
| Tileset bog water (pro 16px, chained on grass base 6018cb33…) | 0f607388… |
| Bram's ram (pro quadruped) + `running-4-frames` group | 788f36d9…, e83df10c… |
| Fury harpy side view fix (pro rotate of the harpy's south view; east rotation + 6 east clips) | e6fadd8d… |
| Fury monsters (pro + Kiana style): harpy, slime girl, cat girl, ghost girl, fox girl, dusk imp, bunny girl, lamia | a5b5dd31…, f96adabf…, 6f04caed…, dafff7c8…, 81fd73d2…, 50f145ce…, df5633d3…, 6a395eea… |
| Fury bosses (80 px): Kitsune Empress, Harpy Queen, Dryad Queen, Banshee Reaper | d3b1e8b3…, daec9796…, 94caef83…, 55147208… |

## Credits
See `CREDITS.md`.

## Willowbrook interiors

`SaveManager.new_game` sets the starting area to `kiana_home.tscn`.
Keep the legacy forest fallback in GameState for older saves. The bed heals
and sets the return point to `start`. It respects the autosave preference.

Each cottage scene exports a home ID, has a door marker and uses
`scripts/core/cottage.gd` for furniture and the south exit. The exit resolves
`from_<home ID>` in the village. Keep those markers and the cottage bindings
in `tools/gen_village.py` in sync with `scenes/levels/village.tscn`.

Run `godot --headless --path game --fixed-fps 60 --quit-after 6000 --script res://tools/interiors_test.gd`.
Require exit zero, `INTERIORS TEST PASS` and no errors. The test uses temporary
slots. Check visual changes at 480 × 270 with a renderer.
