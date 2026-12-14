class_name ClearRoomTrigger
extends Node
## Calls open() on `targets` once every enemy in `enemies` is defeated (a shutter, a hidden
## chest...). Remembered with `flag`: on later visits the targets start open.

@export var enemies: Array[NodePath] = []
@export var targets: Array[NodePath] = []
@export var flag: StringName = &""

var _left := 0


func _ready() -> void:
	if flag != &"" and GameState.get_flag(flag):
		_open_targets.call_deferred(true)
		return
	for p in enemies:
		var e := get_node_or_null(p)
		if e and e.has_signal(&"died"):
			_left += 1
			e.died.connect(_on_died, CONNECT_ONE_SHOT)


func _on_died(_e: Node) -> void:
	_left -= 1
	if _left > 0:
		return
	if flag != &"":
		GameState.set_flag(flag)
	_open_targets(false)


func _open_targets(silent: bool) -> void:
	for t in targets:
		var n := get_node_or_null(t)
		if n and n.has_method(&"open"):
			n.open(silent)
