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
    """A guardian root cellar. The bars hang on a counterweight: the plate takes the
    weight off and the rope holds it, so both the block and an arrow are needed."""
    V = carve(inner_wall=(6, 8))
    sc, put = new_area("MossyHollow", "Mossy Hollow", V, "Color(0.78, 0.92, 0.8, 1)", "shrine")
    put("HeartPiece", P + "heart_piece.tscn", DX, 80, {"piece_id": '&"mossy_hollow"'})
    put("AlcoveBrazierL", O + "brazier.tscn", DX - 64, 76, {"lit": "true"})
    put("AlcoveBrazierR", O + "brazier.tscn", DX + 64, 76, {"lit": "true"})
    put("Bars", P + "shutter_door.tscn", DX, 156, {"flag": '&"hollow_bars"'})
    # lower hall: push the block (west 4, south 1) onto the plate, then cut the counterweight rope
    put("PushBlock", P + "push_block.tscn", 336, 192)
    put("Switch", P + "floor_switch.tscn", 272, 208, {
        "targets": paths(["../../BarsLock/Plate"]), "flag": '&"hollow_switch"'})
    sc.node("Counterweight", "Area2D", parent="Entities", props={
        "script": sc.res("Script", "res://scripts/puzzles/rope_target.gd"), "position": v2(330, 166), "length": 14,
        "targets": paths(["../../BarsLock/Rope"]), "flag": '&"hollow_rope"'})
    put("Sign", P + "sign.tscn", 120, 200, {
        "script": sc.res("Script", "res://scripts/puzzles/reset_sign.gd"),
        "block": 'NodePath("../PushBlock")', "plate": 'NodePath("../Switch")',
        "text": '"Carved in the moss: THE STONE TAKES THE WEIGHT. THE ROPE HOLDS IT UP."'})
    put("Bat1", E + "bat.tscn", 120, 180)
    put("Bat2", E + "bat.tscn", 380, 230)
    for i, (x, y) in enumerate([(56, 176), (408, 176), (72, 232)]):
        put(f"Rock{i + 1}", O + "boulder.tscn", x, y)
    put("Heart", P + "heart_pickup.tscn", 410, 230)
    sc.node("BarsLock", "Node", parent=".", props={
        "script": sc.res("Script", "res://scripts/puzzles/all_of.gd"), "inputs": 2,
        "targets": paths(["../Entities/Bars"]), "flag": '&"hollow_bars_lifted"'})
    for k in ("Plate", "Rope"):
        sc.node(k, "Node", parent="BarsLock", props={"script": sc.res("Script", "res://scripts/puzzles/relay.gd")})
    finish(sc, "scenes/levels/mossy_hollow.tscn", LEVELS + "overworld.tscn", "from_hollow")


