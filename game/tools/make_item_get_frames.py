#!/usr/bin/env python3
"""Kiana's "item get" pose (both hands raised over her head) from the PixelLab download.

    python3 tools/make_item_get_frames.py

Source: assets/characters/kiana/src/item_get/frame_00{0,2,3}.png, PixelLab v3 animation
group cfff3965-bd29-4648-a137-7f6e3adc8c60 on Kiana v2 (68x92 canvas). The model drew her
sword raised in her right hand; the blade is erased here so her hands are free for the
item that ItemGet draws above her head. Output: animations/item_get/south/frame_NNN.png,
48x80 with her feet on the same row as her 48x48 frames (the game lifts the sprite 16 px
while this animation plays, Kiana.ITEM_GET_OFFSET).
"""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
KIANA = os.path.join(HERE, "..", "assets", "characters", "kiana")
SRC = os.path.join(KIANA, "src", "item_get")
OUT = os.path.join(KIANA, "animations", "item_get", "south")
# (source frame, blade rect to clear (x0, y0, x1, y1), rect where light blade pixels become outline)
FRAMES = [
    ("frame_000.png", None, None),
    ("frame_002.png", (45, 0, 52, 27), (43, 26, 52, 30)),
    ("frame_003.png", (40, 0, 46, 25), (38, 24, 47, 28)),
]
CROP = (10, -2, 58, 78)   # Kiana's 48x48 canvas sits at (10, 30) in the 68x92 source
OUTLINE = (34, 20, 30, 255)


def light(p):
    r, g, b, a = p
    return a > 0 and min(r, g, b) > 150 and max(r, g, b) - min(r, g, b) < 60


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT, f))
    for i, (name, clear, fix) in enumerate(FRAMES):
        im = Image.open(os.path.join(SRC, name)).convert("RGBA")
        px = im.load()
        if clear:
            for y in range(clear[1], clear[3]):
                for x in range(clear[0], clear[2]):
                    px[x, y] = (0, 0, 0, 0)
        if fix:
            for y in range(fix[1], fix[3]):
                for x in range(fix[0], fix[2]):
                    if light(px[x, y]):
                        px[x, y] = OUTLINE
        out = Image.new("RGBA", (48, 80))
        out.alpha_composite(im.crop((CROP[0], max(CROP[1], 0), CROP[2], CROP[3])), (0, max(-CROP[1], 0)))
        out.save(os.path.join(OUT, "frame_%03d.png" % i))
    print("item_get frames:", len(FRAMES))


if __name__ == "__main__":
    main()
