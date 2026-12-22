# Arena mode

Strive is a combat game in one place, the training ground, until the Lead Designer reopens the
world (2026-12-21). One setting in `game/project.godot` decides which game runs:

```
[kiana]
game_mode="arena"
```

| `game_mode` | What runs | Saves |
| --- | --- | --- |
| `arena` | Starts unarmed in the courtyard with all elements available. No title screen, travel, quests or dialogue. | `user://saves_arena` |
| `sandbox` | Title screen, Willowbrook and the arena, everything unlocked. | `user://saves_sandbox` |
| `full` | The original game: story, world, progression. | `user://saves` |

**To get the original game back, set `game_mode="full"`.** Nothing else has to change. For one run
only, set the environment variable `KIANA_MODE=full` instead. The three save folders never mix,
so original saves are where they were.

Code: `scripts/systems/game_mode.gd` reads the setting, `scripts/systems/arena_mode.gd` holds what
is different in the arena, `scripts/core/boot.gd` picks the first scene. [Visual Rebirth](visual-rebirth.md) supplies the mage, courtyard and HUD in
Arena mode only. Existing world and character assets remain available.

## Playing

See [The Conjured Arsenal](conjured-arsenal.md) for all weapon controls, switching and tests.

| | Keyboard | Gamepad | Touch |
| --- | --- | --- | --- |
| Arena menu | M | Back / Select | Arena |
| Restart the encounter | R | Pause menu | Pause menu |
| Change menu tab | Page Up / Page Down | LB / RB | tap the tab |
| Change a value | Left / Right | Left / Right | tap the row |

The common hit effects load while the screen is still black (`ArenaMode.warm_up`), so the first hit does not
stutter. Boss-sized explosions still load when they first appear.

The signs by the gate open the Arena menu and the controls. Death, restart and loading all lead back to
the arena. The encounter comes back with them: a set encounter from its first wave, or everything you spawned since
the floor was last empty. Tool settings stay too. After "Remove all enemies" a
restart gives an empty arena. The game never saves by itself here: Save in the pause menu keeps
maximum hearts. Every new run starts unarmed.

## The Arena menu

- **Character** offers healing, invincibility, conjuration, damage multipliers, heart capacity, target profiles and status setup.
- **Enemies**: one enemy or groups of 1, 5, 10 or 20, a mixed group, dummies, the set encounters
  and bosses (one at a time), restart, remove all, freeze AI, infinite enemy health.
- **Magic** opens Combat Lab, all 38 combos, combat metrics, cooldowns, spell queue, sigils and lighting.
- **Animation**: Animation Inspector, live attacks step by step, game speed.
- **Diagnostics**: FPS and frame timing, enemy and effect counts, damage numbers, damage per second,
  hitboxes and hurtboxes, collision, camera shake.

The damage settings scale results. They never change the combat tables, and 100% is the real game.

**Animation Inspector.** Pick Kiana or any enemy, a clip and a direction, or all eight at once. Step
frame by frame, slow it down, zoom, and choose a second clip under "Then" to see the transition. The guide
marks the feet and both hand sockets. The Layer selector includes onion skin and idle reference views. A `~` after a direction means it has no art of its own and
borrows the nearest one.

**Pose Comparison** (Combat Lab) puts one of Kiana's poses beside her idle, and "Inspect live
actions" shows her clip, facing and weapon during a real fight. See [animation-polish.md](animation-polish.md).

## What is preserved and off

Everything below is still in the project, unloaded and tested with
`python3 game/tools/qa/run_suites.py --scope full`:
Willowbrook and its interiors, Sunleaf Woods, the desert, Mossroot Shrine, the temple and other dungeons,
quests, dialogue, NPCs, shops, the world map, day and night, weather, secrets, heart pieces, glimmer drops and
story progression, plus the title screen and the file picker.

## Building

`game/export_presets.cfg` has Web, Web Embed, Windows and Linux. With the export templates installed:
`godot --headless --path game --export-release Windows ../export/windows/Strive.exe`. The build
starts in the mode the setting says. It still contains the world's files.

## Testing

`bash scripts/check.sh` follows the setting. Arena coverage includes `conjured_arsenal`, `arena_elements`, `spell_matrix`, `spell_environment`, `fury`, `arena_mode` (start, no way out, menus, encounters, death, restarts and saves),
`arena_controls` (every control on keyboard, gamepad and touch), `animation_inspector`,
`arena_visual_swap`, and `arena_perf` (1, 5, 10 and 20 enemies).
World suites are listed as skipped.
Only run `--scope full` when the designer opens testing outside the Arena. That scope includes the original mode restoration, equipment and world checks.

Changing the look: [arena-visual-swap.md](arena-visual-swap.md).
