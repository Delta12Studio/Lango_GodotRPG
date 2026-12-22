"""Slice the approved Version C courtyard into reusable scenery.

python courtyard.py /path/to/approved.png output_directory

Source coordinates refer to the supplied 1672 by 941 master. Pack the
architecture separately from the playfield, and lift props off the ground.
The game's original TileMapLayer remains responsible for collision.
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw


def pack(source, dest):
    art = Image.open(source).convert("RGB")
    if art.size != (1672, 941):
        raise ValueError(f"Expected Version C 1672x941 master, got {art.size}")
    dest.mkdir(parents=True, exist_ok=True)

    def save(name, tile):
        tile = tile.convert("RGBA")
        # Binary edges and a local indexed palette for every module.
        alpha = tile.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
        tile = tile.convert("RGB").quantize(127, dither=Image.Dither.NONE).convert("RGBA")
        tile.putalpha(alpha)
        tile.paste((0, 0, 0, 0), mask=alpha.point(lambda a: 255-a))
        tile.save(dest / (name + ".png"), optimize=True)

    def cut(box, size):
        return art.crop(box).resize(size, Image.Resampling.LANCZOS)

    # Cap, masonry with banners, sun lintel, masonry, cap. The lower
    # crenellations and the central stair are independently positioned.
    for label, top, base, height, cuts in [
        ("north", 0, 154, 88, [0, 276, 641, 1031, 1396, 1672]),
        ("south", 796, 941, 84, [0, 276, 658, 1014, 1396, 1672]),
    ]:
        for i, (x, x2) in enumerate(zip(cuts, cuts[1:])):
            width = round(x2 * 960 / 1672) - round(x * 960 / 1672)
            panel = cut((x, top, x2, base), (width, height))
            if label == "north" and i in (1, 3):
                # Blue inner standards use the same cloth values. Keep the
                # gold sun and embroidered hems in their original colours.
                x0 = 131 if i == 1 else 40
                for u in range(x0, x0 + 39):
                    for v in range(10, 78):
                        r, g, b = panel.getpixel((u, v))
                        if r > 1.65 * g and r > 1.3 * b:
                            panel.putpixel((u, v), (b, (r + 2 * g) // 3, r))
            save(f"{label}_{i}", panel)
    for side, x in [("west", 0), ("east", 1672-105)]:
        for i, (top, base, h) in enumerate([(154, 375, 127), (375, 530, 89), (530, 796, 152)]):
            save(f"{side}_{i}", cut((x, top, x+105, base), (60, h)))

    # Four corner aprons, plus the central inlaid stone and eight
    # interchangeable sandstone courses. Keep all props off these tiles.
    for side, x in [("west", 105), ("east", 1672-338)]:
        save(side + "_apron", cut((x, 154, x+233, 375), (134, 127)))
        save(side + "_ivy", cut((x, 530, x+233, 796), (134, 152)))
    save("compass", cut((585, 168, 1087, 620), (288, 260)))
    for i, (x, y) in enumerate([(344, 155), (1095, 154), (1136, 240), (165, 372),
                                (336, 321), (1240, 385), (108, 479), (1205, 682)]):
        save(f"paving_{i}", cut((x, y, x+205, y+103), (120, 60)))

    # Cut the post and sign by their outer contours. Keep the attackable
    # silhouette separate from its shadow so wobble pivots around the feet.
    def prop(name, box, size, contour):
        image = art.crop(box).convert("RGBA")
        mask = Image.new("L", image.size)
        ImageDraw.Draw(mask).polygon([(x-box[0], y-box[1]) for x,y in contour], fill=255)
        image.putalpha(mask)
        save(name, image.resize(size, Image.Resampling.NEAREST))

    prop("post", (370, 529, 500, 699), (68, 88), [
        (417, 541), (420, 534), (432, 530), (448, 533), (451, 542), (468, 548),
        (471, 557), (461, 566), (450, 570), (451, 579), (480, 587), (483, 592),
        (497, 594), (499, 603), (494, 609), (482, 607), (477, 615), (458, 609),
        (460, 653), (449, 647), (445, 657), (439, 650), (439, 674), (466, 664),
        (457, 677), (470, 691), (434, 697), (399, 693), (406, 680), (399, 665),
        (426, 671), (426, 648), (419, 655), (414, 642), (406, 645), (409, 601),
        (389, 598), (386, 590), (372, 587), (371, 574), (389, 575), (392, 570),
        (415, 575), (416, 567), (399, 559), (397, 551), (404, 544)])
    prop("board", (621, 681, 697, 796), (40, 58), [
        (624, 693), (649, 691), (652, 683), (663, 683), (669, 689), (690, 687),
        (694, 693), (694, 733), (668, 740), (668, 770), (684, 762), (681, 776),
        (689, 788), (657, 794), (627, 788), (636, 781), (631, 763), (649, 770),
        (649, 742), (627, 743), (623, 736)])


if __name__ == "__main__":
    pack(Path(sys.argv[1]), Path(sys.argv[2]))
