---
name: save-system
description: "Modify or debug Strive checkpoints, slot recovery, migrations and autosave behavior."
---

Trace game/scripts/systems/save_manager.gd and game_state.gd plus title selection.
Distinguish new_game from reset_run and legacy spawn fallbacks. Check provider
registration and persisted node IDs if state crosses area loads.

Preserve a readable previous copy until the temporary payload passes validation.
Keep future versions protected. Use isolated fixtures for primary, damaged,
backup and future data. Test new game, explicit old checkpoints, reload and
autosave off. Run save_test.gd and save_picker_test.gd under game/tools.
Include interiors_test.gd when changing home or area checkpoints.
