class_name QuestPickup
extends Area2D
## A quest item lying in the world (Mira's satchel). It only shows while `quest_id` is at
## `stage`; walking over it gives `item_id`, moves the quest on and sets `flag`.

@export var quest_id: StringName = &""
@export var stage: int = 0
@export var item_id: StringName = &""
@export var flag: StringName = &""
@export_multiline var message: String = ""

var _spr: Sprite2D
var _shape: CollisionShape2D


func _ready() -> void:
	collision_layer = 64
	collision_mask = 2
	_spr = Sprite2D.new()
	var path := String(GameState.get_item(item_id).get("icon", ""))
	if path != "" and ResourceLoader.exists(path):
		_spr.texture = load(path)
		_spr.offset = Vector2(0, -_spr.texture.get_height() * 0.5)
	add_child(_spr)
	_shape = CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 9.0
	_shape.shape = c
	_shape.position = Vector2(0, -6)
	add_child(_shape)
	var tw := _spr.create_tween().set_loops()
	tw.tween_property(_spr, "position:y", -2.0, 0.5).set_trans(Tween.TRANS_SINE)
	tw.tween_property(_spr, "position:y", 0.0, 0.5).set_trans(Tween.TRANS_SINE)
	body_entered.connect(_on_body)
	GameState.quest_updated.connect(func(_q, _s, _c): _refresh())
	_refresh()


func is_available() -> bool:
	return GameState.is_quest_active(quest_id) and GameState.quest_stage(quest_id) == stage \
			and not (flag != &"" and GameState.get_flag(flag))


func _refresh() -> void:
	var on := is_available()
	visible = on
	_shape.set_deferred(&"disabled", not on)


func _on_body(b: Node) -> void:
	if not b.is_in_group(&"player") or not is_available():
		return
	if flag != &"":
		GameState.set_flag(flag)
	if item_id != &"":
		GameState.give_item(item_id)
	GameState.advance_quest(quest_id)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"collect-burst", global_position, 0.0)
	if message != "":
		GameState.say(message)
	queue_free()
