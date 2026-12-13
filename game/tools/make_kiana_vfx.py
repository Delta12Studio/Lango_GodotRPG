#!/usr/bin/env python3
"""Draws Kiana-sized sword effects as pixel art sheets in the pixelfx layout.

    python3 game/tools/make_kiana_vfx.py      (writes game/assets/vfx/kiana/<name>/sheet.png + sheet.json)

Every effect faces RIGHT (east). Solid pixels are alpha 255 and fading leftovers stay under alpha 128,
so the "opaque pixels = hit area" rule in the player code sees only the active frames.
Deterministic (fixed random seed): re-running gives the same files.
"""
import json
import math
import os
import random
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "vfx", "kiana")

# blue-white palette, matches the pixelfx sword-slash
WHITE = (255, 255, 255)
CORE = (214, 240, 255)
LIGHT = (150, 214, 255)
MID = (86, 160, 255)
DEEP = (52, 98, 214)
FAINT = 110  # alpha for non-hitting sparkles (< 128)


def put(img, x, y, rgb, a=255):
    if 0 <= x < img.width and 0 <= y < img.height:
        if img.getpixel((x, y))[3] <= a:
            img.putpixel((x, y), rgb + (a,))


def sparkle(img, x, y, rgb, a, big=False):
    put(img, x, y, rgb, a)
    if big:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            put(img, x + dx, y + dy, rgb, max(30, a - 40))


def save(name, frames, fps, loop, pivot):
    w, h = frames[0].size
    cols = min(len(frames), 8)
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGBA", (w * cols, h * rows), (0, 0, 0, 0))
    meta_frames = []
    for i, f in enumerate(frames):
        x, y = (i % cols) * w, (i // cols) * h
        sheet.paste(f, (x, y))
        meta_frames.append({"filename": f"{name} {i}", "frame": {"x": x, "y": y, "w": w, "h": h},
                            "rotated": False, "trimmed": False,
                            "spriteSourceSize": {"x": 0, "y": 0, "w": w, "h": h},
                            "sourceSize": {"w": w, "h": h}, "duration": round(1000 / fps)})
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    sheet.save(os.path.join(d, "sheet.png"))
    meta = {"frames": meta_frames, "meta": {
        "app": "tools/make_kiana_vfx.py", "image": "sheet.png", "format": "RGBA8888",
        "size": {"w": sheet.width, "h": sheet.height}, "scale": "1",
        "pixelfx": {"id": f"kiana/{name}", "name": name, "fps": fps, "loop": loop, "frames": len(frames),
                    "frameSize": [w, h], "pivot": list(pivot), "columns": cols}}}
    with open(os.path.join(d, "sheet.json"), "w") as fh:
        json.dump(meta, fh, indent=1)
    print(name, len(frames), "frames", (w, h), "pivot", pivot)


def band_color(t):
    """t: 0 at the outer edge .. 1 at the inner edge of a blade band."""
    if t < 0.18:
        return DEEP
    if t < 0.38:
        return MID
    if t < 0.6:
        return LIGHT
    if t < 0.85:
        return CORE
    return WHITE


# ------------------------------------------------------------------ 1) kiana-slash
def kiana_slash():
    W, H = 64, 56
    pivot = (16, 46)                       # Kiana's feet
    cx, cy = pivot[0], pivot[1] - 14       # arc centre near chest height
    rx, ry = 34.0, 20.0                    # outer reach: x +34, y -34..+6 from the pivot
    a0, a1 = -84.0, 84.0                   # degrees, 0 = east, negative = up
    # (head, tail) of the swept arc for the 4 active frames: top to bottom
    active = [(-20, -84), (30, -84), (84, -50), (84, 10)]
    rnd = random.Random(7)
    frames = []
    for head, tail in active:
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for y in range(H):
            for x in range(W):
                dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                r = math.hypot(dx, dy)
                ang = math.degrees(math.atan2(dy, dx))
                if not (tail <= ang <= head) or not (a0 <= ang <= a1):
                    continue
                # crescent: thick in the middle of the swing, thin at its tips and towards the tail
                along = (ang - tail) / max(1.0, head - tail)          # 0 tail .. 1 head
                taper = math.sin(math.pi * (ang - a0) / (a1 - a0)) ** 0.7
                thick = 0.42 * taper * (0.45 + 0.55 * along)
                if 1.0 - thick <= r <= 1.0:
                    t = (1.0 - r) / max(thick, 1e-3)
                    rgb = band_color(1.0 - t) if along > 0.35 else (MID if t > 0.5 else DEEP)
                    put(img, x, y, rgb)
        # leading-edge sparks
        hx = cx + rx * 0.95 * math.cos(math.radians(head))
        hy = cy + ry * 0.95 * math.sin(math.radians(head))
        for _ in range(3):
            sparkle(img, int(hx + rnd.randint(-3, 4)), int(hy + rnd.randint(-3, 3)), WHITE, 255)
        frames.append(img)
    # 4 fading frames: faint sparkles along the arc only (alpha < 128: no damage)
    pts = [(cx + rx * rr * math.cos(math.radians(a)), cy + ry * rr * math.sin(math.radians(a)))
           for a, rr in ((rnd.uniform(-70, 80), rnd.uniform(0.75, 1.05)) for _ in range(14))]
    for k in range(4):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        a = int(FAINT * (1 - k / 4.5))
        for i, (px, py) in enumerate(pts):
            if (i + k) % 3 == 2:
                continue
            sparkle(img, int(px + k * 0.6), int(py - k), CORE if i % 2 else LIGHT, a, big=(i % 4 == 0 and k < 2))
        frames.append(img)
    save("kiana-slash", frames, 30, False, pivot)


# ------------------------------------------------------------------ 2) kiana-spin
def kiana_spin():
    W, H = 140, 100
    pivot = (70, 62)                       # feet; ring centred on her body
    cx, cy = pivot[0], pivot[1] - 12
    rx, ry = 64.0, 40.0
    thick = 0.2
    # degrees swept clockwise from east, per frame (6 active frames)
    sweep = [140, 300, 400, 460, 500, 520]
    rnd = random.Random(11)
    frames = []
    for i, s in enumerate(sweep):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        head = s
        tail = max(0.0, s - 360.0)
        for y in range(H):
            for x in range(W):
                dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                r = math.hypot(dx, dy)
                ang = math.degrees(math.atan2(dy, dx)) % 360.0   # clockwise on screen (y down)
                # unwrap the angle into the swept window [tail, head]
                cand = [ang + 360 * n for n in range(0, 3) if tail <= ang + 360 * n <= head]
                if not cand:
                    continue
                along = (max(cand) - tail) / max(1.0, head - tail)
                th = thick * (0.55 + 0.45 * along) * (1.0 if i < 5 else 0.7)
                if 1.0 - th <= r <= 1.0:
                    t = (1.0 - r) / th
                    rgb = band_color(1.0 - t) if along > 0.5 else (LIGHT if t > 0.5 else MID)
                    put(img, x, y, rgb)
        ha = math.radians(head % 360)
        hx, hy = cx + rx * 0.92 * math.cos(ha), cy + ry * 0.92 * math.sin(ha)
        for _ in range(4):
            sparkle(img, int(hx + rnd.randint(-4, 4)), int(hy + rnd.randint(-3, 3)), WHITE, 255)
        frames.append(img)
    pts = [(cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a))
           for a, rr in ((rnd.uniform(0, math.tau), rnd.uniform(0.8, 1.05)) for _ in range(26))]
    for k in range(4):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        a = int(FAINT * (1 - k / 4.5))
        for j, (px, py) in enumerate(pts):
            if (j + k) % 3 == 2:
                continue
            sparkle(img, int(px), int(py - k), CORE if j % 2 else LIGHT, a, big=(j % 5 == 0 and k < 2))
        frames.append(img)
    save("kiana-spin", frames, 30, False, pivot)


