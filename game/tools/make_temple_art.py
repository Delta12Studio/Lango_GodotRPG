#!/usr/bin/env python3
"""Builds the Sunscar Temple's game art from the raw PixelLab downloads (the
`src/` folders) plus a few hand-drawn sprites.

    python3 game/tools/make_temple_art.py

Writes:
  assets/characters/kiana/animations/hook/<dir>/    Kiana firing the Sunhook (her push pose, arms out)
  assets/characters/enemies/scarab/animations/      walk_south, flipped_south (belly recoloured from the shell)
  assets/characters/enemies/sand_scorpion/animations/  walk / sting / flipped, facing south_west
  assets/props/temple/sun_mirror.png                bronze mirror turned "/" (flip_h gives "\\")
  assets/props/temple/sun_receiver.png, sun_receiver_glow.png
  assets/items/hook_head.png, hook_link.png, assets/ui/icons/hook.png
"""
import colorsys
import glob
import os
import shutil

from PIL import Image

GAME = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def p(*a):
    return os.path.join(GAME, *a)


def fresh(path):
    if os.path.isdir(path):
        shutil.rmtree(path)
    os.makedirs(path)


def save_frames(frames, folder):
    fresh(folder)
    for i, im in enumerate(frames):
        im.save(os.path.join(folder, f"frame_{i:03d}.png"))


# ------------------------------------------------------------------ Kiana: Sunhook pose

def kiana_hook():
    base = p("assets/characters/kiana/animations")
    for d in ("south", "east", "north", "west"):
        src = sorted(glob.glob(os.path.join(base, "push", d, "frame_*.png")))[:4]
        save_frames([Image.open(f).convert("RGBA") for f in src], os.path.join(base, "hook", d))


# ------------------------------------------------------------------ scarab

def belly(im):
    """Shell -> pale segmented belly; legs and outline stay."""
    out = im.copy()
    px = out.load()
    w, h = out.size
    bb = im.getbbox()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            hh, ss, vv = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            shell = (0.03 < hh < 0.17 and ss > 0.3 and vv > 0.35) or (0.4 < hh < 0.55 and ss > 0.3)
            if not shell:
                continue
            k = 0.45 + 0.6 * vv
            if ((y - bb[1]) % 6) == 0:
                k *= 0.75
            px[x, y] = (min(255, int(226 * k)), min(255, int(186 * k)), min(255, int(132 * k)), a)
    return out


def scarab():
    src = p("assets/characters/enemies/scarab/src")
    walk = [Image.open(f).convert("RGBA").rotate(180) for f in sorted(glob.glob(os.path.join(src, "walk_*.png")))]
    root = p("assets/characters/enemies/scarab/animations")
    save_frames(walk, os.path.join(root, "walk", "south"))
    b = belly(walk[0])
    # legs kicking: the belly and its mirror image, a pixel apart
    b2 = b.transpose(Image.FLIP_LEFT_RIGHT)
    shifted = Image.new("RGBA", b.size)
    shifted.alpha_composite(b2, (0, 1))
    save_frames([b, shifted], os.path.join(root, "flipped", "south"))


# ------------------------------------------------------------------ Skarrak, the sand scorpion

def scorpion():
    src = p("assets/characters/enemies/sand_scorpion/src")
    root = p("assets/characters/enemies/sand_scorpion/animations")
    for name in ("walk", "sting"):
        frames = [Image.open(f).convert("RGBA") for f in sorted(glob.glob(os.path.join(src, name + "_*.png")),
                                                                 key=lambda s: int(s.rsplit("_", 1)[1][:-4]))]
        save_frames(frames, os.path.join(root, name, "south_west"))
    f = Image.open(os.path.join(src, "flipped.png")).convert("RGBA")
    g = Image.new("RGBA", f.size)
    g.alpha_composite(f, (1, 0))
    save_frames([f, g], os.path.join(root, "flipped", "south_west"))


# ------------------------------------------------------------------ props

