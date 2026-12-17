extends SceneTree
## Walk the new village-first route. Room changes use the normal camera and warps.
var gs: Node
var hero: Node2D
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	print("WOODS ", "ok " if ok else "FAIL ", label, " at ", hero.position)
	failed = failed or not ok


func _capture(label: String) -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		return
	# Capture a visible frame during the damage immunity blink.
	for i in 8:
		await RenderingServer.frame_post_draw
		if hero.sprite.visible:
			break
	var img := root.get_texture().get_image()
	img.resize(480, 270, Image.INTERPOLATE_NEAREST)
	img.save_png(args[0].path_join(label + ".png"))


func _walk(dir: Vector2, dest: int) -> void:
	var axis := 0 if dir.x else 1
	var action: String = {Vector2.UP:"move_up", Vector2.DOWN:"move_down",
		Vector2.RIGHT:"move_right", Vector2.LEFT:"move_left"}[dir]
	Input.action_press(action)
	for i in 430:
		await physics_frame
		if (hero.position[axis] - dest) * dir[axis] >= 0:
			break
	Input.action_release(action)
	await _frames(3)
	_check(absf(hero.position[axis] - dest) < 3, "walk to %d" % dest)


func _press(action: String) -> void:
	Input.action_press(action)
	await _frames(3)
	Input.action_release(action)
	await _frames(5)


func _close() -> void:
	var dm := root.get_node("DialogueManager")
	for i in 36:
		if dm.is_active():
			dm.advance()
		if not paused and not dm.is_active():
			return
		await _frames(8)


func _run() -> void:
	gs = root.get_node("GameState")
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/village.tscn"
	gs.spawn_point = &"from_forest"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(60)
	hero = current_scene.player
	await _capture("living_practice")
	Input.action_press("move_left")
	await _frames(30)
	Input.action_release("move_left")
	await _frames(55)
	_check(current_scene.area.area_name == "Sunleaf Woods", "leave Willowbrook")
	await _capture("living_camp")
	# Separate navigation checks from combat RNG without changing world geometry.
	hero.hurtbox.set_invulnerable(90)
	await _walk(Vector2.LEFT, 360)
	await _walk(Vector2.UP, 392)
	await _press("interact")
	await _close()
	_check(gs.has_item("shield") and not gs.has_item("bow"), "shield first")
	await _walk(Vector2.RIGHT, 404)
	await _walk(Vector2.UP, 390)
	await _capture("living_crossroads")
	gs.equipped_spell = 3
	await _press("magic")
	await _press("interact")
	_check(gs.is_secret_found("guardian_echo"), "radiance reveals the oath")
	await _close()
	await _walk(Vector2.LEFT, 300)
	await _walk(Vector2.UP, 150)
	await _capture("living_pond")
	await _walk(Vector2.RIGHT, 720)
	_check(not gs.get_flag("rock_east_pass") and not gs.has_item("bow") and not gs.has_item("bomb"), "no gear gate")
	await _capture("living_shrine")
	await _walk(Vector2.LEFT, 662)
	gs.equipped_spell = 1
	await _press("move_up")
	await _press("magic")
	await _frames(185)
	_check(gs.get_flag("sunleaf_flame_west") and not gs.is_secret_found("shrine_embers"), "first flame")
	await _walk(Vector2.RIGHT, 778)
	await _press("move_up")
	await _press("magic")
	await _frames(185)
	_check(gs.is_secret_found("shrine_embers") and gs.mana_capacity() == 70, "second flame")
	await _walk(Vector2.LEFT, 720)
	Input.action_press("move_up")
	await _frames(46)
	Input.action_release("move_up")
	await _frames(65)
	_check(current_scene.area.scene_file_path.ends_with("dungeon.tscn"), "walk into shrine")
	if not failed:
		print("WOODS TEST PASS")
	quit(1 if failed else 0)
