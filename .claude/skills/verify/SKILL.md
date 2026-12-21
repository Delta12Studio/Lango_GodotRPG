---
name: verify
description: Check a change to The Legend of Kiana by really running and playing it, headless in a cloud session or on Windows. Use before every commit that touches game/ and before opening a pull request.
---

# Verify a change by playing it

Tests passing is not enough: play the part that changed the way a player would, and show
the evidence. Everything below works from a fresh clone, without a screen, with test saves only.

## 1. Run the checks

    bash scripts/check.sh            # linters, import, startup, every suite, scripted playthrough
    bash scripts/check.sh --quick    # while iterating: linters, import, startup, scene loading

It installs Godot 4.8 and its export templates to /tmp/godot when `GODOT` isn't set (one to a few minutes the first time). On Windows, run
`python game/tools/qa/run_suites.py --godot <Godot 4.8 console exe> --out <dir>` from the repo
root. Each suite runs in its own empty profile, so no real save is touched. A suite fails on a
non-zero exit, a missing `... TEST PASS` line, or any error, warning or leak line: read
`<out>/<suite>/test.log` before deciding a failure is noise.

If you add a `game/tools/*_test.gd`, register it in `SUITES` in `game/tools/qa/run_suites.py`:
an unregistered suite fails the run.

## 2. Play what changed

In arena mode (AGENTS.md "Arena mode") play only the arena: model the probe on
`game/tools/arena_mode_test.gd` (start, menus, encounters, restarts) or `arena_controls_test.gd` (keyboard,
gamepad and touch), with `KIANA_MODE=arena`. The rest of this section is for the full game.

The scripted playthrough (`game/tools/qa_playthrough.gd`) covers the main route. For the area
you changed, write a throwaway probe outside the repo (for example `/tmp/kiana-verify/probe.gd`)
modelled on the closest test:

| Change | Model the probe on |
| --- | --- |
| Walking routes, doors, interiors | `game/tools/interiors_test.gd` |
| Fights, enemies, wind-ups, parry | `game/tools/combat_test.gd`, `fury_test.gd` |
| Puzzles, dungeons | `game/tools/temple_test.gd`, `shrine_bow_test.gd` |
| Menus, dialogue, controls | `game/tools/qa_playthrough.gd` (`_tap_key`, `_tap_joy`, `_focus_button`) |
| Saves | `game/tools/save_test.gd` |

Drive it with real input (`Input.parse_input_event` key and pad events), not by calling game
functions. Run it with a renderer so screenshots work:

    HOME=$(mktemp -d) xvfb-run -a -s "-screen 0 1280x720x24" "$GODOT" --path game \
      --rendering-driver opengl3 --audio-driver Dummy --fixed-fps 60 \
      --script /tmp/kiana-verify/probe.gd -- /tmp/kiana-verify/shots

In every probe:
- Take a screenshot at each step and look at it (480x270 native; the playthrough's
  `_shot(label, true)` also saves 640x360 and 1280x720 versions).
- Try something that should fail or be refused: the wrong item, walking into a wall, B in a
  menu, a hit that should be parried.
- Do the return trip, then save, reload and check that nothing was lost or duplicated.
- Use both keyboard and gamepad for anything with input.

## 3. Report

Put in the pull request: the `CHECK PASS` / `CHECK FAIL` summary from `scripts/check.sh`,
the probe's ok/FAIL lines, and the screenshots that show the change working. Say what you
could not check here (real controller feel, GPU frame rate, audio) instead of guessing.
