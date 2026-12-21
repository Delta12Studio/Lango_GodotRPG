# The Legend of Kiana

[AGENTS.md](AGENTS.md) is the handbook for every agent here: the Lead Designer, where decisions
live, what "done" means, the art rule, the QA gate and the boundaries. Read it first.

For Claude in particular:

- While the combat sandbox is on (`kiana/sandbox_mode=true` in `game/project.godot`), build, test
  and review only Willowbrook and the training ground, and never delete out-of-scope content
  (AGENTS.md "Combat sandbox mode"). `scripts/check.sh` and the `qa-tester` follow that scope.

- Check a change with `bash scripts/check.sh` (`--quick` while iterating) and play it with the
  [verify skill](.claude/skills/verify/SKILL.md). Put the summary and screenshots in the PR.
- Run the `qa-tester` subagent once before opening a pull request, and put its report in the
  PR description. Run it again only if game code, scenes or art changed after that report.
- Ask the `world-logic` subagent to review new or changed puzzles, secrets and routes.
- New art follows [game/ART.md](game/ART.md#style-rule-lead-designer-binding) and is drawn with the
  Elemental Mayhem builder, never PixelLab: the [vfx skill](.claude/skills/vfx/SKILL.md) for effects,
  the [pixel-art skill](.claude/skills/pixel-art/SKILL.md) for characters, enemies and other art.
- Pull requests are reviewed against [REVIEW.md](REVIEW.md).
