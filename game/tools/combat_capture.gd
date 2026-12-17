extends SceneTree
## Dev tool: records a short clip of an arena trial for the PR and the playtest notes.
## A simple bot fights: it raises the shield as a white attack arrives (perfect parry),
## rolls sideways out of red ones, and punishes staggered enemies with the combo.
##   xvfb-run -a godot --path game --fixed-fps 60 --script res://tools/combat_capture.gd -- out_dir [trial] [seconds]
## Writes out_dir/frame_0000.png ... (every 2nd frame, 480x270). Encode with ffmpeg -framerate 30.

var gs: Node
var main: Node
var player: Node2D
var out_dir := "/tmp/combat_clip"
var trial := 2
var seconds := 14.0
var _shield_hold := 0
var _cool := 0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	if args.size() > 1:
		trial = int(args[1])
	if args.size() > 2:
		seconds = float(args[2])
	DirAccess.make_dir_recursive_absolute(out_dir)
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _run() -> void:
	gs = root.get_node("GameState")
	var sm := root.get_node("SaveManager")
	sm.autosave_enabled = false
	sm.current_slot = -1
	gs.reset_run()
	gs.give_item(&"shield")
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(80)
	main = get_first_node_in_group(&"main")
	player = get_first_node_in_group(&"player")
	player.global_position += Vector2(0, -70)
	await _frames(10)
	main.area.get_node("Trials").start_trial(trial)
	var shot := 0
	var total := int(seconds * 60.0)
	for f in total:
		_bot()
		await physics_frame
		if f % 2 == 0:
			await RenderingServer.frame_post_draw
			var img := root.get_texture().get_image()
			img.resize(480, 270, Image.INTERPOLATE_NEAREST)
			img.save_png(out_dir.path_join("frame_%04d.png" % shot))
			shot += 1
		if not main.area.get_node("Trials").is_running() and f > 120:
			# a little after the win, then stop
			for g in 50:
				await physics_frame
				if g % 2 == 0:
					await RenderingServer.frame_post_draw
					var im := root.get_texture().get_image()
					im.resize(480, 270, Image.INTERPOLATE_NEAREST)
					im.save_png(out_dir.path_join("frame_%04d.png" % shot))
					shot += 1
			break
	print("CAPTURE frames=", shot, " parries=", player.parries, " perfect_dodges=", player.perfect_dodges,
			" counters=", player.counters, " hp=", gs.health, "/", gs.max_health)
	quit(0)


func _release_all() -> void:
	for a in [&"attack", &"dash", &"move_left", &"move_right", &"move_up", &"move_down"]:
		Input.action_release(a)


func _face(v: Vector2) -> void:
	var c := Vector2(signf(v.x), 0) if absf(v.x) > absf(v.y) else Vector2(0, signf(v.y))
	player.facing4 = c
	player.facing = c


func _move(dir: Vector2) -> void:
	for a in [&"move_left", &"move_right", &"move_up", &"move_down"]:
		Input.action_release(a)
	if dir.x > 0.3: Input.action_press(&"move_right")
	if dir.x < -0.3: Input.action_press(&"move_left")
	if dir.y > 0.3: Input.action_press(&"move_down")
	if dir.y < -0.3: Input.action_press(&"move_up")


func _bot() -> void:
	gs.heal(1)   # keep the clip going; the bot is not a player
	_release_all()
	_cool -= 1
	var foes := get_nodes_in_group(&"trial_enemy").filter(func(e): return is_instance_valid(e) and e.hp > 0)
	if foes.is_empty():
		Input.action_release(&"shield")
		return
	foes.sort_custom(func(a, b): return a.global_position.distance_to(player.global_position) < b.global_position.distance_to(player.global_position))
	var near: Node2D = foes[0]
	var to: Vector2 = near.global_position - player.global_position
	var d := to.length()
	# defence: an attack is arriving
	for e in foes:
		var dist: float = e.global_position.distance_to(player.global_position)
		if e.contact.active and dist < 46.0:
			if e.contact.unblockable:
				if player.state == player.State.MOVE and _cool <= 0:
					_face(e.global_position - player.global_position)
					var side: Vector2 = (e.global_position - player.global_position).orthogonal().normalized()
					_move(side)
					Input.action_press(&"dash")
					_cool = 30
				return
			if _shield_hold <= 0 and player.state == player.State.MOVE:
				_face(e.global_position - player.global_position)
				_shield_hold = 16
	if _shield_hold > 0:
		_shield_hold -= 1
		Input.action_press(&"shield")
		return
	Input.action_release(&"shield")
	# offence: punish an opening
	var open: bool = near.staggered > 0.0 or near._stun > 0.0 or (near.has_method(&"is_flipped") and near.is_flipped())
	if near.get(&"state") != null and String(near.get_script().resource_path).ends_with("slime.gd") and near.state == 4:
		open = true
	if open or (d < 30.0 and not near.contact.active and near._tele == null):
		_face(to)
		if d > 26.0:
			_move(to.normalized())
		elif _cool <= 0 or player.state == player.State.ATTACK:
			Input.action_press(&"attack")
			_cool = 6
		return
	# spacing: keep about 44 px, facing the nearest
	if d > 60.0:
		_move(to.normalized())
	elif d < 34.0:
		_move(-to.normalized())
	_face(to)
