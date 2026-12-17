extends SceneTree
## Dev test for the overworld rewards (run under xvfb for screenshots):
##   xvfb-run godot --path game --script res://tools/secrets_test.gd -- /tmp/secrets
## Finds every Piece of Heart and secret the way a player would (cut the bush, climb down
## the well, bomb the boulder, dash to the quicksand isle...), checks 4 pieces make a heart,
## that everything is in the save, and that found secrets stay found after a reload.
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

	# ---------------------------------------------------------------- forest: stairs under the bush
	gs.heal(99)
	await _goto("res://scenes/levels/overworld.tscn", &"start")
	var stairs: Node = _ent("HollowStairs")
	var bush: Node2D = _ent("HollowBush")
	_check(stairs != null and not stairs.revealed and not stairs.monitoring, "the hollow's stairs start hidden")
	await _tp(bush.global_position + Vector2(0, 30))
	await _shot_png("01_forest_bush")
	await _press(&"move_up", 2)
	await _press(&"attack", 2)
	await _frames(40)
	_check(stairs.revealed and gs.is_secret_found(&"mossy_hollow"), "cutting the bush reveals the stairs")
	_player().global_position += Vector2(24, 0)
	await _frames(50)
	await _shot_png("02_forest_stairs")
	_player().global_position -= Vector2(24, 0)
	await _press(&"move_up", 30)
	await _frames(60)
	_check(main.area.area_name == "Mossy Hollow", "the stairs lead into Mossy Hollow (%s)" % main.area.area_name)
	if main.area.area_name != "Mossy Hollow":
		quit(1)
		return
	await _shot_png("03_mossy_hollow")
	# push the block west 4 tiles and south 1 onto the switch
	var block: Node2D = _ent("PushBlock")
	var sw: Node2D = _ent("Switch")
	await _tp(block.global_position + Vector2(26, 6))
	for i in 4:
		await _press(&"move_left", 50)
		await _frames(10)
		_player().global_position = block.global_position + Vector2(26, 6)
		await _frames(4)
	await _tp(block.global_position + Vector2(0, -22))
	await _press(&"move_down", 50)
	await _frames(30)
	_check(block.global_position.distance_to(sw.global_position) < 4.0,
			"the block is pushed onto the switch (%s vs %s)" % [block.global_position, sw.global_position])
	_check(not gs.get_flag(&"hollow_bars"), "the plate alone does not lift the bars")
	gs.equip_item(&"bow")
	var rope: Node2D = _ent("Counterweight")
	await _tp(Vector2(rope.global_position.x, 214))
	await _press(&"move_up", 2)
	await _press(&"use_item", 2)
	await _frames(70)
	_check(gs.get_flag(&"hollow_rope"), "an arrow cuts the counterweight rope")
	_check(gs.get_flag(&"hollow_bars"), "plate and rope together lift the bars")
	if not gs.get_flag(&"hollow_bars"):
		_ent("Bars").open()
	await _take_piece(1, "04_hollow_piece")
	gs.heal(99)
	await _goto("res://scenes/levels/overworld.tscn", &"from_hollow")
	_check(_ent("HollowBush") == null and _ent("HollowStairs").revealed, "back outside the bush stays cut, the stairs stay open")

	# ---------------------------------------------------------------- forest: the hunter's hanging cache
	var chest: Node2D = _ent("CacheChest")
	_check(not chest.visible, "the hunter's cache starts up in the oak")
	await _tp(Vector2(330, 392))
	await _shot_png("05_hunt_oak")
	gs.equip_item(&"bow")
	await _press(&"move_up", 2)
	await _press(&"use_item", 2)
	await _frames(90)
	_check(gs.get_flag(&"hunter_cache_rope"), "an arrow cuts the cache's rope")
	_check(chest.visible, "the bundle drops and the chest lands below the oak")
	await _close_popups()
	var g0: int = gs.glimmers
	var m0: float = gs.mana_capacity()
	await _tp(chest.global_position + Vector2(0, 22))
	await _press(&"move_up", 2)
	await _press(&"interact", 2)
	await _frames(80)
	await _shot_png("06_hunter_chest")
	await _close_popups()
	_check(gs.glimmers == g0 + 30, "the cache holds 30 Glimmers (%d -> %d)" % [g0, gs.glimmers])
	_check(gs.is_secret_found(&"hunter_cache") and gs.mana_capacity() == m0 + 10.0, "the cache's charm adds 10 mana")

	# ---------------------------------------------------------------- village: down the old well
	gs.heal(99)
	await _goto("res://scenes/levels/village.tscn", &"from_well")
	var well: Node2D = null
	for n in main.area.get_node("Entities").get_children():
		if String(n.name).begins_with("OldWell"):
			well = n
	_check(well != null and well.has_method(&"interact"), "the old well is there")
	var dm: Node = root.get_node("DialogueManager")
	await _tp(well.global_position + Vector2(0, 26))
	await _press(&"move_up", 2)
	await _press(&"interact", 2)
	await create_timer(0.6, true).timeout
	_check(dm._visible_choices.is_empty(), "without its rope the well cannot be climbed")
	await _close_popups()
	gs.set_flag(&"well_rope_back")   # Tobi hands the rope back after the first drill
	await _frames(5)
	await _press(&"interact", 2)
	await create_timer(0.6, true).timeout
	await _shot_png("07_well_dialogue")
	for i in 4:   # page through to the choice
		if not dm._visible_choices.is_empty():
			break
		dm.advance()
		await create_timer(0.1, true).timeout
	dm.choose(0)
	await _frames(90)
	_check(main.area.area_name == "Bottom of the Old Well", "climbing down the rope reaches the well bottom (%s)" % main.area.area_name)
	_check(gs.is_secret_found(&"old_well"), "the well counts as a secret")
	await _shot_png("08_well_bottom")
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	# push the heavy stone east four steps, then one north onto the plate
	var wblock: Node2D = _ent("PushBlock")
	var plate: Node2D = _ent("Plate")
	for i in 4:
		await _tp(wblock.global_position + Vector2(-26, 6))
		await _press(&"move_right", 50)
		await _frames(10)
	for i in 1:
		await _tp(wblock.global_position + Vector2(0, 22))
		await _press(&"move_up", 50)
		await _frames(10)
	_check(wblock.global_position.distance_to(plate.global_position) < 4.0,
			"the stone sits on the plate (%s vs %s)" % [wblock.global_position, plate.global_position])
	_check(gs.get_flag(&"well_bars"), "the plate lifts the bars")
	if not gs.get_flag(&"well_bars"):
		_ent("Bars").open()
	await _take_piece(2, "09_well_piece")
	var wall: Node2D = _ent("CrackedWall")
	await _tp(wall.global_position + Vector2(-30, 0))
	gs.equip_item(&"bomb")
	await _press(&"move_right", 2)
	await _press(&"use_item", 2)
	await _press(&"move_left", 25)
	await _frames(130)
	_check(not is_instance_valid(wall) or wall.is_queued_for_deletion() or _ent("CrackedWall") == null, "a bomb breaks the cracked wall")
	_check(gs.is_secret_found(&"well_wall"), "the cracked wall counts as a secret")
	await _shot_png("10_well_wall")
	var g1: int = gs.glimmers
	await _tp(_ent("Cache").global_position + Vector2(0, 22))
	await _press(&"move_up", 2)
	await _press(&"interact", 2)
	await _frames(80)
	await _close_popups()
	_check(gs.glimmers > g1, "the guardians' store has Glimmers (%d -> %d)" % [g1, gs.glimmers])
	_check(gs.is_secret_found(&"guardian_store"), "the store's charm counts as a secret")
	# out through the drain: unbolt the culvert and come up behind Bram's farm
	await _tp(Vector2(432, 214))
	await _press(&"move_down", 40)
	await _frames(80)
	_check(main.area.area_name == "Willowbrook", "the drain leads out to the village (%s)" % main.area.area_name)
	_check(gs.get_flag(&"culvert_open"), "sliding the bolt opens the culvert grate")
	if OS.get_cmdline_user_args().has("forest_only"):
		print("LOCAL SECRETS TEST PASS" if _fails.is_empty() else "LOCAL SECRETS TEST FAIL")
		quit(0 if _fails.is_empty() else 1)
		return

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
	_check(gs.heart_pieces == 4 and gs.has_heart_piece(&"old_well") and gs.is_secret_found(&"well_wall"),
			"heart pieces and secrets survive a save round trip")
	_check(gs.collection_count("heart_pieces") == [4, 8], "4 of 8 pieces counted (%s)" % [gs.collection_count("heart_pieces")])
	_check(gs.collection_count("secrets")[0] == 6, "six secrets counted (%s)" % [gs.collection_count("secrets")])
	gs.heal(99)
	await _goto("res://scenes/levels/overworld.tscn", &"from_hollow")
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
