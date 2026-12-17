extends Node
## Keeps the listed nodes in the world only at night (or only by day with
## `by_day`). Checked when the area loads, so wolves never pop in on screen.

@export var nodes: Array[NodePath] = []
@export var by_day := false


func _ready() -> void:
	var keep := GameState.is_night() != by_day
	if keep:
		return
	for p in nodes:
		var n := get_node_or_null(p)
		if n:
			n.queue_free()
