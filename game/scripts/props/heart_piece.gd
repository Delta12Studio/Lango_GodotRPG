class_name HeartPiece
extends Area2D
## A Piece of Heart lying in the world. Walk over it to take it: the popup shows how
## many quarters of the next heart are filled, and every 4th piece adds a heart.
## `piece_id` is an id from data/secrets.json ("heart_pieces"); once taken it stays gone.

const TEXTURE := preload("res://assets/ui/secrets/heart_piece.png")
const HOLD_TEXTURE := preload("res://assets/ui/item_get/heart_piece.png")

@export var piece_id: StringName = &""

var _spr: Sprite2D
var _taken := false


func _ready() -> void:
	collision_layer = 64
	collision_mask = 2
	add_to_group(&"heart_piece")
	if piece_id != &"" and GameState.has_heart_piece(piece_id):
		queue_free()
		return
	var shadow := Sprite2D.new()
	shadow.texture = _shadow_texture()
	shadow.modulate = Color(0, 0, 0, 0.28)
	add_child(shadow)
	_spr = Sprite2D.new()
	_spr.texture = TEXTURE
	_spr.offset = Vector2(0, -TEXTURE.get_height() * 0.5 - 2)
	add_child(_spr)
	var shape := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 8.0
	shape.shape = c
	shape.position = Vector2(0, -6)
	add_child(shape)
	# bob, and a soft glint so it reads as treasure from across the screen
	var tw := _spr.create_tween().set_loops()
	tw.tween_property(_spr, "position:y", -3.0, 0.55).set_trans(Tween.TRANS_SINE)
	tw.tween_property(_spr, "position:y", 0.0, 0.55).set_trans(Tween.TRANS_SINE)
	var glint := _spr.create_tween().set_loops()
	glint.tween_property(_spr, "modulate", Color(1.35, 1.25, 1.3), 0.25)
	glint.tween_property(_spr, "modulate", Color.WHITE, 0.35)
	glint.tween_interval(1.4)
	body_entered.connect(_on_body)


func _shadow_texture() -> Texture2D:
	var img := Image.create(12, 4, false, Image.FORMAT_RGBA8)
	for y in 4:
		for x in 12:
			var u := (x + 0.5 - 6.0) / 6.0
			var v := (y + 0.5 - 2.0) / 2.0
			if u * u + v * v <= 1.0:
				img.set_pixel(x, y, Color.WHITE)
	return ImageTexture.create_from_image(img)


func _on_body(b: Node) -> void:
	if _taken or not b.is_in_group(&"player"):
		return
	_taken = true
	set_deferred(&"monitoring", false)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"collect-burst", global_position + Vector2(0, -8), 0.0)
	var total := GameState.collect_heart_piece(piece_id)
	# Kiana holds the piece up; the Piece of Heart card is the text box of that moment.
	var popup := func() -> Node: return HeartPiecePopup.show_for(b, total)
	ItemGet.play(b, HOLD_TEXTURE, "", {"popup": popup})
	var sm := get_node_or_null(^"/root/SaveManager")
	if sm and sm.has_method(&"autosave"):
		sm.autosave()
	queue_free()
