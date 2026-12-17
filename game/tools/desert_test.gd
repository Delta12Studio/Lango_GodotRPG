extends SceneTree
## Dev test for the Sunscar Desert (run under xvfb for screenshots):
##   xvfb-run godot --path game --script res://tools/desert_test.gd -- /tmp/desert
## Walks Dunegate Pass -> desert, checks quicksand, heat + shade, boar charge,
## wolf lunge, the two sun eyes opening the temple and the temple warp.
## Prints "DESERT TEST PASS" / "DESERT TEST FAIL: ..." and saves a shot of every screen.

const RPX := 480
const RPY := 272

var out_dir := "/tmp/desert"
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
	gs.max_health = 12
	gs.health = 12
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
	await _frames(50)
	_player().global_position = pos
	await _frames(2)


func _close_dialogue() -> void:
	for i in 8:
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


func _area_enemies(script_name: String) -> Array:
	var out := []
	for e in get_nodes_in_group(&"enemies"):
		if e.get_script() and String(e.get_script().resource_path).ends_with(script_name):
			out.append(e)
	return out


func _goto(path: String, spawn: StringName) -> void:
	main.change_area(path, spawn, false)
	await _frames(40)


func _run() -> void:
	await _frames(40)
	gs.give_item(&"bow")
	gs.give_item(&"arrows", 30)
	gs.give_item(&"shield")
	main = get_first_node_in_group(&"main")
	# ---- Dunegate Pass -> desert through the new east gap
	await _goto("res://scenes/levels/desert_pass.tscn", &"from_desert")
	await _shot_png("00_dunegate_east")
	var p := _player()
	Input.action_press(&"move_right")
	await _frames(70)
	Input.action_release(&"move_right")
	await _frames(40)
	_check(main.area.area_name == "Sunscar Desert", "walking east from Dunegate Pass reaches the desert (%s)" % main.area.area_name)
	await _close_dialogue()
	p = _player()

	# ---- screen tour
	var tour := {Vector2i(0, 1): Vector2(36, 152), Vector2i(0, 0): Vector2(240, 250),
		Vector2i(1, 0): Vector2(240, 230), Vector2i(1, 1): Vector2(30, 152),
		Vector2i(2, 0): Vector2(20, 150), Vector2i(2, 1): Vector2(300, 160)}
	for r in tour:
		var pos: Vector2 = Vector2(r.x * RPX, r.y * RPY) + tour[r]
		await _tp(pos)
		await _frames(30)
		await _shot_png("room_%d_%d" % [r.x, r.y])
		await _close_dialogue()
		gs.heal(99)

	# remove enemies for the hazard checks
	# (freed: room changes wake a paused enemy, and enemies now hunt Kiana down)
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()

	# ---- quicksand: stand in a pit -> swallowed, hurt, put back outside
	var qs: Node = main.area.get_node("Quicksand")
	var shape: CollisionShape2D = qs.get_child(qs.get_child_count() / 2) as CollisionShape2D
	await _tp(Vector2(RPX + 30, RPY + 150))
	gs.heal(99)
	var hp0: int = gs.health
	var pit: Vector2 = qs.to_global(shape.position)
	p.global_position = pit
	await _frames(20)
	_check(p.speed < 60.0, "quicksand slows Kiana (speed %.0f)" % p.speed)
	await _shot_png("quicksand_sinking")
	await _frames(150)
	_check(gs.health == hp0 - 2, "quicksand swallows Kiana for 1 heart (hp %d -> %d)" % [hp0, gs.health])
	await _close_dialogue()
	await _frames(10)
	_check(p.global_position.distance_to(pit) > 4.0, "Kiana is put back out of the pit")
	await _frames(5)
	# ---- heat: full sun in the Scorched Flats hurts, shade does not
	var heat: Node = main.area.get_node("Heat")
	await _tp(Vector2(2 * RPX + 200, 200))
	gs.heal(99)
	hp0 = gs.health
	await _frames(int(60 * 7.5))
	await _shot_png("heat_gauge")
	_check(gs.health < hp0, "standing in the sun hurts (hp %d -> %d)" % [hp0, gs.health])
	await _close_dialogue()
	var palm: Node2D
	for n in main.area.get_node("Entities").get_children():
		if n.name.begins_with("Palm") and n.global_position.x > 2 * RPX and n.global_position.y < RPY:
			palm = n
	_check(palm != null, "there is a palm in the Scorched Flats")
	if palm:
		await _tp(palm.global_position + Vector2(0, 8))
		gs.heal(99)
		hp0 = gs.health
		heat.heat = 0.9
		await _frames(60 * 4)
		_check(gs.health == hp0 and heat.heat < 0.2, "shade cools Kiana down (heat %.2f, hp %d -> %d)" % [heat.heat, hp0, gs.health])

	# ---- boar: lines up and charges
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(2)
	await _tp(Vector2(240, 130))
	gs.heal(99)
	var boar: Node2D = load("res://scenes/enemies/boar.tscn").instantiate()
	main.area.entities().add_child(boar)
	boar.global_position = p.global_position + Vector2(110, 0)
	await _frames(45)
	_check(boar.state == 2 or boar.state == 1, "boar sees Kiana in line and charges (state %d)" % boar.state)
	var bx: float = boar.global_position.x
	await _frames(12)
	await _shot_png("boar_charge")
	_check(bx - boar.global_position.x > 20.0, "boar charge moves fast (%.0f px in 12 frames)" % (bx - boar.global_position.x))
	await _frames(60)
	boar.queue_free()
	gs.heal(99)
	# ---- wolf: circles and lunges
	await _tp(Vector2(240, 400))
	var wolf: Node2D = load("res://scenes/enemies/wolf.tscn").instantiate()
	main.area.entities().add_child(wolf)
	wolf.global_position = p.global_position + Vector2(90, -30)
	var lunged := false
	for i in 300:
		await physics_frame
		if wolf.state == 3:
			lunged = true
		if i == 60:
			await _shot_png("wolf_prowl")
	_check(lunged, "wolf prowls and lunges")
	wolf.queue_free()
	gs.heal(99)

	# ---- temple: both eyes open the seal, then the warp leads inside
	var ents: Node = main.area.get_node("Entities")
	var temple: Node2D = ents.get_node("TempleEntrance")
	await _tp(temple.global_position + Vector2(0, 50))
	_check(not gs.get_flag(&"sunscar_temple_open"), "temple starts sealed")
	ents.get_node("SunEyeOasis").arrow_hit(null)
	await _frames(10)
	_check(not gs.get_flag(&"sunscar_temple_open"), "one eye is not enough")
	ents.get_node("SunEyeFlats").arrow_hit(null)
	await _frames(30)
	await _shot_png("temple_open")
	_check(gs.get_flag(&"sunscar_temple_open"), "both eyes open the temple")
	await _close_dialogue()
	await _frames(20)
	Input.action_press(&"move_up")
	await _frames(60)
	Input.action_release(&"move_up")
	await _frames(50)
	_check(main.area.area_name == "Sunscar Temple", "the doorway leads into the Sunscar Temple (%s)" % main.area.area_name)
	await _shot_png("temple_inside")

	if _fails.is_empty():
		print("DESERT TEST PASS")
	else:
		print("DESERT TEST FAIL: ", ", ".join(_fails))
	quit(0 if _fails.is_empty() else 1)
