#!/usr/bin/env python3
"""Builds the charged spin attack visual from pixelfx "spin-slash" (MIT, see assets/vfx/pixelfx/LICENSE).

    python3 game/tools/make_spin_from_pixelfx.py
    -> game/assets/vfx/pixelfx/spin-slash-kiana/sheet.png + sheet.json   (what you see)
    -> game/assets/vfx/kiana/spin-hit-kiana/sheet.png + sheet.json      (what hits)

The ring keeps the size of the old kiana-spin hit ring (mid-line ~58x36 px around her, 10 frames
at 30 fps). The canvas is big enough that no part of the ring or its sparks is cut off.
The damage sheet is traced from the visual itself: for every 3 degree slice of a hit frame
(frames 0-5) it covers everything from Kiana (the ring's centre) out to the outer edge of the drawn
slash there, so the swept area is a filled disc: enemies hugging her get hit as well as anything the
visible ring touches. Stray sparks outside the band don't count.
The pixelfx ring is fitted like this:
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
HIT_DST = os.path.join(HERE, "..", "assets", "vfx", "kiana", "spin-hit-kiana")
HIT_FRAMES = 6        # frames 0-5 deal damage, 6-9 are the fade
BIN_DEG = 3

import math
# Source ring (pixelfx spin-slash, fitted on the bright pixels of its full-ring frames 6-7):
# centre in frame pixels, major-axis tilt, and the radii of the ring's bright mid-line.
SRC_CENTER = (107.33, 68.47)
SRC_TILT = math.radians(174.16 - 180.0)   # major axis ~6 deg off horizontal
SRC_MID = (44.2, 13.2)
# Target: pivot at Kiana's feet, ring centred 12 px above the feet, mid-line at 0.9 of 64x40
# (the old kiana-spin ring). Canvas 192x128 so nothing is clipped.
W, H = 192, 128
PIVOT = (96, 76)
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
    save_sheet(frames, DST, "spin-slash-kiana", "tools/make_spin_from_pixelfx.py (from pixelfx melee/spin-slash, MIT)",
               "melee/spin-slash (kiana fit)", "Spin slash (Kiana)")
    hits = [hit_mask(f) if k < HIT_FRAMES else Image.new("RGBA", (W, H), (0, 0, 0, 0)) for k, f in enumerate(frames)]
    save_sheet(hits, HIT_DST, "spin-hit-kiana", "tools/make_spin_from_pixelfx.py (traced from spin-slash-kiana)",
               "kiana/spin-hit-kiana", "Spin hit area (Kiana)")


def ring_coords(x, y):
    nu = (x + 0.5 - CENTER[0]) / DST_MID[0]
    nv = (y + 0.5 - CENTER[1]) / DST_MID[1]
    return math.hypot(nu, nv), math.degrees(math.atan2(nv, nu)) % 360.0


def hit_mask(vis):
    """Filled sector under the drawn ring: per angular slice the slash has reached, from the
    centre (Kiana) out to the outer edge of its solid pixels (90th percentile, so lone sparks
    don't stretch it). Once the ring is complete this is a full filled disc."""
    nb = 360 // BIN_DEG
    rs = [[] for _ in range(nb)]
    for y in range(H):
        for x in range(W):
            if vis.getpixel((x, y))[3] >= 128:
                r, a = ring_coords(x, y)
                rs[int(a // BIN_DEG) % nb].append(r)
    band = [None] * nb
    for b, lst in enumerate(rs):
        if len(lst) >= 4:
            lst.sort()
            band[b] = (lst[int(len(lst) * 0.05)], lst[min(len(lst) - 1, int(len(lst) * 0.90))])
    # smooth: each slice takes the median edges of itself and its neighbours (an even band)
    sm = [None] * nb
    for b in range(nb):
        if band[b] is None:
            continue
        near = [band[(b + k) % nb] for k in range(-3, 4) if band[(b + k) % nb] is not None]
        sm[b] = (sorted(n[0] for n in near)[len(near) // 2], sorted(n[1] for n in near)[len(near) // 2])
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for y in range(H):
        for x in range(W):
            r, a = ring_coords(x, y)
            bb = sm[int(a // BIN_DEG) % nb]
            if bb and r <= bb[1]:
                out.putpixel((x, y), (255, 80, 80, 255))
    return out


def save_sheet(frames, dst, name, app, fx_id, title):
    cols = 5
    rows = (len(frames) + cols - 1) // cols
    big = Image.new("RGBA", (W * cols, H * rows), (0, 0, 0, 0))
    mf = []
    for k, f in enumerate(frames):
        x, y = (k % cols) * W, (k // cols) * H
        big.paste(f, (x, y))
        mf.append({"filename": f"{name} {k}", "frame": {"x": x, "y": y, "w": W, "h": H},
                   "rotated": False, "trimmed": False, "spriteSourceSize": {"x": 0, "y": 0, "w": W, "h": H},
                   "sourceSize": {"w": W, "h": H}, "duration": 33})
    os.makedirs(dst, exist_ok=True)
    big.save(os.path.join(dst, "sheet.png"))
    json.dump({"frames": mf, "meta": {
        "app": app, "image": "sheet.png",
        "format": "RGBA8888", "size": {"w": big.width, "h": big.height}, "scale": "1",
        "pixelfx": {"id": fx_id, "name": title, "fps": 30, "loop": False,
                    "frames": len(frames), "frameSize": [W, H], "pivot": list(PIVOT), "columns": cols}}},
        open(os.path.join(dst, "sheet.json"), "w"), indent=1)
    print("wrote", dst, len(frames), "frames")


if __name__ == "__main__":
    main()
