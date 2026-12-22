extends SceneTree
## The Animation Inspector (scenes/ui/animation_inspector.gd): opened from the Arena menu with the
## pad, then every clip of Kiana and of every enemy in all eight directions, frame stepping,
## playback speeds, transitions and the weapon guide.
##   KIANA_MODE=arena xvfb-run godot --path game --fixed-fps 60 --script res://tools/animation_inspector_test.gd -- /tmp/inspector
## Prints "ANIMATION INSPECTOR TEST PASS" / "ANIMATION INSPECTOR TEST FAIL: ...".

## Everything the fight can play. A clip that loses its art shows up here.
const CORE := ["idle", "walk", "run", "dash", "attack", "sword slash_1", "sword slash_2", "sword slash_3",
		"charge", "spin", "sword spin", "shield", "shield_walk", "bow", "bow (new)", "hook", "hurt", "cast_queue", "cast_hold",
		"cast_charge", "cast_forward", "cast_area", "cast_raise", "imbue_sword", "imbue_bow"]
var out_dir := ""
var _fails: Array[String] = []
var main: Node
var tool: Node


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
		DirAccess.make_dir_recursive_absolute(out_dir)
	_run.call_deferred()


func _check(ok: bool, what: String) -> bool:
	print(("  ok   " if ok else "  FAIL ") + what)
	if not ok:
		_fails.append(what)
	return ok


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _shot(label: String) -> void:
	if out_dir == "" or DisplayServer.get_name() == "headless":
		return
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out_dir.path_join(label + ".png"))


func _pad(button: JoyButton) -> void:
	for down in [true, false]:
		var e := InputEventJoypadButton.new()
		e.button_index = button
		e.pressed = down
		Input.parse_input_event(e)
		await _frames(2)


func _show(clip: String) -> bool:
	var at: int = tool.actions.find(clip)
	if at >= 0:
		tool._pick(at)
	return at >= 0


