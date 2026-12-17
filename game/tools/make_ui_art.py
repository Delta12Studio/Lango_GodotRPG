"""Generates the HUD / menu pixel art for The Legend of Kiana.
Run: python3 make_ui_art.py <game_dir>
Everything is drawn at native resolution (1 px = 1 game px) with a shared palette."""
import sys, os
from PIL import Image, ImageDraw

OUT = os.path.join(sys.argv[1], "assets/ui")
os.makedirs(os.path.join(OUT, "icons"), exist_ok=True)

P = {
    "O": (20, 16, 42, 255),     # outline (deep ink)
    "r": (255, 77, 109, 255),   # heart red
    "h": (255, 196, 210, 255),  # heart highlight
    "d": (176, 24, 72, 255),    # heart shade
    "e": (58, 50, 96, 255),     # empty heart fill
    "E": (88, 78, 138, 255),    # empty heart highlight
    "w": (255, 255, 255, 255),
    "t": (78, 240, 208, 255),   # glimmer teal
    "l": (46, 176, 196, 255),   # glimmer mid
    "D": (40, 96, 160, 255),    # glimmer dark
    "y": (255, 214, 92, 255),   # gold
    "g": (232, 160, 48, 255),   # gold mid
    "G": (160, 92, 32, 255),    # gold dark
    "Y": (255, 246, 196, 255),  # gold highlight
}
OUTLINE = P["O"]
NAVY = (36, 40, 86, 255)
NAVY_LO = (26, 28, 64, 255)
NAVY_HI = (56, 66, 128, 255)


