extends StaticBody2D
## A flat stone that rocks underfoot. Something is buried under it. While a sleeper
## in `guarded_by` (the den's wolves) is still around, Kiana can't get at it.

@export var flag: StringName = &""
@export var glimmers := 50
@export var secret_id: StringName = &""
@export var guarded_by: Array[NodePath] = []
@export var texture: Texture2D
## The wolves dig it loose at night; by day it sits packed into the den floor.
@export var night_only := false
@export_multiline var found_text := "Under the stone: a wolf-chewed pouch with %d Glimmers!"
@export_multiline var day_text := "The stone is packed down hard. Fresh wolf tracks circle it, all from last night."

var _spr := Sprite2D.new()


func _ready() -> void:
	collision_layer = 1
	var cs := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = Vector2(16, 8)
	cs.shape = box
	cs.position = Vector2(0, -4)
	add_child(cs)
	_spr.texture = texture
	_spr.offset = Vector2(0, -6)
	add_child(_spr)
	if GameState.get_flag(flag):
		_spr.rotation = 0.5
		_spr.position = Vector2(10, 0)


func interact(_by: Node) -> void:
	if GameState.get_flag(flag):
		GameState.say("An empty hollow under the stone.")
		return
	if night_only and not GameState.is_night():
		GameState.say(day_text)
		return
	for p in guarded_by:
		var n := get_node_or_null(p)
		if n and is_instance_valid(n):
			GameState.say("A wolf is curled up right beside the stone.")
			return
	GameState.set_flag(flag)
	var tw := create_tween()
	tw.tween_property(_spr, "position", Vector2(10, 0), 0.25)
	tw.parallel().tween_property(_spr, "rotation", 0.5, 0.25)
	GameState.add_glimmers(glimmers)
	Audio.sfx(&"pickup_glimmer")
	if secret_id != &"":
		GameState.find_secret(secret_id)
		Audio.sfx(&"secret")
	GameState.say(found_text % glimmers)
