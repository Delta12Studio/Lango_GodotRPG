extends SceneTree
## Inspect the actual player library and transitions, including during headless CI.
var hero: Node2D
var failures := 0
var checks := 0


func _initialize() -> void:
	_run.call_deferred()


func _wait(n: int) -> void:
	for i in n:
		await physics_frame


func _expect(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		print("ANIMATION FAIL ", label, " ", hero.sprite.animation, " ", hero.sprite.frame)
		failures += 1


func _pose(prefix: String) -> void:
	_expect(hero.sprite.animation.begins_with(prefix + "_"), prefix)


func _heading(index: int) -> void:
	var direction := Vector2.RIGHT.rotated(index * PI / 4.0)
	var suffix: String = hero.MAGIC_DIRS[index]
	var sprite: AnimatedSprite2D = hero.sprite
	var library := sprite.sprite_frames
	hero.position = Vector2(220, 135)
	hero.facing = direction
	hero.facing4 = Vector2.RIGHT.rotated(roundi(index / 2.0) * PI / 2.0)
	for action in [&"idle", &"walk", &"run", &"shield", &"shield_walk", &"dash", &"hurt", &"cast_hold"]:
		hero._play(action, true)
		_pose(action)
	for step in range(1, 4):
		hero._play_body("slash_%d" % step)
		_expect(sprite.animation == "magic_slash_%d_%s" % [step, suffix], "strike")
		for frame in library.get_frame_count(sprite.animation):
			sprite.frame = frame
			var edge: Vector4 = hero.STEEL.blade(sprite)
			if absf(direction.y) > 0.5:
				_expect(edge.x * direction.y < 0, "right hand")
	hero._start_charge()
	_expect(sprite.animation == "magic_spin_" + suffix and not sprite.is_playing(), "hold")
	var boots := {}
	for i in 8:
		hero._step_charge(direction * 4)
		_pose("charge_walk")
		var image := library.get_frame_texture(sprite.animation, sprite.frame).get_image()
		boots[hash(image.get_region(Rect2i(0, 47, 68, 18)).get_data())] = true
		_expect(hero.STEEL.blade(sprite) != Vector4.ZERO, "edge")
	_expect(boots.size() >= 4, "distinct feet")
	hero._step_charge(-direction * 4)
	_expect(sprite.frame == 7, "backstep")
	hero._step_charge(Vector2.ZERO)
	_expect(sprite.frame == 0 and sprite.animation == "magic_spin_" + suffix, "plant")
	Input.action_press("attack")
	Input.action_press("move_right")
	await _wait(16)
	_expect(hero.facing.is_equal_approx(direction) and sprite.frame > 0, "locked strafe")
	Input.action_release("move_right")
	Input.action_release("attack")
	await _wait(3)
	_pose("idle")
	hero._start_spin()
	_expect(sprite.animation == "magic_spin_" + suffix and sprite.is_playing(), "spin")
	hero.lock(true)
	_pose("idle")
	hero.lock(false)
	hero.cast_pose(&"imbue_bow")
	_pose("imbue_bow")
	var bow := "magic_bow_" + suffix
	for i in library.get_frame_count(sprite.animation):
		var texture := library.get_frame_texture(sprite.animation, i)
		_expect(texture in [library.get_frame_texture(bow, 1), library.get_frame_texture(bow, 2)], "bow only")
	hero._start_bow()
	_expect(sprite.animation == bow and hero._pose_left == 0.0, "draw")
	await _wait(26)
	_pose("idle")


func _run() -> void:
	root.get_node("SaveManager").autosave_enabled = false
	var gs := root.get_node("GameState")
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _wait(85)
	hero = current_scene.player
	gs.give_item(&"arrows", 30)
	for index in 8:
		await _heading(index)
	print("Animation checks ", checks)
	print("ANIMATION CONSISTENCY TEST ", "PASS" if failures == 0 else "FAIL")
	quit(0 if failures == 0 else 1)
