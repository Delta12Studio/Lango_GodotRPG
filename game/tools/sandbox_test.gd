extends SceneTree
## Combat sandbox mode (scripts/systems/sandbox.gd): New Game loadout, closed town exits,
## pause-menu travel between Willowbrook and the training ground, and sandbox off.
##   KIANA_SANDBOX=1 xvfb-run godot --path game --script res://tools/sandbox_test.gd -- /tmp/sandbox
## Prints "SANDBOX TEST PASS" / "SANDBOX TEST FAIL: ..." and saves screenshots when a display exists.

var out_dir := "/tmp/sandbox"
var _fails: Array[String] = []
var _shot := 0
var gs: Node
var sm: Node
var main: Node
## Loaded at run time: autoloads are not registered yet when this script compiles.
var Sandbox: GDScript


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	gs = root.get_node("GameState")
	sm = root.get_node("SaveManager")
	Sandbox = load("res://scripts/systems/sandbox.gd")
	Sandbox.set_enabled(true)
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _shot_png(name: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
	await process_frame
	await process_frame
	var img := root.get_texture().get_image()
	if img and not img.is_empty():
		img.save_png("%s/%02d_%s.png" % [out_dir, _shot, name])
	_shot += 1


func _check(ok: bool, what: String) -> void:
	print(("  ok   " if ok else "  FAIL ") + what)
	if not ok:
		_fails.append(what)


func _player() -> Node2D:
	return get_first_node_in_group(&"player")


func _area_path() -> String:
	return main.area.scene_file_path


func _hold(action: StringName, frames: int) -> void:
	Input.action_press(action)
	await _frames(frames)
	Input.action_release(action)
	await _frames(4)


func _tp(pos: Vector2) -> void:
	_player().global_position = pos
	await _frames(50)
	_player().global_position = pos
	await _frames(4)


func _pause_menu() -> Node:
	return get_first_node_in_group(&"pause_menu")


func _wait_area(path: String) -> bool:
	for i in 240:
		if main.area and _area_path() == path and not main._busy:
			return true
		await physics_frame
	return false


func _run() -> void:
	# 1. New Game: Willowbrook, everything unlocked and full.
	sm.new_game(0)
	_check(sm.slot_path(0).begins_with(Sandbox.SAVE_DIR), "sandbox saves use their own folder")
	_check(gs.spawn_area == Sandbox.TOWN and gs.spawn_point == Sandbox.TOWN_SPAWN, "New Game starts in Willowbrook")
	for id in Sandbox.LOADOUT:
		_check(gs.has_item(id), "starts with %s" % id)
	_check(gs.max_health == Sandbox.MAX_HEALTH and gs.health == gs.max_health, "every heart, all full")
	_check(gs.item_count(&"arrows") == gs.max_count(&"arrows") and gs.max_count(&"arrows") == 50, "full Big Quiver")
	_check(gs.item_count(&"bomb") == gs.max_count(&"bomb"), "full bombs")
	_check(gs.item_count(&"potion") == gs.max_count(&"potion"), "full potions")
	_check(gs.mana == gs.mana_capacity() and gs.mana_capacity() == 100.0, "mana at its largest size, full")
	_check(gs.max_glimmers == Sandbox.WALLET and gs.glimmers == Sandbox.WALLET, "Big Wallet, full")
	_check(gs.heart_pieces == gs.secret_db.heart_pieces.size() and gs.collection_count("heart_pieces")[0] == gs.heart_pieces,
			"every Piece of Heart counts as found")
	_check(gs.equipped_item == &"bow", "the bow is on the item button")
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(60)
	main = get_first_node_in_group(&"main")
	_check(_area_path() == Sandbox.TOWN, "the town loads")
	_check(main.area.room_of(_player().global_position) == Vector2i(0, 1), "Kiana starts on the main road")
	await _shot_png("town_start")

	# 2. Every way out of town is closed; the houses too.
	var open_warps: Array = Sandbox._warps(main.area).filter(func(w): return w.monitoring)
	_check(open_warps.is_empty(), "no warp out of town is live")
	var doors: Array = main.area.get_node("Entities").get_children().filter(
			func(n): return "interior" in n and not n.interior.is_empty())
	_check(doors.is_empty(), "house doors are shut")
	var signs: Array = main.area.get_node("Entities").get_children().filter(
			func(n): return n.get("text") == Sandbox.BARRIER_TEXT and not String(n.name).begins_with("SandboxBarrier"))
	_check(signs.size() == 2, "one closed-road sign at each barrier (%d)" % signs.size())
	for side in [[Vector2(100, 422), &"move_left", "west"], [Vector2(870, 422), &"move_right", "east"]]:
		for dy in [-24, -8, 8, 24]:
			await _tp(side[0] + Vector2(0, dy))
			await _hold(side[1], 150)
			var x: float = _player().global_position.x
			_check(_area_path() == Sandbox.TOWN and x > 8.0 and x < 952.0,
					"the %s road is blocked (y %+d, stopped at x %d)" % [side[2], dy, x])
		await _tp(side[0])
		await _hold(side[1], 20)
		await _shot_png("closed_%s_road" % side[2])

	# 3. Pause menu: Travel to the arena (and it refills).
	await _tp(Sandbox.TOWN_SPAWN_POS)
	gs.damage(9)
	gs.consume_item(&"bomb", 4)
	gs.consume_item(&"arrows", 20)
	var menu: Node = _pause_menu()
	menu.open()
	await _frames(3)
	_check(menu._travel_button.visible and menu._travel_button.text == "To Arena", "pause menu offers To Arena")
	await _shot_png("pause_town")
	menu._travel_button.pressed.emit()
	_check(await _wait_area(Sandbox.ARENA), "Travel goes to the training ground")
	_check(gs.health == gs.max_health and gs.item_count(&"bomb") == gs.max_count(&"bomb")
			and gs.item_count(&"arrows") == gs.max_count(&"arrows"), "Travel refills hearts, bombs and arrows")
	await _frames(30)
	await _shot_png("arena")
	menu.open()
	await _frames(3)
	_check(menu._travel_button.visible and menu._travel_button.text == "To Town", "pause menu offers To Town")
	await _shot_png("pause_arena")
	menu.close()
	await _frames(3)

	# 4. The arena's own exit leads back to town, not to the woods.
	var exits: Array = Sandbox._warps(main.area)
	_check(not exits.is_empty() and exits.all(func(w): return w.target_area == Sandbox.TOWN), "arena exit leads to town")
	await _tp(Vector2(232, 254))
	await _hold(&"move_down", 40)
	_check(await _wait_area(Sandbox.TOWN), "walking out of the arena reaches town")
	_check(gs.spawn_point == Sandbox.TOWN_SPAWN, "and lands on the main road")
	await _frames(30)
	menu.open()
	await _frames(3)
	menu._travel_button.pressed.emit()
	_check(await _wait_area(Sandbox.ARENA), "Travel from town again")
	await _frames(20)

	# 5. A sandbox save loads back into the sandbox.
	_check(sm.save_game(0), "sandbox save written")
	gs.reset_run()
	_check(sm.load_game(0) and gs.get_flag(Sandbox.FLAG) and gs.has_item(&"hook"), "sandbox save loads")

	# 6. Sandbox off: the old New Game and an untouched town.
	Sandbox.set_enabled(false)
	sm.new_game(1)
	_check(gs.spawn_area == "res://scenes/levels/kiana_home.tscn" and gs.owned_items.is_empty()
			and gs.max_health == 6, "sandbox off: New Game is the normal start")
	var town: Node = load(Sandbox.TOWN).instantiate()
	Sandbox.prepare_area(town, Sandbox.TOWN)
	_check(Sandbox._warps(town).all(func(w): return w.monitoring) and town.get_node_or_null("Entities/SandboxSign") == null,
			"sandbox off: the town is unchanged")
	town.free()
	_check(Sandbox.travel_target(Sandbox.TOWN) == "", "sandbox off: no Travel button")
	Sandbox.set_enabled(true)

	if _fails.is_empty():
		print("SANDBOX TEST PASS")
	else:
		print("SANDBOX TEST FAIL: " + ", ".join(_fails))
	quit(0 if _fails.is_empty() else 1)
