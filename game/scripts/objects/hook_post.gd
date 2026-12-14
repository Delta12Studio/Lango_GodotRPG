class_name HookPost
extends StaticBody2D
## Stone post with a bronze ring: the Sunhook bites into it and reels Kiana
## across (over quicksand and pits). She lands `landing_gap` px in front of it.

@export var landing_gap: float = 16.0


func _ready() -> void:
	collision_layer = 1
	add_to_group(&"hook_post")


func hook_hit(_hook: Node) -> int:
	var spr := get_node_or_null(^"Sprite") as CanvasItem
	if spr:
		var vfx := get_node_or_null(^"/root/VFX")
		if vfx:
			vfx.flash(spr, Color(1, 0.9, 0.6), 0.12)
	return SunHook.LATCH
