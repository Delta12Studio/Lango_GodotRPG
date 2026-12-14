class_name GlimmerPickup
extends Area2D
## A Glimmer (the currency) lying on the ground. Enemies and bushes drop them; walk over to take.
## Worth 1 (green), 5 (blue) or 20 (red). Dropped ones fade after `lifetime` seconds.

const TEXTURE := preload("res://assets/ui/glimmer.png")
const TINTS := {1: Color(0.55, 1.0, 0.45), 5: Color(1, 1, 1), 20: Color(1.0, 0.45, 0.5)}

@export var value: int = 1
@export var flag: StringName = &""
@export var lifetime: float = 0.0


## Spawns a dropped Glimmer at `pos` under `parent` (deferred: safe from physics callbacks).
static func drop(parent: Node, pos: Vector2, amount: int, life := 14.0) -> void:
	var g := GlimmerPickup.new()
	g.value = amount
	g.lifetime = life
	g.position = pos
	parent.call_deferred(&"add_child", g)


func _ready() -> void:
	collision_layer = 64
	collision_mask = 2
	if flag != &"" and GameState.get_flag(flag):
		queue_free()
		return
	var spr := Sprite2D.new()
	spr.texture = TEXTURE
	spr.offset = Vector2(0, -6)
	spr.modulate = TINTS.get(value, Color.WHITE)
	if value >= 20:
		spr.scale = Vector2(2, 2)
		spr.offset = Vector2(0, -4)
	add_child(spr)
	var shape := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 7.0
	shape.shape = c
	shape.position = Vector2(0, -5)
	add_child(shape)
	var tw := spr.create_tween().set_loops()
	tw.tween_property(spr, "position:y", -2.0, 0.35).set_trans(Tween.TRANS_SINE)
	tw.tween_property(spr, "position:y", 0.0, 0.35).set_trans(Tween.TRANS_SINE)
	body_entered.connect(_on_body)
	if lifetime > 0.0:
		get_tree().create_timer(lifetime - 2.0 if lifetime > 3.0 else lifetime).timeout.connect(_blink.bind(spr))


func _blink(spr: Sprite2D) -> void:
	if not is_instance_valid(self):
		return
	var tw := create_tween().set_loops(10)
	tw.tween_property(spr, "self_modulate:a", 0.2, 0.1)
	tw.tween_property(spr, "self_modulate:a", 1.0, 0.1)
	tw.finished.connect(queue_free)


func _on_body(b: Node) -> void:
	if not b.is_in_group(&"player"):
		return
	GameState.add_glimmers(value)
	if flag != &"":
		GameState.set_flag(flag)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"collect-burst", global_position, 0.0)
	queue_free()
