extends SceneTree
## Dev test for the reworked Sunleaf Woods and Willowbrook puzzles (run under xvfb for shots):
##   xvfb-run godot --path game --script res://tools/world_puzzles_test.gd -- /tmp/puzzles
## Plays each puzzle the way a player would: bomb the dead tree into a bridge to the oath
## stone's island, shield through the dart lanes, raid the wolves' den at night, run the three
## archery drills, shield-daze Bram's rams and shove them home, follow the pattern pages and
## find the garden behind Kiana's cottage. Prints "PUZZLES TEST PASS" / "PUZZLES TEST FAIL: ...".

const WOODS := "res://scenes/levels/overworld.tscn"
const VILLAGE := "res://scenes/levels/village.tscn"

var out_dir := "/tmp/puzzles"
var _fails: Array[String] = []
var gs: Node
var main: Node


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	gs = root.get_node("GameState")
	gs.reset_run()
	change_scene_to_file("res://scenes/core/main.tscn")
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _shot_png(name: String) -> void:
	await process_frame
	var img := root.get_texture().get_image()
	if img and not img.is_empty():
		img.save_png("%s/%s.png" % [out_dir, name])


func _check(ok: bool, what: String) -> void:
	print(("  ok   " if ok else "  FAIL ") + what)
	if not ok:
		_fails.append(what)


func _player() -> Node2D:
	return get_first_node_in_group(&"player")


func _tp(pos: Vector2) -> void:
	_player().global_position = pos
	await _frames(40)
	_player().global_position = pos
	await _frames(2)


func _press(action: StringName, frames: int) -> void:
	Input.action_press(action)
	await _frames(frames)
	Input.action_release(action)


func _close_popups() -> void:
	for i in 10:
		var pop := get_first_node_in_group(&"heart_piece_popup")
		if pop:
			pop.dismiss()
			await _frames(12)
			continue
		var dm := root.get_node_or_null("DialogueManager")
		if not ((dm and dm.is_active()) or paused):
			return
		var e := InputEventAction.new()
		e.action = &"interact"
		e.pressed = true
		Input.parse_input_event(e)
		await process_frame
		var r := InputEventAction.new()
		r.action = &"interact"
		Input.parse_input_event(r)
		await create_timer(0.2, true).timeout


func _goto(path: String, spawn: StringName) -> void:
	main.change_area(path, spawn, false)
	await _frames(45)


func _ent(n: String) -> Node:
	return main.area.get_node_or_null("Entities/" + n)


func _take_piece(expect_total: int, shot: String, piece_name := "") -> void:
	var piece: Node2D = null
	for n in get_nodes_in_group(&"heart_piece"):
		if piece_name == "" or n.name == piece_name:
			piece = n
	_check(piece != null, "a Piece of Heart lies in %s" % main.area.area_name)
	if piece == null:
		return
	gs.heal(99)
	await _tp(piece.global_position + Vector2(0, 26))
	await _shot_png(shot + "_before")
	await _press(&"move_up", 30)
	await create_timer(0.8, true).timeout
	await _shot_png(shot + "_popup")
	_check(get_first_node_in_group(&"heart_piece_popup") != null, "taking it shows the Piece of Heart card")
	_check(gs.heart_pieces == expect_total, "pieces found: %d (want %d)" % [gs.heart_pieces, expect_total])
	await _close_popups()
	await _frames(10)


func _face(dir: Vector2) -> void:
	_player().facing = dir
	_player().facing4 = dir


func _walk(dir: Vector2, dest: float, max_frames := 400) -> bool:
	var axis := 0 if dir.x else 1
	var action: String = {Vector2.UP: "move_up", Vector2.DOWN: "move_down",
		Vector2.RIGHT: "move_right", Vector2.LEFT: "move_left"}[dir]
	Input.action_press(action)
	for i in max_frames:
		await physics_frame
		if (_player().global_position[axis] - dest) * dir[axis] >= 0:
			break
	Input.action_release(action)
	await _frames(3)
	return absf(_player().global_position[axis] - dest) < 4


func _shoot(from: Vector2, dir: Vector2) -> void:
	gs.equip_item(&"bow")
	await _tp(from)
	_face(dir)
	await _frames(3)
	await _press(&"use_item", 2)
	await _frames(45)


func _clear_enemies() -> void:
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(2)


