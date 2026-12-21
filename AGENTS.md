# The Legend of Kiana | Agent handbook

Shared by every agent that works here (Claude and Codex). It holds what the code can't tell
you; read the code for everything else.

## People and decisions

Senad is the Lead Designer, with the final say on experience, story, visuals and priorities.
Ask when a choice would change that vision, and decide the rest yourself. When you recommend
something, give one recommendation with its tradeoff.

Approved direction and what it implies: [DECISIONS.md](DECISIONS.md). The brief:
[DESIGN.md](DESIGN.md). What exists in the world: [WORLD.md](WORLD.md). The current goal and
next playtest: the top of [PRODUCTION.md](PRODUCTION.md). Contracts the code relies on
(combat frame data, physics layers, room maths, autoloads, art inventory):
[game/STUDIO.md](game/STUDIO.md). Record new design decisions in DECISIONS.md with their scope
and what they replace.

## The project

The game is the Godot 4.8 project under `game/`. The repo root is the old Godot 3 "Lango" base
it grew from: leave it untouched (`game/.gdignore` keeps the two apart).

## Done means

- `bash scripts/check.sh` passes: art lint, design rules, import, startup, every Godot suite
  and the scripted playthrough. CI runs the same on every pull request.
- You played the changed area the way the [verify skill](.claude/skills/verify/SKILL.md)
  describes and kept the screenshots.
- The QA tester found no blocker (below).
- If the current goal changed, the handoff at the top of PRODUCTION.md says so.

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

New art must match Kiana and the existing tiles in pixel resolution, sprite size, palette,
outlines, shading and proportions, and is drawn from the existing sprites. Mixed fidelity is the most visible flaw a pixel-art game can have, so nothing
placeholder, higher-resolution or off-style ships. The measured reference, the review steps and
the only approved exception (element magic effects) are in
[game/ART.md](game/ART.md#style-rule-lead-designer-binding). The Lead Designer can waive the rule
for a task. `game/tools/qa/art_lint.py` checks the measurable part (alpha, palette, size); the
side-by-side look still needs an eye.

Don't use PixelLab or any other image generator (Lead Designer, 2026-12-21). New effects, character
animations and enemy animations are drawn with the Lead Designer's Elemental Mayhem builder
([game/tools/vfx/elemental_mayhem](game/tools/vfx/elemental_mayhem/README.md)). Steps: the
[vfx skill](.claude/skills/vfx/SKILL.md) for effects, the
[pixel-art skill](.claude/skills/pixel-art/SKILL.md) for everything else.

## QA gate (Lead Designer, binding)

Two independent checks stand between a change and `main`:

1. **CI** (`.github/workflows/qa.yml`) runs `scripts/check.sh` and the web export checks on every
   push to a pull request. It is the required check: don't merge while it is red.
2. **The QA tester** ([definition](.claude/agents/qa-tester.md)) plays the change before the pull
   request opens and judges what CI can't: feel, controls, visuals, world logic. Claude runs it
   as the `qa-tester` subagent; Codex gives the same file to its QA role. Put its report in the
   pull request. Run it again only if game code, scenes or art changed after its report.

A blocker from either stops the merge: fix it and run that check again. Fix or explain each major
issue in the pull request; minor ones may stay as notes. The tester only reads, runs and plays,
so its findings are fixed by whoever owns the change. When you add a test suite, register it in
`game/tools/qa/run_suites.py` (an unregistered suite fails the run).

## Boundaries

- Work on a branch and open a pull request. Merging to `main`, deploying the web build
  (`game/tools/deploy_web.sh`, which publishes to GitHub Pages), and anything else public need the Lead Designer's OK.
- The tests, `game/tools/qa/`, `scripts/check.sh` and `.github/` decide what passes. Don't change
  them to make a failure go away; if one looks wrong, say so in the pull request.
- Keep old saves loading: a new field in `GameState.to_dict()` needs a default in `from_dict()`.

## Codex

Codex also runs the studio roles in [.codex/STUDIO.md](.codex/STUDIO.md) (staffing, tickets and the
resource log). Claude works through Project threads instead and doesn't use that file.
