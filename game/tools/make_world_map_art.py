#!/usr/bin/env python3
"""World map art (Dec 2026 UI redesign).

assets/ui/map/overworld.png is the PixelLab illustration of the overworld page: two
create_image_pixen maps (jobs 200d48d3 and 01ab2e3c, "top-down illustrated pixel-art
fantasy region map ...") cut and joined on the page's 9 x 2 screen grid, 44 x 72 px per
screen: Sunleaf Woods (3 columns), Willowbrook (2), Dunegate Pass (1), Sunscar Desert (3).
This script writes the dimmed copy the map shows for screens Kiana has not visited:
greyscale, pulled toward the panel navy, every pixel still fully opaque.

    python3 game/tools/make_world_map_art.py
"""
import os
from PIL import Image, ImageOps

MAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui", "map")
FILL = (26, 28, 64)


def main():
    src = Image.open(os.path.join(MAP, "overworld.png")).convert("RGB")
    grey = ImageOps.grayscale(src).convert("RGB")
    dim = Image.blend(grey, Image.new("RGB", src.size, FILL), 0.72)
    dim.save(os.path.join(MAP, "overworld_dim.png"))
    print("wrote overworld_dim.png", src.size)


if __name__ == "__main__":
    main()
