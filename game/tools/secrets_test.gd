extends SceneTree
## Dev test for the overworld rewards (run under xvfb for screenshots):
##   xvfb-run godot --path game --script res://tools/secrets_test.gd -- /tmp/secrets
## Checks Willowbrook and Sunleaf Woods hold no puzzles or secrets any more, wins two
## training-ground trials for their Pieces of Heart, finds the two desert pieces the way a
## player would (bomb the boulder, reach the quicksand isle), checks 4 pieces make a heart,
## that everything is in the save, and that a piece already found is never offered twice.
## Prints "SECRETS TEST PASS" / "SECRETS TEST FAIL: ..." and saves screenshots.

const RPX := 480
const RPY := 272

var out_dir := "/tmp/secrets"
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


func _take_piece(expect_total: int, shot: String) -> void:
	var piece: Node2D = null
	for n in get_nodes_in_group(&"heart_piece"):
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


func _run() -> void:
	await _frames(40)
	main = get_first_node_in_group(&"main")
	gs.give_item(&"bow")
	gs.give_item(&"arrows", 30)
	gs.give_item(&"bomb", 10)
	gs.max_health = 40   # a long walk past slimes and wolves: don't let the bot faint
	gs.heal(99)

	# ---------------------------------------------------------------- no overworld secrets left
	for area in ["res://scenes/levels/overworld.tscn", "res://scenes/levels/village.tscn"]:
		await _goto(area, &"start")
		var leftovers: Array[String] = []
		for n in main.area.find_children("*", "", true, false):
			var sc: Script = n.get_script()
			var path: String = sc.resource_path if sc else ""
			if path.ends_with("heart_piece.gd") or path.contains("/puzzles/") or path.ends_with("secret_entrance.gd") \
					or path.ends_with("secret_marker.gd") or path.ends_with("cracked_rock.gd"):
				leftovers.append(String(n.name))
		_check(leftovers.is_empty(), "%s has no puzzles or secrets (%s)" % [main.area.area_name, leftovers])

	# ---------------------------------------------------------------- arena: trials 1 and 2
	await _goto("res://scenes/levels/training_ground.tscn", &"start")
	var trials: Node = main.area.get_node("Trials")
	var arena_start: Vector2 = main.area.get_node("Spawns/start").global_position
	for i in 2:
		gs.heal(99)
		await _tp(arena_start)   # off the reward spot, so the piece waits to be walked to
		trials.start_trial(i)
		await _frames(30)
		_check(not main.area.get_node("Entities/Gate").is_open, "the gate shuts during trial %d" % (i + 1))
		for w in 10:
			if not trials.is_running():
				break
			await _frames(70)
			for e in get_nodes_in_group(&"trial_enemy"):
				if is_instance_valid(e) and e.has_method(&"_die") and e.hp > 0:
					e.hp = 0
					e._die()
		await _frames(30)
		_check(gs.get_flag(StringName("trial_%d_won" % (i + 1))), "trial %d is won" % (i + 1))
		_check(main.area.get_node("Entities/Gate").is_open, "the gate opens after trial %d" % (i + 1))
		await _shot_png("0%d_trial_%d_won" % [i + 1, i + 1])
		await _take_piece(i + 1, "0%d_trial_piece" % (i + 1))
	# a won trial does not hand out its piece again
	trials.start_trial(0)
	await _frames(30)
	for e in get_nodes_in_group(&"trial_enemy"):
		if is_instance_valid(e) and e.hp > 0:
			e.hp = 0
			e._die()
	await _frames(120)
	_check(get_nodes_in_group(&"heart_piece").is_empty(), "a trial won before gives no second piece")

	# ---------------------------------------------------------------- desert: quicksand isle
	gs.heal(99)
	await _goto("res://scenes/levels/desert.tscn", &"from_pass")
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	var qs: Area2D = main.area.get_node("Quicksand")
	var isle: Vector2 = _ent("QuicksandHeartPiece").global_position
	var sinking_on_isle := false
	var probe := Area2D.new()   # a stand-in for Kiana's feet on the isle, next to the piece
	probe.collision_layer = 2
	var ps := CollisionShape2D.new()
	ps.shape = CircleShape2D.new()
	ps.shape.radius = 3.0
	probe.add_child(ps)
	main.area.entities().add_child(probe)
	probe.global_position = isle + Vector2(10, -2)
	await _frames(5)
	sinking_on_isle = qs.overlaps_area(probe) if qs.monitoring else false
	var pspace: PhysicsDirectSpaceState2D = main.area.get_world_2d().direct_space_state
	var q := PhysicsPointQueryParameters2D.new()
	q.position = isle + Vector2(10, -2)
	q.collide_with_areas = true
	q.collision_mask = qs.collision_layer
	for hit in pspace.intersect_point(q):
		if hit.collider == qs:
			sinking_on_isle = true
	probe.queue_free()
	_check(not sinking_on_isle, "the isle in the middle pit is firm sand")
	await _tp(Vector2(RPX + 262, RPY + 236))
	gs.heal(99)
	await _shot_png("11_quicksand_isle")
	await _take_piece(3, "12_isle_piece")

	# ---------------------------------------------------------------- desert: grotto in the cliffs
	gs.heal(99)
	await _goto("res://scenes/levels/desert.tscn", &"from_grotto")
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	var mouth: Node = _ent("GrottoMouth")
	var rock: Node2D = _ent("GrottoRock")
	await _tp(rock.global_position + Vector2(0, 34))
	await _shot_png("13_grotto_rock")
	gs.equip_item(&"bomb")
	await _press(&"move_up", 2)
	await _press(&"use_item", 2)
	await _press(&"move_down", 25)
	await _frames(130)
	_check(mouth.revealed and gs.is_secret_found(&"sunscar_grotto"), "bombing the boulder opens the cave")
	await _close_popups()
	await _frames(90)
	await _shot_png("14_grotto_mouth")
	await _tp(mouth.global_position + Vector2(0, 30))
	await _press(&"move_up", 60)
	await _frames(60)
	_check(main.area.area_name == "Sandstone Grotto", "Kiana can walk into the cave (%s)" % main.area.area_name)
	await _shot_png("15_grotto_inside")
	_check(not gs.get_flag(&"grotto_bars"), "the grotto bars start shut")
	for e in get_nodes_in_group(&"enemies"):
		if e.has_method(&"_die"):
			e._die()
	await _frames(60)
	_check(gs.get_flag(&"grotto_bars"), "beating the den opens the bars")
	var hp_before: int = gs.max_health
	await _take_piece(4, "16_grotto_piece")
	_check(gs.max_health == hp_before + 2, "the 4th piece adds a heart (max %d -> %d)" % [hp_before, gs.max_health])

	# ---------------------------------------------------------------- save + collection page
	var d: Dictionary = JSON.parse_string(JSON.stringify(gs.to_dict()))
	gs.reset_run()
	gs.from_dict(d)
	_check(gs.heart_pieces == 4 and gs.has_heart_piece(&"guardian_trial") and gs.is_secret_found(&"sunscar_grotto"),
			"heart pieces and secrets survive a save round trip")
	_check(gs.collection_count("heart_pieces") == [4, 8], "4 of 8 pieces counted (%s)" % [gs.collection_count("heart_pieces")])
	_check(gs.collection_count("secrets") == [1, 1], "one secret counted (%s)" % [gs.collection_count("secrets")])
	gs.heal(99)
	await _goto("res://scenes/levels/overworld.tscn", &"start")
	var pm := get_first_node_in_group(&"pause_menu")
	if pm == null:
		for n in main.get_node("UI").get_children():
			if n.has_method(&"open") and n.has_method(&"_fill_collection"):
				pm = n
	if pm:
		pm.open()
		await create_timer(0.3, true).timeout
		pm._show_page("collection")
		await create_timer(0.3, true).timeout
		await _shot_png("17_collection")
		pm.close()
	_check(pm != null, "the pause menu has a Collection page")

	if _fails.is_empty():
		print("SECRETS TEST PASS")
	else:
		print("SECRETS TEST FAIL: ", ", ".join(_fails))
	quit(0 if _fails.is_empty() else 1)
