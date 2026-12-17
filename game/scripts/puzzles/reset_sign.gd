extends Sign
## An inscription that also puts a wedged push block back where it started
## (unless the block already rests on its plate).

@export var block: NodePath
@export var plate: NodePath
var _start := Vector2.INF


func _ready() -> void:
	var b := get_node_or_null(block) as Node2D
	if b:
		_start = b.position


func interact(by: Node) -> void:
	var note := text
	var b := get_node_or_null(block) as PushBlock
	var p := get_node_or_null(plate) as FloorSwitch
	if b and _start != Vector2.INF and not (p and p.is_pressed) and not b.position.is_equal_approx(_start) and not b._moving:
		b.position = _start
		note = "The stone grinds back to where it started. " + note
	GameState.say(note)