def mirror():
    """The round bronze disc squeezed and leant to "/" on a stone foot."""
    disc = Image.open(p("assets/props/temple/src/sun_disc.png")).convert("RGBA")
    d = disc.crop(disc.getbbox())
    face = d.crop((0, 0, d.width, int(d.height * 0.78)))
    face = face.resize((max(8, face.width * 9 // 20), face.height * 4 // 5), Image.NEAREST)
    face = face.rotate(-38, resample=Image.NEAREST, expand=True)
    rec = Image.open(p("assets/props/temple/src/sun_receiver.png")).convert("RGBA")
    rb = rec.getbbox()
    foot = rec.crop((rb[0], rb[3] - 16, rb[2], rb[3]))
    out = Image.new("RGBA", (32, 40))
    out.alpha_composite(foot, ((32 - foot.width) // 2, 40 - foot.height))
    fb = face.getbbox()
    face = face.crop(fb)
    out.alpha_composite(face, ((32 - face.width) // 2, max(0, 40 - foot.height - face.height + 5)))
    out.save(p("assets/props/temple/sun_mirror.png"))


def receiver():
    rec = Image.open(p("assets/props/temple/src/sun_receiver.png")).convert("RGBA")
    rec.save(p("assets/props/temple/sun_receiver.png"))
    w, h = rec.size
    px = rec.load()
    mask = set()
    for y in range(h // 2 + 4):
        for x in range(w):
            r, g, b, a = px[x, y]
            hh, ss, vv = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if a > 128 and ss < 0.35 and vv < 0.62:
                mask.add((x, y))
    # keep the biggest blob (the orb), not stray dark pixels of the frame
    best, seen = set(), set()
    for start in mask:
        if start in seen:
            continue
        blob, stack = set(), [start]
        while stack:
            q = stack.pop()
            if q in seen or q not in mask:
                continue
            seen.add(q)
            blob.add(q)
            stack += [(q[0] + 1, q[1]), (q[0] - 1, q[1]), (q[0], q[1] + 1), (q[0], q[1] - 1)]
        if len(blob) > len(best):
            best = blob
    mask = best
    glow = Image.new("RGBA", (w, h))
    gp = glow.load()
    if mask:
        cx = sum(x for x, _ in mask) / len(mask)
        cy = sum(y for _, y in mask) / len(mask)
        rad = max(max(abs(x - cx), abs(y - cy)) for x, y in mask) + 0.5
        for (x, y) in mask:
            t = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / rad
            c = (255, 250, 215) if t < 0.35 else ((255, 214, 110) if t < 0.7 else (245, 150, 50))
            if (x - cx) < -rad * 0.2 and (y - cy) < -rad * 0.2:
                c = (255, 255, 240)
            gp[x, y] = c + (255,)
        for y in range(h):
            for x in range(w):
                if (x, y) in mask:
                    continue
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if rad < d < rad + 3 and px[x, y][3] < 128:
                    gp[x, y] = (255, 200, 90, 110 if d < rad + 1.6 else 50)
    glow.save(p("assets/props/temple/sun_receiver_glow.png"))


# ------------------------------------------------------------------ Sunhook

HEAD = [   # 10 x 9, pointing east (O outline, B bronze, L light, D dark)
    "....OO....",
    "...OLBO...",
    "OOOOBBBOO.",
    "ODDDBLBBLO",
    "OBBBBBBBBO",
    "ODDDBDBBDO",
    "OOOOBBBOO.",
    "...ODBO...",
    "....OO....",
]
ICON = [   # 16 x 16
    "................",
    "...........OO...",
    "..........OLBO..",
    ".........OBLBBO.",
    "........OBBLBO..",
    ".......OBBBBO...",
    "......OBDDBO....",
    ".....OBDDBO.....",
    "....OODBBO......",
    "...O..OOO.......",
    "..OCO...........",
    ".OCOCO..........",
    ".OCO.OCO........",
    "..O..OCOCO......",
    "......OCOCO.....",
    ".......O.O......",
]
COL = {"O": (52, 30, 22, 255), "B": (204, 140, 60, 255), "L": (252, 222, 140, 255), "D": (138, 82, 38, 255),
       "C": (170, 150, 130, 255)}


def from_ascii(rows):
    im = Image.new("RGBA", (len(rows[0]), len(rows)))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in COL:
                im.putpixel((x, y), COL[ch])
    return im


def hook_art():
    from_ascii(HEAD).save(p("assets/items/hook_head.png"))
    link = Image.new("RGBA", (3, 3))
    for (x, y) in ((1, 0), (0, 1), (2, 1), (1, 2)):
        link.putpixel((x, y), (120, 96, 80, 255))
    link.putpixel((1, 1), (220, 190, 140, 255))
    link.save(p("assets/items/hook_link.png"))
    from_ascii(ICON).save(p("assets/ui/icons/hook.png"))


if __name__ == "__main__":
    kiana_hook()
    scarab()
    scorpion()
    mirror()
    receiver()
    hook_art()
    print("temple art written")
