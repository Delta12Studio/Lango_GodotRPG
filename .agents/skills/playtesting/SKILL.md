---
name: playtesting
description: "Run isolated Strive Godot tests and verify playable routes, logs and visual evidence."
---

The full procedure is the verify skill (.claude/skills/verify/SKILL.md); this is the short form.

Run every suite with isolated profiles from the repo root:

    bash scripts/check.sh                                       # Linux, cloud, CI
    python game/tools/qa/run_suites.py --godot GODOT_EXE --out OUT_DIR   # Windows, any OS

`--only interiors,save` narrows it while iterating. A suite passes on exit code 0, its exact
`... TEST PASS` line and no error, warning or leak lines; read its test.log when it doesn't.
Then play the changed route with key and pad input, including the return trip and a reload,
look at the screenshots with Kiana visible at 480x270, and report untested devices or targets.
The older `.agents/skills/playtesting/scripts/check.py` helper still works for the five headless suites it knows.
