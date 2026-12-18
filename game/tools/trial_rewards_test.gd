extends SceneTree
## Run headless at 60 fixed fps. Stage kills to isolate wave accounting from combat AI.
var failed := false
var trials: Node


func _initialize() -> void:
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	print("ok " if ok else "FAIL ", label)
	failed = failed or not ok


func _enter() -> void:
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(80)
	trials = current_scene.area.get_node("Trials")


func _clear_wave(index: int) -> void:
	trials.start_trial(index)
	await _frames(90)
	for e in get_nodes_in_group(&"trial_enemy"):
		e._die()
	await _frames(70)


func _run() -> void:
	var temp := DirAccess.create_temp("kiana-trials-")
	if temp == null:
		quit(1)
		return
	var sm := root.get_node("SaveManager")
	sm._save_dir = temp.get_current_dir()
	sm.autosave_enabled = false
	var gs := root.get_node("GameState")
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	await _enter()
	await _clear_wave(0)
	_check(get_nodes_in_group(&"heart_piece").size() == 1, "first win drops one piece")
	_check(sm.save_game(0), "save without collecting")
	gs.reset_run()
	_check(sm.load_game(0), "reload unclaimed reward")
	await _enter()
	_check(get_nodes_in_group(&"heart_piece").size() == 1, "unclaimed piece restored")
	await _clear_wave(0)
	_check(get_nodes_in_group(&"heart_piece").size() == 1, "retry cannot duplicate a live piece")
	var drop := get_first_node_in_group(&"heart_piece") as Node2D
	if drop:
		current_scene.player.global_position = drop.global_position
		await _frames(8)
		_check(gs.has_heart_piece(&"mossy_hollow"), "walk onto restored piece")
		await _frames(105)
		var popup := get_first_node_in_group(&"heart_piece_popup")
		_check(popup != null, "heart piece card displayed")
		if popup:
			popup.dismiss()
		await _frames(65)
		_check(not paused, "pickup releases input")
	await _enter()
	_check(get_nodes_in_group(&"heart_piece").is_empty(), "collected piece stays gone")
	await _clear_wave(7)
	var children := get_nodes_in_group(&"trial_enemy")
	_check(children.size() == 2 and trials.is_running() and not gs.get_flag(&"trial_8_won"),
			"Slime Girl split keeps the arena locked")
	for e in children:
		e._die()
	await _frames(75)
	_check(not trials.is_running() and gs.get_flag(&"trial_8_won"), "last slime clears trial")
	if not failed:
		print("TRIAL REWARDS TEST PASS")
	quit(1 if failed else 0)
