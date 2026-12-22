# Review instructions

A bug here is Important when a player could lose or break a save, get soft-locked, take a hit
they can't avoid, be stuck in a menu on keyboard or gamepad, or see art that breaks the style
rule in game/ART.md. Treat those as Important even when the change looks small.

- A claim about behaviour needs a file and line as evidence.
- If a bug is part of a pattern, say so, so every case gets fixed.
- Saves: a new field in `GameState.to_dict()` needs a default in `from_dict()`, and old saves
  must still load (`save_test.gd`).
- Combat: every enemy attack keeps its white or red wind-up, the parry window and a way to
  dodge; at most two enemies attack at once (game/STUDIO.md "Combat").
- Arena mode (`docs/arena-mode.md`): the game must still start in the arena, stay inside it and restart
  there, and `game_mode="full"` must still give the original game.
- Menus and dialogue: A confirms, B goes back, and closing calls `GameState.guard_menu_input()`.
- Levels: a scene under `game/scenes/levels/` changes together with its `game/tools/gen_*.py`
  generator, or the next regeneration loses the change.
- Tests: flag any change to a test, `game/tools/qa/`, `scripts/check.sh` or `.github/` that makes
  a check weaker.
- Skip `.import`, `.uid` and generated `.tres` files, PixelLab frame dumps, and anything CI
  already checks (suites, art lint, design rules).
- Style and naming are a Nit. Report five Nits at most.
