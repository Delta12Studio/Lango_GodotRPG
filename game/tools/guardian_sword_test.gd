extends SceneTree
## Real physics contacts against independent probes, a solid wall and an arena prop.
## Run at several display rates with the default 60 Hz physics clock. The probes have no invulnerability to mask duplicate hits.

const ARENA := "res://scenes/levels/training_ground.tscn"
const HOME := Vector2(220, 130)
var hero: Node2D
var failures := 0
var hits := {}
var targets: Array[Node2D] = []


func _initialize() -> void:
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	if not ok:
		print("GUARDIAN SWORD FAIL ", label)
		failures += 1


func _probe(label: String, offset: Vector2, slime := false) -> void:
	var dummy := Node2D.new()
	hero.get_parent().add_child(dummy)
	dummy.global_position = HOME + offset
	targets.append(dummy)
	var box := Hurtbox.new()
	box.collision_layer = 0
	box.collision_mask = 8
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 9.0 if slime else 6.0
	shape.shape = circle
	shape.position = Vector2(0, -6 if slime else -14)
	box.add_child(shape)
	dummy.add_child(box)
	hits[label] = []
	box.hurt.connect(func(hit: Hitbox):
		hits[label].append(hit.damage)
		# Physics delivers the last active overlap on the following tick.
		if label != "wave":
			_check(hero.recovery_frame() <= 1.01, "%s late damage at recovery %.1f" % [label, hero.recovery_frame()])
		_check(hit.source == hero, label + " owner")
		# At close oblique angles the lunge changes the line to the target.
		var outward := (dummy.global_position - hero.global_position).normalized()
		_check(hit.knock_dir(dummy.global_position).dot(outward) > 0.999, label + " contact knockback")
		if not label.begins_with("edge"):
			_check(hit.knock_dir(dummy.global_position).dot(offset.normalized()) > 0.96, label + " outward knockback")
	)


func _clear() -> void:
	for target in targets:
		target.queue_free()
	targets.clear()
	await _frames(2)
	hits.clear()


func _strike(dir: Vector2, step: int) -> void:
	hero.facing = dir
	hero.facing4 = Vector2(signf(dir.x), 0) if absf(dir.x) > 0.5 else Vector2(0, signf(dir.y))
	hero._grace = 1.0
	hero.combo = step - 1
	if step == 4:
		hero._start_spin()
	else:
		hero._start_attack()


func _coverage() -> void:
	for heading in 8:
		var dir := Vector2.RIGHT.rotated(heading * PI / 4.0)
		for step in range(1, 5):
			var label := "%s %d" % [hero.MAGIC_DIRS[heading], step]
			hero.global_position = HOME
			_probe("near", dir * 16)
			if step < 4:
				var spread := PI / 4.0 if step == 3 else 3.0 * PI / 8.0
				for sign_dir in [-1, 1]:
					_probe("edge%d" % sign_dir, dir.rotated(sign_dir * spread) * (16 if step == 3 else 12))
			_probe("slime", dir * 20, true)
			_probe("mid", dir * 26)
			_probe("back", -dir * 22)
			_probe("low_back", -dir * 12, true)
			_probe("far", dir * 88)
			_strike(dir, step)
			await _frames(2)
			_check(hero.facing.dot(dir) > 0.999, label + " aim")
			_check(hits.near.is_empty() and hits.mid.is_empty(), label + " startup")
			var samples := []
			for tick in 39:
				await physics_frame
				if is_instance_valid(hero._blade) and hero._blade.active:
					samples.append(hero._blade.sprite.frame)
			if step < 4:
				var expected_frames := [0, 1, 2, 3] if step < 3 else [0, 0, 1, 2, 3]
				_check(samples == expected_frames, label + " physical masks " + str(samples))
				_check(hits.low_back.is_empty(), label + " low target behind")
			else:
				# Spin starts with hit-stop. Every mask still has to reach physics.
				for frame in 6:
					_check(samples.has(frame), label + " skipped spin mask %d" % frame)
			var expected := [2 if step < 3 else 4]
			_check(hits.near == expected and hits.mid == expected, label + " contacts " + str(hits))
			if step < 4:
				_check(hits.edge1 == expected and hits["edge-1"] == expected, label + " inner arc")
			_check(hits.slime == expected, label + " low slime " + str(hits.slime))
			_check(hits.back == ([4] if step == 4 else []), label + " behind " + str(hits.back))
			_check(hits.far.is_empty(), label + " beyond reach")
			_check(hero.state == hero.State.MOVE, label + " recovery")
			await _clear()


func _movement(dir: Vector2) -> void:
	var axis := [&"move_left", &"move_right", &"move_up", &"move_down"]
	for i in 4:
		if dir.dot([Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN][i]) > 0.5:
			Input.action_press(axis[i])
		else:
			Input.action_release(axis[i])


func _buffered_combo(imbued := false) -> void:
	for heading in 8:
		hero.global_position = HOME
		var dir := Vector2.RIGHT.rotated(heading * PI / 4.0)
		if imbued:
			hero.elements.imbue_left = 4.0
			hero.elements.imbue_key = "I"
		_movement(dir)
		Input.action_press(&"run")
		await _frames(3)
		_check(hero.running, "sprint before swing")
		Input.action_release(&"run")
		for step in range(1, 4):
			# Tap during recovery, then hold a new direction until the buffered swing begins.
			Input.action_press(&"attack")
			await _frames(1)
			Input.action_release(&"attack")
			for tick in 9:
				if hero.state == hero.State.ATTACK and hero.combo == step:
					break
				await _frames(1)
			_check(hero.state == hero.State.ATTACK and hero.combo == step, "buffered step %d" % step)
			_check(not hero.running, "strike ends sprint")
			_check(hero.facing.dot(dir) > 0.999, "redirect for step %d toward %s" % [step, dir])
			var next := dir.rotated(PI / 2)
			_movement(next)
			await _frames(12)
			_check(hero.facing.dot(dir) > 0.999, "no mid-swing turn on step %d" % step)
			dir = next
		_movement(Vector2.ZERO)
		await _frames(40)
	hero.elements.imbue_left = 0.0
	hero.elements.imbue_key = ""


