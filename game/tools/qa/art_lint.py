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
import subprocess
import sys
from pathlib import Path

from PIL import Image

MAX_COLOURS = 128
MAX_SPRITE = 128
# Lead Designer exceptions (game/ART.md "Element magic effects"): pixelfx originals keep their glow.
EXEMPT_PREFIXES = ("game/assets/vfx/pixelfx/",)
SPRITE_DIRS = ("game/assets/characters/", "game/assets/items/", "game/assets/props/")


def changed_files(base):
    try:
        merge_base = subprocess.run(["git", "merge-base", "HEAD", base], capture_output=True,
                                    text=True, check=True).stdout.strip()
    except subprocess.CalledProcessError:
        merge_base = "HEAD~1"
    if merge_base == subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                                    text=True).stdout.strip():
        merge_base = "HEAD~1"   # on the base branch itself: check the last commit
    out = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AMR", merge_base, "--"],
                         capture_output=True, text=True).stdout.split()
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"],
                               capture_output=True, text=True).stdout.split()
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
    if args.files:
        files = args.files
    elif args.all:
        files = [str(p) for p in Path("game/assets").rglob("*.png")]
    else:
        files = changed_files(args.base)
    files = [f for f in files if f.startswith("game/assets/") and f.endswith(".png")
             and not f.startswith(EXEMPT_PREFIXES) and Path(f).is_file()]
    bad = 0
    for f in files:
        for p in check(f):
            print(f"ART LINT {f}: {p}")
            bad += 1
    print(f"ART LINT {'PASS' if not bad else 'FAIL'}: {len(files)} image(s) checked, {bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
