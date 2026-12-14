#!/usr/bin/env python3
"""Heart piece art for The Legend of Kiana (same palette as make_ui_art.py).

    python3 game/tools/make_secret_art.py

Writes assets/ui/secrets/:
  heart_piece.png        the pickup lying in the world (one quarter of a heart)
  heart_frame_<n>.png    a big heart with n of 4 quarters filled (n = 0..4), for the
                         "Piece of Heart" popup and the pause menu
and assets/props/secrets/:
  well_rope.png          the rope hanging down the old well (bottom of the well cave)
  well_light.png         the pool of daylight under it
(hidden_stairs.png and cave_mouth.png in that folder are PixelLab art, see STUDIO.md.)
"""
import os
from PIL import Image

GAME = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(GAME, "assets/ui/secrets")
INK = (20, 16, 42, 255)
RED = (255, 77, 109, 255)
HI = (255, 196, 210, 255)
SHADE = (176, 24, 72, 255)
EMPTY = (58, 50, 96, 255)
EMPTY_HI = (88, 78, 138, 255)
SEAM = (36, 28, 66, 255)


def inside(x, y, w, h):
    """Classic heart curve, sampled at pixel centres; (0,0) top-left of a w x h box."""
    u = (x + 0.5 - w / 2) / (w / 2) * 1.16
    v = 1.24 - (y + 0.5) / h * 2.3
    return (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0


def heart_mask(w, h):
    return [[inside(x, y, w, h) for x in range(w)] for y in range(h)]


def outline(img):
    w, h = img.size
    out = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    out.paste(img, (1, 1))
    src = out.copy()
    for y in range(h + 2):
        for x in range(w + 2):
            if src.getpixel((x, y))[3] == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w + 2 and 0 <= ny < h + 2 and src.getpixel((nx, ny))[3] > 0:
                        out.putpixel((x, y), INK)
                        break
    return out


def shade_px(m, x, y, filled):
    """Light from the top-left: highlight near the upper-left edge, shade at bottom-right."""
    h, w = len(m), len(m[0])
    def edge(dx, dy):
        nx, ny = x + dx, y + dy
        return not (0 <= nx < w and 0 <= ny < h and m[ny][nx])
    if filled:
        if edge(-1, 0) and edge(0, -1) or (edge(0, -1) and y < h * 0.3 and (x % (w // 2)) < w * 0.3):
            return HI
        if edge(1, 0) or edge(0, 1) or edge(1, 1):
            return SHADE
        return RED
    if edge(0, -1) and y < h * 0.3:
        return EMPTY_HI
    return EMPTY


def big_heart(n_filled, w=24, h=21):
    m = heart_mask(w, h)
    cx, cy = w // 2, int(h * 0.5)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # quarter order: top-left, top-right, bottom-left, bottom-right (the order they are found)
    for y in range(h):
        for x in range(w):
            if not m[y][x]:
                continue
            q = (0 if x < cx else 1) + (0 if y < cy else 2)
            if x in (cx - 1, cx) and y > 3 or y == cy:
                img.putpixel((x, y), SEAM)
                continue
            img.putpixel((x, y), shade_px(m, x, y, q < n_filled))
    return outline(img)


def piece():
    """Top-left quarter of a 26 x 23 heart, cut along the seams, with a sparkle."""
    w, h = 26, 23
    m = heart_mask(w, h)
    cx, cy = w // 2, int(h * 0.48)
    q = [[m[y][x] and x < cx and y < cy + 1 for x in range(cx)] for y in range(cy + 1)]
    img = Image.new("RGBA", (cx, cy + 1), (0, 0, 0, 0))
    for y in range(cy + 1):
        for x in range(cx):
            if q[y][x]:
                img.putpixel((x, y), shade_px(q, x, y, True))
    img = outline(img)
    for x, y in ((4, 4), (5, 4), (4, 5)):   # glint
        if img.getpixel((x, y))[3]:
            img.putpixel((x, y), (255, 255, 255, 255))
    return img


def well_rope():
    """A rope 48 px long, knotted, ending in a loose coil on the floor."""
    w, h = 14, 52
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    light, mid, dark = (222, 190, 128, 255), (176, 134, 78, 255), (104, 70, 40, 255)
    for y in range(0, 44):
        img.putpixel((6, y), mid)
        img.putpixel((7, y), light if (y // 2) % 2 else mid)
        img.putpixel((5, y), dark)
        img.putpixel((8, y), dark)
        if y % 12 == 6:   # knots
            for x in (4, 5, 6, 7, 8, 9):
                img.putpixel((x, y), dark if x in (4, 9) else light)
    for x in range(1, 13):   # the coil on the ground
        for y in range(44, 51):
            u, v = (x - 6.5) / 6.0, (y - 47.5) / 3.5
            r = u * u + v * v
            if r <= 1.0:
                img.putpixel((x, y), dark if r > 0.65 or r < 0.15 else (mid if (x + y) % 2 else light))
    return img


def well_light():
    w, h = 64, 30
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            u, v = (x + 0.5 - w / 2) / (w / 2), (y + 0.5 - h / 2) / (h / 2)
            r = u * u + v * v
            if r <= 1.0:   # three dithered bands of pale daylight
                a = 90 if r < 0.35 else (60 if r < 0.7 else (36 if (x + y) % 2 else 0))
                if a:
                    img.putpixel((x, y), (255, 244, 200, a))
    return img


if __name__ == "__main__":
    props = os.path.join(GAME, "assets/props/secrets")
    os.makedirs(props, exist_ok=True)
    well_rope().save(os.path.join(props, "well_rope.png"))
    well_light().save(os.path.join(props, "well_light.png"))
    os.makedirs(OUT, exist_ok=True)
    piece().save(os.path.join(OUT, "heart_piece.png"))
    for n in range(5):
        big_heart(n).save(os.path.join(OUT, f"heart_frame_{n}.png"))
    print("secret art written to", OUT)
