"""Draws Kiana's bow (north/south) and Leaf Shield (all four directions) frames.

PixelLab kept drawing the bow side-on for north and south, and gave the shield a
different look and size in every direction. This script draws them by hand-coded
pixel art on top of Kiana's own frames, so the bow and shield read correctly from
every side and the shield is the same 14 px Leaf Shield everywhere:

  south: shield face-on in front of her; bow held across her body, arrow down
  north: shield and bow in front of her, seen from behind (body covers the middle)
  east/west: shield side-on (a 6 x 14 oval) in front of her

Run from the repo root (needs Pillow), then rebuild kiana_frames.tres:
  python3 game/tools/make_bow_shield_frames.py

It also writes shield_walk/<dir> (8 frames): the raised shield pose with walking legs.
  godot --headless --path game --script res://tools/build_sprite_frames.gd

Inputs it reads: idle/<dir> frames, and shield/east|west frame_003 for the arm pose
(the old shield pixels in front of her hand are cleared first, so re-running is safe).
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent / "assets/characters/kiana/animations"

OUT = (0, 0, 15, 255)
# wood (bow limbs, shield rim)
W_HI = (247, 169, 69, 255)
W_MID = (225, 133, 45, 255)
W_LO = (171, 81, 36, 255)
W_DK = (93, 36, 40, 255)
W_BACK = (142, 63, 37, 255)
STRAP = (65, 38, 42, 255)
BUCKLE = (219, 211, 170, 255)
# leaf face
G_HI = (196, 211, 83, 255)
G_LT = (163, 179, 59, 255)
G_MID = (129, 144, 51, 255)
G_DK = (108, 110, 37, 255)
GOLD = (236, 155, 66, 255)
# string, arrow, hands
STRING = (208, 204, 172, 255)
SHAFT = (243, 239, 196, 255)
SHAFT_LO = (217, 169, 90, 255)
STEEL = (219, 225, 190, 255)
FLETCH = (199, 28, 28, 255)
SKIN = (250, 192, 156, 255)
GLOVE = (169, 107, 59, 255)
GLOVE_DK = (93, 36, 40, 255)

D = 14  # shield diameter (px) in every direction


def _put(img, x, y, c):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((x, y), c)


def _disc(w, h):
    """Mask of an ellipse w x h: set of (x, y) inside."""
    cx, cy = (w - 1) / 2, (h - 1) / 2
    rx, ry = w / 2, h / 2
    return {(x, y) for y in range(h) for x in range(w)
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0}


def _outlined(w, h, fill):
    """Ellipse sprite: 1 px outline around fill(x, y, ring) where ring = distance to edge."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    m = _disc(w, h)
    for (x, y) in m:
        n4 = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        if any(p not in m for p in n4):
            img.putpixel((x, y), OUT)
            continue
        n8 = [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
        ring = 1 if any(p not in m or not all(q in m for q in [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]) for p in n8) else 2
        img.putpixel((x, y), fill(x, y, ring))
    return img


def shield_face():
    c = (D - 1) / 2

    def fill(x, y, ring):
        lit = (x - c) + (y - c) < 0  # light from the top left
        if ring == 1:
            return W_MID if lit else W_LO
        # leaf face; a leaf emblem with a midrib down the middle
        dx, dy = x - c, y - c
        if abs(dx) <= 0.5 and -4 <= dy <= 4:
            return G_HI
        if abs(dx) <= 2.6 - abs(dy) * 0.45 and abs(dy) <= 4.5:
            return G_LT if dx < 0 else G_MID
        return G_MID if lit else G_DK
    img = _outlined(D, D, fill)
    img.putpixel((int(c), int(c)), GOLD)
    return img


def shield_side(facing_east=True):
    w = 6

    def fill(x, y, ring):
        front = x >= w - 3 if facing_east else x <= 2
        if front and ring == 2:
            return G_LT if y < D / 2 else G_MID
        return W_MID if y < D / 2 else W_LO
    return _outlined(w, D, fill)


def shield_back():
    c = (D - 1) / 2

    def fill(x, y, ring):
        if ring == 1:
            return W_LO
        if abs(y - c) <= 1:
            return STRAP
        return W_BACK if int(x) % 3 == 0 else W_LO
    img = _outlined(D, D, fill)
    img.putpixel((int(c), int(c)), BUCKLE)
    return img


def over(base, sprite, x, y):
    base.alpha_composite(sprite, (x, y))


def under(base, sprite, x, y):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.alpha_composite(sprite, (x, y))
    layer.alpha_composite(base)
    return layer


def clear(img, x0, y0, x1, y1, keep=None):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if keep and keep(img.getpixel((x, y))):
                continue
            _put(img, x, y, (0, 0, 0, 0))


def blade(c):
    """Sword blade / its outline pixels (pale steel or near-black)."""
    r, g, b, a = c
    return a > 0 and ((b > 170 and g > 170) or (r < 40 and g < 40 and b < 60))


def remove_blade(img, x0, y0, x1, y1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if blade(img.getpixel((x, y))):
                _put(img, x, y, (0, 0, 0, 0))


def load(path):
    return Image.open(path).convert("RGBA")


def save(img, action, d, i):
    p = ROOT / action / d
    p.mkdir(parents=True, exist_ok=True)
    img.save(p / f"frame_{i:03d}.png")


# --- shield -----------------------------------------------------------------
RAISE = [(0, 6), (0, 4), (0, 2), (0, 0)]  # shield offset per frame as it comes up


def make_shield():
    face, back = shield_face(), shield_back()
    # east: arm reaches forward to x ~40; old shield was x >= 40
    body = load(ROOT / "shield/east/frame_003.png")
    clear(body, 41, 16, 67, 40)
    side = shield_side(True)
    for i, (dx, dy) in enumerate(RAISE):
        f = body.copy()
        over(f, side, 41 - dx, 21 + dy)
        save(f, "shield", "east", i)
    # west: mirror of east, old shield was x <= 27
    body = load(ROOT / "shield/west/frame_003.png")
    clear(body, 0, 16, 24, 40)
    side = shield_side(False)
    for i, (dx, dy) in enumerate(RAISE):
        f = body.copy()
        over(f, side, 21 + dx, 21 + dy)
        save(f, "shield", "west", i)
    # south: face-on in front of her right side (viewer's left), over the body
    for i, (dx, dy) in enumerate(RAISE):
        f = load(ROOT / f"idle/south/frame_{i:03d}.png")
        over(f, face, 21, 29 + dy)
        save(f, "shield", "south", i)
    # north: held out in front, so seen from behind and partly covered by her
    for i, (dx, dy) in enumerate(RAISE):
        f = load(ROOT / f"idle/north/frame_{i:03d}.png")
        f = under(f, back, 38, 21 + dy)
        save(f, "shield", "north", i)


# --- shield walk ------------------------------------------------------------
LEG_CUT = 46  # rows from here down come from the walk cycle (legs and boots)


def make_shield_walk():
    """Walking while blocking: the raised-shield pose (shield frame 3, so the shield
    has exactly the idle block size and placement) on top, the walk cycle's legs below."""
    for d in ("south", "east", "north", "west"):
        top = load(ROOT / f"shield/{d}/frame_003.png")
        for i in range(8):
            legs = load(ROOT / f"walk/{d}/frame_{i:03d}.png")
            f = top.copy()
            f.paste(legs.crop((0, LEG_CUT, legs.width, legs.height)), (0, LEG_CUT))
            save(f, "shield_walk", d, i)


# --- bow ----------------------------------------------------------------------
def draw_bow_h(img, cx, tip_y, half, depth, string_y, bulge_down=True, string_behind=None):
    """A bow seen from above: limbs as a 2 px arc, tips at tip_y, grip `depth` px
    away (down when bulge_down). The string runs tip to tip, pulled to string_y."""
    s = 1 if bulge_down else -1
    pts = []
    for x in range(cx - half, cx + half + 1):
        t = (x - cx) / half
        y = tip_y + s * round(depth * (1 - t * t))
        pts.append((x, y))
    # string first, so the limbs sit on top of it; with string_behind (her body),
    # only the parts outside her silhouette are drawn
    lx, rx = cx - half + 1, cx + half - 1
    for x in range(lx, rx + 1):
        if string_y == tip_y:
            y = tip_y
        else:
            t = abs(x - cx) / (rx - cx)
            y = round(string_y + (tip_y - string_y) * t)
        if string_behind is not None and string_behind.getpixel((x, y))[3] > 0:
            continue
        _put(img, x, y, STRING)
    for (x, y) in pts:
        _put(img, x, y - 1, OUT)
        _put(img, x, y + 2, OUT)
    for (x, y) in pts:
        _put(img, x, y, W_HI if bulge_down else W_MID)
        _put(img, x, y + 1, W_LO if bulge_down else W_DK)
    for x in (cx - half - 1, cx + half + 1):
        _put(img, x, tip_y, OUT)
        _put(img, x, tip_y + 1, OUT)
    # recurved tips
    _put(img, cx - half, tip_y - 1, W_MID)
    _put(img, cx + half, tip_y - 1, W_MID)
    _put(img, cx - half, tip_y - 2, OUT)
    _put(img, cx + half, tip_y - 2, OUT)


def draw_arrow_v(img, x, nock_y, tip_y):
    """Vertical arrow from nock_y to tip_y (either way round)."""
    step = 1 if tip_y > nock_y else -1
    ys = list(range(nock_y, tip_y + step, step))
    for y in ys:
        _put(img, x - 1, y, OUT)
        _put(img, x + 1, y, OUT)
        _put(img, x, y, SHAFT if (y // 2) % 2 == 0 else SHAFT_LO)
    # fletching at the nock
    for k in range(2):
        y = nock_y + step * k
        _put(img, x - 1, y, FLETCH)
        _put(img, x + 1, y, FLETCH)
    # steel head
    hy = tip_y
    _put(img, x, hy, STEEL)
    _put(img, x - 1, hy - step, STEEL)
    _put(img, x + 1, hy - step, STEEL)
    _put(img, x, hy + step, OUT)
    _put(img, x - 1, hy, OUT)
    _put(img, x + 1, hy, OUT)
    _put(img, x - 2, hy - step, OUT)
    _put(img, x + 2, hy - step, OUT)


def hand(img, x, y, c=GLOVE):
    for dx in (0, 1):
        for dy in (0, 1):
            _put(img, x + dx, y + dy, c)
    for (px, py) in [(x - 1, y), (x - 1, y + 1), (x + 2, y), (x + 2, y + 1), (x, y - 1), (x + 1, y - 1), (x, y + 2), (x + 1, y + 2)]:
        if img.getpixel((px, py))[3] == 0:
            _put(img, px, py, OUT)


# frame: (bow raised?, arrow?, string pull px) like the east/west bow animation
BOW_STEPS = [(False, False, 0), (True, False, 0), (True, True, 0), (True, True, 2), (True, True, 4), (True, True, 5)]


def make_bow():
    idle_s = [load(ROOT / f"idle/south/frame_{i:03d}.png") for i in range(4)]
    idle_n = [load(ROOT / f"idle/north/frame_{i:03d}.png") for i in range(4)]
    cx = 33
    for i, (up, arrow, pull) in enumerate(BOW_STEPS):
        # south: bow across her body, grip toward the viewer, arrow pointing down
        f = idle_s[i % 4].copy()
        remove_blade(f, 42, 39, 47, 51)
        clear(f, 43, 40, 50, 52)  # what is left of the sword hanging at her side
        tip_y = 31 if up else 38
        string_y = tip_y - pull
        draw_bow_h(f, cx, tip_y, 13, 5, string_y, bulge_down=True)
        if arrow:
            draw_arrow_v(f, cx, string_y - 1, tip_y + 12)
            hand(f, cx, string_y - 2, SKIN)
        hand(f, cx, tip_y + 5)
        save(f, "bow", "south", i)
        # north: bow raised in front of her face, seen from behind. The limbs show
        # at both sides of her head and the arrow points up over it.
        body = idle_n[i % 4].copy()
        remove_blade(body, 17, 40, 25, 52)
        clear(body, 14, 44, 23, 54)
        tip_y = 25 if up else 32
        f = body.copy()
        draw_bow_h(f, cx, tip_y, 14, 5, tip_y + pull, bulge_down=False, string_behind=body)
        if arrow:
            draw_arrow_v(f, cx, tip_y - 5, 5)
        # her head stays in front of the grip and the arrow shaft
        for y in range(10, 25):
            for x in range(26, 41):
                c = body.getpixel((x, y))
                if c[3] > 0 and not (arrow and y < 12):
                    f.putpixel((x, y), c)
        save(f, "bow", "north", i)


if __name__ == "__main__":
    make_shield()
    make_shield_walk()
    make_bow()
    print("wrote bow north/south and shield frames under", ROOT)
