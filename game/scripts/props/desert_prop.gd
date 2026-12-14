@tool
class_name DesertProp
extends StaticBody2D
## Generic desert decoration (cactus, rock, skull, palm...). The sprite sits with
## its lowest opaque pixel `foot` px above the node origin; `solid` gives it a
## small collision box at its base. `shade_radius` > 0 adds a shade zone (group
## "shade") that cools Kiana down in a HeatZone.

@export var texture: Texture2D:
	set(v):
		texture = v
		_apply()
@export var foot: int = 2:              ## transparent rows below the art in the texture
	set(v):
		foot = v
		_apply()
@export var solid: bool = true
@export var shape_size: Vector2 = Vector2(18, 8)
@export var shade_radius: float = 0.0
@export var shade_offset: Vector2 = Vector2(0, -4)


func _ready() -> void:
	_apply()
	if Engine.is_editor_hint():
		return
	collision_layer = 1 if solid else 0
	collision_mask = 0
	if solid:
		var cs := CollisionShape2D.new()
		var r := RectangleShape2D.new()
		r.size = shape_size
		cs.shape = r
		cs.position = Vector2(0, -shape_size.y * 0.5)
		add_child(cs)
	if shade_radius > 0.0:
		var a := Area2D.new()
		a.collision_layer = 0
		a.collision_mask = 2
		a.monitorable = false
		a.add_to_group(&"shade")
		var cs2 := CollisionShape2D.new()
		var c := CircleShape2D.new()
		c.radius = shade_radius
		cs2.shape = c
		a.position = shade_offset
		a.add_child(cs2)
		add_child(a)


func _apply() -> void:
	var s := get_node_or_null(^"Sprite") as Sprite2D
	if s == null:
		return
	s.texture = texture
	if texture:
		s.position = Vector2(0, -texture.get_height() * 0.5 + foot)
