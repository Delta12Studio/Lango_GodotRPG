extends SceneTree
## godot --headless --path game --fixed-fps 60 --script res://tools/interiors_test.gd
## Walk the actual route with player inputs. Only the test's temporary slots are used.

const MAIN := "res://scenes/core/main.tscn"
const LEVELS := "res://scenes/levels/"
const HOMES := ["kiana_home", "mira_home", "elder_home", "bram_home"]
var sm: Node
var gs: Node
var main: Node
var player: Node2D
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> bool:
	print("  ok   " if ok else "  FAIL ", label)
	if not ok:
		failed = true
	return ok


func _frames(count: int) -> void:
	for i in count:
		await physics_frame


func _in_level(level: String) -> bool:
	return is_instance_valid(main.area) and main.area.scene_file_path == LEVELS + level + ".tscn"


func _load_main(level: String) -> bool:
	change_scene_to_file(MAIN)
	await _frames(55)
	main = get_first_node_in_group("main")
	if not _check(is_instance_valid(main) and _in_level(level), "loaded " + level):
		return false
	player = main.player
	return true


func _walk(axis: int, goal: float) -> bool:
	var start: float = player.global_position[axis]
	var sign_dir := signf(goal - start)
	if absf(goal - start) < 1.5:
		return true
	var action := "move_right" if sign_dir > 0 else "move_left"
	if axis == 1:
		action = "move_down" if sign_dir > 0 else "move_up"
	Input.action_press(action)
	for i in 420:
		await physics_frame
		if (goal - player.global_position[axis]) * sign_dir <= 0.9 or main._busy:
			break
	Input.action_release(action)
	await _frames(3)
	return _check(absf(goal - player.global_position[axis]) < 3.0,
			"walk %s to %.0f, reached %s" % [action, goal, player.global_position])


func _interact() -> void:
	Input.action_press("interact")
	await physics_frame
	Input.action_release("interact")


func _rest() -> bool:
	gs.health = 2
	gs.mana = 0.0
	await _interact()
	await _frames(180)
	return _check(gs.health == gs.max_health and gs.mana == gs.MAX_MANA and not paused and player.state == player.State.MOVE,
			"rest restores hearts, mana and control")


func _leave(home: String) -> bool:
	if not await _walk(0, 240):
		return false
	Input.action_press("move_down")
	for i in 100:
		await physics_frame
		if main._busy or _in_level("village"):
			break
	Input.action_release("move_down")
	await _frames(60)
	if not _check(_in_level("village"), "exit " + home):
		return false
	var marker: Node2D = main.area.get_node_or_null("Spawns/from_" + home)
	return _check(marker != null and player.global_position.distance_to(marker.global_position) < 3,
			"return outside " + home)


func _visit(home: String) -> bool:
	var marker: Node2D = main.area.get_node_or_null("Spawns/from_" + home)
	if not _check(marker != null, "village door for " + home):
		return false
	var door := marker.global_position
	for n in main.area.get_node("Entities").get_children():
		if String(n.name).begins_with("Ram"):
			n.queue_free()   # Bram's runaway rams charge anyone on the road; this test is about doors
	if not await _walk(1, 428) or not await _walk(0, door.x) or not await _walk(1, door.y):
		return false
	await _interact()
	await _frames(60)
	if not _check(_in_level(home) and gs.spawn_point == &"door", "interact enters " + home):
		return false
	if home == "kiana_home":
		if not await _walk(1, 140) or not await _walk(0, 154):
			return false
		if not await _rest():
			return false
	elif home == "mira_home":
		if not _check(sm.save_game(0), "save inside Mira's cottage"):
			return false
		gs.reset_run()
		if not _check(sm.load_game(0) and gs.glimmers == 33 and gs.spawn_point == &"door", "restore indoor checkpoint"):
			return false
		if not await _load_main(home):
			return false
	return await _leave(home)


func _route() -> void:
	sm.new_game(0)
	if not await _load_main("kiana_home"):
		return
	if not _check(main.area.has_node("Entities/Bed") and gs.spawn_point == &"start"
			and player.facing4 == Vector2.LEFT, "new game beside bed facing left"):
		return
	gs.glimmers = 33
	if not await _rest() or not await _leave("kiana_home"):
		return
	for home in HOMES:
		if not await _visit(home):
			return
	_check(gs.glimmers == 33, "visiting and resting preserve wallet")
	# Older runs may have an explicit forest checkpoint.
	sm.new_game(1)
	gs.spawn_area = LEVELS + "overworld.tscn"
	gs.spawn_point = &"start"
	gs.glimmers = 9
	if not _check(sm.save_game(1), "write forest checkpoint"):
		return
	sm.new_game(2)
	if _check(sm.load_game(1) and gs.glimmers == 9, "load existing forest checkpoint"):
		await _load_main("overworld")


func _run() -> void:
	var temp := DirAccess.create_temp("kiana-interiors-")
	if temp == null:
		print("INTERIORS TEST FAIL: no isolated storage")
		quit(1)
		return
	sm = root.get_node("SaveManager")
	gs = root.get_node("GameState")
	sm._save_dir = temp.get_current_dir()
	sm.autosave_enabled = true
	await _route()
	print("INTERIORS TEST FAIL" if failed else "INTERIORS TEST PASS")
	quit(1 if failed else 0)
