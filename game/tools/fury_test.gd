extends SceneTree
## Test for the monster folk adapted from fury-survivors (scenes/enemies/fury/).
## Runs each monster sparring trial (7-18) in the training ground with a simple bot,
## Kiana kept alive, and checks:
##   - every foe has idle/move/windup/attack/hit/death in all four directions
##   - every melee hit window (Contact on) and every bolt comes after a wind-up pulse
##     (white or red flash) that started at most 1.6 s earlier
##   - the trial can be cleared (all foes dead) within the time limit
##   - bosses show their health bar
##   xvfb-run -a godot --path game --fixed-fps 60 --script res://tools/fury_test.gd -- [first] [last] [shots_dir]
## Prints FURY TEST PASS or the failures.

var gs: Node
var main: Node
var player: Node2D
var _shield_hold := 0
var _cool := 0
var _passive := false
var fails: Array[String] = []
var shots := ""
const DIRS := ["south", "east", "north", "west"]
const ACTS := ["idle", "move", "windup", "attack", "hit", "death"]


func _initialize() -> void:
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check_frames(e: Node) -> void:
	var sf: SpriteFrames = e.sprite.sprite_frames
	for a in ACTS:
		for d in DIRS:
			if not sf.has_animation(StringName("%s_%s" % [a, d])):
				fails.append("%s: no %s_%s" % [e.name, a, d])


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var first := int(args[0]) if args.size() > 0 else 7
	var last := int(args[1]) if args.size() > 1 else 18
	shots = args[2] if args.size() > 2 else ""
	if shots != "":
		DirAccess.make_dir_recursive_absolute(shots)
	gs = root.get_node("GameState")
	var sm := root.get_node("SaveManager")
	sm.autosave_enabled = false
	sm.current_slot = -1
	for t in range(first, last + 1):
		await _trial(t)
	if fails.is_empty():
		print("FURY TEST PASS")
	else:
		for f in fails:
			print("FAIL ", f)
		print("FURY TEST FAIL (%d)" % fails.size())
	quit(0 if fails.is_empty() else 1)


func _trial(number: int) -> void:
	gs.reset_run()
	if not load("res://scripts/systems/game_mode.gd").is_arena():
		gs.give_item(&"shield")
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(80)
	main = get_first_node_in_group(&"main")
	player = get_first_node_in_group(&"player")
	player.global_position += Vector2(0, -70)
	await _frames(10)
	var trials = main.area.get_node("Trials")
	var tname: String = trials.TRIALS[number - 1].name
	if player.arsenal:
		await _conjure()
		if player.arsenal.weapon != "F":
			fails.append("%s: could not summon the greatsword" % tname)
	trials.start_trial(number - 1)
	await _frames(90)
	var foes := get_nodes_in_group(&"trial_enemy")
	if foes.is_empty():
		fails.append("%s: nothing spawned" % tname)
		return
	_check_frames(foes[0])
	var boss: bool = foes[0].has_signal(&"defeated")
	if boss and not is_instance_valid(trials._bar):
		fails.append("%s: no boss bar" % tname)
	var last_tell := {}      # foe id -> msec of the last wind-up pulse
	var was_on := {}
	var bolts_seen := {}
	var strikes := 0
	var limit := (90 if boss else 45) * 60
	var shot_at := [240, 600]
	for f in limit:
		# the first 6 s the bot only defends, so every foe gets to show its attacks;
		# after 60 s a boss is worn down to 2 HP so the death path is tested too
		_passive = f < 360
		if boss and f == 3600:
			for e in foes:
				if is_instance_valid(e) and e.hp > 2:
					e.hp = 2
		_bot()
		await physics_frame
		var now := Time.get_ticks_msec()
		for e in get_nodes_in_group(&"enemies"):
			if not is_instance_valid(e) or not e.has_method(&"begin_windup"):
				continue
			var id: int = e.get_instance_id()
			if e._tele != null and e._tele.is_valid():
				last_tell[id] = now
			var on := false
			for c in e.get_children():
				if c is Hitbox and c.active:
					on = true
			if on and not was_on.get(id, false):
				strikes += 1
				if now - int(last_tell.get(id, -100000)) > 1600 * (1 if Engine.time_scale >= 1.0 else 3):
					fails.append("%s: %s struck without a wind-up" % [tname, e.name])
			was_on[id] = on
		for b in get_nodes_in_group(&"room_entity"):
			if b.has_method(&"reflect") and b.get(&"reflect_damage") != null and not bolts_seen.has(b.get_instance_id()):
				bolts_seen[b.get_instance_id()] = true
				strikes += 1
		if shots != "" and f in shot_at:
			await RenderingServer.frame_post_draw
			var img := root.get_texture().get_image()
			img.resize(480, 270, Image.INTERPOLATE_NEAREST)
			img.save_png(shots.path_join("%02d_%s_%d.png" % [number, tname.to_snake_case(), f]))
		if not trials.is_running():
			break
	if trials.is_running():
		fails.append("%s: not cleared in %d s" % [tname, limit / 60])
	if strikes == 0:
		fails.append("%s: never attacked" % tname)
	if player.arsenal and player.arsenal.strikes == 0:
		fails.append("%s: no conjured weapon strikes" % tname)
	print("trial %d %s: attacks=%d cleared=%s parries=%d dodges=%d" % [number, tname, strikes,
			str(not trials.is_running()), player.parries, player.perfect_dodges])


func _conjure() -> void:
	# Run the actual queue and Imbue inputs before the first wave.
	_release_all()
	Input.action_press(&"element_hold")
	await _frames(3)
	for action in [&"element_fire", &"element_imbue"]:
		Input.action_press(action)
		await _frames(2)
		Input.action_release(action)
		await _frames(2)
	Input.action_release(&"element_hold")
	await _frames(16)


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
			if player.arsenal or e.contact.unblockable:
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
	if _passive:
		_face(to)
		# Let short-range enemies commit to their wind-up. The new
		# greatsword can otherwise finish them from outside grab range.
		if d < (25.0 if player.arsenal else 40.0):
			_move(-to.normalized())
		elif player.arsenal and d > 85.0:
			_move(to.normalized())
		return
	if player.arsenal:
		# Close to just inside the first cleave. Tap on recovery to chain
		# without accidentally holding through to the charged stance.
		if d > 42.0:
			_move(to.normalized())
		elif _cool <= 0 and (player.state == player.State.MOVE or (
				player.state == player.State.ATTACK and player.arsenal.progress >= 0.68)):
			_move(to.normalized())
			Input.action_press(&"attack")
			_cool = 6
		return
	# offence: punish an opening
	var open: bool = near.staggered > 0.0 or near._stun > 0.0 or (near.has_method(&"is_flipped") and near.is_flipped())
	if near.get(&"state") != null and String(near.get_script().resource_path).ends_with("slime.gd") and near.state == 4:
		open = true
	if open or (d < 34.0 and not near.contact.active):
		_face(to)
		if d > 26.0:
			_move(to.normalized())
		elif _cool <= 0 or player.state == player.State.ATTACK:
			Input.action_press(&"attack")
			_cool = 6
		return
	# spacing: keep about 44 px, facing the nearest
	if d > 30.0:
		_move(to.normalized())
	elif d < 34.0:
		_move(-to.normalized())
	_face(to)
