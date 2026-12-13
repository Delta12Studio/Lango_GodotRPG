#!/usr/bin/env python3
"""Builds the charged spin attack visual from pixelfx "spin-slash" (MIT, see assets/vfx/pixelfx/LICENSE).

    python3 game/tools/make_spin_from_pixelfx.py
    -> game/assets/vfx/pixelfx/spin-slash-kiana/sheet.png + sheet.json

The spin's damage area stays the kiana-spin sheet (ring 64x40 px around her, 10 frames at 30 fps,
frames 0-5 active). This tool fits the pixelfx ring onto that same ellipse so what you see lines up
with what hits:
  * every output pixel is copied from one source pixel (no blur, no runtime fractional scaling),
    mapping the pixelfx ring's mid-line onto the hit ring's mid-line;
  * mirrored vertically so it sweeps clockwise from east like the hitbox;
  * 10 frames picked from the 25 so the sweep, full ring and fade match the hit frames;
  * recoloured by brightness to Kiana's blue-white palette (the orange sparks turn blue).
"""
import json
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "assets", "vfx", "pixelfx", "spin-slash")
DST = os.path.join(HERE, "..", "assets", "vfx", "pixelfx", "spin-slash-kiana")

import math
# Source ring (pixelfx spin-slash, fitted on the bright pixels of its full-ring frames 6-7):
# centre in frame pixels, major-axis tilt, and the radii of the ring's bright mid-line.
SRC_CENTER = (107.33, 68.47)
SRC_TILT = math.radians(174.16 - 180.0)   # major axis ~6 deg off horizontal
SRC_MID = (44.2, 13.2)
# Target = kiana-spin: frame 140x100, pivot at Kiana's feet (70, 62), ring centred 12 px above the feet,
# outer radii 64x40, band 20% thick -> mid-line at ~0.9 of the outer radii.
W, H = 140, 100
PIVOT = (70, 62)
CENTER = (PIVOT[0], PIVOT[1] - 12)
DST_MID = (64 * 0.9, 40 * 0.9)
# hit frame i (kiana-spin) shows source frame PICK[i]
# (source head angle after mirroring: 2 -> ~180 deg, 4 -> ~300 deg, 6+ full ring; hit: 140, 300, full)
PICK = [2, 4, 6, 7, 8, 9, 11, 14, 17, 20]
GLOW_CUT = 110   # drop the faintest glow: stretched 2.7x vertically it reads as haze

RAMP = [  # brightness -> palette (matches tools/make_kiana_vfx.py)
    (0.00, (52, 98, 214)),
    (0.35, (86, 160, 255)),
    (0.55, (150, 214, 255)),
    (0.75, (214, 240, 255)),
    (0.90, (255, 255, 255)),
]


def recolor(r, g, b):
    lum = (0.3 * r + 0.55 * g + 0.15 * b) / 255.0
    if r > 180 and g < 140:          # orange sparks -> bright blue
        lum = 0.6
    col = RAMP[0][1]
    for t, c in RAMP:
        if lum >= t:
            col = c
    return col


def main():
    meta = json.load(open(os.path.join(SRC, "sheet.json")))
    sheet = Image.open(os.path.join(SRC, "sheet.png")).convert("RGBA")
    ca, sa = math.cos(SRC_TILT), math.sin(SRC_TILT)
    frames = []
    for i in PICK:
        fr = meta["frames"][i]["frame"]
        src = sheet.crop((fr["x"], fr["y"], fr["x"] + fr["w"], fr["y"] + fr["h"]))
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for y in range(H):
            for x in range(W):
                # target pixel in ring units (mid-line = 1), mirrored so it sweeps clockwise
                nu = (x + 0.5 - CENTER[0]) / DST_MID[0]
                nv = -(y + 0.5 - CENTER[1]) / DST_MID[1]
                # back into the tilted source ellipse
                du, dv = nu * SRC_MID[0], nv * SRC_MID[1]
                px = int(SRC_CENTER[0] + du * ca - dv * sa)
                py = int(SRC_CENTER[1] + du * sa + dv * ca)
                if 0 <= px < src.width and 0 <= py < src.height:
                    r, g, b, a = src.getpixel((px, py))
                    if a > GLOW_CUT:
                        out.putpixel((x, y), recolor(r, g, b) + (a,))
        frames.append(out)
    cols = 5
    rows = (len(frames) + cols - 1) // cols
    big = Image.new("RGBA", (W * cols, H * rows), (0, 0, 0, 0))
    mf = []
    for k, f in enumerate(frames):
        x, y = (k % cols) * W, (k // cols) * H
        big.paste(f, (x, y))
        mf.append({"filename": f"spin-slash-kiana {k}", "frame": {"x": x, "y": y, "w": W, "h": H},
                   "rotated": False, "trimmed": False, "spriteSourceSize": {"x": 0, "y": 0, "w": W, "h": H},
                   "sourceSize": {"w": W, "h": H}, "duration": 33})
    os.makedirs(DST, exist_ok=True)
    big.save(os.path.join(DST, "sheet.png"))
    json.dump({"frames": mf, "meta": {
        "app": "tools/make_spin_from_pixelfx.py (from pixelfx melee/spin-slash, MIT)", "image": "sheet.png",
        "format": "RGBA8888", "size": {"w": big.width, "h": big.height}, "scale": "1",
        "pixelfx": {"id": "melee/spin-slash (kiana fit)", "name": "Spin slash (Kiana)", "fps": 30, "loop": False,
                    "frames": len(frames), "frameSize": [W, H], "pivot": list(PIVOT), "columns": cols}}},
        open(os.path.join(DST, "sheet.json"), "w"), indent=1)
    print("wrote", DST, len(frames), "frames")


if __name__ == "__main__":
    main()
