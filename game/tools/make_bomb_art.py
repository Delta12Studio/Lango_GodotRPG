#!/usr/bin/env python3
"""Draws the placed bomb, its fuse spark and the bomb's explosion sheet.

    python3 game/tools/make_bomb_art.py
    -> game/assets/items/bomb_placed.png     20 x 22 lit bomb (about 1.8x the old 11 x 12 one)
    -> game/assets/items/bomb_spark.png      4 frames of 7 x 7, the burning fuse tip
    -> game/assets/vfx/pixelfx/bomb-explosion/sheet.png + sheet.json
       pixelfx "small-explosion" (MIT, see assets/vfx/pixelfx/LICENSE) at 0.75 size, i.e. 1.5x the
       0.5 size the old bomb used, so the blast grows with the bomb. Downscaled here, once,
       with area averaging, instead of fractional nearest scaling in game.

The bomb's damage ellipse (scripts/items/bomb.gd BLAST) is sized to this sheet's fireball
while the hitbox is live (the first ~8 frames at the bomb's playback speed).
"""
import json
import math
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(HERE, "..")
ITEMS = os.path.join(GAME, "assets", "items")
SRC = os.path.join(GAME, "assets", "vfx", "pixelfx", "small-explosion")
DST = os.path.join(GAME, "assets", "vfx", "pixelfx", "bomb-explosion")
SCALE = 0.75
KEEP_FRAMES = 120    # the rest is faint smoke

INK = (20, 16, 42, 255)          # UI outline colour (tools/make_ui_art.py)
BODY = [(34, 36, 66, 255), (46, 50, 92, 255), (64, 72, 140, 255), (96, 108, 190, 255), (150, 164, 232, 255)]
CAP_LO, CAP, CAP_HI = (96, 96, 118, 255), (150, 150, 170, 255), (206, 206, 222, 255)
FUSE, FUSE_HI = (110, 58, 36, 255), (170, 98, 52, 255)
WHITE = (255, 255, 255, 255)


def bomb():
    w, h = 20, 22
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cx, cy, r = 9.5, 13.0, 8.0
    # sphere, lit from the top left
    for y in range(h):
        for x in range(w):
            dx, dy = (x + 0.5 - cx) / r, (y + 0.5 - cy) / r
            d2 = dx * dx + dy * dy
            if d2 <= 1.0:
                z = math.sqrt(1 - d2)
                lum = max(0.0, (-dx * 0.55 - dy * 0.6 + z * 0.6))
                k = min(len(BODY) - 2, int(lum * 3.2))
                img.putpixel((x, y), BODY[k])
    # glint
    for p in [(6, 8), (7, 8), (6, 9)]:
        img.putpixel(p, BODY[4])
    img.putpixel((6, 8), WHITE)
    # metal cap on top
    for x in range(7, 13):
        for y in range(3, 6):
            img.putpixel((x, y), CAP_HI if x == 8 else CAP_LO if x >= 11 else CAP)
    # outline (1 px ink around the shape)
    out = img.copy()
    for y in range(h):
        for x in range(w):
            if img.getpixel((x, y))[3] == 0 and any(
                    0 <= x + a < w and 0 <= y + b < h and img.getpixel((x + a, y + b))[3] > 0
                    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.putpixel((x, y), INK)
    # fuse: curls up and right from the cap (its tip is where the spark sits: x 15, y 0)
    for (x, y), c in zip([(11, 2), (12, 1), (13, 1), (14, 0)], [FUSE, FUSE_HI, FUSE, FUSE_HI]):
        out.putpixel((x, y), c)
    return out


SPARK_FRAMES = [
    # 7x7, centre (3, 3): . none, y yellow, o orange, w white, r red
    ["...y...", "..oyo..", ".oywyo.", "yywwwyy", ".oywyo.", "..oyo..", "...y..."],
    [".y...o.", "..y.o..", "...wy..", "..wwwo.", "..ow...", ".o...y.", "y......"],
    ["...o...", "...y...", ".r.y.r.", "oyywyyo", "...y...", ".r.y...", "...o..."],
    ["o.....y", ".y...o.", "..ywo..", "...ww..", "..oyy..", ".y...r.", "......."],
]
SPARK_PAL = {"y": (255, 214, 92, 255), "o": (255, 140, 60, 255), "w": WHITE, "r": (255, 77, 60, 255)}


def spark_strip():
    img = Image.new("RGBA", (7 * len(SPARK_FRAMES), 7), (0, 0, 0, 0))
    for k, rows in enumerate(SPARK_FRAMES):
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c in SPARK_PAL:
                    img.putpixel((k * 7 + x, y), SPARK_PAL[c])
    return img


def explosion():
    meta = json.load(open(os.path.join(SRC, "sheet.json")))
    px = meta["meta"]["pixelfx"]
    frames = meta["frames"]
    frames = list(frames.values()) if isinstance(frames, dict) else frames
    sheet = Image.open(os.path.join(SRC, "sheet.png")).convert("RGBA")
    fw, fh = px["frameSize"]
    W, H = round(fw * SCALE), round(fh * SCALE)
    pivot = [round(px["pivot"][0] * SCALE), round(px["pivot"][1] * SCALE)]
    cols = 12
    n = min(KEEP_FRAMES, len(frames))
    rows = (n + cols - 1) // cols
    big = Image.new("RGBA", (W * cols, H * rows), (0, 0, 0, 0))
    mf = []
    for k in range(n):
        r = frames[k]["frame"]
        f = sheet.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
        f = f.resize((W, H), Image.Resampling.BOX)
        # keep alpha crisp: pixel art edges, no half-transparent fringe from the averaging
        a = f.getchannel("A").point(lambda v: 0 if v < 40 else v)
        f.putalpha(a)
        x, y = (k % cols) * W, (k // cols) * H
        big.paste(f, (x, y))
        mf.append({"filename": f"bomb-explosion {k}", "frame": {"x": x, "y": y, "w": W, "h": H},
                   "rotated": False, "trimmed": False, "spriteSourceSize": {"x": 0, "y": 0, "w": W, "h": H},
                   "sourceSize": {"w": W, "h": H}, "duration": 33})
    os.makedirs(DST, exist_ok=True)
    big.save(os.path.join(DST, "sheet.png"))
    json.dump({"frames": mf, "meta": {
        "app": "tools/make_bomb_art.py (pixelfx explosions/small-explosion at 0.75, MIT)", "image": "sheet.png",
        "format": "RGBA8888", "size": {"w": big.width, "h": big.height}, "scale": "1",
        "pixelfx": {"id": "explosions/small-explosion (bomb, 0.75)", "name": "Bomb explosion", "fps": 30,
                    "loop": False, "frames": n, "frameSize": [W, H], "pivot": pivot, "columns": cols}}},
        open(os.path.join(DST, "sheet.json"), "w"), indent=1)
    return W, H, pivot


if __name__ == "__main__":
    bomb().save(os.path.join(ITEMS, "bomb_placed.png"))
    spark_strip().save(os.path.join(ITEMS, "bomb_spark.png"))
    print("explosion", explosion())
