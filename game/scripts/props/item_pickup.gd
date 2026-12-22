class_name ItemPickup
extends Area2D
## An item lying on the ground (arrow bundle, bombs, ...). Walk over it to take it.
## `item_id` is an id from data/items.json. One-time pickups set `flag`.

@export var item_id: StringName = &"arrows"
@export var count: int = 5
@export var flag: StringName = &""
@export var lifetime: float = 0.0   ## > 0: drops vanish after this many seconds

const TEXTURES := {
	&"arrows": "res://assets/ui/icons/arrows.png",   # same bundle as the shop and HUD
	&"bomb": "res://assets/ui/icons/bomb.png",       # same bomb as the HUD and the placed bomb
}


func _ready() -> void:
	add_to_group(&"pickup")
	collision_layer = 64
	collision_mask = 2
	if flag != &"" and GameState.get_flag(flag):
		queue_free()
		return
	var spr := Sprite2D.new()
	var path: String = TEXTURES.get(item_id, GameState.get_item(item_id).get("icon", ""))
	if path != "" and ResourceLoader.exists(path):
		spr.texture = load(path)
		spr.offset = Vector2(0, -spr.texture.get_height() * 0.5)
	add_child(spr)
	var shape := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 7.0
	shape.shape = c
	shape.position = Vector2(0, -5)
	add_child(shape)
	var tw := spr.create_tween().set_loops()
	tw.tween_property(spr, "position:y", -2.0, 0.4).set_trans(Tween.TRANS_SINE)
	tw.tween_property(spr, "position:y", 0.0, 0.4).set_trans(Tween.TRANS_SINE)
	body_entered.connect(_on_body)
	if lifetime > 0.0:
		get_tree().create_timer(lifetime).timeout.connect(func(): if is_instance_valid(self): queue_free())


func _on_body(b: Node) -> void:
	if not b.is_in_group(&"player"):
		return
	GameState.give_item(item_id, count)
	Audio.sfx(&"pickup_item")
	if flag != &"":
		GameState.set_flag(flag)
	var hud := get_tree().get_first_node_in_group(&"hud")
	if hud and hud.has_method(&"toast"):
		hud.toast("+%d %s" % [count, GameState.get_item(item_id).get("name", String(item_id))])
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"collect-burst", global_position, 0.0)
	queue_free()