def build_well_bottom():
    """The guardians' cistern under the old well. Mira and Tobi's hideout. Push the stone
    onto the plate to lift the bars; with bombs, the cracked masonry opens the guardians'
    store and the drain tunnel out to the grate behind Bram's farm (unbolted from inside)."""
    V = carve(inner_wall=(6, 8))
    sc, put = new_area("WellBottom", "Bottom of the Old Well", V, "Color(0.72, 0.8, 0.98, 1)", "shrine")
    put("HeartPiece", P + "heart_piece.tscn", DX, 76, {"piece_id": '&"old_well"'})
    put("Bars", P + "shutter_door.tscn", DX, 156, {"flag": '&"well_bars"'})
    put("Note", P + "sign.tscn", DX - 44, 196, {
        "text": '"Scratched into the stone: M + T. \\"Our hiding place. Don\'t tell the grown-ups!\\" Under it, older and deeper: a shield and the word CISTERN."'})
    put("PushBlock", P + "push_block.tscn", 96, 192)
    put("Plate", P + "floor_switch.tscn", 160, 176, {"targets": paths(["../Bars"]), "flag": '&"well_plate"'})
    put("PlateSign", P + "sign.tscn", 288, 204, {
        "script": sc.res("Script", "res://scripts/puzzles/reset_sign.gd"),
        "block": 'NodePath("../PushBlock")', "plate": 'NodePath("../Plate")',
        "text": '"Tobi\'s chalk: \\"the heavy stone opens the gate!!\\""'})
    for i, (x, y) in enumerate([(300, 180), (200, 210)]):
        put(f"Slime{i + 1}", E + "slime.tscn", x, y)
    # east nook: a column of rubble, the cracked block is the way into the guardians' store
    for i, y in enumerate([152, 168, 200, 216]):
        put(f"NookRock{i + 1}", O + "boulder.tscn", 388, y)
    put("CrackedWall", P + "cracked_rock.tscn", 388, 184, {
        "flag": '&"well_cracked_wall"', "hint": '"Bricked-up masonry, newer than the rest, cracked through. A cold draft whistles out of it."'})
    put("Cache", P + "chest.tscn", 424, 168, {
        "contents": 4, "item_count": 40, "flag": '&"chest_well_cache"',
        "message": '"The guardians\' store: 40 Glimmers, and a guardian\'s charm that strengthens your magic."'})
    sc.node("StoreMana", "Node2D", parent="Entities", props={
        "script": sc.res("Script", "res://scripts/puzzles/mana_secret.gd"), "position": v2(424, 168),
        "secret_id": '&"guardian_store"', "watch": 'NodePath("../Cache")'})
    put("StoreTablet", P + "sign.tscn", 436, 200, {
        "text": '"A guardian\'s tablet: \\"Supplies for the post. The drain runs out past the farm, bolted on this side.\\""'})
    sc.node("WallSecret", "Node2D", parent="Entities", props={
        "script": sc.res("Script", "res://scripts/props/secret_marker.gd"),
        "secret_id": '&"well_wall"', "watch": 'NodePath("../CrackedWall")'})
    sc.node("Drain", "Sprite2D", parent="Entities", props={
        "position": v2(432, 228), "z_index": -3,
        "texture": sc.res("Texture2D", "res://assets/props/secrets/hidden_stairs.png")})
    sc.node("ToCulvert", parent=".", instance=P + "warp.tscn", props={
        "position": v2(432, 232),
        "target_area": f'"{LEVELS}village.tscn"', "target_spawn": '&"from_culvert"'})
    sc.node("Unbolt", "Area2D", parent=".", props={
        "script": sc.res("Script", "res://scripts/puzzles/flag_on_enter.gd"), "position": v2(432, 222),
        "flag": '&"culvert_open"', "size": v2(30, 20)})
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
    sc.node("from_culvert", "Marker2D", "Spawns", {"position": v2(424, 200)})
    sc.save("scenes/levels/well_bottom.tscn")


def build_training_ground():
    """The old guardians' training ground beside the memorial. Two lanes of dart statues
    drill the shield: the first only shoves, the second stings and adds a push block."""
    W, H = RW, RH
    V = [[X] * (W + 1) for _ in range(H + 1)]
    for vy in range(5, 16):                    # lanes
        for vx in range(2, 29):
            V[vy][vx] = F
    for vy in range(15, H + 1):                # entrance from the south
        V[vy][14] = V[vy][15] = F
    for vy in range(9, 12):                    # the wall between the lanes, open at the east end
        for vx in range(2, 23):
            V[vy][vx] = X
    for vy in range(1, 5):                     # the reward niche, north-west
        for vx in range(2, 6):
            V[vy][vx] = F
    sc, put = new_area("TrainingGround", "Guardian Training Ground", V, "Color(0.9, 0.92, 0.85, 1)", "shrine")
    ds = sc.res("Script", "res://scripts/puzzles/dart_statue.gd")

    def statue(name, x, y, facing, interval, phase, damage):
        sc.node(name, parent="Entities", props={"script": ds, "position": v2(x, y), "facing": f'"{facing}"',
                                                "interval": interval, "phase": phase, "damage": damage},
                kind="StaticBody2D")
    # lane 1 (south, y 192-240): statues on the wall face shove you south. Walk east, shield up.
    for i, x in enumerate((280, 328, 376, 424)):
        statue(f"Teach{i + 1}", x, 196, "south", 1.5, i * 0.35, 0)
    put("TeachSign", P + "sign.tscn", 200, 228, {
        "text": '"Carved on the wall: FACE WHAT COMES."'})
    # lane 2 (north, y 80-144): darts from both walls on a rhythm, and one down the lane from the west
    for i, x in enumerate((140, 300)):
        statue(f"North{i + 1}", x, 86, "south", 2.0, i * 0.5, 1)
    for i, x in enumerate((220, 380)):
        statue(f"South{i + 1}", x, 148, "north", 2.0, 1.0 + i * 0.5, 1)
    statue("WestStatue", 44, 118, "east", 1.1, 0.0, 1)
    put("PushBlock", P + "push_block.tscn", 344, 112)
    put("CoverSign", P + "sign.tscn", 420, 150, {
        "script": sc.res("Script", "res://scripts/puzzles/reset_sign.gd"), "block": 'NodePath("../PushBlock")',
        "text": '"Carved on the wall: A GUARDIAN IS NEVER WITHOUT COVER."'})
    put("HeartPiece", P + "heart_piece.tscn", 64, 36, {"piece_id": '&"guardian_trial"'})
    put("Tablet", P + "sign.tscn", 40, 40, {
        "text": '"A guardian\'s tablet: \\"Willowbrook\'s post kept this road for a hundred years. Train here, swear at the island stone, keep watch from the tower.\\""'})
    finish(sc, "scenes/levels/training_ground.tscn", LEVELS + "overworld.tscn", "from_training")