# ------------------------------------------------------------------ 3) sword-wave
def sword_wave():
    W, H = 24, 16
    pivot = (12, 8)                        # centre; moved in code
    frames = []
    for k in range(4):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cx, cy, rx, ry = 6.0, 8.0, 15.0, 7.6
        for y in range(H):
            for x in range(W):
                dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                r = math.hypot(dx, dy)
                ang = math.degrees(math.atan2(dy, dx))
                if abs(ang) > 80:
                    continue
                taper = math.cos(math.radians(ang) * 1.1) ** 0.8
                th = 0.42 * taper
                if 1.0 - th <= r <= 1.0:
                    t = (1.0 - r) / th
                    rgb = band_color(1.0 - t)
                    # shimmer: a bright band travels along the blade each frame
                    if abs(((ang + 80) / 160 * 4 - k) % 4) < 0.6 and rgb != DEEP:
                        rgb = WHITE
                    put(img, x, y, rgb)
        # trailing motes (faint)
        for j in range(3):
            put(img, 1 + (j * 3 + k) % 6, 4 + j * 4, LIGHT, FAINT - 30 * ((k + j) % 2))
        frames.append(img)
    save("sword-wave", frames, 20, True, pivot)


# ------------------------------------------------------------------ 4) charge-glow
def charge_glow():
    W, H = 40, 56
    pivot = (20, 50)                       # feet
    rnd = random.Random(5)
    motes = [(rnd.uniform(6, 34), rnd.uniform(0, 1), rnd.choice([WHITE, CORE, LIGHT])) for _ in range(14)]
    frames = []
    n = 8
    for k in range(n):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        # pulsing ellipse at her feet
        pr = 0.75 + 0.25 * math.sin(k / n * math.tau)
        for y in range(H):
            for x in range(W):
                dx, dy = (x + 0.5 - 20) / (15 * pr), (y + 0.5 - 50) / (5 * pr)
                r = math.hypot(dx, dy)
                if 0.8 <= r <= 1.0:
                    put(img, x, y, LIGHT if (x + k) % 3 else WHITE, 150)
        # sparkles rising around her
        for sx, ph, col in motes:
            p = (ph + k / n) % 1.0
            y = int(48 - p * 44)
            a = int(255 * min(1.0, 1.6 * math.sin(p * math.pi)))
            sparkle(img, int(sx), y, col, a, big=(p > 0.2 and p < 0.7))
        frames.append(img)
    save("charge-glow", frames, 15, True, pivot)


if __name__ == "__main__":
    kiana_slash()
    kiana_spin()
    sword_wave()
    charge_glow()
