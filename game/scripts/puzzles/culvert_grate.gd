extends StaticBody2D
## A rusty grate in the wall behind Bram's farm. Bolted from the far side until
## Kiana comes through the cistern tunnel and slides the bolt (flag `flag`).
## Once open it lets her through (the warp beside it checks the same flag).

@export var flag: StringName = &"culvert_open"
@export var texture: Texture2D
@export_multiline var locked_text := "A rusty grate over an old drain. It won't budge: the bolt is on the other side. Cold air breathes out of it."

var _shape := CollisionShape2D.new()
var _spr := Sprite2D.new()


func _ready() -> void:
	collision_layer = 1
	var box := RectangleShape2D.new()
	box.size = Vector2(24, 10)
	_shape.shape = box
	_shape.position = Vector2(0, -5)
	add_child(_shape)
	_spr.texture = texture
	_spr.offset = Vector2(0, -12)
	add_child(_spr)
	_refresh()
	GameState.flag_changed.connect(func(f, _v): if f == flag: _refresh())


func _refresh() -> void:
	var open := bool(GameState.get_flag(flag))
	_shape.set_deferred(&"disabled", open)
	_spr.modulate = Color(0.55, 0.55, 0.6) if open else Color.WHITE


func interact(_by: Node) -> void:
	if not GameState.get_flag(flag):
		GameState.say(locked_text)