func _charge() -> void:
	for heading in 8:
		hero.global_position = HOME
		var dir := Vector2.RIGHT.rotated(heading * PI / 4.0)
		_movement(dir)
		Input.action_press(&"attack")
		await _frames(3)
		_movement(Vector2.ZERO)
		await _frames(24 + ceili(hero.spin_charge_time * 60))
		_check(hero.state == hero.State.CHARGE_SPIN and hero._charged, "held attack charges")
		_check(not is_instance_valid(hero._charge_fx) and hero.sprite.modulate == Color.WHITE, "physical charge keeps steel finish")
		Input.action_release(&"attack")
		await _frames(2)
		_check(hero._spinning and hero.facing.dot(dir) > 0.999, "spin starts toward " + str(dir))
		_check(not is_instance_valid(hero._charge_fx), "release removes charge effect")
		await _frames(47)
	hero.global_position = HOME
	Input.action_press(&"attack")
	await _frames(28)
	Input.action_press(&"dash")
	await _frames(2)
	Input.action_release(&"attack")
	Input.action_release(&"dash")
	_check(hero.state == hero.State.DASH and not hero._spinning, "dodge cancels partial charge")
	await _frames(28)


func _blocked() -> void:
	var wall := StaticBody2D.new()
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(3, 64)
	shape.shape = rect
	wall.add_child(shape)
	hero.get_parent().add_child(wall)
	wall.global_position = HOME + Vector2(14, 0)
	hero.global_position = HOME
	for step in [1, 4]:
		_probe("blocked", Vector2(26, 0))
		await _frames(2)
		_strike(Vector2.RIGHT, step)
		await _frames(43)
		_check(hits.blocked.is_empty(), "wall blocks move %d" % step)
		await _clear()
	var gs := root.get_node("GameState")
	gs.heal(99)
	_probe("wave", Vector2(70, 0))
	_strike(Vector2.RIGHT, 3)
	await _frames(52)
	_check(hits.wave.is_empty(), "finisher wave stops behind wall")
	wall.queue_free()
	await _frames(2)
	hero.global_position = HOME
	_strike(Vector2.RIGHT, 3)
	await _frames(52)
	_check(hits.wave == [2], "unblocked full-health wave lands once")
	await _clear()
	var post := get_first_node_in_group(&"spell_post")
	_check(post != null, "practice post present")
	if post:
		hero.global_position = post.global_position - Vector2(24, 0)
		var before: int = post.hits
		_strike(Vector2.RIGHT, 1)
		await _frames(28)
		_check(post.hits == before + 1, "practice post receives exactly one hit")


func _interrupt() -> void:
	hero.global_position = HOME
	_probe("late", Vector2(24, 0))
	_strike(Vector2.RIGHT, 3)
	await _frames(4)
	hero.lock(true)
	await _frames(28)
	_check(hits.late.is_empty(), "lock during startup suppresses finisher")
	hero.lock(false)
	await _clear()
	_strike(Vector2.RIGHT, 1)
	await _frames(6)
	var blow := Hitbox.new()
	hero.get_parent().add_child(blow)
	blow.global_position = HOME + Vector2.RIGHT * 18
	hero._on_hurt(blow)
	blow.queue_free()
	_check(hero.state == hero.State.HURT, "damage interrupts swing")
	await _frames(2)
	for child in hero.get_children():
		if child is Hitbox:
			_check(not child.active, "damage cancels active blade")
	await _frames(70)


func _expiry() -> void:
	hero.global_position = HOME
	var magic = hero.elements
	magic.imbue_key = "FFF"
	magic.imbue_left = 0.025
	_strike(Vector2.RIGHT, 1)
	await _frames(7)
	_check(is_instance_valid(hero._blade) and hero._blade.visible and not hero._blade.infusion, "expiry during startup restores steel")
	await _frames(24)
	magic.imbue_key = "III"
	magic.imbue_left = 0.105
	_strike(Vector2.UP, 1)
	await _frames(8)
	var aura = magic.get_node("WeaponAura")
	_check(magic.imbue_key == "" and aura.current == "slash_1" and hero._blade.infusion != null, "contact keeps released coating")
	await _frames(25)
	_check(aura.recipe == "" and not is_instance_valid(hero._blade), "coating clears after contact")


func _run() -> void:
	root.get_node("SaveManager").autosave_enabled = false
	var gs := root.get_node("GameState")
	gs.reset_run()
	gs.spawn_area = ARENA
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(80)
	hero = get_first_node_in_group(&"player")
	if not hero or current_scene.area.scene_file_path != ARENA:
		print("GUARDIAN SWORD TEST FAIL arena")
		quit(1)
		return
	# Isolate physical reach from the full-health finisher projectile.
	gs.health = gs.max_health - 1
	await _coverage()
	await _buffered_combo()
	await _buffered_combo(true)
	await _charge()
	await _blocked()
	await _expiry()
	await _interrupt()
	print("GUARDIAN SWORD TEST ", "PASS" if failures == 0 else "FAIL")
	quit(0 if failures == 0 else 1)
