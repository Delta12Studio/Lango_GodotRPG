extends SceneTree
## --fixed-fps 60 --script res://tools/spell_lab_test.gd [-- <shots>]
var failed := false
var events := []


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	failed = failed or not ok
	print("LAB ", "ok " if ok else "FAIL ", label)


func _wait(n: int) -> void:
	for i in n:
		await physics_frame


func _shot(label: String) -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty() and DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(args[0].path_join(label + ".png"))


func _run() -> void:
	var gs := root.get_node("GameState")
	root.get_node("SaveManager").autosave_enabled = false
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _wait(90)
	var hero = current_scene.player
	hero.position = Vector2(220, 136)
	hero.attacked.connect(func(kind): events.append(kind))
	gs.give_item(&"bow")
	gs.give_item(&"arrows", 5)
	var ammo = gs.item_count(&"arrows")
	var arena = get_first_node_in_group(&"combat_trials")
	var lab = arena.lab
	var menu = get_first_node_in_group(&"pause_menu")
	menu.open()
	menu._show_page("arena")
	var button = menu._arena_box.get_child(0).get_child(0).get_child(-1)
	_check(button.text == "Spell Laboratory", "arena entry")
	button.pressed.emit()
	await _wait(3)
	var panel: Control = menu._pages["lab"]
	_check(panel.size.x <= 480 and panel.size.y <= 270, "lab fits " + str(panel.size))
	await _shot("laboratory")
	var left = menu._lab_box.get_child(0).get_child(0)
	var right = menu._lab_box.get_child(0).get_child(1)
	for i in 9:
		right.get_child(i).get_child(1).button_pressed = i < 6
	_check(arena.infinite_player and arena.infinite_enemy and lab.zones and arena.shake_scale == 0, "toggle tools")
	_check(root.get_meta(&"hide_sigils", false) and root.get_meta(&"hide_spell_light", false), "visual toggles")
	left.get_child(2).pressed.emit()
	left.get_child(3).pressed.emit()
	lab.spell = lab.keys.find("FFF")
	left.get_child(5).pressed.emit()
	await _wait(31)
	_check(lab._serial == 1 and lab.aim == 2, "direction cycle")
	arena.record_zone(hero.global_position, 65.0, Vector2.RIGHT, 0.6)
	lab.toggle()
	await _wait(3)
	var age: int = lab._age
	lab.step()
	await _wait(4)
	_check(lab._age == age + 1 and paused, "one physics tick")
	await _shot("paused")
	lab.reopen()
	lab.mode = 2
	lab.aim = 7
	lab.cycle = 2
	lab.run()
	await _wait(60)
	_check(events.has(&"slash") and lab.spell == lab.keys.find("FFF") + 1, "sword and combo cycle")
	lab.reopen()
	lab.mode = 3
	lab.cycle = 0
	lab.speed = 1
	lab.run()
	await _wait(110)
	_check(events.has(&"arrow") and gs.item_count(&"arrows") == ammo, "bow and ammo")
	_check(is_equal_approx(Engine.time_scale, 0.5), "slow motion")
	# Inspect a physical and an infused chain with the same arena controls.
	for mode in [4, 5, 6, 7, 8, 9, 10, 11, 12]:
		lab.reopen()
		lab.mode = mode
		lab.aim = 7
		lab.speed = 3
		hero.position = Vector2(220, 136)
		events.clear()
		lab.run()
		var saw_live := false
		for i in 106:
			await physics_frame
			if not saw_live and lab._readout.text.contains("LIVE"):
				saw_live = true
				_check(hero.facing.dot(Vector2(1, -1).normalized()) > 0.999, "lab sword heading")
				_check(hero.STEEL.blade(hero.sprite) != Vector4.ZERO, "measured blade anchors")
				_check((hero.elements.imbue_left > 0.0) == (mode >= 9), "lab weapon coating")
				if mode in [4, 8, 11]:
					await _shot("weapon_%d" % mode)
		_check(saw_live, "active frames mode %d" % mode)
		var count := 3 if mode in [7, 11] else 1
		var strike := &"spin" if mode in [8, 12] else &"slash"
		_check(events.count(strike) == count, "lab strike count %d" % mode)
	lab.reopen()
	lab.mode = 1
	lab.speed = 3
	lab.run()
	await _wait(35)
	_check(lab._last.contains("Area"), "area")
	lab.reopen()
	menu._lab_box.get_child(0).get_child(0).get_child(-1).get_child(0).pressed.emit()
	await _wait(3)
	var viewer = menu._inspector
	var view: Control = menu._pages["inspect"]
	_check(view.size.x <= 480 and view.size.y <= 270, "inspector fits " + str(view.size))
	var library: SpriteFrames = hero.sprite.sprite_frames
	var seen := {}
	for key in viewer.actions:
		for i in 8:
			viewer.direction = i
			var clip: StringName = viewer._clip(key)
			seen[clip] = true
	for clip in library.get_animation_names():
		if library.get_frame_count(clip) > 0 and not seen.has(clip):
			_check(false, "unreachable clip " + clip)
	_check(seen.size() > 80, "accessible animation clips %d" % seen.size())
	viewer.action = viewer.actions.find("charge_hold")
	viewer._select()
	viewer.cycle = true
	viewer._process(0.7)
	_check(viewer.direction == 0 and viewer.pose.animation == &"magic_spin_E" and viewer._count() == 1, "charge direction wraps")
	viewer.cycle = false
	viewer.direction = 7
	viewer.action = viewer.actions.find("charge_walk")
	viewer._select()
	_check(viewer.pose.animation == &"charge_walk_north_east" and viewer._count() > 1 and hero.STEEL.blade(viewer.pose) != Vector4.ZERO, "moving charge with anchors")
	await _shot("charge_walk")
	viewer.action = viewer.actions.find("magic_slash_1")
	viewer._select()
	var previous: StringName = hero.sprite.animation
	viewer._step(1)
	await _wait(4)
	_check(viewer.pose.frame == 1 and not viewer.playing and paused, "independent clip step")
	_check(hero.sprite.animation == previous, "preview leaves player untouched")
	await _shot("inspector")
	viewer.get_child(0).get_child(5).pressed.emit()
	await _wait(5)
	_check(lab.inspect_live and lab._telemetry.text.contains("Face"), "inspect live")
	await _shot("live")
	lab.reopen()
	_check(menu._current_page == "inspect", "inspector return")
	menu.close()
	arena.start_trial(0)
	_check(not lab.active and not root.has_meta(&"hide_sigils") and not root.has_meta(&"hide_spell_light"), "trial ends lab")
	_check(not arena.infinite_player and not arena.infinite_enemy and not HitboxDebug.enabled, "practice protections removed")
	await _wait(30)
	if not failed:
		print("SPELL LAB TEST PASS")
	quit(1 if failed else 0)
