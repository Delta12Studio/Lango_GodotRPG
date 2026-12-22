extends SceneTree
## Arena-only. Real input for the queue, switch and charge. Fixed-step sweep
## for 168 registered strikes/releases and all 20 ordered weapon changes.
const KEYS := ["F","I","L","E","W"]
const HOME := Vector2(240,170)
var hero: Node2D
var rack: Node
var failures: Array[String] = []


func _initialize() -> void:
	_run.call_deferred()


func _check(condition: bool, label: String) -> void:
	if not condition:
		print("FAIL ", label)
		failures.append(label)


func _frames(count: int) -> void:
	for i in count:
		await physics_frame


func _button(action: StringName, down: bool, pad: bool) -> void:
	for binding in InputMap.action_get_events(action):
		var ev: InputEvent = binding.duplicate()
		if pad and ev is InputEventJoypadMotion:
			ev.axis_value = signf(ev.axis_value) if down else 0.0
			ev.device = 0
		elif pad and ev is InputEventJoypadButton:
			ev.pressed = down
			ev.device = 0
		elif not pad and ev is InputEventKey:
			ev.pressed = down
			if ev.keycode == KEY_NONE:
				ev.keycode = ev.physical_keycode
		else:
			continue
		Input.parse_input_event(ev)
		return
	_check(false, "binding missing " + action)


func _summon(key: String, pad: bool) -> void:
	_button(&"element_hold", true, pad)
	await _frames(2)
	if key != "":
		var action: StringName = hero.elements.ACTIONS[KEYS.find(key)]
		_button(action, true, pad)
		await _frames(2)
		_button(action, false, pad)
		await _frames(1)
	_button(&"element_imbue", true, pad)
	await _frames(2)
	_button(&"element_imbue", false, pad)
	_button(&"element_hold", false, pad)
	await _frames(14)
	# Heavy attacks must finish their protected frames before the queue applies.
	for tick in 20:
		if hero.state != hero.State.ATTACK:
			break
		await physics_frame
	_check(rack.weapon == key and hero.elements.queue.is_empty(), "conjure " + key)


func _run() -> void:
	change_scene_to_file("res://scenes/core/boot.tscn")
	for i in 240:
		var main := get_first_node_in_group(&"main")
		if main and main.player and not main._busy:
			hero = main.player
			break
		await physics_frame
	if not hero or not hero.arsenal:
		print("CONJURED ARSENAL TEST FAIL: Arena required")
		quit(1)
		return
	await _frames(20)
	rack = hero.arsenal
	var arrows: int = root.get_node("GameState").item_count(&"arrows")
	_check(rack.weapon == "", "starts unarmed")
	for pad in [false,true]:
		for key in KEYS:
			hero.global_position = HOME
			await _summon(key, pad)
			_button(&"attack", true, pad)
			await _frames(76)
			_check(rack.phase == "charge" and rack.progress == 1, "charged " + key)
			_button(&"attack", false, pad)
			await _frames(4)
			_check(rack.phase == "special", "released " + key)
			await _frames(48)
		await _summon("", pad)
	for a in KEYS:
		for b in KEYS:
			if a == b:
				continue
			rack.conjure(a)
			await _frames(1)
			_check(rack.conjure(b) and rack.weapon == b and rack.previous == a, a + " to " + b)
	_check(not rack.conjure("FI") and rack.weapon == "E", "reject invalid recipe")
	var checked := 0
	var arena := get_first_node_in_group(&"element_arena")
	# Queue while the hammer is in startup, then switch as its hit lands.
	hero.global_position = HOME
	hero.facing = Vector2.RIGHT
	var post: Node2D = arena.spawn_practice(0, arena.to_local(HOME + Vector2.RIGHT * 26), true)
	await _frames(3)
	_button(&"attack", true, false)
	await _frames(3)
	_button(&"attack", false, false)
	await _summon("L", false)
	await _frames(15)
	_check(rack.weapon == "L" and rack.perfect_left > 0, "buffered switch reward")
	_button(&"attack", true, true)
	await _frames(46)
	_button(&"move_left", true, false)
	await _frames(8)
	_check(rack.aim == Vector2.RIGHT and hero.sprite.animation == &"arsenal_lightning_charge_walk_east", "charge strafe")
	_button(&"move_left", false, false)
	_button(&"dash", true, true)
	await _frames(3)
	_button(&"attack", false, true)
	_button(&"dash", false, true)
	_check(hero.state == hero.State.DASH and rack.phase == "idle", "dodge interrupts charge")
	await _frames(40)
	post.queue_free()
	await _frames(3)
	for key in KEYS:
		rack.conjure(key)
		await _frames(12)
		for heading in 8:
			var dir := Vector2.from_angle(heading * PI / 4.0)
			hero.elements.set_meta(&"lab_aim", dir)
			var steps: int = rack.MOVES[key].size()
			for index in steps + 1:
				hero.global_position = HOME
				var dummy: Node2D = arena.spawn_practice(0, arena.to_local(HOME + dir * 26), true)
				await _frames(2)
				dummy.remove_from_group(&"practice_dummy") # Keep stationary AI, enable real damage.
				dummy.hp = 100
				var before: int = rack.strikes
				rack.attack(index == steps, index)
				var clip := "arsenal_%s_%s_%s" % [rack.NAMES[key], "release" if index == steps else "strike%d" % (index + 1), hero.DIRS[heading]]
				_check(hero.sprite.animation == clip and rack.aim.dot(dir) > 0.99, clip)
				await _frames(ceili(rack.duration * 60) + 20)
				_check(rack.strikes == before + 1 and rack.phase == "idle", "contact and recovery " + clip)
				_check(dummy.hp < 100, "damage " + clip)
				dummy.queue_free()
				call_group(&"mayhem_effect", &"queue_free")
				checked += 1
	hero.elements.remove_meta(&"lab_aim")
	await _frames(100)
	_check(root.get_node("GameState").item_count(&"arrows") == arrows, "free ammunition")
	_check(not has_group(&"arrow"), "arrow cleanup")
	print("Checked ", checked, " attacks, 20 switches and two input devices")
	print("CONJURED ARSENAL TEST PASS" if failures.is_empty() else "CONJURED ARSENAL TEST FAIL: %d" % failures.size())
	quit(0 if failures.is_empty() else 1)
