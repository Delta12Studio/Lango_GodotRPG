extends Node2D
## A bundle tied up in a tree or over water. open() drops it to the ground below
## and, once it lands, reveals the nodes in `reveal` (usually a hidden chest).

@export var hang := 30.0                  ## px above the landing spot
@export var reveal: Array[NodePath] = []
@export var texture: Texture2D

var _spr := Sprite2D.new()


func _ready() -> void:
	_spr.texture = texture
	_spr.position = Vector2(0, -hang)
	_spr.offset = Vector2(0, -6)
	add_child(_spr)


func open(silent := false) -> void:
	if silent:
		hide()
		return
	var tw := create_tween()
	tw.tween_property(_spr, "position", Vector2.ZERO, 0.35).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(_landed)


func _landed() -> void:
	Audio.sfx(&"rock_land", 1.3)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"poof", global_position, 0.0)
	for p in reveal:
		var n := get_node_or_null(p)
		if n and n.has_method(&"reveal"):
			n.reveal()
		elif n and n.has_method(&"open"):
			n.open(false)
	hide()
