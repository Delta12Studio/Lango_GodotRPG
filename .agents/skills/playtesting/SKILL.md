---
name: playtesting
description: "Run isolated Strive Godot tests and verify playable routes, logs and visual evidence."
---

Use a temporary profile. On Windows run the bundled Python helper from the
project root with an absolute Godot 4.8 console executable, for example

    python .agents/skills/playtesting/scripts/check.py GODOT_EXE interiors save save_picker

The helper covers selected headless suites and keeps logs in a fresh temporary
directory. Import a fresh project first. For screenshot suites such as village
or secrets, use a renderer and pass a writable output directory after --.
Inspect the actual images with Kiana visible at 480×270.

Check the exact pass message, exit code and full output for failures, script
errors or leaks. Follow the player's route using inputs, including the return
trip and reload when relevant. Report untested devices or build targets.
