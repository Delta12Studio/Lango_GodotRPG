extends SceneTree
## Native gameplay captures. Run with a renderer, an isolated save folder and
## --fixed-fps 60 --script res://tools/mayhem_showcase.gd -- <absolute screenshot folder>
## Add --write-movie <absolute movie.avi> before --script for video with sound.


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or not args[0].is_absolute_path() or DisplayServer.get_name() == "headless":
		push_error("A renderer and an absolute output folder are required.")
		quit(1)
		return
	var folder := args[0]
	if DirAccess.make_dir_recursive_absolute(folder) != OK:
		quit(1)
		return
	root.get_node("SaveManager").autosave_enabled = false
	var state := root.get_node("GameState")
	state.reset_run()
	state.spawn_area = "res://scenes/levels/training_ground.tscn"
	state.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await scene_changed
	# Keep physical controllers from steering the demonstration.
	for action in InputMap.get_actions():
		for event in InputMap.action_get_events(action):
			if event is InputEventJoypadMotion or event is InputEventJoypadButton:
				InputMap.action_erase_event(action, event)
	var player = current_scene.player
	var arena := get_first_node_in_group(&"element_arena")
	player.global_position = Vector2(214, 142)
	player.facing = Vector2.RIGHT
	for spot in [Vector2(272, 142), Vector2(309, 104), Vector2(309, 180), Vector2(185, 89), Vector2(164, 174)]:
		arena.spawn_practice(0, spot, true)
	await _wait(80)
	for key in ["F", "FF", "FFF", "FFE", "III", "WWW", "LLL"]:
		var area: bool = key in ["III", "WWW", "LLL"]
		Input.action_press(&"element_hold")
		await _wait(3)
		for element in ElementSpells.elements_of(key):
			var action: StringName = player.elements.ACTIONS[element]
			Input.action_press(action)
			await _wait(3)
			Input.action_release(action)
			await _wait(6)
		if area:
			Input.action_press(&"element_area")
		await _wait(8)
		Input.action_release(&"element_area")
		if player.elements.queue_key() != key or player.elements.mode != int(area):
			push_error("Failed to queue " + key)
			quit(1)
			return
		Input.action_release(&"element_hold")
		for frame in 125:
			await physics_frame
			if frame in [9, 21, 33, 54]:
				await RenderingServer.frame_post_draw
				var path := folder.path_join("%s_%02d.png" % [key, frame])
				if root.get_texture().get_image().save_png(path) != OK:
					quit(1)
					return
		if not player.elements.queue.is_empty():
			push_error("Failed to release " + key)
			quit(1)
			return
	arena.clear_practice()
	await _wait(5)
	print("MAYHEM SHOWCASE COMPLETE")
	quit()


func _wait(frames: int) -> void:
	for i in frames:
		await physics_frame
