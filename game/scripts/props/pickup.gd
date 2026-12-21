class_name Pickup
extends Area2D
## Heart / key / heart container lying on the ground. Visual = a looping pixelfx sheet.

enum Kind { HEART, SMALL_KEY, HEART_CONTAINER }

@export var kind: Kind = Kind.HEART
@export var effect: StringName = &"heart-pickup"
@export var flag: StringName = &""     ## for one-time pickups (keys, containers)


func _ready() -> void:
	add_to_group(&"pickup")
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


const KEY_ICON := preload("res://assets/ui/item_get/small_key.png")
const HEART_ICON := preload("res://assets/ui/item_get/heart_container.png")

var _taken := false


func _on_body(b: Node) -> void:
	if _taken or not b.is_in_group(&"player"):
		return
	_taken = true
	set_deferred(&"monitoring", false)
	match kind:
		Kind.HEART: GameState.heal(2)
		Kind.SMALL_KEY:
			Audio.quiet_for(0.05)   # the jingle plays while Kiana holds it up
			GameState.add_key()
			# keys and Heart Containers get the item-get moment (see ItemGet)
			ItemGet.play(b, KEY_ICON, "You got a small key! It opens a locked door in this dungeon.", {"jingle": &"key_get"})
		Kind.HEART_CONTAINER:
			Audio.quiet_for(0.05)
			GameState.add_heart_container()
			ItemGet.play(b, HEART_ICON, "A Heart Container! Kiana's life grew by one heart.", {"jingle": &"heart_container"})
	if flag != &"":
		GameState.set_flag(flag)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"collect-burst", global_position, 0.0)
	queue_free()
