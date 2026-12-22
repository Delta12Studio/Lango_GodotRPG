extends Node2D
## Arena-only presentation. Native art uses two texels per world unit.
## gen_caves.py still owns the physics tiles, entrances and sorted props.
const ROOT := "res://assets/rebirth/courtyard/"
const FLAME := preload("res://assets/rebirth/courtyard/flame.gdshader")


func _ready() -> void:
	name = "Courtyard"
	scale = Vector2.ONE * 0.5
	position.y = 1.0
	z_index = -9
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var area := get_parent() as GameArea
	area.ambient = Color.WHITE
	# Keep TileMapLayer active for collisions, ray tests and navigation.
	area.get_node("Ground").self_modulate = Color.TRANSPARENT
	_floor_tiles()
	_walls()
	var entities := area.entities()
	entities.get_node("Gate/Sprite").hide()
	for prop in ["PracticePost0", "PracticePost1", "TrialBoard", "Tablet"]:
		var actor := entities.get_node(prop) as Node2D
		var sprite := actor.get_node("Sprite") as Sprite2D
		var post: bool = prop.begins_with("Practice")
		sprite.texture = load(ROOT + ("post.png" if post else "board.png"))
		sprite.scale = scale
		sprite.offset = Vector2(0, -sprite.texture.get_height() / 2.0 + 5)
		_shadow(to_local(actor.global_position), 29 if post else 18)


func _tile(key: String, x: int, y: int) -> Sprite2D:
	var sprite := Sprite2D.new()
	sprite.name = key
	sprite.centered = false
	sprite.texture = load(ROOT + key + ".png")
	sprite.position = Vector2(x, y)
	add_child(sprite)
	return sprite


func _floor_tiles() -> void:
	for row in 7:
		for col in 7:
			var tile := (col * 5 + row * 3 + row * col * 2) % 8
			_tile("paving_%d" % tile, 60 + col * 120, 88 + row * 60)
	_tile("compass", 336, 96)
	_tile("west_apron", 60, 88)
	_tile("east_apron", 766, 88)
	_tile("west_ivy", 60, 304)
	_tile("east_ivy", 766, 304)


func _walls() -> void:
	for edge in ["north", "south"]:
		var x := 0
		for i in 5:
			var piece := _tile("%s_%d" % [edge, i], x, 0 if edge == "north" else 456)
			if edge == "north" and i in [0, 4]:
				_fire(piece, Vector2(89 if i == 0 else 69, 74))
			x += piece.texture.get_width()
	for edge in ["west", "east"]:
		var y := 88
		for i in 3:
			var piece := _tile("%s_%d" % [edge, i], 0 if edge == "west" else 900, y)
			if i == 1:
				_fire(piece, Vector2(32 if edge == "west" else 28, 43))
			y += piece.texture.get_height()


func _fire(piece: Sprite2D, hearth: Vector2) -> void:
	var flame := ShaderMaterial.new()
	flame.shader = FLAME
	flame.set_shader_parameter("hearth", hearth)
	flame.set_shader_parameter("phase", piece.position.x * 0.17)
	piece.material = flame


func _shadow(at: Vector2, width: int) -> void:
	var shade := Polygon2D.new()
	shade.position = at
	shade.color = Color(0.23, 0.12, 0.08, 0.28)
	var oval := PackedVector2Array()
	for i in 16:
		oval.append((Vector2.RIGHT.rotated(i * TAU / 16.0) * Vector2(width, 7)).round())
	shade.polygon = oval
	add_child(shade)
