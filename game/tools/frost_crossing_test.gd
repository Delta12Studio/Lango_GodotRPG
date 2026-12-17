extends SceneTree
## Isolated NW pond traversal. Optionally pass a screenshot directory after --.
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	print("FROST ", "ok " if ok else "FAIL ", label)
	failed = failed or not ok


func _capture(label: String) -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		return
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.resize(480, 270, Image.INTERPOLATE_NEAREST)
	img.save_png(args[0].path_join(label + ".png"))


func _run() -> void:
	var gs := root.get_node("GameState")
	gs.reset_run()
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(55)
	var main := current_scene
	var p: Node2D = main.player
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	p.position = Vector2(124, 190)
	main.area.begin(p, main.camera)
	var crossing: Node2D = main.area.get_node("Entities/FrostCrossing")
	await _frames(5)
	await _capture("frost_before")
	Input.action_press("move_up")
	await _frames(34)
	Input.action_release("move_up")
	await _frames(3)
	_check(p.position.y > 150, "water blocks walking")
	gs.equipped_spell = 2
	Input.action_press("magic")
	await _frames(3)
	Input.action_release("magic")
	await _frames(27)
	_check(crossing._ice.visible, "north cast at water opens the bridge")
	await _capture("frost_open")
	Input.action_press("move_up")
	await _frames(32)
	Input.action_release("move_up")
	await _frames(310)
	_check(gs.is_secret_found(&"frost_isle") and gs.mana_capacity() == 70, "isle grants ten maximum mana")
	_check(crossing._ice.visible, "thaw waits for return")
	Input.action_press("move_down")
	await _frames(54)
	Input.action_release("move_down")
	await _frames(4)
	_check(p.position.y > 175 and not crossing._ice.visible, "walk ashore and restore water")
	gs.give_item(&"bow")
	gs.give_item(&"arrows", 2)
	gs.equip_item(&"bow")
	Input.action_press("move_up")
	await _frames(2)
	Input.action_release("move_up")
	Input.action_press("use_item")
	await _frames(3)
	Input.action_release("use_item")
	await _frames(62)
	_check(gs.get_flag(&"eye_archer_cache"), "arrow still reaches the far eye")
	if not failed:
		print("FROST TEST PASS")
	quit(1 if failed else 0)
