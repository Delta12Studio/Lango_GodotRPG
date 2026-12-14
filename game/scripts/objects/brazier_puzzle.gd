class_name BrazierPuzzle
extends Node
## Calls open() on every target once all listed braziers are lit
## (e.g. a shutter / boss door). Also works when the braziers were lit in an
## earlier visit (their flags are restored before this runs).

signal solved

@export var braziers: Array[NodePath] = []
@export var targets: Array[NodePath] = []

var _done := false


func _ready() -> void:
	for p in braziers:
		var b := get_node_or_null(p)
		if b:
			b.lit_changed.connect(func(_l): _check(false))
	_check.call_deferred(true)


func _check(silent: bool) -> void:
	if _done:
		return
	for p in braziers:
		var b := get_node_or_null(p)
		if b == null or not b.lit:
			return
	_done = true
	if not silent:
		Audio.jingle(&"secret")
		GameState.say("Somewhere above, heavy stone grinds open...")
	for p in targets:
		var t := get_node_or_null(p)
		if t and t.has_method(&"open"):
			t.open(silent)
	solved.emit()
