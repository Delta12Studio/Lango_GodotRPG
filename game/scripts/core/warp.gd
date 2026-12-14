class_name Warp
extends Area2D
## Doorway to another area: walking into it loads target_area at target_spawn.

@export_file("*.tscn") var target_area: String
@export var target_spawn: StringName = &"start"
@export var required_flag: StringName = &""   ## optional: only works once this flag is set


func _ready() -> void:
	collision_layer = 64
	collision_mask = 2
	body_entered.connect(_on_body)


func _on_body(b: Node) -> void:
	if not b.is_in_group(&"player"):
		return
	if required_flag != &"" and not GameState.get_flag(required_flag):
		return
	var area := get_tree().get_first_node_in_group(&"main")
	if area and area.area and area.area.is_transitioning():
		return
	var main := get_tree().get_first_node_in_group(&"main")
	if main:
		Audio.sfx(&"stairs")
		main.call_deferred(&"change_area", target_area, target_spawn)
