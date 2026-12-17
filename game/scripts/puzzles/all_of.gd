extends Node
## Opens its `targets` once every input has called open() on it (a gate that needs
## both a weighted plate and a cut counterweight rope, for example).
## Inputs reach it through their own `targets` lists; give each input a distinct
## `key` by pointing it at a child Relay node of this one.

@export var inputs := 2
@export var targets: Array[NodePath] = []
@export var flag: StringName = &""

var _open := {}


func _ready() -> void:
	for c in get_children():
		if c.has_signal(&"opened"):
			c.opened.connect(_on_input.bind(c.name))
	if flag != &"" and GameState.get_flag(flag):
		_fire(true)


func _on_input(silent: bool, key: StringName) -> void:
	_open[key] = true
	if _open.size() >= inputs:
		if flag != &"":
			GameState.set_flag(flag)
		_fire(silent)


func _fire(silent: bool) -> void:
	for t in targets:
		var n := get_node_or_null(t)
		if n and n.has_method(&"open"):
			n.open(silent)
