#!/usr/bin/env python3
"""Builds the three secret caves of the overworld (one screen each) on the dungeon tiles.

    python3 game/tools/gen_caves.py

Writes:
  scenes/levels/mossy_hollow.tscn    Sunleaf Woods: stairs under a bush. Push the block onto
                                      the switch, the bars open, Piece of Heart.
  scenes/levels/well_bottom.tscn     Willowbrook: down the old well. Slimes, a Piece of Heart,
                                      and a cracked rock (bombs) hiding a Glimmer chest.
  scenes/levels/sunscar_grotto.tscn  Sunscar Desert: a cave behind a cracked boulder in the cliffs.
                                      Beat the bats and wolves, the bars open, Piece of Heart + Glimmers.

Re-running overwrites hand edits to these scenes, like the other generators.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_levels import GAME, TILE, RW, RH, load_meta, cells_bytes, Scene, v2, paths, P, O, E  # noqa: E402

F, X = 0, 1
DX = 232                      # x of the door / corridor centre (vertex columns 14..15)
LEVELS = "res://scenes/levels/"
SECRET = "res://scenes/props/secret_entrance.tscn"


def foot_of_pot():
    from PIL import Image
    im = Image.open(os.path.join(GAME, "assets/props/desert/pot.png"))
    return im.height - im.getbbox()[3]


def carve(inner_wall=None, blocks=()):
    """One room: floor vertices x 2..28, y 3..14, a corridor south at x 14..15.
    inner_wall=(y0, y1): a thick wall across the room with a door gap at x 14..15.
    blocks: extra wall rectangles (vertex coords, inclusive)."""
    W, H = RW, RH
    V = [[X] * (W + 1) for _ in range(H + 1)]
    for vy in range(3, 15):
        for vx in range(2, 29):
            V[vy][vx] = F
    for vy in range(14, H + 1):
        V[vy][14] = V[vy][15] = F
    if inner_wall:
        y0, y1 = inner_wall
        for vy in range(y0, y1 + 1):
            for vx in range(2, 29):
                if vx not in (14, 15):
                    V[vy][vx] = X
    for x0, y0, x1, y1 in blocks:
        for vy in range(y0, y1 + 1):
            for vx in range(x0, x1 + 1):
                V[vy][vx] = X
    return V


def tile_cells(V):
    """Same tile picking as the Mossroot Shrine (gen_levels.build_dungeon)."""
    tiles = load_meta("dungeon_sandstone")
    W, H = RW, RH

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
        raise SystemExit(f"caves: no tile for {len(bad)} cells, e.g. {bad[:5]}")
    return cells


def new_area(root, name, V, ambient, music):
    sc = Scene()
    sc.node(root, "Node2D", parent=None, props={
        "script": sc.res("Script", "res://scripts/core/area.gd"),
        "area_name": f'"{name}"', "ambient": ambient, "music": f'&"{music}"'})
    sc.node("Ground", "TileMapLayer", props={
        "z_index": -10,
        "tile_map_data": f"PackedByteArray({cells_bytes(tile_cells(V))})",
        "tile_set": sc.res("TileSet", "res://assets/tiles/dungeon_tiles.tres")})
    sc.node("Entities", "Node2D", props={"y_sort_enabled": "true"})

    def put(name_, scene, x, y, props=None):
        sc.node(name_, parent="Entities", instance=scene, props={"position": v2(x, y), **(props or {})})
    return sc, put


def finish(sc, path, back_area, back_spawn, exit_south=True, exit_pos=None):
    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": v2(DX, 226) if exit_south else v2(*exit_pos)})
    props = {"target_area": f'"{back_area}"', "target_spawn": f'&"{back_spawn}"'}
    if exit_south:
        sc.node("ExitWarp", parent=".", instance=P + "warp.tscn", props={"position": v2(DX, 266), **props})
    sc.save(path)


def build_mossy_hollow():
    V = carve(inner_wall=(6, 8))
    sc, put = new_area("MossyHollow", "Mossy Hollow", V, "Color(0.78, 0.92, 0.8, 1)", "shrine")
    # alcove behind the bars: the Piece of Heart
    put("HeartPiece", P + "heart_piece.tscn", DX, 80, {"piece_id": '&"mossy_hollow"'})
    put("AlcoveBrazierL", O + "brazier.tscn", DX - 64, 76, {"lit": "true"})
    put("AlcoveBrazierR", O + "brazier.tscn", DX + 64, 76, {"lit": "true"})
    put("Bars", P + "shutter_door.tscn", DX, 156, {"flag": '&"hollow_bars"'})
    # lower hall: push the block (west 4, south 1) onto the switch
    put("PushBlock", P + "push_block.tscn", 336, 192)
    put("Switch", P + "floor_switch.tscn", 272, 208, {
        "targets": paths(["../Bars"]), "flag": '&"hollow_switch"'})
    put("Sign", P + "sign.tscn", 120, 200, {
        "text": '"Carved in the moss: THE STONE KNOWS THE WAY. THE BARS KNOW THE STONE."'})
    put("Bat1", E + "bat.tscn", 120, 180)
    put("Bat2", E + "bat.tscn", 380, 230)
    for i, (x, y) in enumerate([(56, 176), (408, 176), (72, 232)]):
        put(f"Rock{i + 1}", O + "boulder.tscn", x, y)
    put("Heart", P + "heart_pickup.tscn", 410, 230)
    finish(sc, "scenes/levels/mossy_hollow.tscn", LEVELS + "overworld.tscn", "from_hollow")


def build_well_bottom():
    # pillars of old masonry around the room
    V = carve(blocks=[(5, 6, 6, 7), (23, 6, 24, 7), (5, 11, 6, 12), (23, 11, 24, 12)])
    sc, put = new_area("WellBottom", "Bottom of the Old Well", V, "Color(0.72, 0.8, 0.98, 1)", "shrine")
    put("HeartPiece", P + "heart_piece.tscn", DX, 76, {"piece_id": '&"old_well"'})
    put("Note", P + "sign.tscn", DX - 44, 80, {
        "text": '"Scratched into the stone: M + T. \\"Our hiding place. Don\'t tell the grown-ups!\\""'})
    for i, (x, y) in enumerate([(150, 150), (320, 140), (240, 200)]):
        put(f"Slime{i + 1}", E + "slime.tscn", x, y)
    # north-east nook: a ring of rocks, the cracked one is the way in
    for i, (x, y) in enumerate([(372, 60), (372, 76), (372, 92), (388, 108), (452, 108)]):
        put(f"NookRock{i + 1}", O + "boulder.tscn", x, y)
    put("CrackedWall", P + "cracked_rock.tscn", 420, 112, {
        "flag": '&"well_cracked_wall"', "hint": '"The stones here are cracked, and a cold draft whistles through. A bomb might open it."'})
    put("Cache", P + "chest.tscn", 420, 72, {
        "contents": 4, "item_count": 40, "flag": '&"chest_well_cache"',
        "message": '"You found Tobi and Mira\'s secret stash: 40 Glimmers!"'})
    sc.node("WallSecret", "Node2D", parent="Entities", props={
        "script": sc.res("Script", "res://scripts/props/secret_marker.gd"),
        "secret_id": '&"well_wall"', "watch": 'NodePath("../CrackedWall")'})
    # the rope back up, in a pool of daylight
    sc.node("RopeLight", "Sprite2D", parent=".", props={
        "position": v2(DX, 178), "z_index": -9,
        "texture": sc.res("Texture2D", "res://assets/props/secrets/well_light.png")})
    sc.node("Rope", "Sprite2D", parent="Entities", props={
        "position": v2(DX, 180), "offset": v2(0, -24),
        "texture": sc.res("Texture2D", "res://assets/props/secrets/well_rope.png")})
    sc.node("RopeUp", parent=".", instance=P + "warp.tscn", props={
        "position": v2(DX, 176),
        "target_area": f'"{LEVELS}village.tscn"', "target_spawn": '&"from_well"'})
    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": v2(DX, 204)})
    sc.save("scenes/levels/well_bottom.tscn")


def build_sunscar_grotto():
    V = carve(inner_wall=(6, 8), blocks=[(7, 11, 8, 12), (21, 11, 22, 12)])
    sc, put = new_area("SunscarGrotto", "Sandstone Grotto", V, "Color(1, 0.86, 0.74, 1)", "shrine")
    put("HeartPiece", P + "heart_piece.tscn", DX - 40, 80, {"piece_id": '&"sunscar_grotto"'})
    put("Chest", P + "chest.tscn", DX + 40, 76, {
        "contents": 4, "item_count": 50, "flag": '&"chest_grotto"',
        "message": '"50 Glimmers, left by some long-gone desert traveller!"'})
    put("Bars", P + "shutter_door.tscn", DX, 156, {"flag": '&"grotto_bars"'})
    for i, (x, y) in enumerate([(120, 190), (350, 200)]):
        put(f"Wolf{i + 1}", E + "wolf.tscn", x, y)
    for i, (x, y) in enumerate([(200, 220), (300, 180)]):
        put(f"Bat{i + 1}", E + "bat.tscn", x, y)
    put("Sign", P + "sign.tscn", DX + 44, 236, {
        "text": '"Desert travellers rested here. The bars only lift once the den is quiet."'})
    for i, (x, y) in enumerate([(60, 180), (60, 232), (404, 232)]):
        put(f"Pot{i + 1}", "res://scenes/props/desert_prop.tscn", x, y, {
            "texture": sc.res("Texture2D", "res://assets/props/desert/pot.png"), "foot": foot_of_pot(),
            "shape_size": v2(12, 8)})
    sc.node("DenCleared", "Node", parent=".", props={
        "script": sc.res("Script", "res://scripts/objects/clear_room_trigger.gd"),
        "enemies": paths(["../Entities/Wolf1", "../Entities/Wolf2", "../Entities/Bat1", "../Entities/Bat2"]),
        "targets": paths(["../Entities/Bars"]), "flag": '&"grotto_den_cleared"'})
    finish(sc, "scenes/levels/sunscar_grotto.tscn", LEVELS + "desert.tscn", "from_grotto")


if __name__ == "__main__":
    build_mossy_hollow()
    build_well_bottom()
    build_sunscar_grotto()
    print("caves written: mossy_hollow, well_bottom, sunscar_grotto")