def from_ascii(rows, extra=None):
    pal = dict(P)
    if extra:
        pal.update(extra)
    w = max(len(r) for r in rows)
    img = Image.new("RGBA", (w, len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c in pal:
                img.putpixel((x, y), pal[c])
    return img


def outline(img, color=OUTLINE):
    """Adds a 1px outline around every opaque pixel (expands canvas by 1px each side)."""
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
                        out.putpixel((x, y), color)
                        break
    return out


def save(img, name):
    img.save(os.path.join(OUT, name))


# ---------------------------------------------------------------- hearts
HEART = [
    ".OOO...OOO.",
    "OrrrO.OrrrO",
    "OrhhrOrrrrO",
    "OrhrrrrrrrO",
    "OrrrrrrrrdO",
    ".OrrrrrrdO.",
    "..OrrrrdO..",
    "...OrrdO...",
    "....OdO....",
    ".....O.....",
]
EMPTY = {"r": P["e"], "h": P["E"], "d": P["e"]}
full = from_ascii(HEART)
empty = from_ascii(HEART, {"r": P["e"], "h": P["E"], "d": P["e"]})
half = empty.copy()
for y in range(full.height):
    for x in range(6):
        half.putpixel((x, y), full.getpixel((x, y)))
# quarter hearts (for a 4-quarters health model)
def quarter(n):
    img = empty.copy()
    cx, cy = 5, 4
    for y in range(full.height):
        for x in range(full.width):
            px = full.getpixel((x, y))
            if px == P["O"] or px[3] == 0:
                continue
            left, top = x <= cx, y <= cy
            q = 0 if (left and top) else 1 if (not left and top) else 2 if (not left) else 3
            # fill order: bottom-left, top-left, top-right, bottom-right (clockwise from bottom-left)
            order = {3: 0, 0: 1, 1: 2, 2: 3}
            if order[q] < n:
                img.putpixel((x, y), px)
    return img
save(full, "heart_full.png")
save(half, "heart_half.png")
save(empty, "heart_empty.png")
save(quarter(1), "heart_q1.png")
save(quarter(3), "heart_q3.png")

# ---------------------------------------------------------------- glimmer (currency)
GLIMMER = [
    "...OOO...",
    "..OwwlO..",
    ".OwttllO.",
    "OwtttlllO",
    "OttttllDO",
    ".OttllDO.",
    "..OtlDO..",
    "...ODO...",
    "....O....",
]
save(from_ascii(GLIMMER), "glimmer.png")

KEY = [
    ".OOOOO.",
    "OYyyygO",
    "OyO.OgO",
    "OygggGO",
    ".OOgOO.",
    "..OgO..",
    "..OggO.",
    "..OgOO.",
    "..OggO.",
    "..OGO..",
    "...O...",
]
save(from_ascii(KEY), "key.png")

BOSS_KEY = [
    "..OOOOOOO..",
    ".OYyyyyygO.",
    "OYyOOtOOygO",
    "OyO.OtO.OgO",
    "OyyOOtOOggO",
    ".OgggggggO.",
    "..OOOgOOO..",
    "....OgO....",
    "....OggO...",
    "....OgOO...",
    "....OggGO..",
    "....OgOO...",
    "....OGO....",
    ".....O.....",
]
save(from_ascii(BOSS_KEY), "boss_key.png")

# menu cursor
CURSOR = [
    "OO.....",
    "OYOO...",
    "OyyyOO.",
    "OyyyygO",
    "OgggGO.",
    "OGOO...",
    "OO.....",
]
# retired by the Dec 2026 minimal UI (tools/make_minimal_ui_art.py): save(from_ascii(CURSOR), "cursor.png")

# "next page" arrow for dialogue
NEXT = [
    "OOOOOOO",
    "OyyyygO",
    ".OygGO.",
    "..OGO..",
    "...O...",
]
# retired by the Dec 2026 minimal UI (tools/make_minimal_ui_art.py): save(from_ascii(NEXT), "dialogue_next.png")


# ---------------------------------------------------------------- 9-slice panel (24x24, margins 8)
def panel(size=24, fill_top=NAVY_HI, fill=NAVY, fill_bot=NAVY_LO):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size - 1
    # outer outline with cut corners
    d.rectangle([2, 0, s - 2, s], fill=OUTLINE)
    d.rectangle([0, 2, s, s - 2], fill=OUTLINE)
    d.point([(1, 1), (s - 1, 1), (1, s - 1), (s - 1, s - 1)], fill=OUTLINE)
    # gold border
    d.rectangle([2, 1, s - 2, s - 1], fill=P["g"])
    d.rectangle([1, 2, s - 1, s - 2], fill=P["g"])
    d.line([(2, 1), (s - 2, 1)], fill=P["Y"])
    d.line([(1, 2), (1, s - 2)], fill=P["y"])
    d.line([(2, s - 1), (s - 2, s - 1)], fill=P["G"])
    d.line([(s - 1, 2), (s - 1, s - 2)], fill=P["G"])
    # inner dark line
    d.rectangle([3, 3, s - 3, s - 3], fill=OUTLINE)
    # fill with soft vertical gradient (only meaningful in the stretched centre colour)
    d.rectangle([4, 4, s - 4, s - 4], fill=fill)
    d.line([(4, 4), (s - 4, 4)], fill=fill_top)
    d.line([(4, s - 4), (s - 4, s - 4)], fill=fill_bot)
    # corner gems
    for (cx, cy) in ((2, 2), (s - 2, 2), (2, s - 2), (s - 2, s - 2)):
        d.point([(cx, cy)], fill=P["t"])
    return img

# retired by the Dec 2026 minimal UI (tools/make_minimal_ui_art.py): save(panel(), "panel.png")
# lighter panel for speaker name plates / selected buttons
# retired by the Dec 2026 minimal UI (tools/make_minimal_ui_art.py): save(panel(fill_top=(120, 100, 200, 255), fill=(92, 74, 168, 255), fill_bot=(64, 50, 128, 255)), "panel_accent.png")

# item slot 26x26 (round-ish frame)
def slot(size=26):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size - 1
    d.ellipse([0, 0, s, s], fill=OUTLINE)
    d.ellipse([1, 1, s - 1, s - 1], fill=P["g"])
    d.arc([1, 1, s - 1, s - 1], 180, 300, fill=P["Y"])
    d.arc([1, 1, s - 1, s - 1], 0, 120, fill=P["G"])
    d.ellipse([3, 3, s - 3, s - 3], fill=OUTLINE)
    d.ellipse([4, 4, s - 4, s - 4], fill=NAVY)
    d.arc([4, 4, s - 4, s - 4], 200, 290, fill=NAVY_HI)
    return img
# retired by the Dec 2026 minimal UI (tools/make_minimal_ui_art.py): save(slot(), "item_slot.png")


# ---------------------------------------------------------------- item icons (16x16 incl. outline)
def icon_canvas():
    return Image.new("RGBA", (14, 14), (0, 0, 0, 0))

BROWN = (170, 98, 52, 255)
BROWN_HI = (226, 150, 84, 255)
BROWN_LO = (110, 58, 36, 255)
STRING = (236, 230, 214, 255)
STEEL = (200, 214, 236, 255)

# bow
img = icon_canvas(); d = ImageDraw.Draw(img)
d.arc([-6, 0, 9, 13], 300, 60, fill=BROWN)        # limb
d.arc([-5, 1, 8, 12], 310, 50, fill=BROWN_HI)
d.line([(4, 1), (4, 12)], fill=STRING)            # string
d.line([(1, 12), (11, 2)], fill=BROWN_LO)          # arrow shaft
d.point([(11, 2), (12, 1), (10, 1), (12, 3)], fill=STEEL)  # arrow head
d.point([(1, 11), (0, 12), (2, 13), (0, 11), (1, 13)], fill=(255, 92, 120, 255))  # fletching
save(outline(img), "icons/bow.png")

# bomb
img = icon_canvas(); d = ImageDraw.Draw(img)
d.ellipse([1, 3, 12, 13], fill=(64, 72, 140, 255))
d.ellipse([3, 5, 7, 8], fill=(118, 132, 214, 255))
d.point([(4, 5)], fill=P["w"])
d.rectangle([5, 1, 8, 3], fill=(150, 150, 170, 255))
d.line([(8, 1), (10, 0)], fill=BROWN_HI)
d.point([(11, 0), (12, 1), (12, 0)], fill=P["y"])
save(outline(img), "icons/bomb.png")

# arrow bundle (ammo icon: shop, HUD slot and the arrows dropped by enemies and bushes):
# three arrows fanned out from a leather strap, steel heads, pink fletching
def arrow_bundle():
    img = icon_canvas(); d = ImageDraw.Draw(img)
    PINK, PINK_LO = (255, 92, 120, 255), (196, 48, 86, 255)
    tail = (2, 12)
    heads = [(6, 2), (12, 2), (12, 8)]            # steep, diagonal, shallow
    for hx, hy in heads:
        d.line([tail, (hx, hy)], fill=BROWN_HI)
    # fletching: vanes on both sides of the tails
    d.point([(1, 11), (2, 10), (3, 11), (1, 13), (0, 12), (3, 13), (2, 13), (4, 12)], fill=PINK)
    d.point([(1, 12), (2, 11), (3, 12), (0, 13)], fill=PINK_LO)
    # heads: a steel point with a white glint, shaped by the shaft's direction
    for hx, hy in heads:
        if (hx, hy) == (6, 2):
            pts, tip = [(5, 2), (7, 2), (6, 1)], (6, 0)
        elif (hx, hy) == (12, 2):
            pts, tip = [(11, 2), (12, 3), (12, 1), (11, 1)], (13, 1)
        else:
            pts, tip = [(12, 7), (12, 9), (13, 8)], (13, 8)
        d.point(pts, fill=STEEL)
        d.point([tip], fill=P["w"])
    # strap tying them together
    d.point([(3, 9), (4, 10), (5, 11), (4, 9)], fill=BROWN_LO)
    d.point([(5, 10)], fill=P["g"])
    return outline(img)
save(arrow_bundle(), "icons/arrows.png")

# fire rod (magic)
img = icon_canvas(); d = ImageDraw.Draw(img)
d.line([(1, 13), (8, 6)], fill=BROWN)
d.line([(2, 13), (8, 7)], fill=BROWN_LO)
d.ellipse([7, 2, 12, 7], fill=(255, 92, 60, 255))
d.ellipse([8, 3, 11, 6], fill=(255, 184, 64, 255))
d.point([(9, 4)], fill=(255, 250, 200, 255))
d.point([(10, 0), (12, 1), (13, 3)], fill=(255, 140, 60, 255))
save(outline(img), "icons/fire_rod.png")

# potion
img = icon_canvas(); d = ImageDraw.Draw(img)
d.rectangle([5, 0, 8, 1], fill=BROWN)
d.rectangle([5, 2, 8, 4], fill=(210, 230, 250, 255))
d.ellipse([1, 4, 12, 13], fill=(210, 230, 250, 255))
d.ellipse([2, 6, 11, 12], fill=P["r"])
d.rectangle([3, 7, 4, 8], fill=P["h"])
save(outline(img), "icons/potion.png")

# lantern / torch (for torch puzzles)
img = icon_canvas(); d = ImageDraw.Draw(img)
d.rectangle([5, 0, 8, 1], fill=P["g"])
d.rectangle([3, 2, 10, 3], fill=P["g"])
d.rectangle([3, 4, 10, 11], fill=(255, 214, 92, 120))
d.rectangle([5, 6, 8, 10], fill=(255, 160, 64, 255))
d.point([(6, 7)], fill=(255, 250, 200, 255))
d.rectangle([3, 12, 10, 13], fill=P["G"])
d.line([(3, 4), (3, 11)], fill=P["G"]); d.line([(10, 4), (10, 11)], fill=P["G"])
save(outline(img), "icons/lantern.png")

# ---------------------------------------------------------------- touch controls
def circle_button(r, fill, rim, alpha=170):
    size = r * 2
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, size - 1, size - 1], fill=OUTLINE[:3] + (alpha,))
    d.ellipse([1, 1, size - 2, size - 2], fill=rim[:3] + (alpha,))
    d.ellipse([3, 3, size - 4, size - 4], fill=fill[:3] + (alpha,))
    d.arc([3, 3, size - 4, size - 4], 200, 290, fill=(255, 255, 255, alpha))
    return img

save(circle_button(14, NAVY, P["g"]), "touch_button.png")
save(circle_button(14, (92, 74, 168, 255), P["y"], 230), "touch_button_pressed.png")
save(circle_button(28, NAVY_LO, NAVY_HI, 110), "touch_stick_base.png")
save(circle_button(11, NAVY_HI, P["g"], 200), "touch_stick_knob.png")
print("ok", OUT)
