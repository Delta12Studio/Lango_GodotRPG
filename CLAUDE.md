# The Legend of Kiana

Follow [AGENTS.md](AGENTS.md): it is the project's agent handbook and applies to Claude too.

## Combat sandbox mode (Lead Designer, binding while on)

While `kiana/sandbox_mode=true` in `game/project.godot`, tasks and the `qa-tester` only check
Willowbrook and the training ground and skip world, dungeon and progression checks. Never
delete out-of-scope content. Details: [AGENTS.md](AGENTS.md#combat-sandbox-mode-lead-designer-binding-while-it-is-on).

## QA gate (Lead Designer, binding)

Before opening a pull request, and again before merging one, run the `qa-tester` subagent
([definition](.claude/agents/qa-tester.md)) on the change and put its report in the pull
request. Do not merge while it reports a blocker. Details: [AGENTS.md](AGENTS.md#qa-gate-lead-designer-binding).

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
