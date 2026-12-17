@tool
class_name VillageProp
extends StaticBody2D
## A static decoration (house, stall, well, barrel...): a sprite standing on its origin
## (bottom-centre of the art = node position, so Entities' y-sort works) and an optional
## solid footprint at its base. `footprint` = 0 makes it walk-through (flowers, crops).

@export var texture: Texture2D:
	set(v):
		texture = v
		_refresh()
@export var footprint := Vector2(16, 8):
	set(v):
		footprint = v
		_refresh()
@export var footprint_offset := Vector2.ZERO:
	set(v):
		footprint_offset = v
		_refresh()
@export var flip := false:
	set(v):
		flip = v
		_refresh()
## Optional text shown when Kiana interacts (a locked door, a notice...).
@export_multiline var text: String = ""
@export_file("*.tscn") var interior: String = ""
@export var door_offset := 0.0
var _prompt: Label


func _ready() -> void:
	_refresh()
	set_process(false)
	if Engine.is_editor_hint() or interior.is_empty():
		return
	_prompt = Label.new()
	_prompt.add_theme_font_override("font", preload("res://assets/fonts/Jersey15.ttf"))
	_prompt.add_theme_font_size_override("font_size", 16)
	_prompt.add_theme_color_override("font_color", Color("ffe6a5"))
	_prompt.add_theme_constant_override("outline_size", 4)
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.position = Vector2(door_offset - 72, -62)
	_prompt.size = Vector2(144, 20)
	_prompt.z_index = 5
	_prompt.hide()
	add_child(_prompt)
	set_process(true)


func _at_door(player: Node2D) -> bool:
	var relative := to_local(player.global_position)
	return relative.y > 0 and absf(relative.x - door_offset) <= 20


func _process(_delta: float) -> void:
	if not _prompt:
		return
	var player := get_tree().get_first_node_in_group(&"player") as Kiana
	_prompt.visible = player != null and player.state == Kiana.State.MOVE \
		and _at_door(player) and player.interact_probe.overlaps_body(self)
	if _prompt.visible:
		var key := "E  " if Input.get_connected_joypads().is_empty() else "E / Y  "
		_prompt.text = text if SaveManager.touch_controls_wanted() else key + text


func _refresh() -> void:
	if not is_inside_tree():
		return
	var spr := get_node_or_null(^"Sprite") as Sprite2D
	if spr == null:
		spr = Sprite2D.new()
		spr.name = "Sprite"
		add_child(spr)
	spr.texture = texture
	spr.flip_h = flip
	spr.centered = true
	spr.offset = Vector2(0, -texture.get_height() / 2.0) if texture else Vector2.ZERO
	var shape := get_node_or_null(^"Shape") as CollisionShape2D
	if shape == null:
		shape = CollisionShape2D.new()
		shape.name = "Shape"
		add_child(shape)
	var r := RectangleShape2D.new()
	r.size = footprint
	shape.shape = r
	shape.position = Vector2(0, -footprint.y / 2.0) + footprint_offset
	shape.disabled = footprint.x <= 0.0 or footprint.y <= 0.0


func interact(by: Node) -> void:
	if not interior.is_empty():
		if not (by is Node2D and _at_door(by)):
			GameState.say("The door is around the front.")
			return
		var main := get_tree().get_first_node_in_group(&"main")
		if main:
			Audio.sfx(&"stairs")
			main.call_deferred(&"change_area", interior, &"door")
	elif text != "":
		GameState.say(text)
