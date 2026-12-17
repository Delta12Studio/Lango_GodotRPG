extends Node
## Keeps the listed nodes out of the world until every flag in `flags` is set,
## then puts them back (a rope that reappears, a hole after a blast, a reward
## that turns up once a task is done). With `invert`, they leave once the flags are set.

@export var flags: Array[StringName] = []
@export var nodes: Array[NodePath] = []
@export var invert := false

var _held: Array = []     # [node, parent, index]


func _ready() -> void:
	GameState.flag_changed.connect(func(_f, _v): _apply.call_deferred())
	_apply.call_deferred()


func _met() -> bool:
	for f in flags:
		if not GameState.get_flag(f):
			return invert
	return not invert


func _apply() -> void:
	if _met():
		for h in _held:
			if is_instance_valid(h[0]):
				h[1].add_child(h[0])
		_held.clear()
		return
	for p in nodes:
		var n := get_node_or_null(p)
		if n and n.get_parent():
			var parent := n.get_parent()
			_held.append([n, parent])
			parent.remove_child(n)


func _exit_tree() -> void:
	for h in _held:
		if is_instance_valid(h[0]):
			h[0].queue_free()
	_held.clear()
