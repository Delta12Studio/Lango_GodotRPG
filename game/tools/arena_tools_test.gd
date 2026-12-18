extends SceneTree
## Run with an isolated APPDATA/HOME and --fixed-fps 60. Optional -- <capture folder>.
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	if not ok:
		failed = true
	print("ARENA ", "ok " if ok else "FAIL ", label)


func _frames(count: int) -> void:
	for i in count:
		await physics_frame


func _capture(label: String) -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(args[0].path_join(label + ".png"))


func _run() -> void:
	var gs := root.get_node("GameState")
	root.get_node("SaveManager").autosave_enabled = false
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(90)
	var hero: Node2D = current_scene.player
	var arena := get_first_node_in_group(&"combat_trials")
	var menu := get_first_node_in_group(&"pause_menu")
	hero.position = Vector2(188, 160)
	menu.open()
	menu._show_page("arena")
	await process_frame
	await process_frame
	var panel: Control = menu._pages["arena"]
	_check(panel.size.x <= 480 and panel.size.y <= 270, "arena tools fit (%s)" % panel.size)
	await _capture("tools")
	var options: Node = menu._arena_box.get_child(0).get_child(1)
	var numbers_enabled: bool = options.get_child(3).get_child(1).button_pressed
	for i in [0, 1, 2, 3]:
		options.get_child(i).get_child(1).button_pressed = i != 3
	options.get_child(5).get_child(1).pressed.emit()
	_check(arena.shake_scale == 1.5, "shake setting")
	var health: int = gs.health
	gs.damage(1)
	_check(gs.health == health and arena.infinite_player, "player invulnerability")
	var magic = hero.elements
	magic.add(0)
	options.get_child(6).pressed.emit()
	_check(magic.queue.is_empty(), "reset the queue")
	menu.close()
	for count in [5, 10, 20]:
		var mixed: bool = count != 10
		_check(arena.spawn_group(0, count, mixed) == count, "spawn %d" % count)
		var paths := {}
		var positions := {}
		for foe in get_nodes_in_group(&"practice_enemy"):
			paths[foe.scene_file_path] = true
			positions[foe.position] = true
		_check(paths.size() == (5 if mixed else 1) and positions.size() == count, "distinct slots and types")
		if count == 20:
			await _frames(8)
			await _capture("group")
		arena.clear_practice()
		await _frames(4)
	_check(arena.spawn_group(13, 5) == 0, "bosses are individual")
	var hit = load("res://scripts/core/hitbox.gd").new()
	hit.damage = 10
	hit.source = hero
	var slime = arena.spawn_practice(0)
	slime._on_hurt(hit)
	_check(slime.hp == slime.max_hp and arena.infinite_enemy, "enemy invulnerability")
	arena.clear_practice()
	await _frames(4)
	arena.infinite_enemy = false
	arena.spawn_group(0, 1, false, true)
	var dummy := get_first_node_in_group(&"practice_dummy")
	var spot: Vector2 = dummy.position
	dummy._on_hurt(hit)
	hit.free()
	await _frames(12)
	_check(dummy.position == spot and dummy.hp == dummy.max_hp and not dummy.contact.active, "stationary harmless dummy")
	_check(arena.dps == 10, "DPS without damage numbers")
	options.get_child(3).get_child(1).button_pressed = numbers_enabled
	await _capture("dummy")
	await _frames(62)
	_check(arena.dps == 0, "damage expires after one second")
	menu._preview_mode = 2
	var selected := {}
	for page in 5:
		menu._combo_group = page
		var keys: Array = menu._combo_pages()[page]
		for i in keys.size():
			menu.open()
			menu._show_page("combos")
			await process_frame
			if i == 0:
				await _capture("combos%d" % page)
			var grid: Node = menu._combo_box.get_child(1)
			grid.get_child(i).get_child(1).pressed.emit()
			if magic.imbue_key == keys[i] and not menu.visible and magic.cooldowns.is_empty():
				selected[keys[i]] = true
			await process_frame
	_check(selected.size() == 38, "all 38 spells selectable with cooldowns disabled")
	var effect := Node.new()
	effect.add_to_group(&"mayhem_effect")
	arena.add_child(effect)
	arena.start_trial(0)
	await _frames(5)
	_check(not is_instance_valid(effect) and not is_instance_valid(dummy)
			and magic.imbue_key == "" and not arena.infinite_player, "trial resets practice tools and effects")
	options.get_child(2).get_child(1).button_pressed = false
	magic.no_cooldowns = false
	magic.reset_cooldowns()
	var casts := [0]
	magic.cast.connect(func(_k, _m): casts[0] += 1)
	for state in [hero.State.DEAD, hero.State.LOCKED, hero.State.DASH, hero.State.ATTACK]:
		hero.state = state
		menu._preview_spell("FFF")
		_check(casts[0] == 0 and hero.state == state, "menu casts wait until she can act (state %d)" % state)
	hero.state = hero.State.MOVE
	menu._preview_spell("FFF")
	hero.state = hero.State.MOVE
	menu._preview_spell("FFF")
	_check(casts[0] == 1 and magic.queue.is_empty(), "no free recasts from the menu during a trial")
	await _frames(65)
	if not failed:
		print("ARENA TOOLS TEST PASS")
	quit(1 if failed else 0)
