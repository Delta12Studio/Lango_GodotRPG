class_name EyeTarget
extends StaticBody2D
## Stone eye: a switch that only an arrow can trigger (Arrow calls arrow_hit()).
## Calls open() on every node in `targets` (hidden chests, shutters, braziers...),
## closes its eye, and stays done via `flag`. With `resets_after` > 0 it opens
## again after that many seconds and calls close() on the targets (timed puzzles).

signal hit

@export var targets: Array[NodePath] = []
@export var flag: StringName = &""
@export var resets_after: float = 0.0

const OPEN_TEX := "res://assets/props/eye_target_open.png"
const SHUT_TEX := "res://assets/props/eye_target_shut.png"

var triggered := false
@onready var sprite: Sprite2D = get_node_or_null(^"Sprite")


func _ready() -> void:
	collision_layer = 1           # solid; arrows stop on it and call arrow_hit()
	if flag == &"":
		flag = StringName("eye_" + str(get_path()).md5_text().left(8))
	if resets_after <= 0.0 and GameState.get_flag(flag):
		_apply_state(true, true)
	else:
		_apply_state(false, true)


func arrow_hit(_arrow: Node) -> void:
	if triggered:
		return
	_apply_state(true, false)
	hit.emit()
	if resets_after > 0.0:
		await get_tree().create_timer(resets_after).timeout
		_apply_state(false, false)


func _apply_state(on: bool, silent: bool) -> void:
	triggered = on
	if sprite:
		var path := SHUT_TEX if on else OPEN_TEX
		if ResourceLoader.exists(path):
			sprite.texture = load(path)
		sprite.modulate = Color(0.75, 0.8, 0.9) if on and not ResourceLoader.exists(SHUT_TEX) else Color.WHITE
	if on and resets_after <= 0.0:
		GameState.set_flag(flag)
	for t in targets:
		var n := get_node_or_null(t)
		if n == null:
			continue
		if on and n.has_method(&"open"):
			n.open(silent)
		elif not on and not silent and n.has_method(&"close"):
			n.close()
	if on and not silent:
		Audio.sfx(&"switch_press")
		if resets_after <= 0.0:
			Audio.jingle(&"secret")
		var vfx := get_node_or_null(^"/root/VFX")
		if vfx:
			vfx.spawn(&"collect-burst", global_position + Vector2(0, -10), 0.0)
