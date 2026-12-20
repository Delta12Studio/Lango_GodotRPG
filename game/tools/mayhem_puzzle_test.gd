extends SceneTree
## Bonus projectiles are combat-only. Primary weapon contacts retain puzzle behaviour.
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	if not ok:
		print("MAYHEM PUZZLE FAIL ", label)
		failed = true


func _spawn(path: String, at: Vector2):
	var node = load("res://scenes/" + path + ".tscn").instantiate()
	node.position = at
	current_scene.player.get_parent().add_child(node)
	return node


func _run() -> void:
	var gs := root.get_node("GameState")
	root.get_node("SaveManager").autosave_enabled = false
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	for i in 85:
		await physics_frame
	var hero = current_scene.player
	hero.position = Vector2(150, 140)
	hero.facing4 = Vector2.RIGHT
	var brazier = _spawn("objects/brazier", Vector2(70, 90))
	var mirror = _spawn("objects/sun_mirror", Vector2(70, 160))
	var eye = _spawn("props/eye_target", Vector2(260, 100))
	var bush = _spawn("props/bush", Vector2(70, 200))
	var foe = _spawn("enemies/slime", Vector2(390, 140))
	var start: bool = mirror.slash
	hero.elements.imbue_key = "FFF"
	hero.elements.imbue_left = 10.0
	hero.combo = 1
	hero._fire_wave()
	var bonus = hero._wave
	brazier._on_area(bonus)
	mirror._on_hit(bonus)
	_check(not brazier.lit and mirror.slash == start, "bonus crescent ignores switches")
	_check(not bonus.can_hit(bush.get_node("Hurtbox")) and bonus.can_hit(foe.hurtbox), "bonus crescent only hits enemies")
	var blade = hero._make_fx(hero.FX_SLASH)
	hero.add_child(blade)
	brazier._on_area(blade)
	mirror._on_hit(blade)
	_check(brazier.lit and mirror.slash != start, "primary sword retains puzzle interactions")
	blade.free()
	hero.combo = 3
	gs.health = gs.max_health
	hero._fire_wave()
	_check(hero._wave.can_hit(bush.get_node("Hurtbox")), "normal full-health finisher retains its reach")
	var arrow_script = load("res://scripts/items/arrow.gd")
	for shard in [true, false]:
		var arrow = arrow_script.new()
		arrow.is_shard = shard
		arrow.shooter = hero
		arrow.position = Vector2(220, 95)
		arrow.direction = Vector2.RIGHT
		hero.get_parent().add_child(arrow)
		_check(arrow.can_hit(bush.get_node("Hurtbox")) != shard and arrow.can_hit(foe.hurtbox), "arrow filtering")
		for i in 18:
			await physics_frame
		_check(eye.triggered != shard, "only primary arrow activates eye")
	if not failed:
		print("MAYHEM PUZZLE TEST PASS")
	quit(1 if failed else 0)
