extends StaticBody2D
## A stack of hay bales that a bomb scatters. Used by the archery drill to hide a
## target; restore() stacks it again for the next try (no persistent flag).

const TEX := "res://assets/props/village/hay_bale.png"

signal scattered

var gone := false
var _shape := CollisionShape2D.new()
var _sprites: Array[Sprite2D] = []


func _ready() -> void:
	collision_layer = 1 | 32
	add_to_group(&"bombable")
	var box := RectangleShape2D.new()
	box.size = Vector2(52, 14)
	_shape.shape = box
	_shape.position = Vector2(0, -6)
	add_child(_shape)
	for p in [Vector2(-13, -12), Vector2(13, -12), Vector2(0, -26)]:
		var s := Sprite2D.new()
		s.texture = load(TEX)
		s.position = p
		add_child(s)
		_sprites.append(s)


func interact(_by: Node) -> void:
	if not gone:
		GameState.say("Hay bales stacked tight. A target is tucked away behind them.")


func bomb_blast(_by: Node) -> void:
	if gone:
		return
	gone = true
	Audio.sfx(&"bush_cut")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"poof", global_position + Vector2(0, -12), 0.0)
	for s in _sprites:
		s.hide()
	_shape.set_deferred(&"disabled", true)
	scattered.emit()


func restore() -> void:
	gone = false
	for s in _sprites:
		s.show()
	_shape.set_deferred(&"disabled", false)
