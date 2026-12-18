extends SceneTree
## Real training-room weapon releases. Run with isolated APPDATA and --fixed-fps 60.
const START := Vector2(188, 160)
var gs: Node
var hero: Node2D
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _frames(count: int) -> void:
	for i in count:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	if not ok:
		print("MAYHEM IMBUE FAIL ", label)
		failed = true


func _target(offset: Vector2) -> Node2D:
	var foe: Node2D = load("res://scenes/enemies/slime.tscn").instantiate()
	foe.position = START + offset
	hero.get_parent().add_child(foe)
	foe.max_hp = 100
	foe.hp = 100
	foe.knockback_resist = 1.0
	foe.hop_speed = 0.0
	foe.pounce_range = 0.0
	return foe


func _reset() -> void:
	for group in [&"enemies", &"mayhem_effect", &"arrow"]:
		for node in get_nodes_in_group(group):
			node.queue_free()
	await _frames(3)
	hero.position = START
	hero.state = hero.State.MOVE
	hero.facing = Vector2.RIGHT
	hero.facing4 = Vector2.RIGHT
	gs.health = gs.max_health - 1


func _run() -> void:
	gs = root.get_node("GameState")
	root.get_node("SaveManager").autosave_enabled = false
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(85)
	hero = current_scene.player
	var magic = hero.elements
	var spells = load("res://scripts/items/element_spells.gd")
	_check(magic.active(), "arena enabled")
	var keys: PackedStringArray = spells.all_keys()
	_check(keys.size() == 38, "all legal combinations")
	for key in keys:
		await _reset()
		magic.reset_cooldowns()
		magic.queue.assign(spells.elements_of(key))
		_check(magic.release(magic.Cast.IMBUE) and magic.imbue_key == key, key + " release")
		var near := _target(Vector2(24, 0))
		var group := _target(Vector2(48, 12))
		await _frames(2)
		hero.combo = 2
		hero._grace = 0.25
		hero._start_attack()
		await _frames(40)
		_check(near.hp < 100 and hero.combo == 3, key + " sword finisher")
		if key.length() >= 2:
			_check(group.hp < 100, key + " sword secondary")
		await _reset()
		var first := _target(Vector2(68, 0))
		var side := _target(Vector2(90, 14))
		var rear := _target(Vector2(153, 0))
		gs.give_item(&"arrows", 2)
		var ammo: int = gs.item_count(&"arrows")
		hero._start_bow()
		await _frames(18)
		var shots := get_nodes_in_group(&"arrow").size()
		var expected := 5 if key == "III" else (3 if key.contains("II") else 1)
		_check(shots == expected, "%s expected %d arrows, got %d" % [key, expected, shots])
		await _frames(52)
		_check(gs.item_count(&"arrows") == ammo - 1, key + " costs one arrow")
		_check(first.hp < 100, key + " arrow landed")
		if key.length() >= 2:
			_check(side.hp < 100, key + " arrow secondary")
		if key.contains("EE") or key == "LLL":
			_check(rear.hp < 100, key + " piercing or branching")
		print("MAYHEM IMBUE checked ", key)
	await _reset()
	await _frames(60)
	if not failed:
		print("MAYHEM IMBUE TEST PASS")
	quit(1 if failed else 0)
