extends SceneTree
## Run with --fixed-fps 60. Pass a capture folder after -- when using a renderer.
const SHRINE := "res://scenes/levels/dungeon.tscn"
var gs: Node
var sm: Node
var p: Node2D
var room: Node
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _frames(count: int) -> void:
	for i in count:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	print("  ok   " if ok else "  FAIL ", label)
	failed = failed or not ok


func _open_shrine() -> void:
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(55)
	p = current_scene.player
	room = current_scene.area.entities()
	# Isolate collision and puzzle logic from random bat movement.
	for enemy in get_nodes_in_group("enemies"):
		enemy.queue_free()
	await _frames(2)


func _capture(label: String) -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		return
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.resize(480, 270, Image.INTERPOLATE_NEAREST)
	img.save_png(args[0].path_join(label + ".png"))


func _stand(pos: Vector2, dir := Vector2.UP) -> void:
	p.position = pos
	await _frames(45)
	p.position = pos
	p.facing = dir
	p.facing4 = dir
	await _frames(4)


func _press(action: StringName, frames := 2) -> void:
	Input.action_press(action)
	await _frames(frames)
	Input.action_release(action)
	await _frames(2)


func _dismiss() -> void:
	var dm := root.get_node("DialogueManager")
	for i in 32:
		if not paused and not dm.is_active():
			return
		if dm.is_active():
			dm.advance()
		await _frames(8)


func _interact() -> void:
	await _press("interact")
	await _frames(80)
	await _dismiss()


func _shot(pos: Vector2, dir := Vector2.UP) -> void:
	await _stand(pos, dir)
	await _press("use_item")
	await _frames(42)
	await _dismiss()


func _run() -> void:
	gs = root.get_node("GameState")
	sm = root.get_node("SaveManager")
	sm._save_dir = "user://shrine_test_%d" % Time.get_ticks_usec()
	DirAccess.make_dir_recursive_absolute(sm._save_dir)
	gs.reset_run()
	gs.spawn_area = SHRINE
	gs.spawn_point = &"start"
	await _open_shrine()
	await _capture("shrine_start")
	await _press("move_left", 62)
	await _press("move_up", 3)
	await _interact()
	_check(gs.has_item("bow") and gs.item_count("arrows") == 15, "entrance chest gives bow and arrows")
	await _press("move_left", 24)
	await _press("move_up", 56)
	await _press("move_left", 155)
	_check(current_scene.area.current_room == Vector2i(0, 2), "west chamber accessible before locked door")
	await _shot(Vector2(224, 730))
	_check(not room.get_node("KeyEye").visible and not room.get_node("KeyChest").visible, "early shot cannot reveal key")
	var block: Node2D = room.get_node("PushBlock")
	await _stand(Vector2(162, 706), Vector2.RIGHT)
	await _press("move_right", 42)
	await _frames(18)
	_check(block.position.x > 192, "player pushes stone off course")
	await _stand(Vector2(394, 662))
	await _interact()
	_check(block.position == Vector2(192, 704), "inscription restores misplaced stone")
	for dir: Vector2 in [Vector2.LEFT, Vector2.UP]:
		await _stand(block.position - 30 * dir + Vector2.DOWN * 3, dir)
		var action := "move_left" if dir == Vector2.LEFT else "move_up"
		var goal := block.position + dir * (96 if dir == Vector2.LEFT else 80)
		Input.action_press(action)
		for i in 320:
			await physics_frame
			if block.position.is_equal_approx(goal):
				break
		Input.action_release(action)
		await _frames(20)
		_check(block.position.is_equal_approx(goal), "push stone to " + str(goal))
	_check(room.get_node("KeyEye").visible and not room.get_node("KeyChest").visible, "weighted plate raises eye")
	await _frames(28)
	await _capture("shrine_west")
	await _shot(Vector2(224, 730))
	_check(room.get_node("KeyChest").visible, "arrow reveals key chest")
	await _stand(Vector2(296, 658))
	await _interact()
	_check(gs.keys == 1, "key collected")
	await _stand(Vector2(712, 622))
	await _press("move_up", 106)
	_check(current_scene.area.current_room == Vector2i(1, 1) and gs.keys == 0, "walk through locked door to hall")
	gs.consume_item("arrows", gs.item_count("arrows"))
	await _stand(Vector2(756, 496))
	await _interact()
	_check(gs.item_count("arrows") == 3, "empty quiver can refill")
	await _shot(Vector2(624, 482))
	_check(not room.get_node("HallEyeWest").triggered, "statue blocks straight shot")
	await _shot(Vector2(712, 350), Vector2.LEFT)
	_check(room.get_node("HallBrazier4").lit and not room.get_node("SanctumDoor").is_open, "west eye lights east fire only")
	await _capture("shrine_hall")
	_check(sm.save_game(0) and sm.load_game(0), "save and reload halfway")
	await _open_shrine()
	_check(room.get_node("BowChest").opened and gs.item_count("arrows") == 1, "old bow flag preserves loot and ammo")
	_check(room.get_node("LockedDoor").is_open and room.get_node("HallBrazier4").lit, "key door and flame persist")
	await _shot(Vector2(712, 350), Vector2.RIGHT)
	_check(room.get_node("HallBrazier3").lit and room.get_node("SanctumDoor").is_open, "east eye opens sanctum")
	await _stand(Vector2(712, 746), Vector2.DOWN)
	await _press("move_down", 40)
	await _frames(55)
	_check(current_scene.area.scene_file_path.ends_with("overworld.tscn") and gs.has_item("bow"), "return to forest with bow")
	if not failed:
		print("SHRINE BOW TEST PASS")
	quit(1 if failed else 0)
