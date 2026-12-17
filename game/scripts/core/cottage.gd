extends GameArea

const Furniture = preload("res://scripts/props/home_furniture.gd")
const FloorArt = preload("res://scripts/core/cottage_floor.gd")
# Transparent rows below each PixelLab sprite.
const BASE := {"bed":10, "bookshelf":7, "desk":1, "hearth":12, "rug":4, "window":5}
@export var home: StringName
var hint := Label.new()
var rested := 0.0
var hearth_light := Node2D.new()
var elapsed := 0.0

func begin(p: Node2D, cam: RoomCamera) -> void:
	var hero := p as Kiana
	hero.facing = Vector2.LEFT if home == &"kiana_home" and GameState.spawn_point == &"start" else Vector2.UP
	hero.facing4 = hero.facing
	hero._play(&"idle", true)
	super.begin(p, cam)

func _ready() -> void:
	var floor_art := FloorArt.new()
	floor_art.z_index = -5
	floor_art.accent = Color({"mira_home":"973955", "bram_home":"536538", "elder_home":"653b69"}.get(home, "255f78"))
	add_child(floor_art)
	var walls := StaticBody2D.new()
	add_child(walls)
	for rect in [Rect2(50,15,380,75), Rect2(50,90,20,155), Rect2(410,90,20,155),
			Rect2(60,219,160,20), Rect2(260,219,160,20), Rect2(220,236,40,12)]:
		_shape(walls, rect.get_center(), rect.size)
	var exit := Warp.new()
	exit.target_area = "res://scenes/levels/village.tscn"
	exit.target_spawn = StringName("from_" + String(home))
	_shape(exit, Vector2(240,226), Vector2(44,12))
	add_child(exit)
	_decorate()
	hint.position = Vector2(0,245)
	hint.size = Vector2(480,20)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.add_theme_font_override("font", preload("res://assets/fonts/Jersey15.ttf"))
	hint.add_theme_font_size_override("font_size", 17)
	hint.modulate = Color("ffe6af")
	add_child(hint)

func _shape(body: CollisionObject2D, center: Vector2, size: Vector2) -> void:
	var hit := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = size
	hit.shape = box
	hit.position = center
	body.add_child(hit)

func _sprite(kind: String) -> Sprite2D:
	var sprite := Sprite2D.new()
	var folder := "interiors" if BASE.has(kind) else "village"
	sprite.texture = load("res://assets/props/%s/%s.png" % [folder,kind])
	sprite.offset.y = BASE.get(kind, 0) - sprite.texture.get_height() / 2.0
	return sprite

func _flat(kind: String, x: int, y: int) -> void:
	var sprite := _sprite(kind)
	sprite.position = Vector2(x,y)
	sprite.z_index = -4
	add_child(sprite)

func _prop(kind: String, x: int, y: int, size: Vector2, line: String, action := "Look") -> Furniture:
	var prop := Furniture.new()
	prop.name = kind.to_pascal_case()
	prop.position = Vector2(x,y)
	prop.description = line
	prop.label = action
	_shape(prop, -Vector2(0,size.y/2), size)
	prop.add_child(_sprite(kind))
	entities().add_child(prop, true)
	var shadow := Polygon2D.new()
	var w := size.x/2
	shadow.polygon = PackedVector2Array([Vector2(-w-3,-6),Vector2(w,-6),Vector2(w+4,1),
			Vector2(w,3),Vector2(-w,3),Vector2(-w-3,1)])
	shadow.color = Color("40182b70")
	shadow.position = prop.position
	shadow.z_index = -3
	add_child(shadow)
	return prop

func _decorate() -> void:
	_flat("rug",240,176)
	_flat("window",198,76)
	var fire_x := 280 if home != &"elder_home" else 360
	_light(fire_x)
	_prop("hearth",fire_x,102,Vector2(48,15),"A little heat still lingers in the stones.")
	match home:
		&"kiana_home":
			_flat("window",119,76)
			_prop("bed",124,157,Vector2(34,50),"","Rest").rest_requested.connect(_rest)
			_prop("desk",229,116,Vector2(36,21),"A note in my own handwriting. Find Elder Rowan on the west side of Willowbrook.","Read")
			_prop("bookshelf",359,104,Vector2(34,16),"My old trail journals. The last one's still blank.","Read")
			_prop("flower_pot",382,183,Vector2(18,13),"One more bud since yesterday.")
		&"mira_home":
			_flat("window",360,76)
			_prop("bookshelf",118,102,Vector2(34,16),"Pressed flowers mark the pages of a field guide.","Read")
			_prop("desk",360,141,Vector2(36,21),"Mira has drawn a tiny leaf beside every name.","Read")
			for x in [98,132,166]:
				_prop("flower_pot",x,176,Vector2(18,12),"The soil is still damp.")
		&"bram_home":
			_prop("crates",114,127,Vector2(34,22),"Bram has sorted the apples by size.")
			_prop("clay_pot",156,116,Vector2(24,18),"It smells like cider.")
			_prop("hay_bale",357,122,Vector2(32,18),"Fresh straw. A few white feathers stick out.")
			_prop("pumpkin",336,153,Vector2(20,14),"This one could feed the whole village.")
			_prop("desk",121,188,Vector2(36,21),"Bram's harvest tally. The hens have their own column.","Read")
		&"elder_home":
			for x in [114,155,278]:
				_prop("bookshelf",x,105,Vector2(34,16),"Village records, bound in faded blue cloth.","Read")
			_prop("desk",155,171,Vector2(36,21),"Rowan's map shows Willowbrook as a cluster of just three roofs.","Read")
			_prop("flower_pot",346,177,Vector2(18,12),"A tiny oak is sprouting in the pot.")

func _light(x: int) -> void:
	hearth_light.position = Vector2(x,90)
	hearth_light.z_index = 1
	add_child(hearth_light)
	for radius in [14,22,32,45]:
		var glow := Polygon2D.new()
		var points := PackedVector2Array()
		for i in 32:
			points.append((Vector2.RIGHT.rotated(TAU*i/32) * Vector2(radius,radius*0.7)).round())
		glow.polygon = points
		glow.color = Color("ffa13314")
		hearth_light.add_child(glow)

func _process(delta: float) -> void:
	elapsed += delta
	hearth_light.modulate.a = 0.7 + 0.2*sin(7*elapsed) + 0.1*sin(17*elapsed)
	rested = maxf(0,rested-delta)
	hint.text = ""
	if not is_instance_valid(player) or player.state != Kiana.State.MOVE:
		return
	if rested > 0:
		hint.text = "Fully rested"
		return
	for body in player.interact_probe.get_overlapping_bodies():
		if body is Furniture:
			var key := "E   " if Input.get_connected_joypads().is_empty() else "E / Y   "
			hint.text = body.label if SaveManager.touch_controls_wanted() else key + body.label
			return
	if player.position.y > 189 and absf(player.position.x-240) < 28:
		hint.text = "Willowbrook"

func _rest() -> void:
	var main := get_tree().get_first_node_in_group(&"main")
	if not main or player.state != Kiana.State.MOVE:
		return
	player.lock(true)
	await main._fade_to(1.0)
	GameState.heal(GameState.max_health)
	GameState.restore_mana()
	if GameState.is_night():
		GameState.set_clock(7.0)   # sleep through to morning
	GameState.spawn_point = &"start"
	Audio.sfx(&"save_chime")
	if SaveManager.autosave_enabled and SaveManager.current_slot >= 0:
		SaveManager.save_game()
	await get_tree().create_timer(0.45, false).timeout
	await main._fade_to(0.0)
	player.lock(false)
	rested = 1.5
