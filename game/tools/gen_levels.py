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
    gd = load_meta("grass_dirt")      # lower dirt, upper grass
    wg = load_meta("water_grass")     # lower water, upper grass
    T_DIRT, T_GRASS, T_WATER = 0, 1, 2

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
    write_tileset("assets/tiles/overworld_tiles.tres",
                  [("res://assets/tiles/pixellab/grass_dirt.png", src0),
                   ("res://assets/tiles/pixellab/water_grass.png", src1)],
                  [("Dirt", "0.78, 0.6, 0.35, 1"), ("Grass", "0.3, 0.75, 0.3, 1"), ("Water", "0.2, 0.7, 0.9, 1")])

    W, H = 2 * RW, 2 * RH                       # 60 x 34 tiles
    V = [[T_GRASS] * (W + 1) for _ in range(H + 1)]   # vertex grid

    def disc(cx, cy, rx, ry, val):
        for vy in range(H + 1):
            for vx in range(W + 1):
                px, py = vx * TILE, vy * TILE
                if ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2 <= 1.0:
                    V[vy][vx] = val

    def path(pts, width=22):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) / 4) + 1
            for i in range(n + 1):
                t = i / n
                disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width, width, T_DIRT)

    # Dirt paths: start glade -> east meadow; start -> north -> shrine entrance.
    path([(60, 420), (300, 420), (870, 420), (960, 420)])   # always open to Willowbrook
    path([(720, 340), (720, 245)], 12)
    path([(300, 420), (300, 150), (720, 150), (720, 104)])
    disc(300, 420, 40, 34, T_DIRT)              # little crossroads plaza
    disc(720, 118, 34, 26, T_DIRT)              # clearing in front of the shrine
    # Ponds (kept a vertex away from dirt).
    disc(120, 110, 82, 50, T_WATER)
    disc(842, 322, 50, 30, T_WATER)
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
                a = look1.get(key)
                src = 1
            else:
                a = look0.get(key)
                src = 0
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

    # Tree walls: collision bands + trees drawn along them. Gaps = screen exits.
    bands = [
        # outer frame (top band has the shrine in it)
        (0, 0, 664, 30), (776, 0, 960, 30), (0, 514, 960, 544), (0, 0, 22, 544),
        (938, 0, 960, 408), (938, 438, 960, 544),
        # (0,0)|(1,0): open where the path crosses (y 150)
        (466, 0, 494, 116), (466, 184, 494, 272),
        # (0,1)|(1,1): open at y 420
        (466, 272, 494, 386), (466, 454, 494, 544),
        # (0,0)/(0,1): open at x 300
        (0, 258, 266, 286), (334, 258, 480, 286),
        # (1,0)/(1,1): optional bomb shortcut between meadow and shrine
        (480, 258, 690, 286), (750, 258, 960, 286),
    ]
    add_bounds(sc, bands)
    sc.node("Entities", "Node2D", props={"y_sort_enabled": "true"})
    n = [0]

    def put(scene, x, y, base="Obj", props=None):
        n[0] += 1
        sc.node(f"{base}{n[0]}", parent="Entities", instance=scene,
                props={"position": v2(round(x), round(y)), **(props or {})})

    def tree_row(x0, y0, x1, y1, step=38):
        length = math.hypot(x1 - x0, y1 - y0)
        k = max(1, int(length // step))
        for i in range(k + 1):
            t = i / k
            put(P + "tree.tscn", x0 + (x1 - x0) * t + rng.randint(-4, 4),
                y0 + (y1 - y0) * t + rng.randint(-3, 3), "Tree")

    tree_row(10, 24, 650, 24); tree_row(790, 24, 950, 24)
    tree_row(14, 538, 946, 538)
    tree_row(10, 70, 10, 500, 40); tree_row(950, 70, 950, 390, 40)
    tree_row(480, 52, 480, 104, 40); tree_row(480, 214, 480, 270, 40)
    tree_row(480, 300, 480, 374, 40); tree_row(480, 486, 480, 512, 40)
    tree_row(40, 282, 250, 282); tree_row(350, 282, 470, 282)
    tree_row(500, 282, 676, 282); tree_row(768, 282, 930, 282)
    for x in (694, 746):
        put(O + "boulder.tscn", x, 286, "Rubble")

    def free_at(x, y, r=1):
        vx, vy = int(round(x / TILE)), int(round(y / TILE))
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                yy, xx = vy + dy, vx + dx
                if not (0 <= yy <= H and 0 <= xx <= W) or V[yy][xx] != T_GRASS:
                    return False
        return True

    # Interior trees, bushes and boulders (only on grass, off the paths).
    interior_trees = [(90, 330), (60, 450), (205, 345), (410, 340), (405, 480), (560, 330),
                      (630, 480), (560, 70), (880, 90), (610, 220), (880, 210),
                      (380, 80), (250, 230)]
    for x, y in interior_trees:
        if free_at(x, y):
            put(P + "tree.tscn", x, y, "Tree")
    bushes = [(170, 470), (190, 486), (420, 380), (540, 380), (560, 470), (690, 360),
              (760, 470), (900, 380), (240, 70), (250, 200), (400, 230), (560, 120),
              (650, 210), (880, 160), (600, 160), (230, 380)]
    for x, y in bushes:
        if free_at(x, y, 0):
            put(P + "bush.tscn", x, y, "Bush")
    for x, y in [(620, 380), (590, 488), (920, 120), (420, 200), (110, 230), (780, 230)]:
        if free_at(x, y, 0):
            put(O + "boulder.tscn", x, y, "Boulder")

    put(O + "dungeon_entrance.tscn", 720, 92, "ShrineEntrance", {
        "target_area": '"res://scenes/levels/dungeon.tscn"', "target_spawn": '&"start"'})
    put(P + "sign.tscn", 250, 404, "Sign", {
        "text": '"Sunleaf Woods. The Mossroot Shrine lies north, past the pond."'})
    put(P + "sign.tscn", 690, 178, "Sign", {
        "text": '"Mossroot Shrine lies north. An old carving shows a guardian breathing fire into two stone bowls."'})

    # A quiet camp off the entrance road. Keep the pond firing line open.
    def camp_prop(name, x, y, w, h):
        put(P + "village_prop.tscn", x, y, "Camp", {
            "texture": sc.res("Texture2D", "res://assets/props/village/" + name + ".png"),
            "footprint": v2(w, h)})

    camp_prop("bench", 794, 475, 30, 8)
    camp_prop("barrel", 872, 475, 16, 8)
    camp_prop("crates", 891, 482, 22, 10)
    put("res://scenes/vfx/fx_loop.tscn", 837, 472, "Campfire", {
        "effect": '&"campfire"', "embers": "true", "scale": v2(0.5, 0.5)})
    for x, y in [(866, 331), (65, 103), (175, 125)]:
        put("res://scenes/vfx/fx_loop.tscn", x, y, "Ripple", {
            "effect": '&"ripples"', "scale": v2(0.25, 0.25), "modulate": "Color(1, 1, 1, 0.6)"})

    sc.node("FrostCrossing", "Node2D", "Entities", {
        "script": sc.res("Script", "res://scripts/objects/frost_crossing.gd"),
        "position": v2(120, 110)})
    put(P + "sign.tscn", 185, 184, "FrostHint", {
        "text": '"A faded sketch shows ice spreading from this bank to the little island."'})
    # A stair edge amongst the roots hints at Mossy Hollow.
    sc.node("Step", "Sprite2D", "Entities", {
        "position": v2(431, 65), "z_index": -3,
        "texture": sc.res("Texture2D", "res://assets/props/secrets/hidden_stairs.png"),
        "region_enabled": "true", "region_rect": "Rect2(4, 8, 14, 4)"})
    sc.node("Memorial", parent="Entities", instance=O + "guardian_statue.tscn", props={
        "script": sc.res("Script", "res://scripts/objects/guardian_memorial.gd"),
        "position": v2(404, 374)})
    for x, y in [(334, 349), (382, 338), (446, 363), (447, 385), (630, 95), (810, 85)]:
        put(P + "bush.tscn", x, y, "Briar")
    for x, side in ((662, "west"), (778, "east")):
        put(O + "guardian_statue.tscn", x, 87, "Watcher")
        put(O + "brazier.tscn", x, 127, "Offering", {
            "light_by_sword": "false", "forest_offering": "true",
            "flag": '&"sunleaf_flame_' + side + '"'})

    # Keep the first 200 px of the village road outside slime pursuit range.
    for x, y in [(614, 446), (674, 366), (361, 213)]:
        put(E + "slime.tscn", x, y, "Slime")
    put(E + "bat.tscn", 262, 94, "OakBat", {"wake_radius": 91})
    put(E + "wolf.tscn", 827, 177, "ShrineWolf", {"notice_radius": 116})
    put(E + "bat.tscn", 553, 99, "RuinBat", {"wake_radius": 88})
    put(P + "heart_pickup.tscn", 900, 440, "Heart")
    put(P + "heart_pickup.tscn", 40, 200, "Heart")

    # Shield on the peaceful route. Return with the shrine bow for optional rewards.
    put(P + "chest.tscn", 360, 372, "ShieldChest", {
        "contents": 3, "item_id": '&"shield"', "flag": '&"chest_shield"',
        "message": '"You got the Leaf Shield! Hold U or V (LB, or the S button) to raise it and block hits from the front."'})
    # Stone eye on the far bank of the east pond: only an arrow reaches it.
    put(P + "eye_target.tscn", 842, 300, "PondEye", {
        "targets": paths(["../BombChest"]), "flag": '&"eye_pond"'})
    sc.node("BombChest", parent="Entities", instance=P + "chest.tscn", props={
        "position": v2(760, 336), "contents": 3, "item_id": '&"bomb"', "item_count": 5,
        "hidden_until_revealed": "true", "flag": '&"chest_bombs"',
        "message": '"You got 5 Bombs! Press L or Q (X) to set one down. Cracked rocks will not stand a chance."'})
    put(P + "sign.tscn", 892, 448, "Sign", {
        "text": '"East to Willowbrook. West to the guardian stone and the Leaf Shield. Follow the north trail from there to Mossroot Shrine."'})
    put(P + "cracked_rock.tscn", 720, 286, "ShortcutRock", {
        "flag": '&"rock_east_pass"', "broken_message": '"The shortcut to Mossroot Shrine is clear!"'})
    sc.node("ToDunegate", parent=".", instance=P + "warp.tscn", props={
        "position": v2(958, 423), "rotation": "1.5708",
        "target_area": '"res://scenes/levels/village.tscn"', "target_spawn": '&"from_forest"'})

    # --- Secrets (data/secrets.json). Mossy Hollow: stairs under the bush by the north-west oak.
    sc.node("HollowBush", parent="Entities", instance=P + "bush.tscn", props={"position": v2(432, 62)})
    sc.node("HollowBushL", parent="Entities", instance=P + "bush.tscn", props={"position": v2(452, 80)})
    sc.node("HollowBushR", parent="Entities", instance=P + "bush.tscn", props={"position": v2(414, 90)})
    sc.node("HollowStairs", parent="Entities", instance="res://scenes/props/secret_entrance.tscn", props={
        "position": v2(432, 52), "secret_id": '&"mossy_hollow"', "cover": 'NodePath("../HollowBush")',
        "texture": sc.res("Texture2D", "res://assets/props/secrets/hidden_stairs.png"),
        "reveal_message": '"Stairs under the bush! A secret passage!"',
        "target_area": '"res://scenes/levels/mossy_hollow.tscn"', "target_spawn": '&"start"'})
    # Archer's cache: a stone eye on the far bank of the north-west pond reveals a chest of Glimmers.
    sc.node("ArcherEye", parent="Entities", instance=P + "eye_target.tscn", props={
        "position": v2(124, 50), "flag": '&"eye_archer_cache"',
        "targets": paths(["../ArcherChest", "../ArcherSecret"])})
    sc.node("ArcherChest", parent="Entities", instance=P + "chest.tscn", props={
        "position": v2(50, 74), "contents": 4, "item_count": 30, "hidden_until_revealed": "true",
        "flag": '&"chest_archer_cache"', "message": '"An archer\'s cache: 30 Glimmers!"'})
    sc.node("ArcherSecret", "Node2D", parent="Entities", props={
        "script": sc.res("Script", "res://scripts/props/secret_marker.gd"),
        "position": v2(50, 74), "secret_id": '&"archer_cache"'})

    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": v2(120, 420)})
    sc.node("from_dungeon", "Marker2D", "Spawns", {"position": v2(720, 128)})
    sc.node("from_dunegate", "Marker2D", "Spawns", {"position": v2(918, 423)})
    sc.node("from_hollow", "Marker2D", "Spawns", {"position": v2(432, 84)})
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
        # walled nook in the north-east, closed by a shutter the eye opens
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
    sc.node("NookShutter", parent="Entities", instance=P + "shutter_door.tscn", props={
        "position": v2(420, 124), "flag": '&"dunegate_shutter"'})
    sc.node("NookChest", parent="Entities", instance=P + "chest.tscn", props={
        "position": v2(420, 72), "contents": 1, "flag": '&"chest_dunegate_heart"'})
    put(P + "eye_target.tscn", 250, 42, "Eye", {
        "targets": paths(["../NookShutter"]), "flag": '&"eye_dunegate"'})
    put(P + "sign.tscn", 420, 180, "Sign", {
        "text": '"Dunegate Pass. Beyond the dunes lies the Sunscar Desert. East: the Sunscar Desert. Mind the quicksand!"'})
    put(P + "sign.tscn", 60, 128, "Sign", {
        "text": '"An eye of stone watches the pass. They say it blinks for good archers."'})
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
