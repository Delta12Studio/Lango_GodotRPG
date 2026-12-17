#!/usr/bin/env python3
"""Builds the Sunscar Temple, the second dungeon (inside the sealed temple in the
Sunscar Desert), the same way gen_levels.py builds Mossroot Shrine.

    python3 game/tools/gen_temple.py

Writes:
  assets/tiles/temple_tiles.tres       sandstone floor / tall wall (source 0) + deep quicksand (source 1)
  scenes/levels/sunscar_temple.tscn    8 rooms, 3 x 4 screens

Rooms (x, y):                           how to get through
  (1,3) Foyer          turn the mirror so the sunbeam wakes the crystal: the inner shutter opens
  (1,2) Sun Court      hub; wolves; the great sun lock (Big Key door) to the north
  (0,2) Sand Hall      push the block onto the sluice switch: the sand pool drains -> small key 1
  (2,2) Scarab Hall    sand scarabs and a boar; locked door (key 1) north
  (2,1) Mirror Gallery two mirrors bring the light to the crystal -> the Sunhook chest;
                       hook posts across the deep sand trench -> small key 2
  (0,1) Sun Well       hook the stranded mirror out of the sand into the beam -> Big Key
  (1,1) Antechamber    hearts, a hint
  (1,0) Sanctum        Skarrak, the Sunscar Stinger -> Heart Container + Glimmers
Deep temple sand swallows Kiana in half a second and a dash won't cross it.
Re-running overwrites hand edits to the scene.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_levels import (GAME, TILE, RW, RH, RPX, RPY, Scene, v2, paths, cells_bytes, CORNER_BITS,  # noqa: E402
                        load_meta, write_tileset)
from gen_desert import foot_of  # noqa: E402

P = "res://scenes/props/"
O = "res://scenes/objects/"
E = "res://scenes/enemies/"
DP = "res://scenes/props/desert_prop.tscn"

COLS, ROWS = 3, 4
W, H = COLS * RW, ROWS * RH
F, X, Q = 0, 1, 2          # floor, wall, deep quicksand (vertex values)
DX = 232                   # door / corridor centre x inside a room
DY = 136                   # side passage centre y


def build_tileset():
    walls = load_meta("dungeon_sandstone")     # lower floor, upper wall, transition = wall face
    sand = load_meta("temple_quicksand")       # lower quicksand, upper floor
    TID = {"lower": 0, "upper": 1, "transition": 2}
    src0 = [(t["atlas"], [TID[c] for c in t["c"]], [c != "lower" for c in t["c"]]) for t in walls]
    src1 = []
    look = {}
    for t in sand:
        ids = [3 if c == "lower" else 0 for c in t["c"]]
        src1.append((t["atlas"], ids, [False] * 4))
        look[tuple(c == "lower" for c in t["c"])] = t["atlas"]
    write_tileset("assets/tiles/temple_tiles.tres", [
        ("res://assets/tiles/pixellab/dungeon_sandstone.png", src0),
        ("res://assets/tiles/pixellab/temple_quicksand.png", src1),
    ], [("Floor", "0.85, 0.65, 0.35, 1"), ("Wall", "0.2, 0.18, 0.28, 1"),
        ("Wall face", "0.5, 0.5, 0.55, 1"), ("Deep sand", "0.9, 0.7, 0.3, 1")])
    return walls, look


ROOMS = {(1, 3): "Foyer", (1, 2): "SunCourt", (0, 2): "SandHall", (2, 2): "ScarabHall",
         (2, 1): "MirrorGallery", (0, 1): "SunWell", (1, 1): "Antechamber", (1, 0): "Sanctum"}

# Deep sand pools, room-local VERTEX rects (x0, y0, x1, y1 inclusive); name -> drainable flag
POOLS = [
    ((0, 2), (9, 3, 13, 14), "SandHallPool"),       # drained by the sluice switch
    ((2, 1), (2, 6, 28, 9), "GalleryTrench"),
    ((0, 1), (8, 5, 20, 10), "WellPool"),
]


def build():
    walls, sand_look = build_tileset()
    V = [[X] * (W + 1) for _ in range(H + 1)]

    def setv(vx, vy, val):
        if 0 <= vx <= W and 0 <= vy <= H:
            V[vy][vx] = val

    for (rx, ry) in ROOMS:
        for vy in range(3, 15):
            for vx in range(2, 29):
                setv(rx * RW + vx, ry * RH + vy, F)

    def door_ns(rx, ry_top):
        for vy in range(ry_top * RH + 14, (ry_top + 1) * RH + 3):
            setv(rx * RW + 14, vy, F); setv(rx * RW + 15, vy, F)

    def door_we(rx_left, ry):
        for vx in range(rx_left * RW + 28, (rx_left + 1) * RW + 3):
            setv(vx, ry * RH + 8, F); setv(vx, ry * RH + 9, F)

    door_ns(1, 2)   # Sun Court <-> Foyer (sealed shutter)
    door_ns(1, 1)   # Antechamber <-> Sun Court (Big Key door)
    door_ns(1, 0)   # Sanctum <-> Antechamber (boss gate)
    door_ns(2, 1)   # Mirror Gallery <-> Scarab Hall (locked)
    door_ns(0, 1)   # Sun Well <-> Sand Hall (locked)
    door_we(0, 2)   # Sand Hall <-> Sun Court
    door_we(1, 2)   # Sun Court <-> Scarab Hall
    for vy in range(3 * RH + 14, 4 * RH + 1):     # Foyer south exit
        setv(RW + 14, vy, F); setv(RW + 15, vy, F)

    for (rx, ry), (x0, y0, x1, y1), _ in POOLS:
        for vy in range(y0, y1 + 1):
            for vx in range(x0, x1 + 1):
                if V[ry * RH + vy][rx * RW + vx] == F:
                    V[ry * RH + vy][rx * RW + vx] = Q

    # ---- wall layer (quicksand counts as floor here)
    def kind(vx, vy):
        if V[vy][vx] != X:
            return "lower"
        below = V[vy + 1][vx] if vy < H else X
        return "transition" if below != X else "upper"

    K = [[kind(vx, vy) for vx in range(W + 1)] for vy in range(H + 1)]

    def get(vx, vy):
        return K[vy][vx] if 0 <= vx <= W and 0 <= vy <= H else "upper"

    PV = {0: "lower", 1: "upper", 2: "transition"}

    def score(t, tx, ty):
        s = 0
        for row in range(4):
            for col in (1, 2):
                want = t["p"][f"row_{row}"][col]
                if want == 255:
                    continue
                if get(tx + col - 1, ty + row - 1) != PV[want]:
                    return -1
                s += 1
        return s

    cells, bad = {}, []
    for ty in range(H):
        for tx in range(W):
            best = max(walls, key=lambda t: score(t, tx, ty))
            if score(best, tx, ty) < 0:
                corners = (get(tx, ty), get(tx + 1, ty), get(tx, ty + 1), get(tx + 1, ty + 1))
                cand = [t for t in walls if t["c"] == corners]
                if not cand:
                    bad.append((tx, ty, corners))
                    continue
                best = cand[0]
            cells[(tx, ty)] = (0, best["atlas"][0], best["atlas"][1])
    assert not bad, f"temple walls: {len(bad)} cells without a tile, e.g. {bad[:4]}"

    # ---- deep sand: replaces the floor tile wherever a floor cell touches sand
    for ty in range(H):
        for tx in range(W):
            c = (V[ty][tx], V[ty][tx + 1], V[ty + 1][tx], V[ty + 1][tx + 1])
            if X in c or Q not in c:
                continue
            a = sand_look[tuple(v == Q for v in c)]
            cells[(tx, ty)] = (1, a[0], a[1])
    floor_tile = sand_look[(False,) * 4]

    sc = Scene()
    sc.node("SunscarTemple", "Node2D", parent=None, props={
        "script": sc.res("Script", "res://scripts/core/area.gd"),
        "area_name": '"Sunscar Temple"',
        "ambient": "Color(1, 0.88, 0.75, 1)"})
    sc.node("Ground", "TileMapLayer", props={
        "z_index": -10, "tile_map_data": f"PackedByteArray({cells_bytes(cells)})",
        "tile_set": sc.res("TileSet", "res://assets/tiles/temple_tiles.tres")})

    # ---- deep sand hazard areas, one per pool
    qs_script = sc.res("Script", "res://scripts/objects/quicksand.gd")
    for (rx, ry), (x0, y0, x1, y1), name in POOLS:
        sc.node(name, "Area2D", props={"script": qs_script, "sink_time": 0.45, "dash_safe": "false"})
        n = 0
        for ty in range(ry * RH + y0 - 1, ry * RH + y1 + 1):
            tx = rx * RW + x0 - 1
            end = rx * RW + x1 + 1
            while tx < end:
                def qcell(x):
                    return sum(V[yy][xx] == Q for xx in (x, x + 1) for yy in (ty, ty + 1)) >= 3
                if qcell(tx):
                    s0 = tx
                    while tx < end and qcell(tx):
                        tx += 1
                    n += 1
                    shape = sc.sub("RectangleShape2D", {"size": v2((tx - s0) * TILE - 4, TILE - 2)})
                    sc.node(f"Q{n}", "CollisionShape2D", name, {
                        "position": v2((s0 + tx) * TILE / 2, ty * TILE + 8), "shape": shape})
                else:
                    tx += 1

    sc.node("Entities", "Node2D", props={"y_sort_enabled": "true"})

    def R(rx, ry, x, y):
        return v2(rx * RPX + x, ry * RPY + y)

    def put(name, scene, rx, ry, x, y, props=None):
        sc.node(name, parent="Entities", instance=scene, props={"position": R(rx, ry, x, y), **(props or {})})

    pot_tex = sc.res("Texture2D", "res://assets/props/desert/pot.png")
    pot_foot = foot_of("pot")
    npot = [0]

    def pot(rx, ry, x, y):
        npot[0] += 1
        put(f"Pot{npot[0]}", DP, rx, ry, x, y, {"texture": pot_tex, "foot": pot_foot, "shape_size": v2(14, 8)})

    beam_script = sc.res("Script", "res://scripts/objects/sun_beam.gd")

    def beam(name, rx, ry, x, y=50, d=(0, 1)):
        sc.node(name, "Node2D", props={"script": beam_script, "position": R(rx, ry, x, y),
                                       "direction": f"Vector2({d[0]}, {d[1]})"})

    # ================================================================ (1,3) Foyer
    put("BrazierL", O + "brazier.tscn", 1, 3, DX - 56, 76, {"lit": "true"})
    put("BrazierR", O + "brazier.tscn", 1, 3, DX + 56, 76, {"lit": "true"})
    put("FoyerStatue1", O + "guardian_statue.tscn", 1, 3, 72, 208)
    put("FoyerStatue2", O + "guardian_statue.tscn", 1, 3, 392, 208)
    put("SealedDoor", P + "shutter_door.tscn", 1, 3, DX, 44, {"flag": '&"sunscar_inner_door"'})
    beam("FoyerBeam", 1, 3, 96)
    put("FoyerMirror", O + "sun_mirror.tscn", 1, 3, 96, 152, {"slash": "true", "pushable": "false", "hookable": "false"})
    put("FoyerCrystal", O + "sun_receiver.tscn", 1, 3, 408, 152, {
        "targets": paths(["../SealedDoor"]), "flag": '&"sunscar_crystal_foyer"'})
    put("FoyerSign", P + "sign.tscn", 1, 3, DX + 40, 200, {
        "text": '"Sunscar Temple. Sunlight wakes the sun crystals. Strike a mirror with your sword to turn it."'})
    pot(1, 3, 60, 100); pot(1, 3, 420, 100)
    put("FoyerHeart", P + "heart_pickup.tscn", 1, 3, 420, 230)

    # ================================================================ (1,2) Sun Court
    put("BigKeyDoor", P + "big_key_door.tscn", 1, 2, DX, 44, {
        "big_key": '&"sunscar_big_key"', "flag": '&"sunscar_big_door"'})
    for i, (x, y) in enumerate([(136, 96), (328, 96), (136, 184), (328, 184)]):
        put(f"CourtStatue{i + 1}", O + "guardian_statue.tscn", 1, 2, x, y)
    put("CourtWolf1", E + "wolf.tscn", 1, 2, 200, 150)
    put("CourtWolf2", E + "wolf.tscn", 1, 2, 280, 120)
    put("CourtDuskImp", "res://scenes/enemies/fury/dusk_imp.tscn", 1, 2, 360, 200)   # fury-survivors, MIT
    put("CourtSign", P + "sign.tscn", 1, 2, DX + 40, 210, {
        "text": '"The great sun lock answers only to the temple\'s Big Key. West: the sand that flows. East: the shells that turn steel."'})
    pot(1, 2, 60, 70); pot(1, 2, 420, 210)

    # ================================================================ (0,2) Sand Hall
    put("SluiceBlock", P + "push_block.tscn", 0, 2, 280, 96)
    put("SluiceSwitch", P + "floor_switch.tscn", 0, 2, 344, 176, {
        "targets": paths(["../../SandHallDrain"]), "flag": '&"sunscar_sluice_switch"'})
    put("SandKeyChest", P + "chest.tscn", 0, 2, 80, 136, {"contents": 0, "flag": '&"sunscar_key_1"'})
    put("SandHallLockedDoor", P + "locked_door.tscn", 0, 2, DX, 44, {"flag": '&"sunscar_door_well"'})
    put("SandHallSign", P + "sign.tscn", 0, 2, 400, 96, {
        "text": '"The sluice stone drinks the sand. Weigh it down and the pool will drain."'})
    put("SandHallScarab", E + "scarab.tscn", 0, 2, 400, 200)
    put("SandHallBoar", E + "boar.tscn", 0, 2, 380, 70)
    put("SandHallHeart", P + "heart_pickup.tscn", 0, 2, 70, 80)
    pot(0, 2, 60, 200)

    # ================================================================ (2,2) Scarab Hall
    put("ScarabLockedDoor", P + "locked_door.tscn", 2, 2, DX, 44, {"flag": '&"sunscar_door_gallery"'})
    for i, (x, y) in enumerate([(150, 110), (330, 110), (150, 180), (330, 180)]):
        put(f"ScarabStatue{i + 1}", O + "guardian_statue.tscn", 2, 2, x, y)
    for i, (x, y) in enumerate([(240, 100), (100, 190), (380, 190)]):
        put(f"Scarab{i + 1}", E + "scarab.tscn", 2, 2, x, y)
    put("ScarabSign", P + "sign.tscn", 2, 2, 400, 70, {
        "text": '"Scarab shells turn aside steel and arrows. Catch a charging scarab on your shield, or spin, and strike its belly!"'})
    pot(2, 2, 60, 70); pot(2, 2, 76, 72); pot(2, 2, 420, 220)
    put("ScarabHeart", P + "heart_pickup.tscn", 2, 2, 420, 140)

    # ================================================================ (2,1) Mirror Gallery
    beam("GalleryBeam", 2, 1, 80)
    put("GalleryMirror1", O + "sun_mirror.tscn", 2, 1, 80, 184, {"slash": "true", "pushable": "false", "hookable": "false"})
    put("GalleryMirror2", O + "sun_mirror.tscn", 2, 1, 368, 184, {"slash": "true", "pushable": "false", "hookable": "false"})
    put("GalleryMirror3", O + "sun_mirror.tscn", 2, 1, 224, 200, {"slash": "false", "pushable": "false", "hookable": "false"})
    put("GalleryCrystal", O + "sun_receiver.tscn", 2, 1, 368, 216, {
        "targets": paths(["../HookChest"]), "flag": '&"sunscar_crystal_gallery"'})
    put("HookChest", P + "chest.tscn", 2, 1, 280, 216, {
        "contents": 3, "item_id": '&"hook"', "hidden_until_revealed": "true", "flag": '&"sunscar_hook_chest"',
        "message": '"You got the Sunhook! Equip it (Tab / RB) and press L / Q (X) to fire. It reels you across to hook posts, drags things to you and flips armored foes."'})
    put("GalleryPostN", O + "hook_post.tscn", 2, 1, DX + 8, 72)
    put("GalleryPostS", O + "hook_post.tscn", 2, 1, 120, 208)
    put("GalleryKeyChest", P + "chest.tscn", 2, 1, 330, 68, {"contents": 0, "flag": '&"sunscar_key_2"'})
    put("GallerySign", P + "sign.tscn", 2, 1, 430, 176, {
        "text": '"Two mirrors guide the sun. Where light meets crystal, the temple gives up its treasure."'})
    put("GalleryArrows", P + "item_pickup.tscn", 2, 1, 400, 72, {"item_id": '&"arrows"', "count": 10, "flag": '&"sunscar_arrows_1"'})

    # ================================================================ (0,1) Sun Well
    beam("WellBeam", 0, 1, 240)
    put("WellMirror", O + "sun_mirror.tscn", 0, 1, 272, 120, {"slash": "false", "pushable": "false", "rotatable": "false"})
    put("WellCrystal", O + "sun_receiver.tscn", 0, 1, 424, 120, {
        "targets": paths(["../BigKeyChest"]), "flag": '&"sunscar_crystal_well"'})
    put("BigKeyChest", P + "chest.tscn", 0, 1, 400, 200, {
        "contents": 3, "item_id": '&"sunscar_big_key"', "hidden_until_revealed": "true", "flag": '&"sunscar_big_key_chest"',
        "message": '"You got the Sunscar Big Key! It opens the great sun lock in the Sun Court."'})
    put("WellSign", P + "sign.tscn", 0, 1, 80, 200, {
        "text": '"A sun mirror lies stranded in the sinking sand. It is too heavy to reach... but not to pull."'})
    put("WellScarab1", E + "scarab.tscn", 0, 1, 160, 200)
    put("WellScarab2", E + "scarab.tscn", 0, 1, 330, 70)
    pot(0, 1, 60, 70); pot(0, 1, 420, 70)

    # ================================================================ (1,1) Antechamber
    put("AnteBrazierL", O + "brazier.tscn", 1, 1, DX - 56, 76, {"lit": "true"})
    put("AnteBrazierR", O + "brazier.tscn", 1, 1, DX + 56, 76, {"lit": "true"})
    for i, (x, y) in enumerate([(120, 170), (344, 170)]):
        put(f"AnteHeart{i + 1}", P + "heart_pickup.tscn", 1, 1, x, y)
    put("AnteSign", P + "sign.tscn", 1, 1, DX + 40, 196, {
        "text": '"Here sleeps Skarrak, the Sunscar Stinger. No blade bites its armor... but when its stinger is buried in the stone, a hook may turn the beast over."'})
    for i, (x, y) in enumerate([(72, 120), (392, 120)]):
        put(f"AnteStatue{i + 1}", O + "guardian_statue.tscn", 1, 1, x, y)
    pot(1, 1, 60, 210); pot(1, 1, 420, 210)

    # ================================================================ (1,0) Sanctum
    put("SanctumBrazierL", O + "brazier.tscn", 1, 0, 160, 76, {"lit": "true"})
    put("SanctumBrazierR", O + "brazier.tscn", 1, 0, 304, 76, {"lit": "true"})
    put("BossGate", P + "shutter_door.tscn", 1, 0, DX, 250, {"flag": '&"sunscar_boss_gate"'})
    put("HeartContainer", P + "heart_container.tscn", 1, 0, DX, 104, {"flag": '&"sunscar_heart_container"'})
    put("EndSign", P + "sign.tscn", 1, 0, DX + 48, 176, {
        "text": '"Skarrak is gone and the sun shines freely through the Sunscar Temple again. Thank you for playing The Legend of Kiana!"'})
    for i, (x, y) in enumerate([(72, 80), (392, 80)]):
        put(f"SanctumStatue{i + 1}", O + "guardian_statue.tscn", 1, 0, x, y)

    sc.node("Drains", "Node2D")
    sc.node("SandHallDrain", "Node2D", "Drains", {
        "script": sc.res("Script", "res://scripts/objects/sand_drain.gd"),
        "position": R(0, 2, 0, 0),
        "rect": f"Rect2({9 * TILE}, {3 * TILE}, {4 * TILE}, {11 * TILE})",
        "quicksand": 'NodePath("../../SandHallPool")', "ground": 'NodePath("../../Ground")',
        "floor_source": 1, "floor_atlas": f"Vector2i({floor_tile[0]}, {floor_tile[1]})",
        "sand_source": 1, "flag": '&"sunscar_sand_drained"'})
    # the floor switch's target path is relative to the switch (Entities/SluiceSwitch)
    sc.nodes = [n.replace('NodePath("../../SandHallDrain")', 'NodePath("../../Drains/SandHallDrain")') for n in sc.nodes]

    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": R(1, 3, DX, 216)})
    sc.node("Markers", "Node2D")
    sc.node("boss_spot", "Marker2D", "Markers", {"position": R(1, 0, DX, 140)})
    sc.node("minion_spot_1", "Marker2D", "Markers", {"position": R(1, 0, 96, 200)})
    sc.node("minion_spot_2", "Marker2D", "Markers", {"position": R(1, 0, 384, 200)})
    sc.node("BossArena", "Node2D", props={
        "script": sc.res("Script", "res://scripts/objects/boss_arena.gd"),
        "room": "Vector2i(1, 0)", "flag": '&"sunscar_boss_defeated"',
        "boss_scene": sc.res("PackedScene", "res://scenes/enemies/sand_scorpion.tscn"),
        "spawn_marker": 'NodePath("../Markers/boss_spot")', "gate": 'NodePath("../Entities/BossGate")',
        "trigger_line": 226.0,
        "reveal_on_victory": paths(["../Entities/HeartContainer", "../Entities/EndSign"]),
        "glimmer_reward": 60, "quest_id": '&""',
        "minion_scene": sc.res("PackedScene", "res://scenes/enemies/scarab.tscn"),
        "minion_spots": paths(["../Markers/minion_spot_1", "../Markers/minion_spot_2"]),
        "victory_text": '"Skarrak, the Sunscar Stinger, is beaten! Sunlight pours into the temple again. (+%d Glimmers)"'})
    sc.node("ExitWarp", parent=".", instance=P + "warp.tscn", props={
        "position": R(1, 3, DX, 266),
        "target_area": '"res://scenes/levels/desert.tscn"', "target_spawn": '&"from_temple"'})
    sc.node("Weather", parent=".", instance="res://scenes/vfx/weather.tscn", props={"mode": 7})
    sc.save("scenes/levels/sunscar_temple.tscn")


if __name__ == "__main__":
    build()
    print("temple written")
