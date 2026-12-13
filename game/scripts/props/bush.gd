class_name Bush
extends StaticBody2D
## Cuttable bush: one sword hit removes it (may drop a heart). Grows back on area reload.

@export var drop_chance: float = 0.15


func _ready() -> void:
	collision_layer = 1
	var hb := get_node_or_null(^"Hurtbox") as Hurtbox
	if hb:
		hb.hurt.connect(func(_h): _cut())


func _cut() -> void:
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"grass-cut", global_position + Vector2(0, -6), 0.0)
	if randf() < drop_chance:
		var h: Node2D = load("res://scenes/props/heart_pickup.tscn").instantiate()
		h.position = position
		get_parent().call_deferred(&"add_child", h)
	queue_free()
