#!/usr/bin/env python3
"""Import the fury-survivors enemy remakes from PixelLab character ZIPs.

    python3 tools/import_fury_enemies.py <unzipped_dir> <name> [--colors 48]

<unzipped_dir> is a PixelLab character download (…/download, unzipped): it holds
<state>/rotations/<dir>.png and <state>/animations/<action>/<dir>/frame_NNN.png.
Writes assets/characters/enemies/fury/<name>/ in the layout
tools/build_sprite_frames.gd reads:

    rotations/<dir>.png
    animations/<action>/<dir>/frame_NNN.png

Only the four cardinal directions are kept. West is mirrored from east when
PixelLab did not draw it. All frames of one character are reduced together to
one shared palette of at most --colors colours (Kiana uses about 40), with no
dithering and alpha forced to 0 or 255 (ART.md: no partial alpha).

The source art is original PixelLab work made with Kiana v2 as the style
reference; the designs are adapted from fury-survivors (MIT, see CREDITS.md).
"""
import argparse
import glob
import os
import shutil

from PIL import Image

DIRS = ["south", "east", "north", "west"]
ROOT = os.path.join(os.path.dirname(__file__), "..", "assets", "characters", "enemies", "fury")


def solid(im: Image.Image) -> Image.Image:
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255) if a >= 128 else (0, 0, 0, 0)
    return im


OWN: set = set()   # colours of the character's own rotations


def no_red_spark(im: Image.Image) -> Image.Image:
    """PixelLab's hit clips sometimes paint a red impact spark; the game draws its own.
    Removes strong reds that are not near any colour of the character itself."""
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and r > 150 and g < 100 and b < 100 and \
                    min(abs(r - o[0]) + abs(g - o[1]) + abs(b - o[2]) for o in OWN) > 60:
                px[x, y] = (0, 0, 0, 0)
    return im


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("name")
    ap.add_argument("--colors", type=int, default=48)
    args = ap.parse_args()

    state = sorted(glob.glob(os.path.join(args.src, "*", "rotations")))[0].rsplit(os.sep, 1)[0]
    frames: dict[str, Image.Image] = {}
    for d in DIRS:
        p = os.path.join(state, "rotations", d + ".png")
        if os.path.exists(p):
            frames[f"rotations/{d}.png"] = solid(Image.open(p))
            OWN.update(c[:3] for c in frames[f"rotations/{d}.png"].getdata() if c[3])
    # "<action>2" is a redo of some directions of <action>: it replaces them
    adirs = sorted(glob.glob(os.path.join(state, "animations", "*")), key=lambda a: a.endswith("2"))
    for adir in adirs:
        action = os.path.basename(adir)
        redo = action.endswith("2")
        action = action.rstrip("2")
        for d in DIRS:
            files = sorted(glob.glob(os.path.join(adir, d, "frame_*.png")))
            if redo and files:
                for k in [k for k in frames if k.startswith(f"animations/{action}/{d}/")]:
                    del frames[k]
            for f in files:
                im = solid(Image.open(f))
                if action == "hit":
                    im = no_red_spark(im)
                frames[f"animations/{action}/{d}/{os.path.basename(f)}"] = im
        # west = mirrored east where PixelLab drew no west
        if not glob.glob(os.path.join(adir, "west", "*.png")) and glob.glob(os.path.join(adir, "east", "*.png")):
            for k in [k for k in frames if k.startswith(f"animations/{action}/west/")]:
                del frames[k]
            for f in sorted(glob.glob(os.path.join(adir, "east", "frame_*.png"))):
                frames[f"animations/{action}/west/{os.path.basename(f)}"] = \
                    frames[f"animations/{action}/east/{os.path.basename(f)}"].transpose(Image.FLIP_LEFT_RIGHT)

    # one shared palette for the whole character
    tiles = list(frames.values())
    w = max(t.width for t in tiles)
    sheet = Image.new("RGB", (w, sum(t.height for t in tiles)), (0, 0, 0))
    y = 0
    for t in tiles:
        sheet.paste(t.convert("RGB"), (0, y), t)
        y += t.height
    opaque = [p for t in tiles for p in t.get_flattened_data() if p[3] == 255]
    pal_src = Image.new("RGB", (len(opaque), 1))
    pal_src.putdata([p[:3] for p in opaque])
    pal = pal_src.quantize(colors=args.colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)

    out = os.path.join(ROOT, args.name)
    if os.path.isdir(out):
        for sub in ("rotations", "animations"):
            shutil.rmtree(os.path.join(out, sub), ignore_errors=True)
    for rel, im in frames.items():
        q = im.convert("RGB").quantize(palette=pal, dither=Image.Dither.NONE).convert("RGBA")
        q.putalpha(im.getchannel("A"))
        dst = os.path.join(out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        q.save(dst)
    print(f"{args.name}: {len(frames)} frames, palette {args.colors}")


if __name__ == "__main__":
    main()
