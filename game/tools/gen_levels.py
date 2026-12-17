#!/usr/bin/env python3
"""Builds the milestone levels from code: TileSets with collision + the
overworld and mini-dungeon area scenes.

    python3 game/tools/gen_levels.py        (from the repo root, or anywhere)

Writes:
  assets/tiles/overworld_tiles.tres   grass / dirt / water (water collides, layer 1)
  assets/tiles/dungeon_tiles.tres     sandstone floor / tall wall (wall collides, layer 1)
  scenes/levels/overworld.tscn        Sunleaf Woods, 2x2 screens
  scenes/levels/dungeon.tscn          Mossroot Shrine, 5 rooms

Terrain is laid out on a VERTEX grid (one value per tile corner), then every
cell picks the PixelLab Wang tile whose corners match. The scenes are plain
Godot scenes afterwards: re-running this script overwrites hand edits, so once
the layouts settle, edit the .tscn files in the editor instead.
"""
import json
import math
import os
import random
import struct

GAME = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TILE = 16
RW, RH = 30, 17            # room size in tiles
RPX, RPY = RW * TILE, RH * TILE

# --------------------------------------------------------------------------- tiles


def load_meta(name):
    with open(os.path.join(GAME, "assets/tiles/pixellab", name + ".json")) as f:
        d = json.load(f)
    tiles = []
    for t in d["tileset_data"]["tiles"]:
        bb = t["bounding_box"]
        tiles.append({
            "atlas": (bb["x"] // TILE, bb["y"] // TILE),
            "c": (t["corners"]["NW"], t["corners"]["NE"], t["corners"]["SW"], t["corners"]["SE"]),
            "p": t["pattern_4x4"],
        })
    return tiles


QUAD = {  # quadrant rects (relative to tile centre) for NW, NE, SW, SE
    0: (-8, -8, 0, 0), 1: (0, -8, 8, 0), 2: (-8, 0, 0, 8), 3: (0, 0, 8, 8)}


def quad_polys(blocked):
    """Merge blocked quadrants (bool[4]) into a few rectangles."""
    nw, ne, sw, se = blocked
    rects = []
    if nw and ne and sw and se:
        return [(-8, -8, 8, 8)]
    if nw and ne:
        rects.append((-8, -8, 8, 0)); nw = ne = False
    if sw and se:
        rects.append((-8, 0, 8, 8)); sw = se = False
    if nw and sw:
        rects.append((-8, -8, 0, 8)); nw = sw = False
    if ne and se:
        rects.append((0, -8, 8, 8)); ne = se = False
    for i, b in enumerate((nw, ne, sw, se)):
        if b:
            rects.append(QUAD[i])
    return rects


def poly_str(r):
    x0, y0, x1, y1 = r
    return f"PackedVector2Array({x0}, {y0}, {x1}, {y0}, {x1}, {y1}, {x0}, {y1})"


CORNER_BITS = ("top_left_corner", "top_right_corner", "bottom_left_corner", "bottom_right_corner")


def write_tileset(path, sources, terrains):
    """sources: list of (texture_path, [ (atlas, corner_terrain_ids[4], blocked[4]) ])"""
    out = ['[gd_resource type="TileSet" format=3]\n']
    for i, (tex, _) in enumerate(sources):
        out.append(f'[ext_resource type="Texture2D" path="{tex}" id="t{i}"]')
    out.append("")
    for i, (_, tiles) in enumerate(sources):
        out.append(f'[sub_resource type="TileSetAtlasSource" id="src{i}"]')
        out.append(f'texture = ExtResource("t{i}")')
        out.append("texture_region_size = Vector2i(16, 16)")
        for atlas, tids, blocked in tiles:
            k = f"{atlas[0]}:{atlas[1]}/0"
            out.append(f"{k} = 0")
            out.append(f"{k}/terrain_set = 0")
            out.append(f"{k}/terrain = {max(set(tids), key=tids.count)}")
            for bit, tid in zip(CORNER_BITS, tids):
                out.append(f"{k}/terrains_peering_bit/{bit} = {tid}")
            for j, r in enumerate(quad_polys(blocked)):
                out.append(f"{k}/physics_layer_0/polygon_{j}/points = {poly_str(r)}")
        out.append("")
    out.append("[resource]")
    out.append("physics_layer_0/collision_layer = 1")
    out.append("physics_layer_0/collision_mask = 0")
    out.append("terrain_set_0/mode = 1")
    for i, (name, color) in enumerate(terrains):
        out.append(f'terrain_set_0/terrain_{i}/name = "{name}"')
        out.append(f"terrain_set_0/terrain_{i}/color = Color({color})")
    for i in range(len(sources)):
        out.append(f'sources/{i} = SubResource("src{i}")')
    with open(os.path.join(GAME, path), "w") as f:
        f.write("\n".join(out) + "\n")


def cells_bytes(cells):
    """cells: {(x, y): (source, ax, ay)} -> TileMapLayer.tile_map_data ints."""
    b = struct.pack("<H", 0)
    for (x, y), (s, ax, ay) in sorted(cells.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        b += struct.pack("<hhHHHH", x, y, s, ax, ay, 0)
    return ", ".join(str(v) for v in b)


# --------------------------------------------------------------------------- scene writer


class Scene:
    def __init__(self):
        self.ext, self.subs, self.nodes = [], [], []

    def res(self, kind, path):
        for i, (k, p) in enumerate(self.ext):
            if p == path:
                return f'ExtResource("e{i + 1}")'
        self.ext.append((kind, path))
        return f'ExtResource("e{len(self.ext)}")'

    def sub(self, kind, props):
        sid = f"s{len(self.subs) + 1}"
        self.subs.append((kind, sid, props))
        return f'SubResource("{sid}")'

    def node(self, name, kind=None, parent=".", props=None, instance=None, groups=None):
        head = f'[node name="{name}"'
        if kind:
            head += f' type="{kind}"'
        if parent is not None:
            head += f' parent="{parent}"'
        if instance:
            head += f" instance={self.res('PackedScene', instance)}"
        if groups:
            head += " groups=[" + ", ".join(f'"{g}"' for g in groups) + "]"
        s = head + "]\n"
        for k, v in (props or {}).items():
            s += f"{k} = {v}\n"
        self.nodes.append(s)

    def save(self, path):
        out = ["[gd_scene format=3]\n"]
        for i, (k, p) in enumerate(self.ext):
            out.append(f'[ext_resource type="{k}" path="{p}" id="e{i + 1}"]')
        out.append("")
        for k, sid, props in self.subs:
            out.append(f'[sub_resource type="{k}" id="{sid}"]')
            for kk, vv in props.items():
                out.append(f"{kk} = {vv}")
            out.append("")
        out += self.nodes
        with open(os.path.join(GAME, path), "w") as f:
            f.write("\n".join(out))


def v2(x, y):
    return f"Vector2({x:g}, {y:g})"


def paths(lst):
    return "Array[NodePath]([" + ", ".join(f'NodePath("{p}")' for p in lst) + "])"


def add_bounds(sc, rects, parent="Bounds"):
    sc.node(parent, "StaticBody2D", props={"collision_layer": 1, "collision_mask": 0})
    for i, (x0, y0, x1, y1) in enumerate(rects):
        shape = sc.sub("RectangleShape2D", {"size": v2(x1 - x0, y1 - y0)})
        sc.node(f"R{i}", "CollisionShape2D", parent, {"position": v2((x0 + x1) / 2, (y0 + y1) / 2), "shape": shape})


P = "res://scenes/props/"
O = "res://scenes/objects/"
E = "res://scenes/enemies/"

# =========================================================================== OVERWORLD


def build_overworld():
    """Sunleaf Woods, 3x2 screens. Columns: Mirewater (west), Old Grove over Guardian's Rest
    (middle), Shrine Clearing and the Ruined Watchtower over the Woodcutters' Camp (east).
    Every puzzle belongs to someone: the old guardian post built the training ground, the
    watchtower and the oath stone; a hunter hung the cache; the wolves keep the den."""
    gd = load_meta("grass_dirt")      # lower dirt, upper grass
    wg = load_meta("water_grass")     # lower water, upper grass
    bg = load_meta("bog_water")       # lower bog water, upper grass (same grass base tile)
    T_DIRT, T_GRASS, T_WATER, T_BOG = 0, 1, 2, 3

    def tl(tiles, lower_id, upper_id, blocked_lower):
        out, look = [], {}
        for t in tiles:
            ids = [lower_id if c == "lower" else upper_id for c in t["c"]]
            blocked = [c == "lower" and blocked_lower for c in t["c"]]
            out.append((t["atlas"], ids, blocked))
            look[tuple(ids)] = t["atlas"]
        return out, look

    src0, look0 = tl(gd, T_DIRT, T_GRASS, False)
    src1, look1 = tl(wg, T_WATER, T_GRASS, True)
    src2, look2 = tl(bg, T_BOG, T_GRASS, True)
    write_tileset("assets/tiles/overworld_tiles.tres",
                  [("res://assets/tiles/pixellab/grass_dirt.png", src0),
                   ("res://assets/tiles/pixellab/water_grass.png", src1),
                   ("res://assets/tiles/pixellab/bog_water.png", src2)],
                  [("Dirt", "0.78, 0.6, 0.35, 1"), ("Grass", "0.3, 0.75, 0.3, 1"), ("Water", "0.2, 0.7, 0.9, 1"),
                   ("Bog", "0.2, 0.4, 0.3, 1")])

    W, H = 3 * RW, 2 * RH                       # 90 x 34 tiles, 1440 x 544 px
    V = [[T_GRASS] * (W + 1) for _ in range(H + 1)]   # vertex grid

    def disc(cx, cy, rx, ry, val):
        for vy in range(H + 1):
            for vx in range(W + 1):
                px, py = vx * TILE, vy * TILE
                if ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2 <= 1.0:
                    V[vy][vx] = val

    def path(pts, width=22, val=T_DIRT):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) / 4) + 1
            for i in range(n + 1):
                t = i / n
                disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width, width, val)

    # --- water and bog first, paths on top
    path([(240, -10), (236, 90), (248, 180), (240, 290)], 26, T_WATER)   # the Mirewater stream
    disc(240, 300, 46, 30, T_WATER)                                    # it pools before the bog
    disc(110, 92, 66, 38, T_BOG); disc(384, 124, 56, 34, T_BOG); disc(130, 196, 44, 24, T_BOG)
    disc(120, 470, 60, 24, T_BOG)
    disc(600, 110, 82, 50, T_WATER)             # Old Grove pond
    disc(600, 94, 26, 18, T_GRASS)              # the oath stone's island
    disc(1322, 322, 50, 30, T_WATER)            # camp pond
    disc(1350, 320, 18, 13, T_GRASS)            # the woodcutters' islet in it
    # dirt: the road from Willowbrook, the north trail, worn paths
    path([(1440, 420), (780, 420)])
    path([(780, 420), (300, 420)], 14)
    path([(1200, 340), (1200, 245)], 12)
    path([(780, 420), (780, 150), (1200, 150), (1200, 104)])
    path([(1200, 150), (1076, 150), (1076, 128)], 10)                # worn path to the tower ladder
    path([(760, 440), (680, 470), (620, 462)], 10)                   # scuffed path to the training ground
    disc(780, 420, 40, 34, T_DIRT)              # crossroads plaza
    disc(1200, 118, 34, 26, T_DIRT)             # clearing in front of the shrine
    # keep a vertex of grass between dirt and water/bog, and between water and bog
    for vy in range(H + 1):
        for vx in range(W + 1):
            if V[vy][vx] in (T_DIRT, T_WATER):
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = vy + dy, vx + dx
                        if not (0 <= yy <= H and 0 <= xx <= W):
                            continue
                        o = V[yy][xx]
                        if V[vy][vx] == T_DIRT and o in (T_WATER, T_BOG) or V[vy][vx] == T_WATER and o == T_BOG:
                            V[yy][xx] = T_GRASS

    cells, missing = {}, 0
    for ty in range(H):
        for tx in range(W):
            key = (V[ty][tx], V[ty][tx + 1], V[ty + 1][tx], V[ty + 1][tx + 1])
            if T_WATER in key:
                a, src = look1.get(key), 1
            elif T_BOG in key:
                a, src = look2.get(key), 2
            else:
                a, src = look0.get(key), 0
            if a is None:
                missing += 1
                a, src = look0[(T_GRASS,) * 4], 0
            cells[(tx, ty)] = (src, a[0], a[1])
    assert missing == 0, f"overworld: {missing} cells had no matching tile"

    rng = random.Random(7)
    sc = Scene()
    sc.node("Overworld", "Node2D", parent=None, props={
        "script": sc.res("Script", "res://scripts/core/area.gd"),
        "area_name": '"Sunleaf Woods"'})
    sc.node("Ground", "TileMapLayer", props={
        "z_index": -10,
        "tile_map_data": f"PackedByteArray({cells_bytes(cells)})",
        "tile_set": sc.res("TileSet", "res://assets/tiles/overworld_tiles.tres")})

    TX, TY = 1050, 128          # the watchtower's foot
    LX = TX + 26                # its ladder
    AX, AY = 620, 470           # training ground archway
    bands = [
        # outer frame (the shrine sits in the top band)
        (0, 0, 1144, 30), (1256, 0, 1440, 30), (0, 514, 1440, 544), (0, 0, 22, 544),
        (1418, 0, 1440, 408), (1418, 438, 1440, 544),
        # Mirewater | Old Grove: open at y 204; Mirewater | Guardian's Rest: open at y 420
        (466, 0, 494, 176), (466, 232, 494, 272), (466, 272, 494, 386), (466, 454, 494, 544),
        # Old Grove | Shrine Clearing: open at y 150; Guardian's Rest | Camp: open at y 420
        (946, 0, 974, 116), (946, 184, 974, 272), (946, 272, 974, 386), (946, 454, 974, 544),
        # Mirewater rows: open west of the stream (x 130) and east of it (x 390)
        (0, 258, 96, 286), (164, 258, 356, 286), (424, 258, 480, 286),
        # Old Grove / Guardian's Rest: open at x 780
        (480, 258, 746, 286), (814, 258, 960, 286),
        # Shrine Clearing / Camp: the rockslide shortcut at x 1200
        (960, 258, 1170, 286), (1230, 258, 1440, 286),
        # the watchtower's foot and the training ground archway's pillars
        (TX - 22, TY - 20, TX + 16, TY), (AX - 26, AY - 12, AX - 12, AY), (AX + 12, AY - 12, AX + 26, AY),
    ]
    add_bounds(sc, bands)
    sc.node("Entities", "Node2D", props={"y_sort_enabled": "true"})
    n = [0]

    def put(scene, x, y, base="Obj", props=None, name=None):
        n[0] += 1
        sc.node(name or f"{base}{n[0]}", parent="Entities", instance=scene,
                props={"position": v2(round(x), round(y)), **(props or {})})

    def tree_row(x0, y0, x1, y1, step=38):
        length = math.hypot(x1 - x0, y1 - y0)
        k = max(1, int(length // step))
        for i in range(k + 1):
            t = i / k
            put(P + "tree.tscn", x0 + (x1 - x0) * t + rng.randint(-4, 4),
                y0 + (y1 - y0) * t + rng.randint(-3, 3), "Tree")

    def tex(path):
        return sc.res("Texture2D", path)

    def script(path):
        return sc.res("Script", path)

    def free_at(x, y, r=1):
        vx, vy = int(round(x / TILE)), int(round(y / TILE))
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                yy, xx = vy + dy, vx + dx
                if not (0 <= yy <= H and 0 <= xx <= W) or V[yy][xx] != T_GRASS:
                    return False
        return True

    # --- tree walls
    tree_row(10, 24, 1130, 24); tree_row(1270, 24, 1430, 24)
    tree_row(14, 538, 1426, 538)
    tree_row(10, 70, 10, 500, 40); tree_row(1430, 70, 1430, 390, 40)
    for x in (480, 960):
        tree_row(x, 52, x, 104 if x == 960 else 164, 40)
        tree_row(x, 214 if x == 960 else 246, x, 270, 40)
        tree_row(x, 300, x, 374, 40); tree_row(x, 486, x, 512, 40)
    tree_row(40, 282, 80, 282); tree_row(180, 282, 340, 282); tree_row(440, 282, 470, 282)
    tree_row(500, 282, 730, 282); tree_row(830, 282, 950, 282)
    tree_row(980, 282, 1156, 282); tree_row(1248, 282, 1410, 282)
    for x in (1174, 1226):
        put(O + "boulder.tscn", x, 286, "Rubble")

    # --- scattered cover (only on grass, off the paths)
    for x, y in [(570, 330), (540, 450), (685, 345), (890, 340), (885, 480), (1040, 330), (1110, 480),
                 (1360, 90), (1090, 220), (1360, 210), (860, 80), (730, 230), (520, 52),
                 (60, 330), (40, 420), (420, 470), (440, 60), (190, 60), (60, 240)]:
        if free_at(x, y):
            put(P + "tree.tscn", x, y, "Tree")
    for x, y in [(900, 380), (1020, 380), (1040, 470), (1170, 360), (1240, 470), (1380, 380),
                 (720, 70), (730, 200), (880, 230), (1040, 210), (1130, 210), (1360, 160), (1080, 160),
                 (710, 380), (330, 200), (430, 210), (300, 470), (200, 330), (60, 150)]:
        if free_at(x, y, 0) and math.hypot(x - AX, y - AY) > 48:
            put(P + "bush.tscn", x, y, "Bush")
    for x, y in [(1100, 380), (1070, 488), (1400, 120), (900, 200), (590, 230), (1260, 230), (340, 60)]:
        if free_at(x, y, 0):
            put(O + "boulder.tscn", x, y, "Boulder")
    for x, y in [(814, 349), (862, 338), (926, 363), (927, 385), (1110, 95), (1290, 85)]:
        put(P + "bush.tscn", x, y, "Briar")

    def prop(name, x, y, w, h, base="Prop", folder="res://assets/props/village/"):
        put(P + "village_prop.tscn", x, y, base, {"texture": tex(folder + name + ".png"), "footprint": v2(w, h)})

    # ================================================= Woodcutters' Camp (east, lower)
    prop("bench", 1274, 475, 30, 8, "Camp"); prop("barrel", 1352, 475, 16, 8, "Camp")
    prop("crates", 1371, 482, 22, 10, "Camp"); prop("hay_cart", 1396, 372, 38, 14, "Camp")
    put("res://scenes/vfx/fx_loop.tscn", 1317, 472, "Campfire", {
        "effect": '&"campfire"', "embers": "true", "scale": v2(0.5, 0.5)})
    put("res://scenes/vfx/fx_loop.tscn", 1300, 342, "Ripple", {
        "effect": '&"ripples"', "scale": v2(0.25, 0.25), "modulate": "Color(1, 1, 1, 0.6)"})
    put(P + "sign.tscn", 1372, 448, "Sign", {
        "text": '"Woodcutters\' camp. West: Guardian\'s Rest and the old memorial. The shrine trail runs north from the memorial."'})
    put(P + "sign.tscn", 1226, 352, "Notice", {
        "text": '"Notice: the spring rockslide buried the short way to the shrine. It\'ll take blasting powder to shift, and nobody\'s had any since the guardians left the watchtower. Also: the log store\'s rope is fraying. If it goes, the whole stack rolls into the pond. Mind, that would make a bridge out to the islet, where old Tam buried his savings before he left for the coast. He never came back for them. - Foreman"'})
    # The log store: one fraying rope holds the stack. Cut it and the logs roll into the
    # pond as a bridge to the islet, where the woodcutters hide their pay under a stone.
    sc.node("LogStore", parent="Entities", props={
        "script": script("res://scripts/puzzles/fell_tree.gd"), "position": v2(1248, 322),
        "flag": '&"camp_logs_rolled"', "bombable": "false", "keep_standing": "true",
        "standing_texture": tex("res://assets/props/forest/log_store.png"),
        "empty_texture": tex("res://assets/props/forest/log_store_empty.png"),
        "bridge": "Rect2(20, -8, 74, 16)", "log_rotation": 1.5708,
        "fallen_message": '"The logs rolled into the pond!"',
        "hint": '"The woodcutters\' log store. One frayed rope across the front holds the whole stack back."'},
        kind="StaticBody2D")
    sc.node("LogRope", "Area2D", parent="Entities", props={
        "script": script("res://scripts/puzzles/rope_target.gd"), "position": v2(1272, 306), "length": 14,
        "targets": paths(["../LogStore"]), "flag": '&"camp_log_rope"'})
    sc.node("PayStone", parent="Entities", props={
        "script": script("res://scripts/puzzles/loose_stone.gd"), "position": v2(1354, 318),
        "flag": '&"camp_pay_stone"', "glimmers": 40, "secret_id": '&"camp_stash"',
        "found_text": '"Under the stone: old Tam\'s savings tin, %d Glimmers! He never did come back for them."',
        "texture": tex("res://assets/props/forest/loose_stone.png")}, kind="StaticBody2D")
    put(P + "cracked_rock.tscn", 1200, 286, "ShortcutRock", {
        "flag": '&"rock_east_pass"', "broken_message": '"The shortcut to Mossroot Shrine is clear!"',
        "hint": '"Fresh rockfall, cracked right through. The woodcutters tried to dig it out by hand."'})
    put(P + "heart_pickup.tscn", 1380, 440, "Heart")
    for x, y in [(1094, 446), (1154, 366)]:
        put(E + "slime.tscn", x, y, "Slime")
    sc.node("ToVillage", parent=".", instance=P + "warp.tscn", props={
        "position": v2(1438, 423), "rotation": "1.5708",
        "target_area": '"res://scenes/levels/village.tscn"', "target_spawn": '&"from_forest"'})

    # ================================================= Guardian's Rest (middle, lower)
    put(P + "sign.tscn", 730, 404, "Sign", {
        "text": '"Guardian\'s Rest. North: Old Grove and the trail to Mossroot Shrine. West: Mirewater. East: Willowbrook."'})
    sc.node("Memorial", parent="Entities", instance=O + "guardian_statue.tscn", props={
        "script": script("res://scripts/objects/guardian_memorial.gd"), "position": v2(884, 374)})
    put(P + "chest.tscn", 840, 372, "ShieldChest", {
        "contents": 3, "item_id": '&"shield"', "flag": '&"chest_shield"',
        "message": '"You got the Leaf Shield, left at the memorial for the next apprentice! Hold U or V (LB, or the S button) to raise it and block hits from the front."'},
        name="ShieldChest")
    sc.node("TrainingArch", "Sprite2D", parent="Entities", props={
        "position": v2(AX, AY), "offset": v2(0, -28), "texture": tex("res://assets/props/forest/guardian_archway.png")})
    sc.node("ToTraining", parent=".", instance=P + "warp.tscn", props={
        "position": v2(AX, AY - 4),
        "target_area": '"res://scenes/levels/training_ground.tscn"', "target_spawn": '&"start"'})

    # ================================================= Old Grove (middle, upper)
    sc.node("OathStone", parent="Entities", instance=O + "guardian_statue.tscn", props={"position": v2(586, 96)})
    put(P + "heart_piece.tscn", 614, 98, "IslandPiece", {"piece_id": '&"grove_island"'}, name="IslandPiece")
    sc.node("DeadTree", parent="Entities", props={
        "script": script("res://scripts/puzzles/fell_tree.gd"), "position": v2(600, 184),
        "flag": '&"grove_tree_felled"', "bridge": "Rect2(-14, -74, 28, 60)"}, kind="StaticBody2D")
    sc.node("Oak", parent="Entities", instance=P + "tree.tscn", props={"position": v2(820, 190), "scale": v2(1.4, 1.4)})
    for x, y in [(870, 210), (900, 240), (850, 236)]:
        put(E + "slime.tscn", x, y, "GroveSlime")
    put(E + "bat.tscn", 742, 94, "OakBat", {"wake_radius": 91})
    put(E + "bat.tscn", 700, 230, "LogBat", {"wake_radius": 70})
    put(E + "slime.tscn", 841, 213, "Slime")
    for x, y in [(626, 103), (575, 85)]:
        put("res://scenes/vfx/fx_loop.tscn", x - 60 if x < 600 else x + 50, y + 20, "Ripple", {
            "effect": '&"ripples"', "scale": v2(0.25, 0.25), "modulate": "Color(1, 1, 1, 0.6)"})
    put(P + "heart_pickup.tscn", 520, 200, "Heart")
    # Mossy Hollow: stairs under the bush by the north-east oak.
    sc.node("Step", "Sprite2D", "Entities", {
        "position": v2(911, 65), "z_index": -3,
        "texture": tex("res://assets/props/secrets/hidden_stairs.png"),
        "region_enabled": "true", "region_rect": "Rect2(4, 8, 14, 4)"})
    sc.node("HollowBush", parent="Entities", instance=P + "bush.tscn", props={"position": v2(912, 62)})
    sc.node("HollowBushL", parent="Entities", instance=P + "bush.tscn", props={"position": v2(932, 80)})
    sc.node("HollowBushR", parent="Entities", instance=P + "bush.tscn", props={"position": v2(894, 90)})
    sc.node("HollowStairs", parent="Entities", instance="res://scenes/props/secret_entrance.tscn", props={
        "position": v2(912, 52), "secret_id": '&"mossy_hollow"', "cover": 'NodePath("../HollowBush")',
        "texture": tex("res://assets/props/secrets/hidden_stairs.png"),
        "reveal_message": '"Stairs under the bush! A secret passage!"',
        "target_area": '"res://scenes/levels/mossy_hollow.tscn"', "target_spawn": '&"start"'})

    # ================================================= Shrine Clearing and the Ruined Watchtower
    put(O + "dungeon_entrance.tscn", 1200, 92, "ShrineEntrance", {
        "target_area": '"res://scenes/levels/dungeon.tscn"', "target_spawn": '&"start"'})
    put(P + "sign.tscn", 1170, 178, "Sign", {"text": '"Mossroot Shrine. Its keepers left long ago."'})
    for x in (1142, 1258):
        put(O + "guardian_statue.tscn", x, 87, "Watcher")
        put(O + "brazier.tscn", x, 127, "Offering", {"lit": "true"})
    sc.node("Watchtower", "Sprite2D", parent="Entities", props={
        "position": v2(TX, TY), "offset": v2(0, -62), "texture": tex("res://assets/props/forest/watchtower.png")})
    sc.node("TowerLadder", "Node2D", parent="Entities", props={
        "script": script("res://scripts/puzzles/rope_ladder.gd"), "position": v2(LX, 40),
        "flag": '&"tower_ladder"', "drop": 86})
    sc.node("LadderRope", "Area2D", parent="Entities", props={
        "script": script("res://scripts/puzzles/rope_target.gd"), "position": v2(LX, 46), "length": 8,
        "targets": paths(["../TowerLadder"]), "flag": '&"tower_ladder_rope"'})
    sc.node("ToTower", parent=".", instance=P + "warp.tscn", props={
        "position": v2(LX, TY - 4), "required_flag": '&"tower_ladder"',
        "target_area": '"res://scenes/levels/watchtower.tscn"', "target_spawn": '&"start"'})
    put(P + "sign.tscn", 1112, 170, "TowerSign", {
        "text": '"The guardians\' watchtower. Its rope ladder is still rolled up at the top, tied off with a single rope."'})
    put(E + "wolf.tscn", 1307, 177, "ShrineWolf", {"notice_radius": 116})
    put(E + "wolf.tscn", 1000, 245, "TowerWolf", {"notice_radius": 80})
    put(E + "bat.tscn", 1010, 70, "RuinBat", {"wake_radius": 88})

    # ================================================= Mirewater (west)
    put(P + "sign.tscn", 360, 404, "Sign", {"text": '"Mirewater. The old hunters\' grounds. Mind the bog."'})
    sc.node("HunterHide", "Sprite2D", parent="Entities", props={
        "position": v2(420, 360), "offset": v2(0, -26), "texture": tex("res://assets/props/forest/hunter_lean_to.png")})
    sc.node("HuntOak", parent="Entities", instance=P + "tree.tscn", props={"position": v2(356, 304)})
    sc.node("HunterCache", "Node2D", parent="Entities", props={
        "script": script("res://scripts/puzzles/hanging_bundle.gd"), "position": v2(330, 352), "hang": 40,
        "texture": tex("res://assets/props/forest/hunter_bundle.png"), "reveal": paths(["../CacheChest"])})
    sc.node("CacheRope", "Area2D", parent="Entities", props={
        "script": script("res://scripts/puzzles/rope_target.gd"), "position": v2(330, 312), "length": 18,
        "targets": paths(["../HunterCache"]), "flag": '&"hunter_cache_rope"'})
    sc.node("CacheChest", parent="Entities", instance=P + "chest.tscn", props={
        "position": v2(330, 356), "contents": 4, "item_count": 30, "hidden_until_revealed": "true",
        "flag": '&"chest_hunter_cache"', "message": '"Hilda\'s old hunting cache: 30 Glimmers, and a charm that steadies your magic."'})
    sc.node("CacheMana", "Node2D", parent="Entities", props={
        "script": script("res://scripts/puzzles/mana_secret.gd"), "position": v2(330, 356),
        "secret_id": '&"hunter_cache"', "watch": 'NodePath("../CacheChest")'})
    put(E + "boar.tscn", 150, 420, "BogBoar")
    for x, y in [(400, 200), (330, 220), (60, 380)]:
        put(E + "slime.tscn", x, y, "ReedSlime")
    # The wolves' den: they only sleep here at night. Something is buried under the flat stone.
    put(E + "wolf.tscn", 96, 66, "DenWolf", {"notice_radius": 70}, name="DenWolf1")
    put(E + "wolf.tscn", 54, 96, "DenWolf", {"notice_radius": 70}, name="DenWolf2")
    sc.node("DenStone", parent="Entities", props={
        "script": script("res://scripts/puzzles/loose_stone.gd"), "position": v2(70, 54),
        "flag": '&"den_stone"', "glimmers": 50, "secret_id": '&"night_den"',
        "texture": tex("res://assets/props/forest/loose_stone.png"), "night_only": "true",
        "guarded_by": paths(["../DenWolf1", "../DenWolf2"])}, kind="StaticBody2D")
    sc.node("DenNight", "Node", parent=".", props={
        "script": script("res://scripts/puzzles/night_only.gd"),
        "nodes": paths(["../Entities/DenWolf1", "../Entities/DenWolf2"])})

    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": v2(600, 420)})
    sc.node("from_dungeon", "Marker2D", "Spawns", {"position": v2(1200, 128)})
    sc.node("from_village", "Marker2D", "Spawns", {"position": v2(1398, 423)})
    sc.node("from_hollow", "Marker2D", "Spawns", {"position": v2(912, 84)})
    sc.node("from_tower", "Marker2D", "Spawns", {"position": v2(LX, TY + 20)})
    sc.node("from_tower_drop", "Marker2D", "Spawns", {"position": v2(1110, 400)})
    sc.node("from_training", "Marker2D", "Spawns", {"position": v2(AX, AY + 26)})
    sc.node("DayNight", parent=".", instance="res://scenes/vfx/day_night.tscn")
    sc.node("Weather", parent=".", instance="res://scenes/vfx/weather.tscn", props={
        "mode": 3, "auto_fireflies": "true"})
    sc.save("scenes/levels/overworld.tscn")



# =========================================================================== DUNEGATE PASS


def build_desert_pass():
    """One screen east of Sunleaf Woods, past the cracked rock: the forest thins into
    sand. Placeholder for the desert biome (uses the overworld grass/dirt tiles)."""
    gd = load_meta("grass_dirt")
    T_DIRT, T_GRASS = 0, 1
    look = {}
    for t in gd:
        look[tuple(T_DIRT if c == "lower" else T_GRASS for c in t["c"])] = t["atlas"]
    W, H = RW, RH
    rng = random.Random(11)
    V = [[T_GRASS] * (W + 1) for _ in range(H + 1)]
    for vy in range(H + 1):
        for vx in range(W + 1):
            # sand everywhere inside, grass hugging the west edge and the borders
            edge = vx < 4 + rng.randint(0, 2) or vy < 3 or vy > H - 2 or vx > W - 2
            if not edge or (6 <= vy <= 12 and vx >= 0):
                V[vy][vx] = T_DIRT
    for vx, vy in [(9, 5), (10, 5), (18, 12), (19, 12), (23, 4)]:   # little grass tufts
        V[vy][vx] = T_GRASS
    cells = {}
    for ty in range(H):
        for tx in range(W):
            a = look[(V[ty][tx], V[ty][tx + 1], V[ty + 1][tx], V[ty + 1][tx + 1])]
            cells[(tx, ty)] = (0, a[0], a[1])

    sc = Scene()
    sc.node("DunegatePass", "Node2D", parent=None, props={
        "script": sc.res("Script", "res://scripts/core/area.gd"),
        "area_name": '"Dunegate Pass"'})
    sc.node("Ground", "TileMapLayer", props={
        "z_index": -10,
        "tile_map_data": f"PackedByteArray({cells_bytes(cells)})",
        "tile_set": sc.res("TileSet", "res://assets/tiles/overworld_tiles.tres")})
    add_bounds(sc, [
        (0, 0, 480, 34), (0, 248, 480, 272), (0, 0, 14, 132), (0, 172, 14, 272),
        (462, 0, 480, 132), (462, 176, 480, 272),   # east: gap at y 152 to the Sunscar Desert
        # walled nook in the north-east, sealed by rockfall since the toll post closed (bombs)
        (370, 34, 386, 118), (370, 112, 404, 128), (436, 112, 462, 128),
    ])
    sc.node("Entities", "Node2D", props={"y_sort_enabled": "true"})
    n = [0]

    def put(scene, x, y, base="Obj", props=None):
        n[0] += 1
        sc.node(f"{base}{n[0]}", parent="Entities", instance=scene,
                props={"position": v2(round(x), round(y)), **(props or {})})

    for x in range(10, 480, 36):                      # forest edge, top and bottom
        put(P + "tree.tscn", x + rng.randint(-3, 3), 26, "Tree")
        put(P + "tree.tscn", x + rng.randint(-3, 3), 266, "Tree")
    for y in range(60, 130, 34):
        put(P + "tree.tscn", 8, y, "Tree")
    for y in range(196, 250, 34):
        put(P + "tree.tscn", 8, y, "Tree")
    for y in range(50, 250, 22):                      # rock wall to the east (the dunes)
        if not 130 <= y <= 170:                       # the way into the desert
            put(O + "boulder.tscn", 470, y, "Boulder")
    for y in range(44, 120, 18):                      # the nook's walls
        put(O + "boulder.tscn", 378, y, "Boulder")
    for x in (386, 450):
        put(O + "boulder.tscn", x, 124, "Boulder")
    for x, y in [(150, 90), (300, 210), (210, 200), (330, 70)]:
        put(O + "boulder.tscn", x, y, "Boulder")
    # The old toll-keeper's nook, sealed by a rockfall. A chest glints through the cracks.
    put(P + "cracked_rock.tscn", 420, 124, "NookRock", {
        "flag": '&"dunegate_nook_rock"',
        "hint": '"Rockfall has sealed the old toll-keeper\'s nook. Through the cracks you can see a chest."'})
    sc.node("NookChest", parent="Entities", instance=P + "chest.tscn", props={
        "position": v2(420, 72), "contents": 1, "flag": '&"chest_dunegate_heart"'})
    put(P + "sign.tscn", 420, 180, "Sign", {
        "text": '"Dunegate Pass. Beyond the dunes lies the Sunscar Desert. East: the Sunscar Desert. Mind the quicksand!"'})
    put(P + "sign.tscn", 60, 128, "Sign", {
        "text": '"Toll post of the old guardians. Closed since the rockfall."'})
    for x, y in [(200, 130), (320, 160)]:
        put(E + "slime.tscn", x, y, "Slime")
    put(P + "item_pickup.tscn", 290, 120, "Arrows", {"item_id": '&"arrows"', "count": 5})

    sc.node("ToForest", parent=".", instance=P + "warp.tscn", props={
        "position": v2(2, 152), "rotation": "1.5708",
        "target_area": '"res://scenes/levels/village.tscn"', "target_spawn": '&"from_dunegate"'})
    sc.node("ToDesert", parent=".", instance=P + "warp.tscn", props={
        "position": v2(478, 152), "rotation": "1.5708",
        "target_area": '"res://scenes/levels/desert.tscn"', "target_spawn": '&"from_pass"'})
    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": v2(34, 152)})
    sc.node("from_forest", "Marker2D", "Spawns", {"position": v2(34, 152)})
    sc.node("from_desert", "Marker2D", "Spawns", {"position": v2(440, 152)})
    sc.node("DayNight", parent=".", instance="res://scenes/vfx/day_night.tscn")
    sc.save("scenes/levels/desert_pass.tscn")


# =========================================================================== DUNGEON


def build_dungeon():
    tiles = load_meta("dungeon_sandstone")    # lower floor, upper wall, transition = wall face
    TID = {"lower": 0, "upper": 1, "transition": 2}
    src = []
    for t in tiles:
        ids = [TID[c] for c in t["c"]]
        src.append((t["atlas"], ids, [c != "lower" for c in t["c"]]))
    write_tileset("assets/tiles/dungeon_tiles.tres",
                  [("res://assets/tiles/pixellab/dungeon_sandstone.png", src)],
                  [("Floor", "0.85, 0.65, 0.35, 1"), ("Wall", "0.2, 0.18, 0.28, 1"),
                   ("Wall face", "0.5, 0.5, 0.55, 1")])

    COLS, ROWS = 3, 3
    W, H = COLS * RW, ROWS * RH
    F, X = 0, 1
    V = [[X] * (W + 1) for _ in range(H + 1)]
    rooms = {(1, 2): "Entrance", (0, 2): "BlockRoom", (1, 1): "BrazierHall",
             (2, 1): "BatRoost", (1, 0): "Sanctum"}

    def setv(vx, vy, val):
        if 0 <= vx <= W and 0 <= vy <= H:
            V[vy][vx] = val

    for (rx, ry) in rooms:
        ox, oy = rx * RW, ry * RH
        for vy in range(3, 15):
            for vx in range(2, 29):
                setv(ox + vx, oy + vy, F)

    def door_ns(rx, ry_top):     # opening between (rx, ry_top) and the room below
        ox = rx * RW
        for vy in range(ry_top * RH + 14, (ry_top + 1) * RH + 3):
            setv(ox + 14, vy, F); setv(ox + 15, vy, F)

    def door_we(rx_left, ry):    # opening between (rx_left, ry) and the room to its right
        oy = ry * RH
        for vx in range(rx_left * RW + 28, (rx_left + 1) * RW + 3):
            setv(vx, oy + 8, F); setv(vx, oy + 9, F)

    door_ns(1, 1)                 # BrazierHall <-> Entrance  (locked door)
    door_ns(1, 0)                 # Sanctum <-> BrazierHall  (boss shutter)
    door_we(0, 2)                 # BlockRoom <-> Entrance
    door_we(1, 1)                 # BrazierHall <-> BatRoost
    for vy in range(2 * RH + 14, 3 * RH + 1):     # Entrance south exit
        setv(RW + 14, vy, F); setv(RW + 15, vy, F)

    # Wall vertices with floor right below become the wall's front face.
    def kind(vx, vy):
        if V[vy][vx] == F:
            return "lower"
        below = V[vy + 1][vx] if vy < H else X
        return "transition" if below == F else "upper"

    K = [[kind(vx, vy) for vx in range(W + 1)] for vy in range(H + 1)]

    def get(vx, vy):
        return K[vy][vx] if 0 <= vx <= W and 0 <= vy <= H else "upper"

    PV = {0: "lower", 1: "upper", 2: "transition"}

    def score(t, tx, ty):
        p = t["p"]
        s = 0
        for row in range(4):
            for col in (1, 2):
                want = p[f"row_{row}"][col]
                if want == 255:
                    continue
                vx = tx + col - 1
                vy = ty + row - 1
                if get(vx, vy) != PV[want]:
                    return -1
                s += 1
        return s

    cells, bad = {}, []
    for ty in range(H):
        for tx in range(W):
            best = max(tiles, key=lambda t: score(t, tx, ty))
            if score(best, tx, ty) < 0:
                corners = (get(tx, ty), get(tx + 1, ty), get(tx, ty + 1), get(tx + 1, ty + 1))
                cand = [t for t in tiles if t["c"] == corners]
                if not cand:
                    bad.append((tx, ty, corners))
                    continue
                best = cand[0]
            cells[(tx, ty)] = (0, best["atlas"][0], best["atlas"][1])
    if bad:
        raise SystemExit(f"dungeon: no tile for {len(bad)} cells, e.g. {bad[:5]}")

    sc = Scene()
    sc.node("Dungeon", "Node2D", parent=None, props={
        "script": sc.res("Script", "res://scripts/core/area.gd"),
        "area_name": '"Mossroot Shrine"',
        "ambient": "Color(0.85, 0.82, 0.95, 1)"})
    sc.node("Ground", "TileMapLayer", props={
        "z_index": -10,
        "tile_map_data": f"PackedByteArray({cells_bytes(cells)})",
        "tile_set": sc.res("TileSet", "res://assets/tiles/dungeon_tiles.tres")})
    sc.node("Entities", "Node2D", props={"y_sort_enabled": "true"})

    def R(rx, ry, x, y):
        return v2(rx * RPX + x, ry * RPY + y)

    def put(name, scene, rx, ry, x, y, props=None):
        sc.node(name, parent="Entities", instance=scene, props={"position": R(rx, ry, x, y), **(props or {})})

    DX = 232      # door / corridor centre x inside a room (tiles 14..15)
    # --- Entrance (1,2): two bats, braziers either side of the locked door.
    put("EntranceBrazierL", O + "brazier.tscn", 1, 2, DX - 56, 76, {"lit": "true"})
    put("EntranceBrazierR", O + "brazier.tscn", 1, 2, DX + 56, 76, {"lit": "true"})
    put("EntranceBat1", E + "bat.tscn", 1, 2, 120, 120)
    put("EntranceBat2", E + "bat.tscn", 1, 2, 360, 150)
    sign = sc.res("Script", "res://scripts/objects/shrine_sign.gd")
    put("BowChest", P + "chest.tscn", 1, 2, 136, 192, {
        "contents": 3, "item_id": '&"bow"', "flag": '&"chest_bow"',
        "message": '"You found the Starwood Bow and 15 arrows! Shoot with L or Q (X). Switch items with Tab (RB). Shrine signs offer spare arrows when you run out."'})
    put("EntranceSign", P + "sign.tscn", 1, 2, DX + 40, 200, {
        "script": sign,
        "text": '"Mossroot Shrine. Take the bow from the chest. Seek the key in the west chamber. The locked door lies north."'})
    put("LockedDoor", P + "locked_door.tscn", 1, 2, DX, 44)
    # --- Block room: the pressure plate raises the eye. Shoot it to reveal the key.
    put("PushBlock", P + "push_block.tscn", 0, 2, 192, 160)
    put("BlockSwitch", P + "floor_switch.tscn", 0, 2, 96, 80, {
        "flag": '&"shrine_block_switch"'})
    put("KeyChest", P + "chest.tscn", 0, 2, 296, 96, {
        "contents": 0, "hidden_until_revealed": "true", "flag": '&"shrine_key_chest"'})
    put("KeyEye", P + "eye_target.tscn", 0, 2, 224, 72, {
        "targets": paths(["../KeyChest"]), "flag": '&"shrine_key_eye"'})
    put("BlockSign", P + "sign.tscn", 0, 2, 394, 100, {
        "script": sign, "block_room": "true",
        "text": '"Weight wakes the eye. An arrow closes it. Read this sign to reset a misplaced stone."'})
    put("BlockBat", E + "bat.tscn", 0, 2, 380, 190)
    # --- Brazier hall (1,1): light the two cold braziers -> the sanctum shutter opens.
    put("HallBrazier1", O + "brazier.tscn", 1, 1, 72, 76, {"lit": "true"})
    put("HallBrazier2", O + "brazier.tscn", 1, 1, 392, 76, {"lit": "true"})
    put("HallBrazier3", O + "brazier.tscn", 1, 1, 72, 216, {"flag": '&"shrine_brazier_3"', "light_by_sword": "false"})
    put("HallBrazier4", O + "brazier.tscn", 1, 1, 392, 216, {"flag": '&"shrine_brazier_4"', "light_by_sword": "false"})
    # Statues block straight shots from the entrance. Aim from between the statues instead.
    put("HallEyeWest", P + "eye_target.tscn", 1, 1, 144, 72, {
        "targets": paths(["../HallBrazier4"]), "flag": '&"shrine_eye_west"'})
    put("HallEyeEast", P + "eye_target.tscn", 1, 1, 320, 72, {
        "targets": paths(["../HallBrazier3"]), "flag": '&"shrine_eye_east"'})
    put("HallSign", P + "sign.tscn", 1, 1, 276, 206, {
        "script": sign,
        "text": '"Two watchers face each other beyond the statues. Close each eye to kindle the opposite flame."'})
    put("HallBat1", E + "bat.tscn", 1, 1, 160, 180)
    put("HallBat2", E + "bat.tscn", 1, 1, 310, 110)
    put("SanctumDoor", O + "boss_door.tscn", 1, 1, DX, 44, {"flag": '&"shrine_sanctum_open"'})
    # --- Bat roost (2,1): side room, bats guarding hearts.
    for i, (x, y) in enumerate([(150, 100), (330, 90), (380, 200)]):
        put(f"RoostBat{i + 1}", E + "bat.tscn", 2, 1, x, y)
    for i, (x, y) in enumerate([(420, 72), (420, 216), (300, 136)]):
        put(f"RoostHeart{i + 1}", P + "heart_pickup.tscn", 2, 1, x, y)
    # --- Sanctum (1,0): preserve the live arena when regenerating the shrine.
    put("SanctumBrazierL", O + "brazier.tscn", 1, 0, 160, 76, {"lit": "true"})
    put("SanctumBrazierR", O + "brazier.tscn", 1, 0, 304, 76, {"lit": "true"})
    put("DemoEndSign", P + "sign.tscn", 1, 0, DX + 48, 176, {
        "text": '"The goblin chief is gone and Mossroot Shrine is at peace. This is the end of the demo. Thank you for playing The Legend of Kiana!"'})
    put("HeartContainer", P + "heart_container.tscn", 1, 0, DX, 104, {"flag": '&"shrine_heart_container"'})
    put("BossGate", P + "shutter_door.tscn", 1, 0, DX, 250, {"flag": '&"shrine_boss_gate"'})

    # Guardian statues: solid decoration (block-room ones stay off the block's route).
    statues = {(0, 2): [(344, 88), (344, 216)], (1, 1): [(144, 152), (320, 152)],
               (1, 0): [(104, 112), (360, 112), (104, 200), (360, 200)],
               (2, 1): [(216, 104), (216, 200)], (1, 2): [(72, 120), (392, 120)]}
    for (rx, ry), pts in statues.items():
        for i, (x, y) in enumerate(pts):
            put(f"Statue_{rooms[(rx, ry)]}_{i + 1}", O + "guardian_statue.tscn", rx, ry, x, y)

    sc.node("Puzzles", "Node")
    sc.node("BrazierPuzzle", "Node", "Puzzles", {
        "script": sc.res("Script", "res://scripts/objects/brazier_puzzle.gd"),
        "braziers": paths(["../../Entities/HallBrazier3", "../../Entities/HallBrazier4"]),
        "targets": paths(["../../Entities/SanctumDoor"])})

    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": R(1, 2, DX, 216)})
    sc.node("Markers", "Node2D")
    sc.node("boss_spot", "Marker2D", "Markers", {"position": R(1, 0, DX, 150)})
    sc.node("minion_spot_1", "Marker2D", "Markers", {"position": R(1, 0, 80, 64)})
    sc.node("minion_spot_2", "Marker2D", "Markers", {"position": R(1, 0, 384, 64)})
    sc.node("BossArena", "Node2D", props={
        "script": sc.res("Script", "res://scripts/objects/boss_arena.gd"),
        "boss_scene": sc.res("PackedScene", E + "goblin_boss.tscn"),
        "spawn_marker": 'NodePath("../Markers/boss_spot")', "gate": 'NodePath("../Entities/BossGate")',
        "reveal_on_victory": paths(["../Entities/HeartContainer", "../Entities/DemoEndSign"]),
        "minion_scene": sc.res("PackedScene", E + "bat.tscn"),
        "minion_spots": paths(["../Markers/minion_spot_1", "../Markers/minion_spot_2"])})
    sc.node("ExitWarp", parent=".", instance=P + "warp.tscn", props={
        "position": R(1, 2, DX, 266),
        "target_area": '"res://scenes/levels/overworld.tscn"', "target_spawn": '&"from_dungeon"'})
    sc.node("Weather", parent=".", instance="res://scenes/vfx/weather.tscn", props={"mode": 7})
    sc.save("scenes/levels/dungeon.tscn")


if __name__ == "__main__":
    import sys
    # python3 gen_levels.py [overworld] [dungeon] [desert_pass]   (default: all)
    which = sys.argv[1:] or ["overworld", "dungeon", "desert_pass"]
    if "overworld" in which:
        build_overworld()
    if "dungeon" in which:
        build_dungeon()
    if "desert_pass" in which:
        build_desert_pass()
    print("levels written:", ", ".join(which))
