extends SceneTree
## Dev test for the shield, bow and bombs (headless or under xvfb for screenshots):
##   xvfb-run godot --path game --script res://tools/items_test.gd -- /tmp/items
## Prints "ITEMS TEST PASS" / "ITEMS TEST FAIL: ..." and saves shots when a display exists.

var out_dir := "/tmp/items"
var _fails: Array[String] = []
var _shot := 0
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


func _press(action: StringName, frames := 2) -> void:
	Input.action_press(action)
	await _frames(frames)
	Input.action_release(action)
	await _frames(1)


func _shot_png(name: String) -> void:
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


func _ent(name: String) -> Node:
	for n in main.area.get_node("Entities").get_children():
		if n.name.begins_with(name):
			return n
	return null


func _close_dialogue() -> void:
	for i in 8:
		var dm := root.get_node_or_null("DialogueManager")
		if not ((dm and dm.is_active()) or paused):
			return
		# the dialogue box reads input events, so send real ones
		var e := InputEventAction.new()
		e.action = &"interact"
		e.pressed = true
		Input.parse_input_event(e)
		await process_frame
		var r := InputEventAction.new()
		r.action = &"interact"
		Input.parse_input_event(r)
		await create_timer(0.2, true).timeout


## Teleport; waits out the room-slide (the player is locked while the camera slides).
func _tp(pos: Vector2) -> void:
	_player().global_position = pos
	await _frames(50)
	_player().global_position = pos
	await _frames(2)


func _face(dir: Vector2) -> void:
	var p := _player()
	p.facing4 = dir
	p.facing = dir


