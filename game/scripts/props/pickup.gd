class_name Pickup
extends Area2D
## Heart / key / heart container lying on the ground. Visual = a looping pixelfx sheet.

enum Kind { HEART, SMALL_KEY, HEART_CONTAINER }

@export var kind: Kind = Kind.HEART
@export var effect: StringName = &"heart-pickup"
@export var flag: StringName = &""     ## for one-time pickups (keys, containers)


func _ready() -> void:
	collision_layer = 64
	collision_mask = 2
	body_entered.connect(_on_body)
	if flag != &"" and GameState.get_flag(flag):
		queue_free()
		return
	var spr := get_node_or_null(^"Sprite") as AnimatedSprite2D
	if spr and spr.sprite_frames == null:
		spr.sprite_frames = SheetFrames.get_frames(effect)
		spr.offset = SheetFrames.pivot(effect)
		spr.play(&"default")


func _on_body(b: Node) -> void:
	if not b.is_in_group(&"player"):
		return
	match kind:
		Kind.HEART: GameState.heal(2)
		Kind.SMALL_KEY:
			GameState.add_key()
			GameState.say("Got a small key!")
		Kind.HEART_CONTAINER: GameState.add_heart_container()
	if flag != &"":
		GameState.set_flag(flag)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"collect-burst", global_position, 0.0)
	queue_free()
