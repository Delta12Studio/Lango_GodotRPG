#!/usr/bin/env python3
"""Builds the Sunscar Desert (the biome east of Dunegate Pass) and the Sunscar
Temple foyer from code, the same way gen_levels.py builds the forest.

    python3 game/tools/gen_desert.py

Writes:
  assets/tiles/desert_tiles.tres      sand / clay / quicksand / oasis water / mesa cliffs
  scenes/levels/desert.tscn           Sunscar Desert, 3x2 screens
  scenes/levels/sunscar_temple.tscn   the second dungeon's entrance hall

Ground terrain is laid out on a VERTEX grid (one value per tile corner) and every
cell picks the PixelLab Wang tile whose corners match. Mesa cliffs are a second
TileMapLayer on top (tall cliff faces, picked by pattern_4x4 like the dungeon walls).
Re-running overwrites hand edits to these two scenes.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_levels import (GAME, TILE, RW, RH, RPX, RPY, Scene, v2, paths, cells_bytes,  # noqa: E402
                        quad_polys, poly_str, CORNER_BITS, load_meta)

P = "res://scenes/props/"
O = "res://scenes/objects/"
E = "res://scenes/enemies/"
DP = "res://scenes/props/desert_prop.tscn"
ART = os.path.join(GAME, "assets/props/desert")

SAND, CLAY, QS, WATER, MESA = 0, 1, 2, 3, 4
# terrain ids in the TileSet's terrain set
T_SAND, T_CLAY, T_QS, T_WATER, T_MESA, T_FACE = range(6)


# --------------------------------------------------------------------------- tileset

def write_tileset(path, sources, terrains):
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


def two_terrain(tiles, lower_id, upper_id, blocked_lower=False, blocked_upper=False):
    src, look = [], {}
    for t in tiles:
        ids = [lower_id if c == "lower" else upper_id for c in t["c"]]
        blocked = [(c == "lower" and blocked_lower) or (c != "lower" and blocked_upper) for c in t["c"]]
        src.append((t["atlas"], ids, blocked))
        look[tuple(ids)] = t["atlas"]
    return src, look


def build_tileset():
    sc_ = load_meta("sand_clay")          # lower sand, upper clay
    qs_ = load_meta("quicksand_sand")     # lower quicksand, upper sand
    ws_ = load_meta("oasis_water")        # lower water, upper sand
    ms_ = load_meta("mesa_cliff")         # lower sand, upper mesa, transition = cliff face
    s0, l0 = two_terrain(sc_, T_SAND, T_CLAY)
    s1, l1 = two_terrain(qs_, T_QS, T_SAND)
    s2, l2 = two_terrain(ws_, T_WATER, T_SAND, blocked_lower=True)
    TID = {"lower": T_SAND, "upper": T_MESA, "transition": T_FACE}
    s3 = [(t["atlas"], [TID[c] for c in t["c"]], [c != "lower" for c in t["c"]]) for t in ms_]
    write_tileset("assets/tiles/desert_tiles.tres", [
        ("res://assets/tiles/pixellab/sand_clay.png", s0),
        ("res://assets/tiles/pixellab/quicksand_sand.png", s1),
        ("res://assets/tiles/pixellab/oasis_water.png", s2),
        ("res://assets/tiles/pixellab/mesa_cliff.png", s3),
    ], [("Sand", "0.93, 0.78, 0.4, 1"), ("Clay", "0.8, 0.4, 0.2, 1"), ("Quicksand", "0.5, 0.36, 0.22, 1"),
        ("Water", "0.2, 0.8, 0.8, 1"), ("Mesa", "0.7, 0.4, 0.3, 1"), ("Cliff face", "0.45, 0.2, 0.15, 1")])
    return (l0, l1, l2), ms_


# --------------------------------------------------------------------------- props

def foot_of(name):
    from PIL import Image
    im = Image.open(os.path.join(ART, name + ".png"))
    bb = im.getbbox()
    return im.height - bb[3]


PROPS = {
    # name: (solid, shape_size, shade_radius)
    "palm": (True, (12, 8), 30),
    "saguaro": (True, (10, 8), 0),
    "barrel_cactus": (True, (14, 8), 0),
    "prickly_pear": (True, (18, 8), 0),
    "agave": (False, (0, 0), 0),
    "red_rocks": (True, (24, 10), 0),
    "boulder": (True, (24, 12), 0),
    "pillar_stump": (True, (20, 10), 18),
    "skull": (False, (0, 0), 0),
    "bones": (False, (0, 0), 0),
    "tumbleweed": (False, (0, 0), 0),
    "dry_grass": (False, (0, 0), 0),
    "pot": (True, (14, 8), 0),
}


# --------------------------------------------------------------------------- desert

def build_desert(looks, mesa_tiles):
    look_sc, look_qs, look_ws = looks
    COLS, ROWS = 3, 2
    W, H = COLS * RW, ROWS * RH                 # 90 x 34 tiles
    rng = random.Random(23)
    V = [[SAND] * (W + 1) for _ in range(H + 1)]

    def setv(vx, vy, val):
        if 0 <= vx <= W and 0 <= vy <= H:
            V[vy][vx] = val

    def rect(x0, y0, x1, y1, val):      # vertex coords, inclusive
        for vy in range(y0, y1 + 1):
            for vx in range(x0, x1 + 1):
                setv(vx, vy, val)

    def blob(cx, cy, rx, ry, val, wobble=0.0):    # pixel coords
        for vy in range(H + 1):
            for vx in range(W + 1):
                px, py = vx * TILE, vy * TILE
                a = math.atan2(py - cy, px - cx)
                k = 1.0 + wobble * math.sin(a * 3 + cx * 0.01) * 0.5
                if ((px - cx) / (rx * k)) ** 2 + ((py - cy) / (ry * k)) ** 2 <= 1.0 and V[vy][vx] != MESA:
                    V[vy][vx] = val

    # ---- Mesa walls: outer frame + walls between screens, with gaps (exits).
    rect(0, 0, W, 2, MESA)                 # north (thick: the cliff face shows)
    rect(0, H - 1, W, H, MESA)             # south
    rect(0, 0, 1, H, MESA)                 # west
    rect(W - 1, 0, W, H, MESA)             # east
    rect(0, 26, 0, 28, SAND); rect(1, 26, 1, 28, SAND)   # west exit to Dunegate Pass (room (0,1), y ~ 424)
    # vertical walls between columns (x = 30, 60), gaps at the room's middle
    for wx in (RW, 2 * RW):
        rect(wx - 1, 0, wx, H, MESA)
        rect(wx - 1, 7, wx, 10, SAND)             # top row gap
        rect(wx - 1, RH + 7, wx, RH + 10, SAND)   # bottom row gap
    # horizontal wall between rows (y = 17); gaps in each column
    rect(0, RH - 1, W, RH + 1, MESA)
    for gx in (14, RW + 13, 2 * RW + 6):
        rect(gx, RH - 1, gx + 3, RH + 1, SAND)

    # Small mesas inside rooms (rocks to crash boars into, shade for heat).
    rect(6, 6, 9, 8, MESA)                 # (0,0) north-west butte
    rect(20, 9, 23, 11, MESA)              # (0,0) east butte
    rect(2 * RW + 10, 5, 2 * RW + 13, 7, MESA)    # (2,0) butte
    rect(2 * RW + 20, 9, 2 * RW + 24, 11, MESA)   # (2,0) butte
    # Temple court (2,1): the temple stands in front of a high mesa wall on the east.
    rect(2 * RW + 22, RH, W, H, MESA)

    # ---- Ground details
    # (0,0) boar flats: big clay pans
    blob(120, 150, 60, 30, CLAY, 0.4)
    blob(330, 70, 40, 22, CLAY, 0.4)
    # (0,1) dune gate: a clay patch
    blob(300, 272 + 200, 60, 26, CLAY, 0.3)
    # (1,0) oasis
    blob(RPX + 250, 120, 92, 50, WATER, 0.25)
    # (1,1) quicksand sea: three pits with a winding sand path between them
    pits = [(RPX + 110, RPY + 110, 62, 44), (RPX + 260, RPY + 170, 70, 40), (RPX + 390, RPY + 90, 56, 40)]
    for cx, cy, rx, ry in pits:
        blob(cx, cy, rx, ry, QS, 0.3)
    # (0,0) and (2,1) small pits
    # Quicksand Isle: a patch of firm sand in the middle pit (a Piece of Heart waits there)
    blob(RPX + 262, RPY + 168, 18, 12, SAND)
    blob(250, 200, 34, 22, QS, 0.2)
    blob(2 * RPX + 170, RPY + 190, 46, 30, QS, 0.25)
    # (2,0) scorched flats: clay
    blob(2 * RPX + 260, 190, 80, 34, CLAY, 0.4)

    # Keep different special terrains a vertex apart (a cell can only mix sand + one other).
    def cleanup():
        changed = True
        while changed:
            changed = False
            for vy in range(H + 1):
                for vx in range(W + 1):
                    a = V[vy][vx]
                    if a == SAND:
                        continue
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            yy, xx = vy + dy, vx + dx
                            if 0 <= yy <= H and 0 <= xx <= W:
                                b = V[yy][xx]
                                if b != SAND and b != a:
                                    # mesa wins over everything, water over the rest
                                    lose = min(a, b) if MESA not in (a, b) else (a if a != MESA else b)
                                    if lose == MESA:
                                        continue
                                    for (x2, y2) in ((vx, vy), (xx, yy)):
                                        if V[y2][x2] == lose:
                                            V[y2][x2] = SAND
                                    changed = True
    cleanup()

    # ---- Ground layer
    cells, missing = {}, []
    for ty in range(H):
        for tx in range(W):
            raw = (V[ty][tx], V[ty][tx + 1], V[ty + 1][tx], V[ty + 1][tx + 1])
            c = tuple(SAND if v == MESA else v for v in raw)
            kinds = set(c) - {SAND}
            if not kinds or kinds == {CLAY}:
                a = look_sc.get(tuple(T_SAND if v == SAND else T_CLAY for v in c)); s = 0
            elif kinds == {QS}:
                a = look_qs.get(tuple(T_QS if v == QS else T_SAND for v in c)); s = 1
            elif kinds == {WATER}:
                a = look_ws.get(tuple(T_WATER if v == WATER else T_SAND for v in c)); s = 2
            else:
                a = None
            if a is None:
                missing.append((tx, ty, c))
                a, s = look_sc[(T_SAND,) * 4], 0
            cells[(tx, ty)] = (s, a[0], a[1])
    assert not missing, f"desert ground: {len(missing)} cells without a tile, e.g. {missing[:4]}"

    # ---- Cliff layer (pattern_4x4 match like the dungeon walls)
    def kind(vx, vy):
        if V[vy][vx] != MESA:
            return "lower"
        below = V[vy + 1][vx] if vy < H else MESA
        return "transition" if below != MESA else "upper"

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
                if get(tx + col - 1, ty + row - 1) != PV[want]:
                    return -1
                s += 1
        return s

    lower_tile = [t for t in mesa_tiles if t["c"] == ("lower",) * 4][0]
    cliff, bad = {}, []
    for ty in range(H):
        for tx in range(W):
            corners = (get(tx, ty), get(tx + 1, ty), get(tx, ty + 1), get(tx + 1, ty + 1))
            near = any(get(tx + dx, ty + dy) != "lower" for dx in (0, 1) for dy in (-1, 0, 1))
            if not near:
                continue
            best = max(mesa_tiles, key=lambda t: score(t, tx, ty))
            if score(best, tx, ty) < 0:
                cand = [t for t in mesa_tiles if t["c"] == corners]
                if not cand:
                    bad.append((tx, ty, corners))
                    continue
                best = cand[0]
            if best is lower_tile:
                continue
            cliff[(tx, ty)] = (3, best["atlas"][0], best["atlas"][1])
    assert not bad, f"desert cliffs: {len(bad)} cells without a tile, e.g. {bad[:4]}"

    # ---- Scene
    sc = Scene()
    sc.node("SunscarDesert", "Node2D", parent=None, props={
        "script": sc.res("Script", "res://scripts/core/area.gd"),
        "area_name": '"Sunscar Desert"',
        "ambient": "Color(1, 0.97, 0.9, 1)"})
    ts = sc.res("TileSet", "res://assets/tiles/desert_tiles.tres")
    sc.node("Ground", "TileMapLayer", props={
        "z_index": -10, "tile_map_data": f"PackedByteArray({cells_bytes(cells)})", "tile_set": ts})
    sc.node("Cliffs", "TileMapLayer", props={
        "z_index": -9, "tile_map_data": f"PackedByteArray({cells_bytes(cliff)})", "tile_set": ts})

    # Quicksand hazard areas: one rectangle per run of quicksand cells in a row.
    sc.node("Quicksand", "Area2D", props={"script": sc.res("Script", "res://scripts/objects/quicksand.gd")})
    qn = 0
    for ty in range(H):
        tx = 0
        while tx < W:
            # a cell counts when at least 3 of its corners are quicksand (the pit's solid part)
            def qcell(x):
                return sum(V[yy][xx] == QS for xx in (x, x + 1) for yy in (ty, ty + 1)) >= 3
            if qcell(tx):
                x0 = tx
                while tx < W and qcell(tx):
                    tx += 1
                qn += 1
                shape = sc.sub("RectangleShape2D", {"size": v2((tx - x0) * TILE - 4, TILE)})
                sc.node(f"Q{qn}", "CollisionShape2D", "Quicksand", {
                    "position": v2((x0 + tx) * TILE / 2, ty * TILE + 8), "shape": shape})
            else:
                tx += 1

    # Heat: the two eastern screens are the Scorched Flats.
    sc.node("Heat", "Area2D", props={"script": sc.res("Script", "res://scripts/objects/heat_zone.gd")})
    hs = sc.sub("RectangleShape2D", {"size": v2(RPX - 40, 2 * RPY - 40)})
    sc.node("Shape", "CollisionShape2D", "Heat", {"position": v2(2 * RPX + RPX / 2, RPY), "shape": hs})

    sc.node("Entities", "Node2D", props={"y_sort_enabled": "true"})
    n = [0]
    feet = {k: foot_of(k) for k in PROPS}

    def put(scene, x, y, base="Obj", props=None, name=None):
        n[0] += 1
        sc.node(name or f"{base}{n[0]}", parent="Entities", instance=scene,
                props={"position": v2(round(x), round(y)), **(props or {})})

    def vat(x, y):
        vx, vy = int(round(x / TILE)), int(round(y / TILE))
        return V[min(max(vy, 0), H)][min(max(vx, 0), W)]

    def free(x, y, r=1):
        vx, vy = int(round(x / TILE)), int(round(y / TILE))
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                yy, xx = vy + dy, vx + dx
                if not (0 <= yy <= H and 0 <= xx <= W) or V[yy][xx] in (MESA, WATER, QS):
                    return False
        return True

    def prop(kind, x, y, check=True):
        if check and not free(x, y):
            return
        solid, size, shade = PROPS[kind]
        props = {"texture": sc.res("Texture2D", f"res://assets/props/desert/{kind}.png"),
                 "foot": feet[kind]}
        if not solid:
            props["solid"] = "false"
        else:
            props["shape_size"] = v2(*size)
        if shade:
            props["shade_radius"] = shade
        put(DP, x, y, kind.title().replace("_", ""), props)

    def R(rx, ry, x, y):
        return rx * RPX + x, ry * RPY + y

    # --- (0,1) Dune Gate: the way in from Dunegate Pass. Wolves.
    put(P + "sign.tscn", *R(0, 1, 70, 120), "Sign", {
        "text": '"Sunscar Desert. Beware the quicksand: dash to cross it before it pulls you under. Past the oasis, the sun burns; rest in the shade."'})
    for k, (x, y) in [("saguaro", (90, 60)), ("barrel_cactus", (160, 220)), ("prickly_pear", (380, 70)),
                      ("skull", (210, 110)), ("tumbleweed", (340, 210)), ("red_rocks", (420, 200)),
                      ("agave", (60, 210)), ("bones", (250, 60)), ("saguaro", (400, 140))]:
        prop(k, *R(0, 1, x, y))
    for x, y in [(260, 140), (330, 110)]:
        put(E + "wolf.tscn", *R(0, 1, x, y), "Wolf")

    # --- (0,0) Boar Flats: clay pans, buttes and boulders to crash boars into.
    for x, y in [(300, 150), (130, 220)]:
        put(E + "boar.tscn", *R(0, 0, x, y), "Boar")
    for k, (x, y) in [("boulder", (210, 90)), ("boulder", (400, 210)), ("red_rocks", (60, 200)),
                      ("saguaro", (420, 100)), ("barrel_cactus", (180, 220)), ("skull", (340, 210)),
                      ("dry_grass", (60, 90)), ("tumbleweed", (260, 120)), ("agave", (440, 230))]:
        prop(k, *R(0, 0, x, y))
    # Bombable boulder sealing a nook in the north-west corner: bombs + hearts behind it.
    put(P + "cracked_rock.tscn", *R(0, 0, 52, 102), "NookRock", {
        "flag": '&"desert_nook_rock"', "hint": '"A cracked sandstone boulder. A bomb would crack it open."'}, name="NookRock")
    sc.node("Sprite", parent="Entities/NookRock", props={
        "texture": sc.res("Texture2D", "res://assets/props/desert/cracked_boulder.png")})
    # the nook: a ring of rocks in the corner, the cracked boulder is the only way in
    for x, y in [(84, 44), (84, 60), (84, 76), (84, 92), (22, 100), (82, 100)]:
        prop("boulder", *R(0, 0, x, y), check=False)
    put(P + "chest.tscn", *R(0, 0, 40, 60), "NookChest", {
        "contents": 3, "item_id": '&"bomb"', "item_count": 5, "flag": '&"chest_desert_bombs"',
        "message": '"You found 5 Bombs hidden behind the boulder!"'})

    # --- (1,0) Oasis: palms (shade), hearts, the first sun eye across the water.
    for x, y in [(110, 70), (140, 210), (390, 60), (410, 200), (250, 230), (60, 150)]:
        prop("palm", *R(1, 0, x, y))
    for k, (x, y) in [("agave", (180, 60)), ("dry_grass", (330, 230)), ("pot", (90, 110)), ("pot", (104, 118))]:
        prop(k, *R(1, 0, x, y))
    put(P + "heart_pickup.tscn", *R(1, 0, 300, 220), "Heart")
    put(P + "heart_pickup.tscn", *R(1, 0, 200, 220), "Heart")
    put(P + "eye_target.tscn", *R(1, 0, 250, 74), "SunEyeOasis", {
        "targets": paths(["../TempleEntrance/Seal"]), "flag": '&"eye_sunscar_oasis"'}, name="SunEyeOasis")
    put(P + "sign.tscn", *R(1, 0, 180, 180), "Sign", {
        "text": '"Two stone eyes guard the sun seal of the temple. One watches over the oasis, the other the burning flats."'})
    put(P + "item_pickup.tscn", *R(1, 0, 420, 130), "Arrows", {"item_id": '&"arrows"', "count": 10, "flag": '&"desert_arrows_1"'})

    # --- (1,1) Quicksand Sea: wolves on the winding path between the pits.
    for k, (x, y) in [("skull", (200, 70)), ("bones", (380, 210)), ("tumbleweed", (60, 220)),
                      ("pillar_stump", (190, 230)), ("pillar_stump", (320, 60)), ("barrel_cactus", (440, 230))]:
        prop(k, *R(1, 1, x, y))
    for x, y in [(180, 170), (340, 110)]:
        put(E + "wolf.tscn", *R(1, 1, x, y), "Wolf")
    put(P + "heart_pickup.tscn", *R(1, 1, 440, 180), "Heart")

    # --- (2,0) Scorched Flats: heat, boars, shade under rocks and pillars; second sun eye.
    for x, y in [(120, 200), (330, 120)]:
        put(E + "boar.tscn", *R(2, 0, x, y), "Boar")
    for k, (x, y) in [("pillar_stump", (70, 120)), ("pillar_stump", (260, 80)), ("palm", (430, 230)),
                      ("red_rocks", (200, 140)), ("skull", (300, 230)), ("saguaro", (420, 70)),
                      ("bones", (100, 60)), ("barrel_cactus", (360, 200))]:
        prop(k, *R(2, 0, x, y))
    put(P + "eye_target.tscn", *R(2, 0, 352, 204), "SunEyeFlats", {
        "targets": paths(["../TempleEntrance/Seal"]), "flag": '&"eye_sunscar_flats"'}, name="SunEyeFlats")

    # --- (2,1) Temple Court: the Sunscar Temple, wolves on guard.
    put(O + "temple_entrance.tscn", *R(2, 1, 300, 120), "TempleEntrance", {
        "target_area": '"res://scenes/levels/sunscar_temple.tscn"', "target_spawn": '&"start"'},
        name="TempleEntrance")
    put(P + "sign.tscn", *R(2, 1, 250, 150), "Sign", {
        "text": '"Sunscar Temple. The door opens when both stone eyes have seen the light of an arrow."'})
    for k, (x, y) in [("palm", (90, 70)), ("palm", (60, 220)), ("pillar_stump", (220, 70)),
                      ("pillar_stump", (220, 230)), ("pot", (330, 150)), ("agave", (120, 140))]:
        prop(k, *R(2, 1, x, y))
    for x, y in [(160, 110), (200, 190), (130, 230)]:
        put(E + "wolf.tscn", *R(2, 1, x, y), "Wolf")

    # ---- Secrets (data/secrets.json)
    sc.node("QuicksandHeartPiece", parent="Entities", instance=P + "heart_piece.tscn", props={
        "position": v2(*R(1, 1, 262, 172)), "piece_id": '&"quicksand_isle"'})
    # Sandstone Grotto: a cave in the north cliff of the Scorched Flats, behind a cracked boulder
    sc.node("GrottoRock", parent="Entities", instance=P + "cracked_rock.tscn", props={
        "position": v2(*R(2, 0, 330, 58)), "flag": '&"desert_grotto_rock"',
        "hint": '"A cracked boulder leans against the cliff. Cool air seeps out from behind it..."'})
    sc.node("Sprite", parent="Entities/GrottoRock", props={
        "texture": sc.res("Texture2D", "res://assets/props/desert/cracked_boulder.png")})
    sc.node("GrottoMouth", parent="Entities", instance="res://scenes/props/secret_entrance.tscn", props={
        "position": v2(*R(2, 0, 330, 46)), "secret_id": '&"sunscar_grotto"', "cover": 'NodePath("../GrottoRock")',
        "texture": sc.res("Texture2D", "res://assets/props/secrets/cave_mouth.png"),
        "sprite_offset": v2(0, -17), "reveal_message": '"A hidden cave in the cliffs!"',
        "target_area": '"res://scenes/levels/sunscar_grotto.tscn"', "target_spawn": '&"start"'})

    # ---- Exits and spawns
    sc.node("ToDunegate", parent=".", instance=P + "warp.tscn", props={
        "position": v2(2, RPY + 152), "rotation": "1.5708",
        "target_area": '"res://scenes/levels/desert_pass.tscn"', "target_spawn": '&"from_desert"'})
    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": v2(36, RPY + 152)})
    sc.node("from_pass", "Marker2D", "Spawns", {"position": v2(36, RPY + 152)})
    sc.node("from_temple", "Marker2D", "Spawns", {"position": v2(*R(2, 1, 301, 140))})
    sc.node("from_grotto", "Marker2D", "Spawns", {"position": v2(*R(2, 0, 330, 76))})
    sc.node("DayNight", parent=".", instance="res://scenes/vfx/day_night.tscn")
    sc.node("Weather", parent=".", instance="res://scenes/vfx/weather.tscn", props={"mode": 6, "wind": 0.5, "density": 0.5})
    sc.save("scenes/levels/desert.tscn")
    return V


# --------------------------------------------------------------------------- temple foyer

def build_temple():
    """Sunscar Temple entrance hall: one room in the dungeon tileset, the way on is
    sealed (the second dungeon's rooms come in a later milestone)."""
    tiles = load_meta("dungeon_sandstone")
    W, H = RW, RH
    F, X = 0, 1
    V = [[X] * (W + 1) for _ in range(H + 1)]
    for vy in range(3, 15):
        for vx in range(2, 29):
            V[vy][vx] = F
    for vy in range(14, H + 1):          # south exit
        V[vy][14] = V[vy][15] = F
    for vy in range(0, 4):               # sealed north passage
        V[vy][14] = V[vy][15] = F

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

    cells = {}
    for ty in range(H):
        for tx in range(W):
            best = max(tiles, key=lambda t: score(t, tx, ty))
            if score(best, tx, ty) < 0:
                corners = (get(tx, ty), get(tx + 1, ty), get(tx, ty + 1), get(tx + 1, ty + 1))
                best = [t for t in tiles if t["c"] == corners][0]
            cells[(tx, ty)] = (0, best["atlas"][0], best["atlas"][1])

    sc = Scene()
    sc.node("SunscarTemple", "Node2D", parent=None, props={
        "script": sc.res("Script", "res://scripts/core/area.gd"),
        "area_name": '"Sunscar Temple"',
        "ambient": "Color(1, 0.88, 0.75, 1)"})
    sc.node("Ground", "TileMapLayer", props={
        "z_index": -10, "tile_map_data": f"PackedByteArray({cells_bytes(cells)})",
        "tile_set": sc.res("TileSet", "res://assets/tiles/dungeon_tiles.tres")})
    sc.node("Entities", "Node2D", props={"y_sort_enabled": "true"})
    DX = 232

    def put(name, scene, x, y, props=None):
        sc.node(name, parent="Entities", instance=scene, props={"position": v2(x, y), **(props or {})})

    put("BrazierL", O + "brazier.tscn", DX - 56, 76, {"lit": "true"})
    put("BrazierR", O + "brazier.tscn", DX + 56, 76, {"lit": "true"})
    put("Statue1", O + "guardian_statue.tscn", 104, 120)
    put("Statue2", O + "guardian_statue.tscn", 360, 120)
    put("SealedDoor", P + "shutter_door.tscn", DX, 44, {"flag": '&"sunscar_inner_door"'})
    put("Sign", P + "sign.tscn", DX + 40, 180, {
        "text": '"The heart of the Sunscar Temple lies beyond this sealed door. (To be continued in the next update!)"'})
    for i, (x, y) in enumerate([(70, 200), (400, 200)]):
        put(f"Pot{i + 1}", DP, x, y, {
            "texture": sc.res("Texture2D", "res://assets/props/desert/pot.png"),
            "foot": foot_of("pot"), "shape_size": v2(14, 8)})
    put("Heart", P + "heart_pickup.tscn", 400, 230)
    sc.node("Spawns", "Node2D")
    sc.node("start", "Marker2D", "Spawns", {"position": v2(DX, 230)})
    sc.node("ExitWarp", parent=".", instance=P + "warp.tscn", props={
        "position": v2(DX, 266),
        "target_area": '"res://scenes/levels/desert.tscn"', "target_spawn": '&"from_temple"'})
    sc.save("scenes/levels/sunscar_temple.tscn")


if __name__ == "__main__":
    looks, mesa = build_tileset()
    build_desert(looks, mesa)
    build_temple()
    print("desert written")