def build_watchtower():
    """Inside the guardians' watchtower. The lookout (south) and the storeroom (north),
    whose hatch is held shut by a rope. The store holds the old blasting powder: bombs.
    The cracked floor drops you back down beside the woodcutters' road."""
    V = carve(inner_wall=(6, 8))
    sc, put = new_area("Watchtower", "Ruined Watchtower", V, "Color(0.86, 0.86, 0.95, 1)", "shrine")
    put("Lookout", P + "sign.tscn", 96, 200, {
        "text": '"Through the arrow slit: the whole of Sunleaf Woods. The shrine, the island stone in the grove pond, the bog to the west, and the camp road right below."'})
    put("Feather", P + "item_pickup.tscn", 380, 210, {"item_id": '&"guardian_feather"', "count": 1, "flag": '&"got_guardian_feather"'})
    put("Hatch", P + "shutter_door.tscn", DX, 156, {"flag": '&"tower_hatch"'})
    sc.node("HatchRope", "Area2D", parent="Entities", props={
        "script": sc.res("Script", "res://scripts/puzzles/rope_target.gd"), "position": v2(300, 170), "length": 14,
        "targets": paths(["../Hatch"]), "flag": '&"tower_hatch_rope"'})
    put("Bat1", E + "bat.tscn", 140, 180)
    put("Bat2", E + "bat.tscn", 340, 200)
    put("BombChest", P + "chest.tscn", DX - 60, 76, {
        "contents": 3, "item_id": '&"bomb"', "item_count": 5, "flag": '&"chest_bombs"',
        "message": '"You found the guardians\' blasting powder: 5 Bombs! Press L or Q (X) to set one down. Cracked rock will not stand a chance."'})
    put("StoreSign", P + "sign.tscn", DX + 60, 76, {
        "text": '"Stamped on a crate: POWDER. FOR ROCKFALLS ON THE SHRINE ROAD ONLY."'})
    put("CrackedFloor", P + "cracked_rock.tscn", 380, 96, {
        "flag": '&"tower_floor"', "hint": '"The floorboards here are rotten and the stone under them is cracked. You can hear the wind below."'})
    sc.node("DropSecret", "Node2D", parent="Entities", props={
        "script": sc.res("Script", "res://scripts/props/secret_marker.gd"),
        "secret_id": '&"tower_drop"', "watch": 'NodePath("../CrackedFloor")'})
    sc.node("Hole", "Sprite2D", parent="Entities", props={
        "position": v2(380, 96), "z_index": -3,
        "texture": sc.res("Texture2D", "res://assets/props/secrets/hidden_stairs.png")})
    sc.node("DropDown", parent=".", instance=P + "warp.tscn", props={
        "position": v2(380, 92), "required_flag": '&"tower_floor"',
        "target_area": f'"{LEVELS}overworld.tscn"', "target_spawn": '&"from_tower_drop"'})
    sc.node("HoleGate", "Node", parent=".", props={
        "script": sc.res("Script", "res://scripts/puzzles/flag_gate.gd"),
        "flags": 'Array[StringName]([&"tower_floor"])', "nodes": paths(["../Entities/Hole"])})
    finish(sc, "scenes/levels/watchtower.tscn", LEVELS + "overworld.tscn", "from_tower")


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
    which = sys.argv[1:] or ["mossy_hollow", "well_bottom", "sunscar_grotto", "training_ground", "watchtower"]
    for name in which:
        globals()["build_" + name]()
    print("caves written:", ", ".join(which))
