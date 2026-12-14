class_name FloorSwitch
extends Area2D
## Pressure plate. Pressed by Kiana (momentary) or by a push block (stays down
## while the block is on it). When `latch` is on, it stays pressed for good.
## Calls open()/close() on every node in `targets` and sets `flag` when latched.

signal pressed
signal released

@export var targets: Array[NodePath] = []
@export var latch: bool = true
@export var player_can_press: bool = false   ## puzzles usually need the block
@export var flag: StringName = &""

var is_pressed := false
@onready var sprite: Sprite2D = get_node_or_null(^"Sprite")


func _ready() -> void:
	collision_layer = 64
	collision_mask = 2 | 32
	if flag != &"" and GameState.get_flag(flag):
		_set_pressed(true, true)


func _physics_process(_delta: float) -> void:
	if is_pressed and latch:
		return
	var on := false
	for b in get_overlapping_bodies():
		if b.is_in_group(&"pushable") and b.global_position.distance_to(global_position) < 6.0:
			on = true
		elif player_can_press and b.is_in_group(&"player"):
			on = true
	if on != is_pressed:
		_set_pressed(on)


func _set_pressed(on: bool, silent := false) -> void:
	is_pressed = on
	if sprite:
		sprite.modulate = Color(0.6, 1.4, 1.6) if on else Color.WHITE
		sprite.position.y = 1 if on else 0
	for t in targets:
		var n := get_node_or_null(t)
		if n:
			if on and n.has_method(&"open"):
				n.open(silent)
			elif not on and n.has_method(&"close"):
				n.close()
	if on:
		if flag != &"" and latch:
			GameState.set_flag(flag)
		if not silent:
			Audio.sfx(&"switch_press")
			var vfx := get_node_or_null(^"/root/VFX")
			if vfx:
				vfx.spawn(&"collect-burst", global_position, 0.0)
		pressed.emit()
	else:
		released.emit()
