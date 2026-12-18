extends SceneTree
## Arena integration, run under --fixed-fps 60 with an isolated save folder.
const START := Vector2(188, 144)
var arena
var hero
var field
var spells
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _wait(frames: int) -> void:
	for i in frames:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	if not ok:
		failed = true
		print("FAIL ", label)


func _clear() -> void:
	arena.clear_practice()
	hero.elements.reset_cooldowns()
	await _wait(3)
	hero.position = START
	hero.facing = Vector2.RIGHT
	hero.state = hero.State.MOVE


func _target(x: float):
	var foe = arena.spawn_practice(0, START + Vector2(x, 0))
	foe.hp = 150
	foe.max_hp = 150
	foe.knockback_resist = 1.0
	foe.hop_speed = 0.0
	return foe


func _cast(key: String, mode: int) -> void:
	for element in spells.elements_of(key):
		hero.elements.add(element)
	_check(hero.elements.release(mode), key + " release")


func _run() -> void:
	field = load("res://scripts/items/mayhem_field.gd")
	spells = load("res://scripts/items/element_spells.gd")
	var hits = load("res://scripts/items/element_hit.gd")
	var status = load("res://scripts/enemies/element_status.gd")
	root.get_node("SaveManager").autosave_enabled = false
	var gs := root.get_node("GameState")
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _wait(85)
	hero = current_scene.player
	arena = get_first_node_in_group(&"element_arena")
	arena.infinite_player = true
	for key in spells.all_keys():
		for mode in 2:
			await _clear()
			var foe = _target(32 if key != "EEE" or mode == 1 else 60)
			_cast(key, mode)
			await _wait(54 if key.length() == 3 else 34)
			_check(foe.hp < 150, "%s mode %d hit target" % [key, mode])
	print("Checked 38 forward and 38 area casts")
	await _clear()
	var wall := StaticBody2D.new()
	var shape := CollisionShape2D.new()
	shape.shape = RectangleShape2D.new()
	shape.shape.size = Vector2(5, 96)
	wall.add_child(shape)
	wall.position = START + Vector2(20, 0)
	hero.get_parent().add_child(wall)
	var behind = _target(40)
	await _wait(3)
	for key in ["FFF","LLL","III","EEE","WWW","FFE","IIE"]:
		_cast(key, 0)
		await _wait(44)
	_check(behind.hp == 150, "wall blocks all shapes")
	wall.queue_free()
	await _clear()
	var a = _target(36)
	var b = _target(60)
	status.of(a).soak(6)
	status.of(b).soak(6)
	hits.new("L").strike(a, 2, hero)
	await _wait(4)
	_check(a.hp == 146 and b.hp == 146, "wet conduction stops after one generation")
	status.of(a).chill(2)
	hits.new("E").strike(a, 5, hero)
	await _wait(4)
	_check(not a.frozen and b.hp == 144, "heavy shatter hits neighbour")
	a.hp = 1
	hits.new("F").strike(a, 2, hero)
	await _wait(4)
	_check(b.hp < 144, "burning death explosion")
	await _clear()
	for pair in [["water","L","charge"],["water","I","ice"],["fire","W","steam"],["mud","F","fire"]]:
		field.place(hero, START, pair[0])
		field.react(hero, START, 8, pair[1])
		_check(get_first_node_in_group(&"mayhem_field").kind == pair[2], str(pair))
		await _clear()
	for i in field.LIMIT + 1:
		field.place(hero, Vector2(70 + (i % 5) * 80, 70 + (i / 5) * 60), "mud" if i < field.LIMIT else "lava", 20)
	var pools := get_nodes_in_group(&"mayhem_field")
	_check(pools.size() == field.LIMIT and pools.any(func(p): return p.kind == "lava"), "newest pool replaces the oldest")
	await _clear()
	field.place(hero, START, "water", 30)
	var pool = get_first_node_in_group(&"mayhem_field")
	await _wait(14)
	_check(pool.covers(START + Vector2(28, 0)) and not pool.covers(START + Vector2(0, 28)), "pools are flat ellipses")
	await _wait(14)
	pool.life = 0.1
	await _wait(2)
	_check(not pool.covers(START + Vector2(20, 0)), "a drying pool hits only where it is drawn")
	field.place(hero, Vector2(240, 260), "ice", 30)
	_check(get_node_count_in_group(&"mayhem_field") == 1, "no pool in the exit or the walls")
	field.place(hero, START, "water", 30)
	_check(pool.life > 2.0 and pool._floor[0].get_shader_parameter(&"radius") == 30.0, "a recast refills a drying pool")
	await _clear()
	var boss = arena.spawn_practice(13)
	await _wait(80)
	for i in 2:
		var blade = load("res://scripts/core/effect_hitbox.gd").new()
		blade.source = hero
		blade.damage = 2
		hits.new("III", true).apply_to(blade)
		boss._on_hurt(blade)
		blade.free()
		_check(boss.frozen == (i == 0), "an icy sword freezes a boss once, swing %d" % i)
	await _clear()
	var slab := StaticBody2D.new()
	var slab_shape := CollisionShape2D.new()
	slab_shape.shape = RectangleShape2D.new()
	slab_shape.shape.size = Vector2(6, 96)
	slab.add_child(slab_shape)
	slab.position = START + Vector2(62, 0)
	hero.get_parent().add_child(slab)
	var pinned = _target(44)
	await _wait(3)
	_cast("WWW", 0)
	await _wait(70)
	_check(pinned.hp == 150 - spells.forward_damage("WWW") - 2, "one wall slam per cast (hp %d)" % pinned.hp)
	slab.queue_free()
	await _clear()
	_cast("FFF", 0)
	await _wait(16)
	Input.action_press(&"dash")
	await _wait(4)
	Input.action_release(&"dash")
	_check(not hero.elements.spraying(), "dodge cancels spray")
	await _clear()
	arena.infinite_enemy = true
	_check(arena.spawn_group(0, 20, true) == 20, "20 foes")
	var samples := PackedFloat64Array()
	var peak := 0
	var last := Time.get_ticks_usec()
	for key in ["LLL","FFF","WWW","III","EEE","ILL","FEE","FLL","IIW","FWW"]:
		_cast(key, 1)
		for i in 24:
			await process_frame
			var now := Time.get_ticks_usec()
			samples.append((now - last) / 1000.0)
			last = now
			peak = maxi(peak, get_node_count_in_group(&"mayhem_effect"))
			_check(get_node_count_in_group(&"mayhem_field") <= 14, "terrain budget")
	samples.sort()
	print("stress ", DisplayServer.get_name(), " 20 foes 240 frames median ", samples[120], " ms p95 ", samples[228], " ms peak effects ", peak)
	await _clear()
	_check(not has_group(&"mayhem_effect"), "reset clears active effects")
	await _wait(30)
	if not failed:
		print("MAYHEM TEST PASS")
	quit(1 if failed else 0)
