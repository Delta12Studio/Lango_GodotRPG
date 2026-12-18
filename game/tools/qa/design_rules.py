#!/usr/bin/env python3
"""Design-rule check for The Legend of Kiana: the Lead Designer's decisions (DECISIONS.md)
that can be checked by reading files. Run from the repository root:

    python3 game/tools/qa/design_rules.py

Each failure names the decision it breaks. Rules that need judgment (a reason to exist,
hints, ramps) stay with the world-logic reviewer (.claude/agents/world-logic.md).
"""
import re
import sys
from pathlib import Path

LEVELS = Path("game/scenes/levels")
# Scenes that are dungeons: the only places an eye-switch may appear.
DUNGEONS = {"dungeon.tscn", "sunscar_temple.tscn", "sunscar_grotto.tscn"}
# Open exceptions, each with its reason. Remove an entry when the Lead Designer decides it.
EYE_EXCEPTIONS = {
    "desert.tscn": "pending a Lead Designer decision: the two Sunscar sun eyes predate the "
                   "2026-12-17 eye-switch decision, and the desert waits for a later pass",
}
PUZZLE_SCRIPTS = [Path("game/scripts/props"), Path("game/scripts/objects")]
# A line that mentions a spell only to exclude it carries "# design-rules: ok (<why>)".
# Combat-only scripts that may talk about magic (training ground, practice dummy).
SPELL_OK = {"combat_trials.gd", "practice_post.gd"}
SPELL = re.compile(r"\b(magic|spell|ElementMagic|element_magic|release_ward|forest_offering|"
                   r"bloom_plot|frost_crossing|healing_bloom|fire_breath|ice_spikes|divine_shield)\b", re.I)


def code_lines(path):
    for n, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        code = line.split("#", 1)[0]
        if code.strip() and "design-rules: ok" not in line:
            yield n, code


def main():
    problems = []
    for scene in sorted(LEVELS.glob("*.tscn")):
        if scene.name in DUNGEONS or scene.name in EYE_EXCEPTIONS:
            continue
        if "eye_target" in scene.read_text(errors="replace"):
            problems.append(f"{scene}: has an eye-switch outside a dungeon "
                            "(decision: eye-switches appear only inside dungeons)")
    for folder in PUZZLE_SCRIPTS:
        for script in sorted(folder.glob("*.gd")):
            if script.name in SPELL_OK:
                continue
            for n, code in code_lines(script):
                if SPELL.search(code):
                    problems.append(f"{script}:{n}: a puzzle or world object refers to spells "
                                    "(decision: spells are combat-only)")
    for p in problems:
        print("DESIGN RULE", p)
    print(f"DESIGN RULES {'PASS' if not problems else 'FAIL'}: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
