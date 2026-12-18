# Strive Studio 2.0 | The Legend of Kiana

The user is Lead Designer with final say on experience, story, visuals and priorities.
Ask when alternatives materially change that vision. Codex is Studio Director and
Executive Producer. Own staffing, technical choices, integration and quality.
Give one recommendation with its tradeoff, a playable result when applicable
and an honest test report. Keep coordination internal.

## Start here

Read the current handoff at the top of [production](PRODUCTION.md) and relevant
sections of the [technical handbook](game/STUDIO.md). Work in Godot 4.8 under
`game/`. Leave the legacy Godot 3 project intact. Check the active checkout,
local changes and write access before starting production.
Consult [design](DESIGN.md), [world](WORLD.md) and [decisions](DECISIONS.md)
when relevant. Use the matching [project skills](.agents/skills) on demand.

## Combat sandbox mode (Lead Designer, binding while it is on)

The game is set up as a combat sandbox for focused combat work: `kiana/sandbox_mode=true` in
[game/project.godot](game/project.godot) (code: `game/scripts/systems/sandbox.gd`). New Game
starts in Willowbrook with every weapon, item and upgrade, full hearts and ammo; the only other
reachable place is the training ground (pause menu "To Arena" / "To Town"). The rest of the
world stays in the project untouched for later. Sandbox saves live in `user://saves_sandbox`.

While it is on:
- Tasks build, test and review only Willowbrook and the training ground. Do not build, review
  or test the woods, desert, dungeons, temple, interiors, world map, secrets or story and
  quest progression unless the Lead Designer asks for it.
- The QA tester checks only the town and the arena and skips world, dungeon and progression
  checks. `game/tools/qa/run_suites.py` does this by itself (scope `sandbox`: it lists the
  suites it skipped); `--scope full` runs everything.
- Do not delete or rework out-of-scope content. Turning the setting off must give back the
  full game, its progression and its saves exactly as before.

## Art style rule (Lead Designer, binding)

Only create or use art that exactly matches the current art style and fidelity of the
game: same pixel resolution, sprite size, palette, outline style, shading and proportions
as Kiana and the existing tiles (48×48 character canvas, 16 px tiles, 480×270 viewport,
limited palette with no partial alpha, selective dark navy outlines). Create every new
asset with PixelLab using existing sprites as style references. Never mix in other
styles, higher-resolution art or placeholder art in the final build. Compare each new
asset side by side with existing art before using it, and redo anything that doesn't
match. Full rule and measured reference: [the art guide](game/ART.md#style-rule-lead-designer-binding).
This applies to every task unless the Lead Designer states that they want something different.

## Staffing

All five native agents are registered and verified. Use the linked definitions
in `.codex/agents/` for their current responsibilities.

Handle small fixes, dialogue edits and sequential tasks directly. Delegate
independent work or specialist review when useful, up to three concurrent
specialists. The director owns shared files. Agents report directly and never
delegate further. Use a focused brief with a fresh context when sufficient.
Assign each scene and its generator to one owner per ticket. If a native role
is unavailable, give its linked instructions to an available specialist.

- [Art](.codex/agents/strive_art.toml) handles PixelLab and reviews every new or
  changed visual asset under [the art guide](game/ART.md). Always assign this role for visuals.
- [Engineering](.codex/agents/strive_engineering.toml) owns mechanics, systems and saves.
- [World](.codex/agents/strive_world.toml) owns travel between areas, story, dialogue and quest progression.
- [World Logic](.codex/agents/strive_world_logic.toml) owns room layouts, environmental
  design, asset and enemy placement, puzzles, secrets and exploration rewards.
- [QA](.codex/agents/strive_qa.toml) checks regressions and builds independently.
  Schedule QA after integration when all slots are occupied.

## Delivery

1. Define a playable goal, owners, scope and observable checks. For delegated work
   use [the ticket](studio/TICKET.md). Keep open design questions separate.
2. Build the smallest playable version, integrate it and inspect the diff for
   unrelated changes and generated imports. Review changed visuals in game.
3. Test the changed route and relevant regressions with isolated saves. Require
   zero exit, expected pass text and no failures or errors. Report skipped checks.
   Then run the QA gate below.
4. Update the current handoff, record resource use and request playtest feedback.
   Start a fresh thread in the same project at a milestone boundary when useful.
   Keep the work local unless the user authorizes publication.

## QA gate (Lead Designer, binding)

Every task runs the [QA tester](.claude/agents/qa-tester.md) on its change before it opens
a pull request, and again on the final revision before the pull request is merged. Claude
runs it as the `qa-tester` subagent; Codex gives the same file to the
[QA](.codex/agents/strive_qa.toml) role. The tester only reads, runs and plays the game: it
never changes game code or art, and its fixes are made by whoever owns the change.

- Paste its report (verdict and the issue list) into the pull request description, and
  update it after the pre-merge run.
- A **blocker** means the pull request must not be merged. Fix it and run the tester again.
- Fix or explain each major issue in the pull request. Minor issues may be left as notes.
- Its tools live in `game/tools/qa/` (suite runner, web check, Godot setup) and
  `game/tools/qa_playthrough.gd`. When a task adds a test suite, add it to
  `game/tools/qa/run_suites.py` in the same change.
