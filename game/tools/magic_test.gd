extends SceneTree
## Pass an output directory after -- for native-size captures with a renderer.
var gs: Node
var player: Node2D
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	print("MAGIC ", "ok " if ok else "FAIL ", label)
	failed = failed or not ok


func _capture(label: String) -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		return
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.resize(480, 270, Image.INTERPOLATE_NEAREST)
	img.save_png(args[0].path_join(label + ".png"))


func _trigger(value: float) -> void:
	var event := InputEventJoypadMotion.new()
	event.axis = JOY_AXIS_TRIGGER_RIGHT
	event.axis_value = value
	Input.parse_input_event(event)


func _cast() -> void:
	_trigger(1.0)
	await _frames(3)
	_check(Input.is_action_pressed("magic") and not Input.is_action_pressed("run"), "RT casts without sprinting")
	_trigger(0.0)
	await _frames(2)


func _select(index: int) -> void:
	var action: String = ["move_up", "move_right", "move_down", "move_left"][index]
	var pos := player.position
	_trigger(1.0)
	await _frames(18)
	Input.action_press(action)
	await _frames(3)
	_check(player.magic.wheel_open and Engine.time_scale < 0.3, "wheel slows time")
	if index == 1:
		await _capture("wheel")
	Input.action_release(action)
	_trigger(0.0)
	await _frames(3)
	_check(player.position == pos and gs.equipped_spell == index and Engine.time_scale == 1.0, "equip %d without moving" % index)


func _target(x: float) -> Node2D:
	var foe: Node2D = load("res://scenes/enemies/slime.tscn").instantiate()
	foe.position = player.position + Vector2(x, 0)
	player.get_parent().add_child(foe)
	foe.hp = 20
	foe.hop_speed = 0
	foe.contact.active = false
	return foe


func _button_b(pressed: bool) -> void:
	var button := InputEventJoypadButton.new()
	button.button_index = JOY_BUTTON_B
	button.pressed = pressed
	Input.parse_input_event(button)
	Input.flush_buffered_events()


func _check_dodge_run() -> void:
	# Wait for the opening area transition before injecting controller events.
	for i in 120:
		if player.state == player.State.MOVE:
			break
		await _frames(1)
	var start := player.position
	Input.action_press("move_right")
	_button_b(true)
	await _frames(3)
	_check(player.state == player.State.DASH and not player.running, "B starts with a dodge")
	_button_b(false)
	await _frames(35)
	_check(not player.running and player.velocity.length() == player.speed, "tap B returns to walking")
	player.position = start
	_button_b(true)
	await _frames(3)
	_check(player.state == player.State.DASH, "second press dodges")
	await _frames(24)   # the roll is 20 frames with its recovery
	_check(player.running and player.velocity.length() > player.speed, "held B sprints after dodge")
	await _frames(22)
	_check(player.running and player.state == player.State.MOVE, "holding past cooldown does not dodge again")
	_button_b(false)
	await _frames(3)
	_check(not player.running and player.velocity.length() == player.speed, "release B resumes walking")
	Input.action_release("move_right")
	player.position = start
	await _frames(3)


