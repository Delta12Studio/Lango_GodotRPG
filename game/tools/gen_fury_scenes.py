#!/usr/bin/env python3
"""Writes scenes/enemies/fury/<name>.tscn for the fury-survivors remakes.

    python3 tools/gen_fury_scenes.py

Stats are in Kiana units: max_hp in sword damage (one slash = 2), damage in half hearts.
Behaviour lives in scripts/enemies/fury/<name>.gd; art in assets/characters/enemies/fury/<name>/.
"""
import os

ROOT = os.path.join(os.path.dirname(__file__), "..")

# name: (Node name, max_hp, contact_damage, poise, knockback_resist, move_speed, boss?, extra exports)
FOES = {
    "harpy": ("Harpy", 2, 2, 0, 0.0, 70.0, False, {}),
    "slime_girl": ("SlimeGirl", 6, 2, 1, 0.3, 26.0, False, {}),
    "cat_girl": ("CatGirl", 6, 2, 0, 0.0, 62.0, False, {}),
    "ghost_girl": ("GhostGirl", 4, 2, 0, 0.5, 34.0, False, {}),
    "fox_girl": ("FoxGirl", 8, 2, 1, 0.2, 52.0, False, {}),
    "dusk_imp": ("DuskImp", 6, 2, 0, 0.2, 46.0, False, {}),
    "bunny_girl": ("BunnyGirl", 6, 2, 0, 0.0, 0.0, False, {}),
    "lamia": ("Lamia", 14, 3, 3, 0.7, 30.0, False, {}),
    "kitsune_empress": ("KitsuneEmpress", 64, 3, 6, 1.0, 40.0, True,
                        {"display_name": '"Kitsune Empress"', "rage_at": "0.4"}),
    "harpy_queen": ("HarpyQueen", 64, 3, 6, 1.0, 58.0, True, {"display_name": '"Harpy Queen"'}),
    "dryad_queen": ("DryadQueen", 80, 3, 8, 1.0, 32.0, True, {"display_name": '"Dryad Queen"'}),
    "banshee_reaper": ("BansheeReaper", 60, 4, 6, 1.0, 44.0, True, {"display_name": '"Banshee Reaper"'}),
}

TEMPLATE = """[gd_scene format=3]

[ext_resource type="Script" path="res://scripts/enemies/fury/{name}.gd" id="1"]
[ext_resource type="SpriteFrames" path="res://assets/characters/enemies/fury/{name}/{name}_frames.tres" id="2"]
[ext_resource type="Script" path="res://scripts/core/hitbox.gd" id="3"]
[ext_resource type="Script" path="res://scripts/core/hurtbox.gd" id="4"]

[sub_resource type="CircleShape2D" id="body"]
radius = {body}

[sub_resource type="RectangleShape2D" id="hurt"]
size = Vector2({hw}, {hh})

[sub_resource type="CircleShape2D" id="contact"]
radius = {contact}

[node name="{node}" type="CharacterBody2D"]
collision_layer = 4
collision_mask = 37
motion_mode = 1
script = ExtResource("1")
max_hp = {hp}
contact_damage = {dmg}
heart_drop_chance = {heart}
knockback_resist = {kr}
poise = {poise}
move_speed = {speed}
{extra}
[node name="Shadow" type="Polygon2D" parent="."]
color = Color(0, 0, 0, 0.25)
polygon = PackedVector2Array({shadow})

[node name="Sprite" type="AnimatedSprite2D" parent="."]
position = Vector2(0, {sy})
sprite_frames = ExtResource("2")
animation = &"idle_south"

[node name="Body" type="CollisionShape2D" parent="."]
position = Vector2(0, -4)
shape = SubResource("body")

[node name="Hurtbox" type="Area2D" parent="."]
collision_layer = 0
collision_mask = 8
script = ExtResource("4")

[node name="Shape" type="CollisionShape2D" parent="Hurtbox"]
position = Vector2(0, {hy})
shape = SubResource("hurt")

[node name="Contact" type="Area2D" parent="."]
collision_layer = 16
collision_mask = 0
script = ExtResource("3")
knockback = 180.0

[node name="Shape" type="CollisionShape2D" parent="Contact"]
position = Vector2(0, -10)
shape = SubResource("contact")
"""


def shadow(rx: int, ry: int) -> str:
    pts = [(-rx, 0), (-rx * 3 // 4, -ry * 3 // 4), (0, -ry), (rx * 3 // 4, -ry * 3 // 4), (rx, 0),
           (rx * 3 // 4, ry * 3 // 4), (0, ry), (-rx * 3 // 4, ry * 3 // 4)]
    return ", ".join(f"{x}, {y}" for x, y in pts)


for name, (node, hp, dmg, poise, kr, speed, boss, extra) in FOES.items():
    text = TEMPLATE.format(
        name=name, node=node, hp=hp, dmg=dmg, poise=poise, kr=kr, speed=speed,
        heart=0.0 if boss else 0.2,
        extra="".join(f"{k} = {v}\n" for k, v in extra.items()),
        body=12 if boss else 6, hw=36 if boss else 20, hh=54 if boss else 30,
        hy=-26 if boss else -14, contact=16 if boss else 9,
        # feet sit on the canvas bottom row: sprite centre = -(canvas/2) + 1
        sy=-39 if boss else -23,
        shadow=shadow(18, 5) if boss else shadow(10, 3))
    path = os.path.join(ROOT, "scenes", "enemies", "fury", name + ".tscn")
    with open(path, "w") as f:
        f.write(text)
    print("wrote", path)