func _run() -> void:
	await _frames(40)
	main = get_first_node_in_group(&"main")
	gs.give_item(&"bow")
	gs.give_item(&"shield")
	gs.give_item(&"arrows", 40)
	gs.max_health = 40
	gs.heal(99)

	# ------------------------------------------------ Old Grove: fell the dead tree onto the island
	print("GROVE")
	gs.clock_hour = 10.0
	await _goto(WOODS, &"start")
	await _clear_enemies()
	await _tp(Vector2(600, 214))
	_check(not await _walk(Vector2.UP, 112, 90), "the pond keeps Kiana off the island")
	gs.give_item(&"bomb", 5)
	gs.equip_item(&"bomb")
	await _tp(Vector2(600, 214))
	_face(Vector2.UP)
	await _press(&"use_item", 2)
	await _press(&"move_down", 20)
	await _frames(150)
	await _shot_png("01_grove_bridge")
	_check(gs.get_flag(&"grove_tree_felled"), "a bomb fells the dead tree")
	await _tp(Vector2(600, 214))
	_check(await _walk(Vector2.UP, 112), "the fallen trunk bridges the pond (%s)" % _player().global_position)
	await _take_piece(1, "02_island_piece")

	# ------------------------------------------------ the wolves' den: only at night
	print("DEN")
	await _tp(Vector2(70, 76))
	_check(_ent("DenWolf1") == null, "by day the den is empty")
	_face(Vector2.UP)
	await _press(&"interact", 2)
	await _frames(20)
	await _close_popups()
	_check(not gs.get_flag(&"den_stone"), "by day the den stone is packed down")
	gs.clock_hour = 22.0
	await _goto(WOODS, &"from_hollow")
	_check(_ent("DenWolf1") != null and _ent("DenWolf2") != null, "at night two wolves sleep in the den")
	await _tp(Vector2(70, 76))
	await _shot_png("03_den_night")
	_face(Vector2.UP)
	await _press(&"interact", 2)
	await _frames(20)
	await _close_popups()
	_check(not gs.get_flag(&"den_stone"), "the wolves guard the stone")
	for w in ["DenWolf1", "DenWolf2"]:
		var wolf := _ent(w)
		if wolf:
			wolf.heart_drop_chance = 0.0
			wolf._die()
	await _frames(60)
	var g0: int = gs.glimmers
	await _tp(Vector2(70, 76))
	_face(Vector2.UP)
	await _press(&"interact", 2)
	await _frames(20)
	await _close_popups()
	_check(gs.get_flag(&"den_stone") and gs.is_secret_found(&"night_den") and gs.glimmers == g0 + 50,
			"with the wolves gone, the stone hides 50 Glimmers")
	gs.clock_hour = 10.0

	# ------------------------------------------------ Woodcutters' Camp: roll the log store into the pond
	print("CAMP")
	await _goto(WOODS, &"from_village")
	await _clear_enemies()
	await _tp(Vector2(1272, 324))
	_check(not await _walk(Vector2.RIGHT, 1334, 90), "the pond keeps Kiana off the islet")
	await _shoot(Vector2(1272, 372), Vector2.UP)
	await _frames(60)
	await _close_popups()
	_check(gs.get_flag(&"camp_log_rope") and gs.get_flag(&"camp_logs_rolled"), "an arrow through the rope rolls the logs into the pond")
	await _shot_png("03b_camp_logs")
	await _tp(Vector2(1272, 324))
	_check(await _walk(Vector2.RIGHT, 1334), "the logs bridge the pond (%s)" % _player().global_position)
	var g_camp: int = gs.glimmers
	_face(Vector2.RIGHT)
	await _press(&"interact", 2)
	await _frames(20)
	await _close_popups()
	_check(gs.is_secret_found(&"camp_stash") and gs.glimmers == g_camp + 40, "old Tam's tin is under the islet's stone")

	# ------------------------------------------------ Guardian training ground: the shield lanes
	print("TRAINING")
	await _goto(WOODS, &"from_training")
	await _tp(Vector2(620, 488))
	await _press(&"move_up", 50)
	await _frames(80)
	_check(main.area.area_name == "Guardian Training Ground", "the archway leads to the training ground (%s)" % main.area.area_name)
	if main.area.area_name != "Guardian Training Ground":
		await _goto("res://scenes/levels/training_ground.tscn", &"start")
	await _clear_enemies()
	var hp0: int = gs.health
	await _tp(Vector2(330, 226))
	await _frames(150)
	_check(gs.health == hp0, "lane one's darts only shove, they never hurt")
	await _tp(Vector2(260, 118))   # between the side statues, in line with the west one
	_face(Vector2.LEFT)
	Input.action_press(&"shield")
	await _frames(200)
	await _shot_png("04_lane_two_shield")
	Input.action_release(&"shield")
	_check(gs.health == hp0, "the shield turns the west statue's darts (hp %d -> %d)" % [hp0, gs.health])
	await _tp(Vector2(260, 118))
	_face(Vector2.UP)
	await _frames(150)
	_check(gs.health < hp0, "without the shield, lane two's darts sting")
	gs.heal(99)
	await _take_piece(2, "05_trial_piece")

	# ------------------------------------------------ Willowbrook: the archery drills
	print("DRILLS")
	await _goto(VILLAGE, &"from_forest")
	for n in main.area.get_node("Entities").get_children():
		if String(n.name).begins_with("Ram"):
			n.set_physics_process(false)   # the rams are tested below
	var board: Node = _ent("DrillBoard")
	var t1: Array = [_ent("Drill1Target1"), _ent("Drill1Target2"), _ent("Drill1Target3")]
	await _tp(board.global_position + Vector2(0, 22))
	_face(Vector2.UP)
	await _press(&"interact", 2)
	await _frames(10)
	await _close_popups()
	_check(board.running == 0, "the board starts drill one")
	for t in t1:
		await _shoot(Vector2(t.global_position.x, t.global_position.y - 34), Vector2.DOWN)
	await _frames(30)
	await _close_popups()
	_check(gs.get_flag(&"archery_drill_1"), "three arrows clear drill one")
	await _tp(board.global_position + Vector2(0, 22))
	_face(Vector2.UP)
	await _press(&"interact", 2)
	await _frames(10)
	await _close_popups()
	_check(board.running == 1, "the board starts drill two")
	await _shot_png("06_drill_two")
	for i in 3:
		_ent("Drill2Target%d" % (i + 1)).arrow_hit(null)
		await _frames(20)
	await _frames(30)
	await _close_popups()
	_check(gs.get_flag(&"archery_drill_2"), "drill two cleared inside the time")
	var hidden: Node2D = _ent("Drill3Target1")
	await _tp(board.global_position + Vector2(0, 22))
	_face(Vector2.UP)
	await _press(&"interact", 2)
	await _frames(10)
	await _close_popups()
	_check(board.running == 2, "with bombs in hand, the board starts drill three")
	await _shoot(Vector2(hidden.global_position.x, hidden.global_position.y - 44), Vector2.DOWN)
	_check(board.running == 2 and not gs.get_flag(&"archery_drill_3"), "the hay stops the arrow")
	gs.equip_item(&"bomb")
	await _tp(Vector2(hidden.global_position.x, hidden.global_position.y - 44))
	_face(Vector2.DOWN)
	await _press(&"use_item", 2)
	await _press(&"move_up", 20)
	await _frames(140)
	await _shot_png("07_hay_blown")
	await _shoot(Vector2(hidden.global_position.x, hidden.global_position.y - 44), Vector2.DOWN)
	for i in [2, 3]:
		_ent("Drill3Target%d" % i).arrow_hit(null)
		await _frames(20)
	await _frames(40)
	await create_timer(3.0, true).timeout
	await _close_popups()
	_check(gs.get_flag(&"archery_drill_3") and gs.has_item(&"big_quiver"), "drill three earns the Big Quiver")
	_check(gs.max_count(&"arrows") > 30, "the Big Quiver holds more arrows (%d)" % gs.max_count(&"arrows"))

	# ------------------------------------------------ Bram's rams: daze with the shield, shove home
	print("RAMS")
	await _goto(VILLAGE, &"from_forest")
	var ram: Node2D = _ent("Ram1")
	var other: Node2D = _ent("Ram2")
	other.set_physics_process(false)
	ram.global_position = Vector2(300, 470)
	ram.home = ram.global_position
	await _tp(Vector2(236, 470))
	_face(Vector2.RIGHT)
	Input.action_press(&"shield")
	var dazed := false
	for i in 360:
		await physics_frame
		if ram.state == 3:
			dazed = true
			break
	Input.action_release(&"shield")
	await _shot_png("08_ram_dazed")
	_check(dazed, "a ram that charges into the shield is left dazed")
	_check(gs.health == gs.max_health, "the ram only shoves")
	for r in [ram, other]:
		r.set_physics_process(true)
		r.global_position = Vector2(72, 424)
		r.state = 3
		r._t = 3.0
		await _tp(Vector2(72, 400))
		await _press(&"move_down", 150)
		await _frames(10)
		_check(r.penned, "%s is shoved through the gate into the pen (%s)" % [r.name, r.global_position])
		await _tp(Vector2(160, 400))
	_check(gs.get_flag(&"bram_ram_1") and gs.get_flag(&"bram_ram_2"), "both rams are home")
	var bram: Node2D = _ent("Bram")
	gs.spend_glimmers(gs.glimmers)   # room in the wallet for the reward
	var g1: int = gs.glimmers
	await _tp(bram.global_position + Vector2(0, 24))
	_face(Vector2.UP)
	await _press(&"interact", 2)
	await _frames(20)
	await _close_popups()
	_check(gs.get_flag(&"bram_rams_thanked") and gs.glimmers == g1 + 30, "Bram pays 30 Glimmers")
	await _frames(10)
	_check(_ent("PenPiece") != null, "a Piece of Heart waits in the pen")
	await _take_piece(3, "09_pen_piece", "PenPiece")

	# ------------------------------------------------ the pattern pages and the garden
	print("TRAIL")
	_check(_ent("Page1") != null, "Mira's pattern pages lie along the path")
	await _tp(_ent("TrailSecret").global_position)
	await _frames(20)
	await _close_popups()
	_check(gs.is_secret_found(&"satchel_trail"), "the trail ends at the hens' nest")
	await _tp(Vector2(928, 384))
	_check(await _walk(Vector2.UP, 252), "a trail behind Kiana's cottage leads through the hedge (%s)" % _player().global_position)
	await _frames(20)
	await _close_popups()
	_check(gs.is_secret_found(&"hidden_garden"), "the hidden garden counts as a secret")
	await _shot_png("10_hidden_garden")
	await _take_piece(4, "11_garden_piece", "GardenPiece")

	if _fails.is_empty():
		print("PUZZLES TEST PASS")
	else:
		print("PUZZLES TEST FAIL: ", ", ".join(_fails))
	quit(0 if _fails.is_empty() else 1)
