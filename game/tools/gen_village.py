#!/usr/bin/env python3
"""Builds Willowbrook, the first village (between Sunleaf Woods and Dunegate Pass).

    python3 game/tools/gen_village.py

Writes scenes/levels/village.tscn: 2x2 screens on the overworld grass/dirt/water tiles.

  (0,0) Bram's cabbage field (quest: Slimes in the Cabbages)   (1,0) the old well and the pond (Mira's satchel)
  (0,1) west gate from the woods, Bram's farm, Elder Rowan       (1,1) village square: Pip's stall, Mira, east gate (Hilda)

Re-running overwrites hand edits to village.tscn, like gen_levels.py does for its levels.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_levels import (GAME, TILE, RW, RH, load_meta, cells_bytes, Scene, v2, paths, add_bounds,  # noqa: E402
                        P, O, E)

VP = "res://assets/props/village/"
PROP = "res://scenes/props/village_prop.tscn"
NPC = "res://scenes/npcs/villager.tscn"


def build_village():
    gd = load_meta("grass_dirt")
    wg = load_meta("water_grass")
    T_DIRT, T_GRASS, T_WATER = 0, 1, 2
    look0 = {tuple(T_DIRT if c == "lower" else T_GRASS for c in t["c"]): t["atlas"] for t in gd}
    look1 = {tuple(T_WATER if c == "lower" else T_GRASS for c in t["c"]): t["atlas"] for t in wg}

    W, H = 2 * RW, 2 * RH                       # 60 x 34 tiles, 960 x 544 px
    V = [[T_GRASS] * (W + 1) for _ in range(H + 1)]

    def disc(cx, cy, rx, ry, val):
        for vy in range(H + 1):
            for vx in range(W + 1):
                if ((vx * TILE - cx) / rx) ** 2 + ((vy * TILE - cy) / ry) ** 2 <= 1.0:
                    V[vy][vx] = val

    def rect(x0, y0, x1, y1, val):
        for vy in range(H + 1):
            for vx in range(W + 1):
                if x0 <= vx * TILE <= x1 and y0 <= vy * TILE <= y1:
                    V[vy][vx] = val

    def path(pts, width=22):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) / 4) + 1
            for i in range(n + 1):
                t = i / n
                disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width, width, T_DIRT)

    ROAD_Y = 420
    path([(0, ROAD_Y), (960, ROAD_Y)])                     # the east-west road
    disc(720, 410, 120, 70, T_DIRT)                        # village square
    path([(720, 380), (720, 150), (800, 120)], 18)         # square -> old well
    disc(810, 118, 44, 30, T_DIRT)                         # yard around the well
    path([(200, ROAD_Y), (200, 330), (130, 300), (130, 230)], 16)   # farm lane -> field gap
    rect(48, 64, 416, 208, T_DIRT)                         # the tilled cabbage field
    path([(330, ROAD_Y), (330, 380)], 14)                  # elder's front path
    disc(200, 476, 80, 31, T_DIRT)                        # guardian practice yard
    path([(200, 420), (200, 460)], 12)
    path([(870, 420), (870, 366)], 14)                    # Kiana's garden gate
    disc(661, 171, 24, 12, T_DIRT)                        # worn bank beside the old well
    disc(620, 110, 64, 44, T_WATER)                        # the pond by the well
    # keep a vertex of grass between dirt and water (no dirt/water transition tiles)
    for vy in range(H + 1):
        for vx in range(W + 1):
            if V[vy][vx] == T_DIRT:
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = vy + dy, vx + dx
                        if 0 <= yy <= H and 0 <= xx <= W and V[yy][xx] == T_WATER:
                            V[yy][xx] = T_GRASS

    cells, missing = {}, 0
    for ty in range(H):
        for tx in range(W):
            key = (V[ty][tx], V[ty][tx + 1], V[ty + 1][tx], V[ty + 1][tx + 1])
            if T_WATER in key:
                a, src = look1.get(key), 1
            else:
                a, src = look0.get(key), 0
            if a is None:
                missing += 1
                a, src = look0[(T_GRASS,) * 4], 0
            cells[(tx, ty)] = (src, a[0], a[1])
    assert missing == 0, f"village: {missing} cells had no matching tile"

    rng = random.Random(23)
    sc = Scene()
    sc.node("Willowbrook", "Node2D", parent=None, props={
        "script": sc.res("Script", "res://scripts/core/area.gd"),
        "area_name": '"Willowbrook"'})
    sc.node("Ground", "TileMapLayer", props={
        "z_index": -10,
        "tile_map_data": f"PackedByteArray({cells_bytes(cells)})",
        "tile_set": sc.res("TileSet", "res://assets/tiles/overworld_tiles.tres")})

    # Tree walls (collision bands); gaps are the exits and the paths between screens.
    bands = [
        (0, 0, 960, 30), (0, 514, 960, 544),                    # top, bottom
        (0, 0, 22, 404), (0, 438, 22, 544),                     # west, gap = road from the woods
        (938, 0, 960, 404), (938, 438, 960, 544),               # east, gap = road to Dunegate Pass
        (466, 0, 494, 272),                                     # field | well: no way through
        (0, 258, 100, 286), (160, 258, 690, 286), (750, 258, 960, 286),   # top | bottom rows
    ]
    add_bounds(sc, bands)
    sc.node("Entities", "Node2D", props={"y_sort_enabled": "true"})
    n = [0]

    def put(scene, x, y, base="Obj", props=None, name=None):
        n[0] += 1
        sc.node(name or f"{base}{n[0]}", parent="Entities", instance=scene,
                props={"position": v2(round(x), round(y)), **(props or {})})

    house_returns = {}

    def prop(tex, x, y, foot=(16, 8), base=None, text=None, flip=False, foot_off=None,
             name=None, home=None, door_offset=0):
        props = {"texture": sc.res("Texture2D", VP + tex + ".png"), "footprint": v2(*foot)}
        if foot_off:
            props["footprint_offset"] = v2(*foot_off)
        if flip:
            props["flip"] = "true"
        if text:
            props["text"] = '"' + text.replace('"', '\\"') + '"'
        if home:
            props["interior"] = f'"res://scenes/levels/{home}.tscn"'
            props["door_offset"] = f"{door_offset}.0"
            house_returns["from_" + home] = v2(x + door_offset, y + 18)
        put(PROP, x, y, base or tex.title().replace("_", ""), props, name)

    def tree_row(x0, y0, x1, y1, step=38):
        k = max(1, int(math.hypot(x1 - x0, y1 - y0) // step))
        for i in range(k + 1):
            t = i / k
            put(P + "tree.tscn", x0 + (x1 - x0) * t + rng.randint(-4, 4),
                y0 + (y1 - y0) * t + rng.randint(-3, 3), "Tree")

    # --- frame of trees
    tree_row(10, 24, 950, 24)
    tree_row(14, 538, 946, 538)
    tree_row(10, 64, 10, 380, 40); tree_row(10, 470, 10, 520, 40)
    tree_row(950, 64, 950, 380, 40); tree_row(950, 470, 950, 520, 40)
    tree_row(480, 60, 480, 250, 40)
    # hedge between the top and bottom rows (gaps at the field lane and the well path)
    tree_row(40, 280, 90, 280); tree_row(176, 280, 450, 280, 46)
    tree_row(510, 280, 680, 280, 46); tree_row(770, 280, 930, 280, 46)

    # =================================================== (0,1) west gate, farm, elder
    put(P + "sign.tscn", 70, 396, "Sign", {
        "text": '"West to Sunleaf Woods. The guardian practice yard is just south of the farm."'})
    prop("farmhouse", 120, 360, (92, 40), "Farmhouse", foot_off=(0, -4),
         text="Bram's farm", home="bram_home", door_offset=-18)
    prop("hay_bale", 186, 352, (24, 12))
    prop("hay_cart", 60, 470, (38, 14))
    prop("barrel", 176, 368, (18, 10))
    prop("scarecrow", 92, 300, (10, 6))
    prop("elder_house", 330, 370, (104, 44), "ElderHouse", foot_off=(0, -4),
         text="Rowan's house", home="elder_home", door_offset=18)
    prop("flower_pot", 268, 372, (12, 6)); prop("flower_pot", 392, 372, (12, 6))
    prop("bench", 410, 470, (30, 10))
    prop("lamp_post", 256, 404, (6, 6)); prop("lamp_post", 450, 446, (6, 6))
    put(P + "tree.tscn", 430, 330, "Tree")   # the old oak
    for x, y in [(70, 500), (300, 500)]:
        put(P + "bush.tscn", x, y, "Bush")

    # =================================================== (1,1) village square, east gate
    prop("shop_stall", 690, 372, (86, 26), "ShopStall", foot_off=(0, -2),
         text="Pip's Pantry. Talk to Pip to shop.")
    prop("crates", 750, 370, (30, 14)); prop("barrel", 628, 372, (18, 10))
    prop("clay_pot", 610, 378, (12, 6))
    prop("cottage", 560, 360, (96, 40), "MiraCottage", foot_off=(0, -4),
         text="Mira's cottage", home="mira_home", door_offset=-4)
    prop("cottage", 870, 360, (96, 40), "Cottage", flip=True, foot_off=(0, -4),
         text="Kiana's home", home="kiana_home", door_offset=4)
    prop("well", 790, 476, (34, 16), "SquareWell", text="A deep stone well. The water is cool and clear.")
    prop("bench", 620, 476, (30, 10)); prop("flower_pot", 664, 478, (12, 6))
    prop("lamp_post", 516, 404, (6, 6)); prop("lamp_post", 806, 404, (6, 6))
    prop("hen", 560, 470, (0, 0)); prop("hen", 584, 486, (0, 0), flip=True)
    for x, y in [(520, 500), (900, 492), (860, 500)]:
        put(P + "bush.tscn", x, y, "Bush")
    put(P + "sign.tscn", 910, 396, "Sign", {
        "text": '"West to Elder Rowan by the old oak. North to the pond. East to Dunegate Pass."'})

    # =================================================== (0,0) Bram's cabbage field
    for x in range(64, 420, 40):            # field fence (south side, gap at the lane)
        if not 100 <= x <= 160:
            prop("fence", x + 12, 228, (34, 6))
    for row, y in enumerate((96, 136, 176)):
        for col, x in enumerate(range(80, 400, 36)):
            if (row, col) in ((1, 3), (1, 4), (0, 6), (2, 1), (2, 7)):
                continue   # a few eaten ones
            prop("cabbage", x + (8 if row % 2 else 0), y, (0, 0))
    prop("carrots", 440, 120, (0, 0)); prop("carrots", 440, 170, (0, 0))
    prop("pumpkin", 36, 120, (0, 0)); prop("pumpkin", 40, 190, (0, 0))
    put(P + "sign.tscn", 91, 246, "Sign", {"text": '"Bram\'s cabbages. Keep out, slimes! (That means you.)"'})
    for i, (x, y) in enumerate([(150, 84), (296, 94), (208, 128), (371, 130)]):
        put(E + "slime.tscn", x, y, "FieldSlime", name=f"FieldSlime{i + 1}")

    # =================================================== (1,0) the old well and the pond
    # The old well: interact to climb down the rope into the Bottom of the Old Well (a secret cave).
    n[0] += 1
    sc.node(f"OldWell{n[0]}", parent="Entities", instance=PROP, props={
        "script": sc.res("Script", "res://scripts/props/secret_well.gd"),
        "position": v2(810, 110), "texture": sc.res("Texture2D", VP + "well.png"), "footprint": v2(34, 16),
        "text": '"The old well. Someone carved \\"M + T\\" into the stones."'})
    prop("flower_pot", 860, 140, (12, 6)); prop("barrel", 760, 92, (18, 10))
    for x, y in [(540, 200), (560, 60), (900, 210), (880, 70), (700, 220), (640, 210)]:
        put(P + "bush.tscn", x, y, "Bush")
    put(P + "tree.tscn", 900, 150, "Tree"); put(P + "tree.tscn", 530, 130, "Tree")
    sc.node("Satchel", "Area2D", parent="Entities", props={
        "position": v2(656, 174),
        "script": sc.res("Script", "res://scripts/quests/quest_pickup.gd"),
        "quest_id": '&"lost_satchel"', "stage": 0, "item_id": '&"satchel"', "flag": '&"found_satchel"',
        "message": '"You found Mira\'s Satchel! A white star is stitched on the flap. Better take it back to her."'})

    # Practice targets are props, so strikes here cannot award drops or advance quests.
    for x in (143, 184, 225, 266):
        prop("fence", x, 504, (34, 6))
    for i, x in enumerate((158, 238)):
        sc.node(f"PracticePost{i}", parent="Entities", instance=PROP, props={
            "script": sc.res("Script", "res://scripts/props/practice_post.gd"),
            "position": v2(x, 477), "texture": sc.res("Texture2D", VP + "scarecrow.png"),
            "footprint": v2(0, 0)})  # no wall collision, the spell line can hit both
    prop("hay_bale", 110, 498, (22, 10))
    put(P + "sign.tscn", 282, 470, "Sign", {
        "text": '"Guardian practice yard. Strike both posts with one spin, or line them up for a spell."'})
    put(P + "sign.tscn", 540, 389, "Sign", {
        "text": '"Village notices. Elder Rowan is west by the old oak. Guardian practice is open south of the farm."'})
    prop("carrots", 764, 375, (0, 0))
    prop("pumpkin", 748, 379, (0, 0))
    prop("flower_pot", 835, 369, (10, 6))
    prop("flower_pot", 910, 369, (10, 6))
    prop("fence", 836, 398, (34, 6))
    prop("fence", 910, 381, (34, 6))
    prop("scarecrow", 397, 79, (10, 6))
    prop("barrel", 47, 86, (16, 8))
    prop("hay_bale", 396, 208, (24, 10))
    prop("hen", 423, 212, (0, 0), flip=True)
    prop("bench", 591, 184, (30, 8))
    prop("hen", 626, 172, (0, 0))
    put(P + "bush.tscn", 676, 185, "Bush")
    prop("fence", 849, 106, (34, 6))
    sc.node("WellRope", "Sprite2D", "Entities", {
        "texture": sc.res("Texture2D", "res://assets/props/secrets/well_rope.png"),
        "position": v2(819, 111), "offset": v2(0, -13),
        "region_enabled": "true", "region_rect": "Rect2(0, 25, 11, 26)"})
    for name, pos, secret, tex in [
            ("LastSeedling", (332, 176), "bram_bloom", "cabbage"),
            ("GardenPot", (818, 386), "home_bloom", "flower_pot")]:
        sc.node(name, parent="Entities", instance=PROP, props={
            "script": sc.res("Script", "res://scripts/props/bloom_plot.gd"),
            "position": v2(*pos), "texture": sc.res("Texture2D", VP + tex + ".png"),
            "footprint": v2(10, 5), "secret_id": f'&"{secret}"'})

    # =================================================== villagers
    def villager(name, char, x, y, dialogue, marker_if="", facing="south"):
        props = {"character": f'"{char}"', "dialogue_id": f'"{dialogue}"', "facing": f'"{facing}"'}
        if marker_if:
            props["marker_if"] = f'"{marker_if}"'
        sc.node(name, parent="Entities", instance=NPC, props={"position": v2(x, y), **props})

    villager("Pip", "pip", 646, 384, "pip_shop")
    villager("Mira", "mira", 600, 410, "mira",
             "!quest_active:lost_satchel and !quest_done:lost_satchel or quest:lost_satchel=1")
    villager("Elder", "elder", 300, 400, "elder", "!quest_active:goblin_king and !quest_done:goblin_king")
    villager("Bram", "bram", 236, 372, "bram",
             "!quest_active:cabbage_slimes and !quest_done:cabbage_slimes or quest:cabbage_slimes=1")
    villager("Tobi", "tobi", 520, 450, "tobi")
    villager("Hilda", "hilda", 916, 450, "hilda", "!flag:met_hilda", "west")

    # Bram's quest: the field slimes only show up once he asks for help.
    sc.node("CabbageSlimes", "Node", parent=".", props={
        "script": sc.res("Script", "res://scripts/quests/quest_kill_group.gd"),
        "quest_id": '&"cabbage_slimes"', "stage": 0, "flag": '&"cabbage_field_cleared"',
        "enemies": paths([f"../Entities/FieldSlime{i}" for i in range(1, 5)]),
        "message": '"The cabbage field is quiet again. Bram will be glad to hear it!"'})

    # --- exits
    sc.node("ToForest", parent=".", instance=P + "warp.tscn", props={
        "position": v2(2, ROAD_Y + 2), "rotation": "1.5708",
        "target_area": '"res://scenes/levels/overworld.tscn"', "target_spawn": '&"from_dunegate"'})
    sc.node("ToDunegate", parent=".", instance=P + "warp.tscn", props={
        "position": v2(958, ROAD_Y + 2), "rotation": "1.5708",
        "target_area": '"res://scenes/levels/desert_pass.tscn"', "target_spawn": '&"from_forest"'})

    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": v2(40, ROAD_Y + 2)})
    sc.node("from_forest", "Marker2D", "Spawns", {"position": v2(40, ROAD_Y + 2)})
    sc.node("from_dunegate", "Marker2D", "Spawns", {"position": v2(918, ROAD_Y + 2)})
    sc.node("from_well", "Marker2D", "Spawns", {"position": v2(810, 134)})
    for marker, pos in house_returns.items():
        sc.node(marker, "Marker2D", "Spawns", {"position": pos})
    sc.node("DayNight", parent=".", instance="res://scenes/vfx/day_night.tscn")
    sc.node("Weather", parent=".", instance="res://scenes/vfx/weather.tscn", props={
        "mode": 3, "auto_fireflies": "true"})
    sc.save("scenes/levels/village.tscn")


if __name__ == "__main__":
    build_village()
    print("village written")