func _run() -> void:
	change_scene_to_file("res://scenes/core/boot.tscn")
	for i in 240:
		main = get_first_node_in_group(&"main")
		if main and main.player and not main._busy:
			break
		await physics_frame
	await _frames(10)
	var menu := get_first_node_in_group(&"pause_menu")
	await _pad(JOY_BUTTON_BACK)
	for i in 3:
		await _pad(JOY_BUTTON_RIGHT_SHOULDER)
	await _pad(JOY_BUTTON_A)
	if not _check(menu._current_page == "inspector", "opens from the Animation tab"):
		quit(1)
		return
	tool = menu.arena_inspector
	_check(menu._pages["inspector"].size.y <= 266 and menu._pages["inspector"].size.x <= 476, "fits the screen (%s)" % menu._pages["inspector"].size)
	for i in tool.rows.size():
		_check(root.gui_get_focus_owner() == tool.rows[i], "row %d has the focus" % i)
		await _pad(JOY_BUTTON_DPAD_DOWN)
	await _pad(JOY_BUTTON_DPAD_DOWN)
	tool.rows[1].grab_focus()
	var clip: String = tool.current()
	await _pad(JOY_BUTTON_DPAD_RIGHT)
	_check(tool.current() != clip, "right picks the next clip")
	await _pad(JOY_BUTTON_DPAD_LEFT)
	_check(tool.current() == clip, "left goes back")

	# Kiana: each clip in each direction draws a frame.
	print("  Kiana's clips: ", ", ".join(tool.actions))
	for what in CORE:
		_check(tool.actions.has(what), "Kiana has '%s'" % what)
	tool.playing = false
	var drawn := 0
	var missing: Array[String] = []
	for who in load("res://scripts/objects/combat_trials.gd").PRACTICE.size() + 1:
		tool.subject = who
		tool._load_subject()
		if who > 0:
			_check(tool.actions.size() > 0, "%s: %s" % [tool.rows[0].value_text(), ", ".join(tool.actions)])
		for what in tool.actions:
			for d in 8:
				var name_: StringName = tool.clip_for(what, d)
				if name_ == &"" or tool._frames.get_frame_count(name_) == 0:
					missing.append("%s %s %d" % [tool.rows[0].value_text(), what, d])
					continue
				for f in tool._frames.get_frame_count(name_):
					if tool._frames.get_frame_texture(name_, f) == null:
						missing.append("%s %s frame %d" % [who, name_, f])
				drawn += 1
	_check(missing.is_empty(), "every clip has art in all eight directions (%d shown) %s" % [drawn, missing])
	tool.subject = 0
	tool._load_subject()

	var borrowed: Array[String] = []
	for what in tool.actions:
		var own := range(8).filter(func(d): return tool.is_authored(what, d)).size()
		if own < 8:
			borrowed.append("%s %d" % [what, own])
			_check(own >= 4 or what == "item_get", "%s has at least the four main directions" % what)
	print("  clips with fewer than eight drawn directions: ", ", ".join(borrowed))
	# Each facing asks for its own clip.
	for what in ["idle", "sword slash_1", "sword slash_2", "sword slash_3", "sword spin", "bow (new)", "cast_forward"]:
		_show(what)
		var names := {}
		for d in 8:
			names[tool.clip_for(what, d)] = true
		_check(names.size() == 8, "%s has eight clips of its own" % what)

	# Frame by frame, both ways, and round.
	_show("sword slash_1")
	tool.aim = 0
	tool.restart()
	var count: int = tool._count()
	for i in range(1, count):
		tool.step(1)
		_check(tool.frame == i, "sword frame %d" % (i + 1))
	tool.step(1)
	_check(tool.frame == 0, "and round to frame 1")
	tool.step(-1)
	_check(tool.frame == count - 1, "back to the last")
	_check(not tool.playing, "stepping pauses")
	var blades := {}
	for i in count:
		blades[tool.weapon(tool.clip_for("sword slash_1", 0), i)] = true
	_check(blades.size() > 2, "the weapon guide follows the blade (%d places)" % blades.size())

	# Speeds: the same clip takes four times as long at 25%.
	tool.playing = true
	_show("walk")
	var took := []
	for s in [3, 1]:
		tool.speed = s
		tool.restart()
		var n := 0
		while tool.frame < 2 and n < 400:
			await process_frame
			n += 1
		took.append(n)
	_check(absf(float(took[1]) / took[0] - 4.0) < 0.8, "25%% speed (%s frames)" % [took])

	# A transition plays the first clip, then the second, then repeats.
	tool.speed = 3
	_show("sword slash_1")
	tool.next_action = tool.actions.find("idle")
	tool.restart()
	var seen := []
	for i in 240:
		if seen.is_empty() or seen[-1] != tool.current():
			seen.append(tool.current())
		await process_frame
	_check(seen.size() >= 3 and seen.slice(0, 3) == ["sword slash_1", "idle", "sword slash_1"], "transition %s" % [seen])
	tool.playing = false
	tool.restart()
	for i in count:
		tool.step(1)
	_check(tool.current() == "idle" and tool.frame == 0, "stepping crosses it")
	tool.next_action = -1

	await _frames(2)
	await _shot("01_sword_east")
	tool.aim = tool.ALL
	_show("walk")
	await _shot("02_walk_all")
	for name_ in ["bow", "spin", "cast"]:
		if _show(name_):
			tool.frame = mini(3, tool._count() - 1)
			tool._refresh()
			await _shot("03_all_" + name_)
	tool.subject = 7
	tool._load_subject()
	tool.aim = 2
	tool._refresh()
	await _shot("04_enemy")
	# The fight underneath did not move, and nothing is left running.
	var hero: Node2D = main.player
	_check(hero.sprite.animation.begins_with("idle") and paused, "the live game is untouched")
	await _pad(JOY_BUTTON_B)
	_check(menu._current_page == "arena" and not tool.is_processing(), "B goes back and stops it")
	await _pad(JOY_BUTTON_START)
	_check(not paused, "back to the fight")
	if _fails.is_empty():
		print("ANIMATION INSPECTOR TEST PASS")
	else:
		print("ANIMATION INSPECTOR TEST FAIL: " + "; ".join(_fails))
	quit(0 if _fails.is_empty() else 1)
