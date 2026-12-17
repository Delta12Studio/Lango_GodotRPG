extends StaticBody2D
## A dead tree with a split, scorched base, leaning over water. A bomb at its foot
## brings it down across the water: the log becomes a bridge. Stays down via `flag`.
## `bridge` is the strip (in this node's local space) that loses water collision.
## With `bombable` off it is a rope-held log stack instead: open() (from a RopeTarget)
## rolls the logs into the water the same way.

const STANDING := "res://assets/props/forest/dead_tree.png"
const LOG := "res://assets/props/forest/log_bridge.png"

@export var flag: StringName = &""
@export var bridge := Rect2(-16, -96, 32, 80)
@export_multiline var hint := "A dead tree, leaning out over the water. Its base is split and scorched."
@export var bombable := true
@export var standing_texture: Texture2D
@export var empty_texture: Texture2D     ## with keep_standing: what is left once the logs are gone
@export var log_rotation := 0.0
@export var fallen_message := "The tree fell across the water!"
@export var keep_standing := false      ## the log store stays; only its logs roll off

var _ground: TileMapLayer
var _spr := Sprite2D.new()
var _log := Sprite2D.new()
var _shape := CollisionShape2D.new()


func _ready() -> void:
	collision_layer = 1 | 32
	if bombable:
		add_to_group(&"bombable")
	var box := RectangleShape2D.new()
	box.size = Vector2(18, 10)
	_shape.shape = box
	_shape.position = Vector2(0, -5)
	add_child(_shape)
	_spr.texture = standing_texture if standing_texture else load(STANDING)
	_spr.offset = Vector2(0, -_spr.texture.get_height() * 0.5)
	add_child(_spr)
	_log.texture = load(LOG)
	_log.position = bridge.get_center()
	_log.rotation = log_rotation
	_log.z_index = -4
	_log.z_as_relative = false
	add_child(_log)
	_ground = get_node_or_null(^"../../Ground") as TileMapLayer
	if GameState.get_flag(flag):
		_fallen()
	else:
		_log.hide()


func interact(_by: Node) -> void:
	if not GameState.get_flag(flag):
		GameState.say(hint)


## The split, scorched foot that marks it as something a bomb could bring down.
func _draw() -> void:
	if not bombable or GameState.get_flag(flag):
		return
	draw_set_transform(Vector2(0, -2), 0.0, Vector2(1.0, 0.45))
	draw_circle(Vector2.ZERO, 13.0, Color(0.08, 0.06, 0.05, 0.55))
	draw_set_transform(Vector2.ZERO)
	var crack := Color(0.12, 0.08, 0.05, 0.9)
	draw_polyline(PackedVector2Array([Vector2(-2, -1), Vector2(0, -6), Vector2(-1, -11), Vector2(1, -16)]), crack, 1.0)
	draw_polyline(PackedVector2Array([Vector2(3, -2), Vector2(5, -7), Vector2(4, -10)]), crack, 1.0)


func open(silent := false) -> void:
	if silent or GameState.get_flag(flag):
		return
	bomb_blast(null)


func bomb_blast(_by: Node) -> void:
	if GameState.get_flag(flag):
		return
	GameState.set_flag(flag)
	Audio.sfx(&"rock_break", 0.7)
	var tw := create_tween()
	queue_redraw()
	if not keep_standing:
		tw.tween_property(_spr, "rotation", 0.22, 0.35)
		tw.tween_property(_spr, "modulate:a", 0.0, 0.2)
	else:
		tw.tween_interval(0.4)
	tw.tween_callback(func():
		Audio.sfx(&"splash")
		var cam := get_viewport().get_camera_2d()
		if cam and cam.has_method(&"shake"):
			cam.shake(4.0, 0.3)
		SecretMarker.announce(self, fallen_message)
		_fallen())


func _fallen() -> void:
	if keep_standing:
		if empty_texture:
			_spr.texture = empty_texture
	else:
		_spr.hide()
		_shape.set_deferred(&"disabled", true)
	_log.show()
	if _ground == null:
		return
	# Keep the tiles, lose their collision: copy them to a layer without physics.
	var over := TileMapLayer.new()
	over.tile_set = _ground.tile_set
	over.collision_enabled = false
	over.z_index = -10
	_ground.add_sibling.call_deferred(over)
	var a := _ground.local_to_map(_ground.to_local(to_global(bridge.position)))
	var b := _ground.local_to_map(_ground.to_local(to_global(bridge.end - Vector2.ONE)))
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			var c := Vector2i(x, y)
			var src := _ground.get_cell_source_id(c)
			if src < 0:
				continue
			over.set_cell(c, src, _ground.get_cell_atlas_coords(c))
			_ground.erase_cell(c)
