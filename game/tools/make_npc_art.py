#!/usr/bin/env python3
"""Install the redrawn villagers (Dec 2026 proportions pass) from PixelLab downloads.

    python3 tools/make_npc_art.py <download dir>

<download dir>/<npc>/ is the unzipped `/mcp/characters/<id>/download` of each villager
(Idle/rotations/<dir>.png, Idle/animations/idle/south/frame_NNN.png). Writes
assets/characters/npcs/<npc>/rotations/{south,east,north,west}.png and
animations/idle/south/frame_NNN.png on a 48x48 canvas with the feet on the bottom row,
like Kiana's frames. Smaller sprites (Tobi, 36 px) are padded, never scaled.
Existing east/west profiles for Pip and Hilda are hand-finished. Remove a
profile first if you intend to replace it from the download.
PixelLab ids are listed in STUDIO.md.
"""
import os
import sys
from PIL import Image

NPCS = ["pip", "mira", "elder", "bram", "tobi", "hilda"]
DIRS = ["south", "east", "north", "west"]
CANVAS = 48
## Idle frames to keep (some generated frames drift: a different hat size, a new face).
## None = all, [] = no idle loop (the villager stands on its south rotation).
IDLE_FRAMES = {"pip": [0, 1, 2], "elder": [0, 1, 2], "bram": [0, 1, 2], "tobi": []}
ROOT = os.path.join(os.path.dirname(__file__), "..", "assets", "characters", "npcs")


def place(im, ref_box):
    """Keep the south pose's horizontal centre and ground each idle or turn separately."""
    out = Image.new("RGBA", (CANVAS, CANVAS))
    x0, _, x1, _ = ref_box
    dx = (CANVAS - (x1 + x0)) // 2
    bounds = im.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError("Empty villager frame")
    dy = CANVAS - bounds[3]
    out.alpha_composite(im, (dx, dy)) if dx >= 0 and dy >= 0 else out.paste(im, (dx, dy), im)
    return out


def match_offset(frame, rot):
    """Where `rot` (the rotation) sits inside a bigger animation frame: best pixel match."""
    fw, fh = frame.size
    rw, rh = rot.size
    best, at = None, (0, 0)
    fa, ra = frame.load(), rot.load()
    box = rot.getbbox()
    pts = [(x, y) for y in range(box[1], box[3]) for x in range(box[0], box[2]) if ra[x, y][3] > 0][::3]
    for oy in range(0, fh - rh + 1):
        for ox in range(0, fw - rw + 1):
            d = 0
            for x, y in pts:
                p, q = fa[x + ox, y + oy], ra[x, y]
                d += abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2]) + abs(p[3] - q[3])
            if best is None or d < best:
                best, at = d, (ox, oy)
    return at


def main(src):
    for npc in NPCS:
        base = os.path.join(src, npc, "Idle")
        south = Image.open(os.path.join(base, "rotations", "south.png")).convert("RGBA")
        ref = south.getbbox()
        out = os.path.join(ROOT, npc)
        os.makedirs(os.path.join(out, "rotations"), exist_ok=True)
        for d in DIRS:
            target = os.path.join(out, "rotations", d + ".png")
            if npc in ("pip", "hilda") and d in ("east", "west") and os.path.isfile(target):
                continue
            im = Image.open(os.path.join(base, "rotations", d + ".png")).convert("RGBA")
            place(im, ref).save(target)
        idle = os.path.join(base, "animations", "idle", "south")
        dst = os.path.join(out, "animations", "idle", "south")
        if os.path.isdir(idle):
            for f in os.listdir(dst) if os.path.isdir(dst) else []:
                if f.endswith(".png"):
                    os.remove(os.path.join(dst, f))
            os.makedirs(dst, exist_ok=True)
            frames = sorted(f for f in os.listdir(idle) if f.endswith(".png"))
            keep = IDLE_FRAMES.get(npc)
            if keep is not None:
                frames = [frames[i] for i in keep]
            if not frames:
                continue
            ox, oy = match_offset(Image.open(os.path.join(idle, frames[0])).convert("RGBA"), south)
            for i, f in enumerate(frames):
                im = Image.open(os.path.join(idle, f)).convert("RGBA")
                im = im.crop((ox, oy, ox + south.width, oy + south.height))
                place(im, ref).save(os.path.join(dst, "frame_%03d.png" % i))
        print(npc, "ok", ref)


if __name__ == "__main__":
    main(sys.argv[1])
