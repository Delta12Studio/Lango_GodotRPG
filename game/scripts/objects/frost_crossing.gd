extends Node2D
## North-west pond. The island uses the existing shoreline corners. Only the
## three rows south of it lose water collision during the crossing.
const ISLAND := [
	Vector2i(3, 1), Vector2i(1, 2), Vector2i(2, 2),
	Vector2i(3, 2), Vector2i(0, 3), Vector2i(1, 0),
	Vector2i(2, 0), Vector2i(3, 0), Vector2i(1, 1)
]
const SECRET := &"frost_isle"
const ICE := preload("res://assets/vfx/pixelfx/ice-spikes/sheet.png")
const LIFETIME := 5.0

@onready var ground: TileMapLayer = $"../../Ground"
var _cells: Dictionary[Vector2i, Vector2i] = {}
var _ice := TileMapLayer.new()
var _reward := Sprite2D.new()
var _remaining := 0.0


func _ready() -> void:
	z_index = -5
	var center := ground.local_to_map(ground.to_local(global_position))
	for i in ISLAND.size():
		var cell := center + Vector2i(i % 3 - 1, floori(i / 3.0) - 1)
		ground.set_cell(cell, 1, ISLAND[i])
	_ice.tile_set = ground.tile_set
	_ice.collision_enabled = false
	add_child(_ice)
	_ice.global_position = ground.global_position
	for y in range(1, 4):
		for x in range(-1, 2):
			var cell := center + Vector2i(x, y)
			_cells[cell] = ground.get_cell_atlas_coords(cell)
			_ice.set_cell(cell, 1, _cells[cell])
	_ice.modulate = Color(2.5, 1.1, 1.5)
	_ice.hide()

	_reward.texture = ICE
	_reward.region_enabled = true
	_reward.region_rect = Rect2(93, 352, 78, 88)
	_reward.scale = Vector2.ONE * 0.32
	_reward.position.y = -14
	add_child(_reward)
	_reward.visible = not GameState.is_secret_found(SECRET)
	var ripples := VFX.attach(&"ripples", self, Vector2(0, 33))
	ripples.scale = Vector2.ONE * 0.25
	# Sense the shoreline, since the spikes stop at the first water tile.
	var shore := Area2D.new()
	shore.collision_layer = 0
	shore.collision_mask = 8
	shore.position = Vector2(0, 49)
	var shape := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = Vector2(36, 16)
	shape.shape = box
	shore.add_child(shape)
	add_child(shore)
	shore.area_entered.connect(_on_spell)
	set_physics_process(false)


func _on_spell(hit: Area2D) -> void:
	if not hit.is_in_group(&"ice_spikes") or hit.direction.y > -0.9:
		return
	_remaining = LIFETIME
	if _ice.visible:
		return
	for cell in _cells:
		ground.erase_cell(cell)
	_ice.show()
	set_physics_process(true)
	Audio.sfx(&"charge_ready", 1.45)


func _physics_process(delta: float) -> void:
	_remaining -= delta
	var hero := get_tree().get_first_node_in_group(&"player") as Node2D
	if hero:
		var offset := to_local(hero.global_position)
		if _reward.visible and offset.length() <= 16:
			_reward.hide()
			GameState.award_mana_secret(SECRET)
		# Never restore collision beneath Kiana or strand her on the island.
		if Rect2(-32, -40, 64, 102).has_point(offset):
			return
	if _remaining <= 0.0:
		for cell in _cells:
			ground.set_cell(cell, 1, _cells[cell])
		_ice.hide()
		set_physics_process(false)
