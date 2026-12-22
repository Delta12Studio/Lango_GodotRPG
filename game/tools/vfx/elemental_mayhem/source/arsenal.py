"""Arena weapons. Project hand-local facets onto a half-unit pixel grid."""
import json
from math import sin, cos, tau
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[4] / "assets/rebirth"
CELL = 192
PALETTES = [
    "260f27 642036 ba2533 fb461b ff9926 ffea5c fffed3",
    "111e49 28418a 316aba 389bdf 5cdafe b9ffff ffffff",
    "210e46 502899 8944e8 aa79ff 51cdff e7ffff ffffff",
    "201631 50343c 865042 c17f48 f4ab42 ffdb65 ffffbd",
    "101947 14367b 1464c6 199df6 33e4fc a2ffff f8ffff",
]


def draw(kind, index, tick):
    a = index * tau / 32
    u, v = cos(a), sin(a)
    depth = 1 - abs(v) * .19
    tile = Image.new("RGBA", (CELL, CELL))
    pen = ImageDraw.Draw(tile)
    pal = ["#" + c for c in PALETTES[kind].split()]

    def project(x, y):
        return round(96 + u*x - v*y), round(96 + depth*v*x + u*y)

    def shape(col, *points):
        pen.polygon([project(x, y) for x, y in points], pal[col])

    def line(col, *points, width=1):
        pen.line([project(x, y) for x, y in points], pal[col], width=width)

    def jewel(x, y, w, h):
        for i, c in enumerate([0, 3, 5]):
            shape(c, (x-w+i,y), (x,y-h+i), (x+w-i,y), (x,y+h-i))
        line(6, (x,y-1), (x+1,y))

    def grip(start, end):
        for col, w in [(0, 6), (1, 4), (3, 2)]:
            line(col, (start,0), (end,0), width=w)
        for t in range(start, end, 5):
            line(4, (t,-2), (t+1,1))
        jewel(start,0,4,3)

    if kind == 0:
        grip(-12,10)
        for s in (-1,1):
            for x in range(14,62,7):
                b = (x*5+tick*3+s) % 9
                shape(3, (x,s*5), (x+2,s*(8+b//2)), (x+10,s*(10+b)), (x+7,s*8), (x+14,s*4))
                line(4,(x+4,s*6),(x+6,s*(9+b//2)), width=2)
            shape(0,(6,0),(13,s*10),(19,s*7),(57,s*8),(72,0))
            shape(5,(7,0),(14,s*9),(19,s*6),(56,s*7),(71,0))
            shape(3,(10,0),(19,s*5),(54,s*5),(67,0))
            shape(1,(11,0),(19,s*4),(26,s*2),(35,s*4),(56,s*2),(64,0))
            line(4,(19,0),(32,s*2),(28,0),(43,0),(49,s*2),(58,0))
            shape(0,(2,0),(10,s*13),(20,s*15),(12,s*6),(14,0))
            shape(4,(4,0),(11,s*12),(17,s*13),(10,s*5))
        jewel(10,0,7,5)
        line(6,(17,0),(26,0))
    if kind == 1:
        grip(-22,5)
        for col,w in [(0,6),(2,4),(5,2)]:
            line(col,(5,0),(54,0),width=w)
        for s in (-1,1):
            shape(0,(39,0),(48,s*9),(63,s*12),(54,s*5),(65,s*7),(89,0))
            shape(4,(41,0),(49,s*8),(59,s*10),(51,s*4),(64,s*6),(87,0))
            shape(2 if s>0 else 5,(53,0),(63,s*5),(86,0))
            line(6,(55,0),(88,0))
        for x in (9,35,41):
            line(5,(x,-3),(x,3),width=2)
        jewel(49,0,8,6)
        jewel(62+tick*4,-3,3,3)
    if kind == 2:
        grip(-6,4)
        shape(0,(2,0),(6,-9),(13,-7),(10,-4),(24,-6),(20,-3),(40,-6),(20,5),(21,2),(11,5),(10,9))
        shape(3,(3,0),(7,-8),(11,-7),(7,-2),(22,-5),(18,-1),(38,-5),(22,3),(24,0),(10,4),(9,7))
        line(5,(6,1),(18,-3),(16,1),(36,-5),width=2)
        line(4,(8,4),(14,7-tick),(21,5+tick),(26,2),(34,1-tick))
        jewel(6,0,4,4)
    if kind == 3:
        grip(-13,50)
        line(0,(10,0),(46,0),width=8)
        line(3,(10,0),(46,0),width=4)
        line(5,(10,-1),(46,-1))
        for s in (-1,1):
            shape(0,(36,0),(34,s*14),(38,s*21),(58,s*21),(63,s*15),(60,0))
            shape(2,(38,0),(36,s*14),(39,s*19),(57,s*19),(61,s*15),(58,0))
            shape(1,(38,0),(37,s*11),(48,s*14),(58,s*9),(58,0))
            shape(3,(37,s*13),(40,s*18),(56,s*18),(59,s*13))
            line(5,(36,s*14),(43,s*14),(46,s*17),(49,s*14),(59,s*14))
            line(0,(36,s*11),(44,s*11),(47,s*14),(50,s*11),(59,s*11),width=2)
            line(4,(39,s*5),(47,s*10),(56,s*5),width=2)
            x=32-tick
            jewel(x,s*12,3,3)
        jewel(47,0,12,10)
        jewel(47,0,7,6)
    if kind == 4:
        grip(-2,2)
        for s in (-1,1):
            arc = [(0,0),(3,s*8),(1,s*16),(-7,s*25),(-10,s*32),(-7,s*39)]
            for color,w in [(0,8),(2,6),(4,4),(6,1)]:
                line(color,*arc,width=w)
            shape(3,(0,s*7),(10,s*9),(7,s*19),(-3,s*25),(2,s*15))
            line(5,(1,s*8),(8,s*10),(6,s*17),(0,s*22))
            jewel(2,s*9,4,5)
            jewel(-8,s*36,3,4)
            jewel(-2+tick,s*30,3,3)
    box = tile.getbbox()
    assert min(box[:2]) and max(box[2:]) < CELL
    return tile


if __name__ == "__main__":
    offsets = {}
    for kind,name in enumerate(["fire","ice","lightning","earth","water"]):
        # Trim transparent space per heading. Preserve the integer grip origin
        # of every exposure so the projected pixels survive packing unchanged.
        tiles = [draw(kind, i, t) for t in range(4) for i in range(32)]
        boxes = [tile.getbbox() for tile in tiles]
        w = max(b[2]-b[0] for b in boxes) + 2
        h = max(b[3]-b[1] for b in boxes) + 2
        sheet = Image.new("RGBA",(w*8,h*16))
        offsets[name] = []
        for i, (tile,box) in enumerate(zip(tiles,boxes)):
            x,y = i%8*w+1, i//8*h+1
            sheet.paste(tile.crop(box), (x,y))
            offsets[name].append([box[0]-97, box[1]-97])
        sheet.save(ROOT / ("conjured_" + name + ".png"))
        print(name, w, h, "pixels per cell")
    (ROOT / "weapon_grips.json").write_text(json.dumps(offsets), encoding="utf-8")