func _run() -> void:
	# Exercise the retained Guardian implementation independently of the global queue.
	load("res://scripts/player/element_magic.gd").disabled = true
	gs = root.get_node("GameState")
	gs.reset_run()
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(50)
	player = get_first_node_in_group("player")
	var stick := InputEventJoypadButton.new()
	stick.pressed = true
	stick.button_index = JOY_BUTTON_LEFT_STICK
	_check(not stick.is_action_pressed("run"), "L3 no longer runs")
	stick.button_index = JOY_BUTTON_RIGHT_STICK
	_check(not stick.is_action_pressed("magic"), "R3 no longer casts")
	for e in get_nodes_in_group("enemies"):
		e.queue_free()
	await _frames(5)
	await _check_dodge_run()
	player.facing = Vector2.RIGHT
	player.facing4 = Vector2.RIGHT
	gs.health = 2
	await _cast()
	await _cast()
	await _frames(27)
	_check(gs.health == 4 and gs.mana > 50 and gs.mana < 52, "bloom restores one heart, cooldown and regen")
	await _frames(14)
	await _capture("bloom")
	await _frames(96)
	await _select(1)
	var b := _target(66)
	await _cast()
	await _frames(24)
	await _capture("fire")
	_check(b.hp == 19, "breath damages in front")
	b.queue_free()
	var start := player.position
	Input.action_press("move_down")
	await _frames(12)
	_check(player.position.y > start.y + 5 and player.facing == Vector2.RIGHT and
			is_equal_approx(player.velocity.length(), player.speed * player.SHIELD_SPEED), "strafe at guard speed while facing east")
	await _capture("fire_south")
	Input.action_release("move_down")
	Input.action_press("move_left")
	await _frames(12)
	_check(player.position.x < start.x - 5 and player.magic._breath.direction == Vector2.RIGHT and
			player.sprite.animation == &"walk_east", "backpedal without reversing fire or sprite")
	await _capture("fire_west")
	Input.action_release("move_left")
	Input.action_press("move_up")
	await _frames(12)
	await _capture("fire_north")
	Input.action_release("move_up")
	await _frames(114)
	_check(is_instance_valid(player.magic._breath), "fire still active before three seconds")
	await _frames(14)
	_check(not is_instance_valid(player.magic._breath), "fire ends after three seconds")
	player.position = start
	player.facing = Vector2.RIGHT
	player.facing4 = Vector2.RIGHT
	await _select(2)
	var a := _target(66)
	await _cast()
	await _frames(32)
	_check(a.frozen and is_instance_valid(a._ice), "spikes freeze and show crystals")
	_check(a.bound_left > 1.45 and a.bound_left < 1.85, "freeze starts at two seconds")
	await _capture("spikes")
	await _frames(65)
	await _capture("ice")
	_check(a.frozen and a.bound_left > 0.0, "ice persists after wave")
	await _frames(55)
	_check(not a.frozen and not is_instance_valid(a._ice), "thaw removes crystals")
	a.queue_free()
	a = _target(26)
	await _cast()
	await _frames(16)
	_check(a.frozen, "ice freezes")
	await _frames(12)
	Input.action_press("attack")
	await _frames(3)
	Input.action_release("attack")
	await _frames(33)
	_check(not a.frozen and a.hp == 15, "sword shatters ice (hp %d)" % a.hp)
	a.queue_free()
	await _frames(70)
	for i in range(1, 8):
		var dir := Vector2.from_angle(i * PI / 4.0)
		player.facing = dir
		var target := _target(0)
		target.position = player.position + dir * 36
		gs.restore_mana()
		await _cast()
		await _frames(34)
		_check(target.frozen, "ice hits along " + str(player.DIRS[i]))
		await _capture("spikes_" + str(player.DIRS[i]))
		target.queue_free()
		await _frames(96)
	player.facing = Vector2.RIGHT
	await _select(3)
	await _cast()
	await _frames(15)
	await _capture("ward")
	await _frames(278)
	_check(is_instance_valid(player.magic._ward), "shield lasts almost five seconds")
	await _frames(12)
	_check(not is_instance_valid(player.magic._ward), "shield expires at five seconds")
	await _cast()
	var hp: int = gs.health
	var enemy := _target(7)
	enemy.contact.active = true
	await _frames(8)
	_check(gs.health == hp and player.hurtbox.is_invulnerable(), "ward absorbs hit")
	await _frames(42)
	_check(gs.health == hp and enemy.position.x > player.position.x + 22 and
			not is_instance_valid(player.magic._ward), "ward consumed and attacker bounced clear")
	enemy.position = player.position
	await _frames(6)
	_check(gs.health < hp, "second contact can hurt")
	enemy.queue_free()
	await _frames(40)
	gs.mana = 0
	await _cast()
	_check(not is_instance_valid(player.magic._ward), "low mana rejection")
	Input.action_press("magic")
	await _frames(20)
	paused = true
	Input.action_release("magic")
	await _frames(3)
	paused = false
	await _frames(4)
	_check(not player.magic.wheel_open and Engine.time_scale == 1.0, "pause cancels wheel")
	gs.restore_mana()
	Input.action_press("magic")
	await _frames(20)
	await current_scene.change_area("res://scenes/levels/kiana_home.tscn", &"start", false)
	Input.action_release("magic")
	await _frames(3)
	_check(Engine.time_scale == 1.0 and gs.mana == 60 and not player.magic.wheel_open, "area change cancels wheel")
	await _cast()
	_check(is_instance_valid(player.magic._ward), "casting works again at home")
	await _frames(28)
	if not failed:
		print("MAGIC TEST PASS")
	quit(1 if failed else 0)
