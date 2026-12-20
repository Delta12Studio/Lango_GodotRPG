#!/usr/bin/env python3
"""Art lint for The Legend of Kiana: the measurable half of the art style rule (game/ART.md).

    python3 game/tools/qa/art_lint.py [--base origin/main] [--all] [files...]

Checks every PNG under game/assets that was added or changed against the base revision
(or the files given, or every asset with --all):
  - no partial alpha: every pixel is fully opaque or fully transparent
  - a limited palette: at most MAX_COLOURS distinct colours (Kiana uses about 40)
  - no high-resolution sprites: characters, items and props fit in MAX_SPRITE px
Style, proportions, outlines and shading still need a person's eye (side by side with Kiana).
Exit 1 when a file breaks a rule; each line names the file and the rule.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image

MAX_COLOURS = 128
MAX_SPRITE = 128
# Lead Designer exceptions (game/ART.md "Element magic effects"): pixelfx originals and the
# designer's spell atlases keep their glow and soft edges.
EXEMPT_PREFIXES = ("game/assets/vfx/pixelfx/", "game/assets/vfx/mayhem/")
SPRITE_DIRS = ("game/assets/characters/", "game/assets/items/", "game/assets/props/")
# Known art debt: images that broke these rules before the lint existed (2026-12-18). They are
# reported as WARN, not failures, so a small fix to one of them isn't blocked. Remove an entry
# once the image is redrawn to the rule. Listed in game/ART.md "Known art debt".
KNOWN_DEBT = {
    "game/assets/props/brazier_unlit.png", "game/assets/props/secrets/well_light.png",
    "game/assets/props/temple/sun_receiver_glow.png", "game/assets/tiles/pixellab/dungeon_sandstone.png",
    "game/assets/ui/icons/lantern.png", "game/assets/ui/touch_button.png",
    "game/assets/ui/touch_button_pressed.png", "game/assets/ui/touch_stick_base.png",
    "game/assets/ui/touch_stick_knob.png", "game/assets/vfx/kiana/charge-glow/sheet.png",
    "game/assets/vfx/kiana/kiana-slash/sheet.png", "game/assets/vfx/kiana/kiana-spin/sheet.png",
    "game/assets/vfx/kiana/sword-wave/sheet.png", "game/assets/vfx/particles/glow3.png",
    "game/assets/vfx/particles/glow5.png", "game/assets/vfx/particles/petal.png",
    "game/assets/vfx/particles/puff.png", "game/assets/vfx/particles/rain.png",
    "game/assets/vfx/particles/snow.png", "game/assets/vfx/particles/splash.png",
}


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def changed_files(base):
    found = git("merge-base", "HEAD", base)
    merge_base = found.stdout.strip()
    if found.returncode != 0:
        print(f"ART LINT WARN: base {base} not found (shallow clone?), checking the last commit only")
        merge_base = "HEAD~1"
    elif merge_base == git("rev-parse", "HEAD").stdout.strip():
        merge_base = "HEAD~1"   # on the base branch itself: check the last commit
    if git("rev-parse", "--verify", "--quiet", merge_base).returncode != 0:
        print("ART LINT WARN: no earlier commit to compare with, checking every image")
        return [str(p) for p in Path("game/assets").rglob("*.png")]
    out = git("diff", "--name-only", "--diff-filter=AMR", merge_base, "--").stdout.split()
    untracked = git("ls-files", "--others", "--exclude-standard").stdout.split()
    return sorted(set(out + untracked))


def check(path):
    problems = []
    im = Image.open(path).convert("RGBA")
    alpha = im.getchannel("A").histogram()
    partial = sum(alpha[1:255])
    if partial:
        problems.append(f"{partial} pixels with partial alpha (only 0 or 255 allowed)")
    colours = im.getcolors(1 << 24)
    opaque = len({c[:3] for n, c in colours if c[3] == 255})
    if opaque > MAX_COLOURS:
        problems.append(f"{opaque} colours (limit {MAX_COLOURS}; Kiana uses about 40)")
    if path.startswith(SPRITE_DIRS) and max(im.size) > MAX_SPRITE:
        problems.append(f"{im.size[0]}x{im.size[1]} px sprite (limit {MAX_SPRITE}; characters are 48x48, bosses about 80)")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--all", action="store_true", help="check every asset, not just changed ones")
    ap.add_argument("files", nargs="*")
    args = ap.parse_args()
    given = [os.path.abspath(f) for f in args.files]
    root = str(Path(__file__).resolve().parents[3])
    if not root or not Path(root, "game/project.godot").is_file():
        ap.error("run inside the Legend of Kiana repository")
    os.chdir(root)
    if args.files:
        files = [Path(os.path.relpath(f, root)).as_posix() for f in given]
    elif args.all:
        files = [str(p) for p in Path("game/assets").rglob("*.png")]
    else:
        files = changed_files(args.base)
    files = [f for f in files if f.startswith("game/assets/") and f.endswith(".png")
             and not f.startswith(EXEMPT_PREFIXES) and Path(f).is_file()]
    bad = 0
    for f in files:
        for p in check(f):
            if f in KNOWN_DEBT:
                print(f"ART LINT WARN {f}: {p} (known art debt)")
            else:
                print(f"ART LINT {f}: {p}")
                bad += 1
    print(f"ART LINT {'PASS' if not bad else 'FAIL'}: {len(files)} image(s) checked, {bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
