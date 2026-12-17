#!/usr/bin/env python3
"""Adds the few glyphs the UI needs to the two PixelLab UI fonts.

PixelLab's create_font covers A-Z, a-z, 0-9 and .,!?:;'"-+()/%*=_$ only. The UI also
shows < > ~ and the touch "dash" button's ». This script draws those as pixel bitmaps in
each font's own stroke and metrics and writes them into the TTF in place (re-running is
safe: existing glyphs with these names are replaced).

    python3 game/tools/make_ui_fonts.py

Needs fonttools (pip install fonttools).
Fonts: assets/fonts/KianaClean12.ttf (body, 12 px, 1 px strokes) and
assets/fonts/KianaRound16.ttf (titles, 16 px, 2 px strokes), both made with PixelLab.
"""
import os
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "assets", "fonts")

# Bitmaps: rows top to bottom; the int is the row of the first line counted in pixels
# above the baseline (so 6 means the top row sits 6 px above the baseline).
CLEAN12 = {
    "<": (7, ["...#", "..#.", ".#..", "#...", ".#..", "..#.", "...#"]),
    ">": (7, ["#...", ".#..", "..#.", "...#", "..#.", ".#..", "#..."]),
    "~": (5, [".##..#", "#..##."]),
    "»": (6, ["#..#..", ".#..#.", "..#..#", ".#..#.", "#..#.."]),
}
ROUND16 = {
    "<": (10, ["....##", "..##..", "##....", "..##..", "....##"]),
    ">": (10, ["##....", "..##..", "....##", "..##..", "##...."]),
    "~": (7, [".###..##", "##..###.", "#.......".replace("#", ".")]),
    "»": (9, ["##..##..", ".##..##.", "..##..##", ".##..##.", "##..##.."]),
}


def add_glyphs(path, px, glyphs):
    font = TTFont(path)
    unit = font["head"].unitsPerEm / px
    glyf, hmtx, cmap_tables = font["glyf"], font["hmtx"], font["cmap"].tables
    order = font.getGlyphOrder()
    for ch, (top, rows) in glyphs.items():
        name = "uni%04X" % ord(ch)
        pen = TTGlyphPen(None)
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit != "#":
                    continue
                x0, x1 = c * unit, (c + 1) * unit
                y1 = (top - r) * unit
                y0 = y1 - unit
                pen.moveTo((x0, y0)); pen.lineTo((x0, y1)); pen.lineTo((x1, y1)); pen.lineTo((x1, y0))
                pen.closePath()
        glyph = pen.glyph()
        glyf[name] = glyph
        width = max(len(r) for r in rows)
        hmtx[name] = (int(round((width + 1) * unit)), 0)
        if name not in order:
            order.append(name)
        for t in cmap_tables:
            if t.isUnicode():
                t.cmap[ord(ch)] = name
    font.setGlyphOrder(order)
    font["maxp"].numGlyphs = len(order)
    font.save(path)
    print("added", "".join(glyphs), "to", os.path.basename(path))


if __name__ == "__main__":
    add_glyphs(os.path.join(FONTS, "KianaClean12.ttf"), 12, CLEAN12)
    add_glyphs(os.path.join(FONTS, "KianaRound16.ttf"), 16, ROUND16)
