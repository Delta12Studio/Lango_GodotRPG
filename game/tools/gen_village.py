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


def build_additions(sc, put, prop):
    S = lambda path: sc.res("Script", path)
    T = lambda path: sc.res("Texture2D", path)
    # --- V2: the archery drills. Board by the road, targets south of it, hay hiding the last one.
    drill = {1: [(320, 486), (370, 486), (420, 486)],
             2: [(310, 488, 22, 1.8, 0.0), (370, 488, 26, 2.2, 0.6), (430, 488, 20, 1.6, 1.1)],
             3: [(370, 490, 0, 2, 0), (310, 488, 22, 1.5, 0.3), (430, 488, 22, 1.7, 0.9)]}
    names = {}
    for stage, items in drill.items():
        names[stage] = []
        for i, it in enumerate(items):
            x, y = it[0], it[1]
            props = {"script": S("res://scripts/puzzles/straw_target.gd"), "position": v2(x, y)}
            if len(it) > 2 and it[2]:
                props.update({"swing": it[2], "period": it[3], "phase": it[4]})
            nm = f"Drill{stage}Target{i + 1}"
            sc.node(nm, parent="Entities", props=props, kind="StaticBody2D")
            names[stage].append("../" + nm)
    sc.node("DrillHay", parent="Entities", props={
        "script": S("res://scripts/puzzles/hay_wall.gd"), "position": v2(370, 470)}, kind="StaticBody2D")
    sc.node("DrillBoard", parent="Entities", props={
        "script": S("res://scripts/puzzles/archery_drill.gd"), "position": v2(276, 446),
        "texture": T("res://assets/props/signpost.png"),
        "stage_1": paths(names[1]), "stage_2": paths(names[2]), "stage_3": paths(names[3]),
        "hay": 'NodePath("../DrillHay")'}, kind="StaticBody2D")
    # --- V3: Bram's ram pen (south-west corner) and the two runaway rams
    for x in (40, 104):                 # the pen's north fence, the gate gap at x 57-87
        prop("fence", x, 452, (34, 6))
    for y in (468, 484, 498):
        prop("barrel", 122, y, (16, 10))
    pen = "Rect2(26, 454, 88, 44)"
    for i, (x, y, rx) in enumerate([(240, 440, 40), (600, 446, 100)]):
        sc.node(f"Ram{i + 1}", parent="Entities", instance="res://scenes/npcs/ram.tscn", props={
            "position": v2(x, y), "pen": pen, "flag": f'&"bram_ram_{i + 1}"', "rest_spot": v2(rx, 484)})
    put(P + "heart_piece.tscn", 72, 478, "PenPiece", {"piece_id": '&"bram_rams"'}, name="PenPiece")
    sc.node("PenPieceGate", "Node", parent=".", props={
        "script": S("res://scripts/puzzles/flag_gate.gd"),
        "flags": 'Array[StringName]([&"bram_rams_thanked"])', "nodes": paths(["../Entities/PenPiece"])})
    # --- V1: the culvert grate behind Bram's farm, bolted from the cistern side
    sc.node("Culvert", parent="Entities", props={
        "script": S("res://scripts/puzzles/culvert_grate.gd"), "position": v2(240, 300),
        "texture": T("res://assets/props/village/culvert_grate.png")}, kind="StaticBody2D")
    sc.node("ToCistern", parent=".", instance=P + "warp.tscn", props={
        "position": v2(240, 292), "required_flag": '&"culvert_open"',
        "target_area": '"res://scenes/levels/well_bottom.tscn"', "target_spawn": '&"from_culvert"'})
    # --- S1: Mira's pattern pages lead from the well path to the hens' nest
    pages = [(728, 330, "A loose page of sewing patterns, Mira's neat handwriting in the margin."),
             (735, 196, "Another pattern page, trodden into the dirt. Hen tracks all over it."),
             (600, 196, "A third page, pecked full of holes. The hen tracks lead west around the pond."),
             (540, 120, "A page caught on a bush. Something is clucking very proudly nearby.")]
    for i, (x, y, text) in enumerate(pages):
        put(P + "page.tscn", x, y, "Page", {"text": '"' + text + '"'}, name=f"Page{i + 1}")
    prop("hen", 498, 100, (0, 0)); prop("hen", 526, 106, (0, 0), flip=True); prop("hay_bale", 500, 80, (22, 10))
    sc.node("TrailSecret", parent="Entities", props={
        "script": S("res://scripts/puzzles/flag_on_enter.gd"), "position": v2(512, 100),
        "flag": '&"satchel_trail_end"', "secret_id": '&"satchel_trail"', "size": v2(40, 30)}, kind="Area2D")
    # --- S2: the garden behind Kiana's cottage: the guardian post's old flag
    prop("guardian_banner", 910, 236, (8, 6))
    put(P + "heart_piece.tscn", 872, 236, "GardenPiece", {"piece_id": '&"hidden_garden"'}, name="GardenPiece")
    prop("flower_pot", 856, 226, (10, 6)); prop("flower_pot", 924, 214, (10, 6))
    put(P + "sign.tscn", 892, 214, "GardenSign", {
        "text": '"The guardian post\'s old banner, still flying where nobody looks. Somebody waters these flowers."'})
    sc.node("GardenSecret", parent="Entities", props={
        "script": S("res://scripts/puzzles/flag_on_enter.gd"), "position": v2(926, 250),
        "flag": '&"found_hidden_garden"', "secret_id": '&"hidden_garden"', "size": v2(24, 16)}, kind="Area2D")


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
    path([(928, 404), (928, 292)], 6)                     # a trail of flattened grass behind her house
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
        (0, 0, 960, 30), (0, 500, 960, 544),                    # top, bottom
        (0, 0, 22, 404), (0, 438, 22, 544),                     # west, gap = road from the woods
        (938, 0, 960, 404), (938, 438, 960, 544),               # east, gap = road to Dunegate Pass
        (466, 0, 494, 272),                                     # field | well: no way through
        (0, 258, 100, 286), (160, 258, 690, 286), (750, 258, 916, 286),   # top | bottom rows (gap behind Kiana's)
        (830, 186, 938, 196), (826, 186, 840, 258),             # the hidden garden's hedge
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
    tree_row(14, 566, 946, 566)   # trunks below the screen edge, canopy only
    tree_row(10, 64, 10, 380, 40); tree_row(10, 470, 10, 520, 40)
    tree_row(950, 64, 950, 380, 40); tree_row(950, 470, 950, 520, 40)
    tree_row(480, 60, 480, 250, 40)
    # hedge between the top and bottom rows (gaps at the field lane and the well path)
    tree_row(40, 280, 90, 280); tree_row(176, 280, 450, 280, 46)
    tree_row(510, 280, 680, 280, 46); tree_row(770, 280, 900, 280, 46)
    tree_row(842, 190, 930, 190, 30); tree_row(834, 214, 834, 250, 30)

    # =================================================== (0,1) west gate, farm, elder
    put(P + "sign.tscn", 70, 396, "Sign", {
        "text": '"West to Sunleaf Woods. The guardian practice yard is just south of the farm."'})
    prop("farmhouse", 120, 360, (92, 40), "Farmhouse", foot_off=(0, -4),
         text="Bram's farm", home="bram_home", door_offset=-18)
    prop("hay_bale", 186, 352, (24, 12))
    prop("hay_cart", 150, 490, (38, 14))
    prop("barrel", 176, 368, (18, 10))
    prop("scarecrow", 92, 318, (10, 6))
    prop("elder_house", 330, 370, (104, 44), "ElderHouse", foot_off=(0, -4),
         text="Rowan's house", home="elder_home", door_offset=18)
    prop("flower_pot", 268, 372, (12, 6)); prop("flower_pot", 392, 372, (12, 6))
    prop("lamp_post", 256, 404, (6, 6)); prop("lamp_post", 450, 446, (6, 6))
    put(P + "tree.tscn", 430, 330, "Tree")   # the old oak
    put(P + "bush.tscn", 300, 492, "Bush")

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
    for x, y in [(520, 492), (900, 488), (860, 494)]:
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
    for x, y in [(540, 200), (560, 60), (880, 70), (700, 220), (640, 210)]:
        put(P + "bush.tscn", x, y, "Bush")
    put(P + "tree.tscn", 900, 150, "Tree"); put(P + "tree.tscn", 530, 130, "Tree")
    sc.node("Satchel", "Area2D", parent="Entities", props={
        "position": v2(512, 92),
        "script": sc.res("Script", "res://scripts/quests/quest_pickup.gd"),
        "quest_id": '&"lost_satchel"', "stage": 0, "item_id": '&"satchel"', "flag": '&"found_satchel"',
        "message": '"You found Mira\'s Satchel in the hens\' nest! A white star is stitched on the flap. Better take it back to her."'})

    # Practice targets are props, so strikes here cannot award drops or advance quests.
    for x in (143, 184, 225, 266):
        prop("fence", x, 496, (34, 6))
    for i, x in enumerate((158, 238)):
        sc.node(f"PracticePost{i}", parent="Entities", instance=PROP, props={
            "script": sc.res("Script", "res://scripts/props/practice_post.gd"),
            "position": v2(x, 477), "texture": sc.res("Texture2D", VP + "scarecrow.png"),
            "footprint": v2(0, 0)})  # no wall collision, the spell line can hit both
    prop("hay_bale", 110, 498, (22, 10))
    put(P + "sign.tscn", 282, 470, "Sign", {
        "text": '"Guardian practice yard. Strike both posts with one spin. Archers: read the drill board."'})
    put(P + "sign.tscn", 540, 389, "Sign", {
        "text": '"Village notices. Elder Rowan is west by the old oak. Guardian practice and archery drills south of the farm. Pip\'s Pantry: sunup till dusk. LOST: two rams, ask Bram."'})
    prop("carrots", 764, 375, (0, 0))
    prop("pumpkin", 748, 379, (0, 0))
    prop("flower_pot", 835, 369, (10, 6))
    prop("flower_pot", 910, 369, (10, 6))
    prop("fence", 836, 398, (34, 6))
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
    sc.node("WellRopeGate", "Node", parent=".", props={
        "script": sc.res("Script", "res://scripts/puzzles/flag_gate.gd"),
        "flags": 'Array[StringName]([&"well_rope_back"])', "nodes": paths(["../Entities/WellRope"])})
    # =================================================== new: drills, rams, the culvert, the trail, the garden
    build_additions(sc, put, prop)

    # =================================================== villagers
    def villager(name, char, x, y, dialogue, marker_if="", facing="south", night=None, away=False):
        props = {"character": f'"{char}"', "dialogue_id": f'"{dialogue}"', "facing": f'"{facing}"'}
        if night:
            props["night_position"] = v2(*night[:2])
            props["night_facing"] = f'"{night[2]}"'
        if away:
            props["night_away"] = "true"
        if marker_if:
            props["marker_if"] = f'"{marker_if}"'
        sc.node(name, parent="Entities", instance=NPC, props={"position": v2(x, y), **props})

    villager("Pip", "pip", 646, 384, "pip_shop", away=True)
    villager("Mira", "mira", 600, 410, "mira",
             "!quest_active:lost_satchel and !quest_done:lost_satchel or quest:lost_satchel=1", away=True)
    villager("Elder", "elder", 300, 400, "elder", "!quest_active:goblin_king and !quest_done:goblin_king",
             night=(400, 476, "west"))
    villager("Bram", "bram", 236, 372, "bram",
             "!quest_active:cabbage_slimes and !quest_done:cabbage_slimes or quest:cabbage_slimes=1", away=True)
    villager("Tobi", "tobi", 520, 450, "tobi", night=(840, 140, "west"))
    villager("Hilda", "hilda", 916, 450, "hilda", "!flag:met_hilda", "west", night=(890, 476, "east"))

    # Bram's quest: the field slimes only show up once he asks for help.
    sc.node("CabbageSlimes", "Node", parent=".", props={
        "script": sc.res("Script", "res://scripts/quests/quest_kill_group.gd"),
        "quest_id": '&"cabbage_slimes"', "stage": 0, "flag": '&"cabbage_field_cleared"',
        "enemies": paths([f"../Entities/FieldSlime{i}" for i in range(1, 5)]),
        "message": '"The cabbage field is quiet again. Bram will be glad to hear it!"'})

    # --- exits
    sc.node("ToForest", parent=".", instance=P + "warp.tscn", props={
        "position": v2(2, ROAD_Y + 2), "rotation": "1.5708",
        "target_area": '"res://scenes/levels/overworld.tscn"', "target_spawn": '&"from_village"'})
    sc.node("ToDunegate", parent=".", instance=P + "warp.tscn", props={
        "position": v2(958, ROAD_Y + 2), "rotation": "1.5708",
        "target_area": '"res://scenes/levels/desert_pass.tscn"', "target_spawn": '&"from_forest"'})

    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": v2(40, ROAD_Y + 2)})
    sc.node("from_forest", "Marker2D", "Spawns", {"position": v2(40, ROAD_Y + 2)})
    sc.node("from_dunegate", "Marker2D", "Spawns", {"position": v2(918, ROAD_Y + 2)})
    sc.node("from_well", "Marker2D", "Spawns", {"position": v2(810, 134)})
    sc.node("from_culvert", "Marker2D", "Spawns", {"position": v2(240, 324)})
    for marker, pos in house_returns.items():
        sc.node(marker, "Marker2D", "Spawns", {"position": pos})
    sc.node("DayNight", parent=".", instance="res://scenes/vfx/day_night.tscn")
    sc.node("Weather", parent=".", instance="res://scenes/vfx/weather.tscn", props={
        "mode": 3, "auto_fireflies": "true"})
    sc.save("scenes/levels/village.tscn")


if __name__ == "__main__":
    build_village()
    print("village written")