func _run() -> void:
	await _frames(40)
	main = get_first_node_in_group(&"main")
	var p := _player()
	# ---- shield chest
	print("SHIELD")
	await _tp(Vector2(360, 392))
	_face(Vector2.UP)
	await _frames(5)
	await _press(&"interact")
	await _frames(70)
	await _shot_png("shield_chest")
	await _close_dialogue()
	_check(gs.has_item(&"shield"), "shield chest gives the shield")
	# ---- block a slime from the front
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(2)
	var slime: Node2D = load("res://scenes/enemies/slime.tscn").instantiate()
	main.area.entities().add_child(slime)
	await _tp(Vector2(400, 440))
	_face(Vector2.RIGHT)
	slime.global_position = p.global_position + Vector2(16, 0)
	var hp0: int = gs.health
	Input.action_press(&"shield")
	await _frames(40)
	await _shot_png("shield_block")
	_check(p.is_shielding(), "holding shield puts Kiana in guard")
	_check(gs.health == hp0, "frontal slime contact is blocked (hp %d -> %d)" % [hp0, gs.health])
	Input.action_release(&"shield")
	await _frames(2)
	# hit from behind still hurts
	slime.global_position = p.global_position + Vector2(-8, 0)
	slime.set_physics_process(false)
	Input.action_press(&"shield")
	await _frames(45)
	Input.action_release(&"shield")
	_check(gs.health < hp0, "hit from behind is not blocked")
	slime.queue_free()
	gs.heal(99)
	await _frames(70)
	# ---- bow chest + arrow vs slime
	print("BOW")
	_check(_ent("BowChest") == null, "forest has no bow chest")
	await main.change_area("res://scenes/levels/dungeon.tscn", &"start", false)
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _tp(_ent("BowChest").global_position + Vector2(0, 20))
	_face(Vector2.UP)
	await _frames(5)
	await _press(&"interact")
	await _frames(70)
	await _close_dialogue()
	_check(gs.has_item(&"bow") and gs.item_count(&"arrows") == 15, "bow chest gives bow + 15 arrows (%d)" % gs.item_count(&"arrows"))
	_check(gs.equipped_item == &"bow", "bow is equipped")
	await main.change_area("res://scenes/levels/overworld.tscn", &"from_dungeon", false)
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(3)
	var s2: Node2D = load("res://scenes/enemies/slime.tscn").instantiate()
	main.area.entities().add_child(s2)
	await _tp(Vector2(150, 236))
	s2.global_position = Vector2(150 + 90, 236)
	s2.set_physics_process(false)
	_face(Vector2.RIGHT)
	var shp: int = s2.hp
	await _press(&"use_item")
	await _frames(12)
	await _shot_png("bow_shot")
	await _frames(30)
	_check(gs.item_count(&"arrows") == 14, "shooting uses one arrow")
	_check(not is_instance_valid(s2) or s2.hp < shp, "arrow hurts a slime 90 px away")
	if is_instance_valid(s2):
		s2.queue_free()
	# ---- eye target across the pond reveals the bomb chest
	print("EYE")
	var chest: Node2D = _ent("BombChest")
	_check(chest != null and not chest.visible, "bomb chest starts hidden")
	await _tp(Vector2(842, 372))
	_face(Vector2.UP)
	await _frames(40)
	await _press(&"use_item")
	await _frames(20)
	await _shot_png("arrow_over_pond")
	await _frames(40)
	await _shot_png("eye_hit")
	_check(gs.get_flag(&"eye_pond"), "arrow over the pond hits the stone eye")
	_check(chest != null and chest.visible, "eye reveals the bomb chest")
	await _tp(chest.global_position + Vector2(0, 18))
	_face(Vector2.UP)
	await _frames(5)
	await _press(&"interact")
	await _frames(70)
	await _close_dialogue()
	_check(gs.item_count(&"bomb") == 5, "bomb chest gives 5 bombs")
	# ---- bomb the cracked rock
	print("BOMB")
	gs.equip_item(&"bomb")
	await _tp(Vector2(720, 313))
	_face(Vector2.UP)
	await _frames(5)
	await _press(&"use_item")
	await _frames(20)
	await _shot_png("bomb_lit")
	await _frames(100)
	await _shot_png("bomb_boom")
	_check(gs.item_count(&"bomb") == 4, "placing a bomb uses one")
	_check(gs.get_flag(&"rock_east_pass"), "bomb breaks the cracked rock")
	await _tp(Vector2(918, 428))
	await _frames(20)
	for i in 50:
		Input.action_press(&"move_right")
		await physics_frame
	Input.action_release(&"move_right")
	await _frames(90)
	_check(main.area.area_name == "Willowbrook", "walking east enters Willowbrook (%s)" % main.area.area_name)
	if OS.get_cmdline_user_args().has("forest_only"):
		print("FOREST ITEMS TEST PASS" if _fails.is_empty() else "FOREST ITEMS TEST FAIL")
		quit(0 if _fails.is_empty() else 1)
		return
	# the village's east road leads on to the pass (tools/village_test.gd walks it)
	await main.change_area("res://scenes/levels/desert_pass.tscn", &"from_forest")
	await _frames(30)
	_check(main.area.area_name == "Dunegate Pass", "Dunegate Pass loads (%s)" % main.area.area_name)
	await _shot_png("dunegate")
	# ---- eye in the pass opens the nook shutter
	p = _player()
	await _tp(Vector2(250, 120))
	_face(Vector2.UP)
	await _frames(20)
	gs.equip_item(&"bow")
	await _press(&"use_item")
	await _frames(60)
	_check(gs.get_flag(&"eye_dunegate"), "Dunegate eye hit")
	var sh: Node = _ent("NookShutter")
	_check(sh != null and sh.is_open, "eye opens the nook shutter")
	await _shot_png("dunegate_open")
	# ---- save round trip
	var saved := JSON.stringify(gs.to_dict())
	gs.reset_run()
	gs.from_dict(JSON.parse_string(saved))
	_check(gs.has_item(&"shield") and gs.has_item(&"bow") and gs.item_count(&"bomb") == 4, "items survive a save round trip")
	if _fails.is_empty():
		print("ITEMS TEST PASS")
	else:
		print("ITEMS TEST FAIL: ", ", ".join(_fails))
	quit(0 if _fails.is_empty() else 1)
