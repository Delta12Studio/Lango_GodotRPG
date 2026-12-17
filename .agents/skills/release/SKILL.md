---
name: release
description: "Prepare or verify a local Strive playtest build, desktop launcher or release candidate."
---

Identify the active checkout and the launcher's resolved game path. Check
git status including untracked assets, generated metadata and local changes.
Keep game/.godot, profiles, credentials and exports out of source changes.

Use an isolated profile for Godot 4.8 import and 300 startup frames. Run
affected suites and a route smoke test on the target build. Validate resources
and save/reload on that target. A desktop pass leaves web refresh unverified.
Report build, tested revision or working changes, limitations and verdict.
Keep publication separate and require the user's explicit authorization.
