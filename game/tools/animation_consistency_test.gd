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


## Every infusion, heading and exposure: the art on the blade is where the drawn blade is.
func _flames() -> void:
	var fit := preload("res://scripts/player/held_flame.gd")
	var part := preload("res://scripts/vfx/directional_part.gd")
	var tracks: Dictionary = hero.STEEL.TRACKS
	var keys := []
	for file in ResourceLoader.list_directory(part.ROOT):
		if file.ends_with("_sword.json"):
			keys.append(file.trim_suffix("_sword.json"))
	_expect(keys.size() == 38, "38 infusions, not %d" % keys.size())
	for key: String in keys:
		for index in 8:
			var direction := Vector2.RIGHT.rotated(index * PI / 4.0)
			for phase in ["slash_1", "slash_2", "slash_3", "spin", "spin_charge"]:
				var data: Dictionary = part.catalog(key, "sword")[fit.fit(key, direction, phase)]
				var feet := Vector2(data.anchors.caster_feet[0], data.anchors.caster_feet[1])
				var clip := StringName("magic_%s_%s" % [phase.trim_suffix("_charge"), hero.MAGIC_DIRS[index]])
				var worst := 0.0
				for frame in int(data.frame_count):
					var pose := 0 if phase == "spin_charge" else frame
					var edge: Vector4 = tracks[preload("res://scripts/player/weapon_poses.gd").source_clip(clip, pose)][pose]
					var middle := Vector2(edge.x + edge.z, edge.y + edge.w) / 2.0
					var cover := Rect2()
					for layer in data.layers:
						if layer.id == "cast" and not layer.frames[frame].is_empty():
							var r: Array = layer.frames[frame]
							cover = Rect2(Vector2(r[5], r[6]) - feet, Vector2(r[3], r[4]))
					if cover.has_area():
						worst = maxf(worst, middle.distance_to(middle.clamp(cover.position, cover.end)))
				if phase == "spin_charge":   # all the blade's cover, also the part behind her back
					var spin: Dictionary = part.catalog(key, "sword")[fit.fit(key, direction, "spin")]
					for id in fit.ON_BLADE:
						var cover: Dictionary = fit._layer(spin, id)
						if cover.is_empty() or cover.frames[0].is_empty():
							continue
						_expect(data.layers.any(func(l): return l.id == id and l.frames[0].slice(0, 5) == cover.frames[0].slice(0, 5)),
								"%s %s charge wears the spin's %s" % [key, hero.MAGIC_DIRS[index], id])
				_expect(worst <= 6.0, "%s %s %s art %.1f px off the blade" % [key, hero.MAGIC_DIRS[index], phase, worst])


## The art follows the body page by page while really fighting.
func _infused(index: int) -> void:
	hero.elements.imbue_key = "FFF"
	hero.elements.imbue_left = 30.0
	hero.position = Vector2(220, 135)
	hero.velocity = Vector2.ZERO
	hero.facing = Vector2.RIGHT.rotated(index * PI / 4.0)
	var aura: Node2D = hero.elements.get_node("WeaponAura")
	for step in 5:
		if step == 3:
			hero._start_charge()
		elif step == 4:
			hero._start_spin()
		else:
			hero.combo = step
			hero._grace = 1.0
			hero._start_attack()
		Input.action_press("attack")   # keeps the charge up
		var off := 0
		var seen := 0
		for tick in 20:
			await process_frame   # what the last frame drew
			var edge: Vector4 = hero.STEEL.blade(hero.sprite)
			if edge == Vector4.ZERO or not is_instance_valid(aura.active):
				continue
			seen += 1
			var grip: Vector2 = aura.active.anchor("sword_grip") - aura.active.anchor("caster_feet")
			off += int(grip.distance_to(Vector2(edge.x, edge.y)) > 1.0)
		Input.action_release("attack")
		_expect(seen > 10 and off == 0, "infused move %d heading %d: %d of %d ticks off" % [step, index, off, seen])
		hero.state = hero.State.MOVE
		hero._clear_blade()
		hero._end_charge()
		await _wait(2)
	hero.elements.imbue_left = 0.0
	hero.elements.imbue_key = ""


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
	_flames()
	for index in 8:
		await _infused(index)
	print("Animation checks ", checks)
	print("ANIMATION CONSISTENCY TEST ", "PASS" if failures == 0 else "FAIL")
	quit(0 if failures == 0 else 1)
