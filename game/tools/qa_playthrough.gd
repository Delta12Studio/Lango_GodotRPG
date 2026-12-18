extends SceneTree
## QA smoke playthrough, driven only by real key and gamepad events (Input.parse_input_event),
## the way a player would. Used by the qa-tester agent (.claude/agents/qa-tester.md).
##   xvfb-run -a godot --path game --fixed-fps 60 --audio-driver Dummy --script res://tools/qa_playthrough.gd -- <out_dir>
## Run it with an empty HOME so the save slots are fresh (tools/qa/run_suites.py does this).
## Route: title (keyboard + pad) -> New Game -> Kiana's home -> village -> screen changes ->
## dialogue -> pause menu pages (keyboard + pad) -> world map (M + Back) -> training ground fight
## (keyboard + pad) -> shield, bow, bombs, Sunhook, magic, item cycling -> Save -> Title -> Continue
## -> state compare. Every step saves <out_dir>/NN_<step>.png at 480x270, and the key screens also
## at the window sizes 640x360 and 1280x720 (integer scaling, letterboxed, as the player sees them).
## Prints "QA STEP ok|FAIL ...", "QA NOTE ..." and finally QA PLAYTHROUGH PASS or FAIL.

const MAIN := "res://scenes/core/main.tscn"
const LEVELS := "res://scenes/levels/"
const ACTIONS := [&"move_up", &"move_down", &"move_left", &"move_right", &"attack", &"dash", &"run",
		&"interact", &"pause", &"use_item", &"item_cycle", &"magic", &"shield", &"world_map"]

var out_dir := ""
var gs: Node
var sm: Node
var dm: Node
var main: Node
var player: Node2D
var failed: Array = []
var shot_n := 0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
		DirAccess.make_dir_recursive_absolute(out_dir)
	_run.call_deferred()


# ------------------------------------------------------------------ helpers

func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, label: String) -> bool:
	print("QA STEP ", "ok   " if ok else "FAIL ", label)
	if not ok:
		failed.append(label)
	return ok


func _note(text: String) -> void:
	print("QA NOTE ", text)


func _shot(label: String, window_sizes := false) -> void:
	shot_n += 1
	if out_dir == "" or DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.resize(480, 270, Image.INTERPOLATE_NEAREST)
	var base := out_dir.path_join("%02d_%s" % [shot_n, label])
	img.save_png(base + ".png")
	if window_sizes:
		for size in [Vector2i(640, 360), Vector2i(1280, 720)]:
			# stretch mode viewport + integer scaling: largest whole factor that fits, centred.
			var k: int = maxi(1, mini(size.x / 480, size.y / 270))
			var scaled := img.duplicate() as Image
			scaled.resize(480 * k, 270 * k, Image.INTERPOLATE_NEAREST)
			var canvas := Image.create(size.x, size.y, false, scaled.get_format())
			canvas.fill(Color.BLACK)
			canvas.blit_rect(scaled, Rect2i(Vector2i.ZERO, scaled.get_size()),
					(size - scaled.get_size()) / 2)
			canvas.save_png("%s_%dx%d.png" % [base, size.x, size.y])


func _key(code: Key, pressed: bool) -> void:
	var e := InputEventKey.new()
	e.keycode = code
	e.physical_keycode = code
	e.pressed = pressed
	Input.parse_input_event(e)


func _joy(button: JoyButton, pressed: bool) -> void:
	var e := InputEventJoypadButton.new()
	e.device = 0
	e.button_index = button
	e.pressed = pressed
	Input.parse_input_event(e)


func _tap_key(code: Key, hold := 2) -> void:
	_key(code, true)
	await _frames(hold)
	_key(code, false)
	await _frames(4)


func _tap_joy(button: JoyButton, hold := 2) -> void:
	_joy(button, true)
	await _frames(hold)
	_joy(button, false)
	await _frames(4)


func _release_all() -> void:
	for k in [KEY_W, KEY_A, KEY_S, KEY_D, KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT, KEY_J, KEY_K,
			KEY_SHIFT, KEY_E, KEY_ESCAPE, KEY_L, KEY_TAB, KEY_F, KEY_U, KEY_M, KEY_ENTER]:
		_key(k, false)
	for b in [JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_X, JOY_BUTTON_Y, JOY_BUTTON_START, JOY_BUTTON_BACK,
			JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_LEFT_SHOULDER, JOY_BUTTON_RIGHT_SHOULDER]:
		_joy(b, false)


## Nothing may stay held after every key and button is up.
func _no_stuck_input(label: String) -> bool:
	_release_all()
	await _frames(6)
	var held: Array = []
	for a in ACTIONS:
		if InputMap.has_action(a) and Input.is_action_pressed(a):
			held.append(a)
	var calm := true
	if is_instance_valid(player):
		await _frames(20)
		calm = player.state == player.State.MOVE and player.velocity.length() < 1.0
	return _check(held.is_empty() and calm, "%s: no stuck input (held=%s, state=%s)" % [label, held,
			player.State.keys()[player.state] if is_instance_valid(player) else "-"])


func _focused() -> Control:
	return root.gui_get_focus_owner()


func _focus_text() -> String:
	var f := _focused()
	return (f as Button).text if f is Button else ""


## Move focus with the d-pad (or arrow keys) until the focused button's text starts with `text`.
func _focus_button(text: String, pad: bool) -> bool:
	for i in 10:
		if _focus_text().begins_with(text):
			return true
		if pad:
			await _tap_joy(JOY_BUTTON_DPAD_DOWN)
		else:
			await _tap_key(KEY_DOWN)
	return _focus_text().begins_with(text)


func _wait_main(level: String, frames := 240) -> bool:
	for i in frames:
		main = get_first_node_in_group(&"main")
		if main and is_instance_valid(main.area) and not main._busy \
				and main.area.scene_file_path == LEVELS + level + ".tscn":
			player = main.player
			await _frames(10)
			return true
		await physics_frame
	return false


func _in_level(level: String) -> bool:
	return is_instance_valid(main) and is_instance_valid(main.area) \
			and main.area.scene_file_path == LEVELS + level + ".tscn"


## Hold a direction key until the axis reaches `goal`, a room changes or time runs out.
func _walk(axis: int, goal: float, max_frames := 420) -> bool:
	var sign_dir := signf(goal - player.global_position[axis])
	if absf(goal - player.global_position[axis]) < 1.5:
		return true
	var key: Key = KEY_D if sign_dir > 0 else KEY_A
	if axis == 1:
		key = KEY_S if sign_dir > 0 else KEY_W
	_key(key, true)
	for i in max_frames:
		await physics_frame
		if (goal - player.global_position[axis]) * sign_dir <= 0.9 or main._busy:
			break
	_key(key, false)
	await _frames(3)
	return absf(goal - player.global_position[axis]) < 3.0


func _dump_state() -> Dictionary:
	var d: Dictionary = gs.to_dict().duplicate(true)   # to_dict() shares the live flags/items/quests
	d.erase("play_time")
	return d


# ------------------------------------------------------------------ route

func _run() -> void:
	gs = root.get_node("GameState")
	sm = root.get_node("SaveManager")
	dm = root.get_node("DialogueManager")
	for i in sm.SLOT_COUNT:
		if sm.has_slot_data(i):
			_note("save slot %d already has data: run with an empty HOME" % i)
	await _title_and_new_game()
	if is_instance_valid(player):
		await _home_and_village()
		await _dialogue()
		await _pause_menu()
		await _world_map()
		await _fight()
		await _items()
		await _save_quit_load()
	print("QA SCREENSHOTS ", shot_n, " in ", out_dir)
	print("QA PLAYTHROUGH ", "PASS" if failed.is_empty() else "FAIL: " + ", ".join(failed))
	quit(0 if failed.is_empty() else 1)


func _title_and_new_game() -> void:
	change_scene_to_file("res://scenes/ui/title_screen.tscn")
	await _frames(60)
	await _shot("title", true)
	var title := current_scene
	_check(_focus_text() == "New Game", "title: fresh profile focuses New Game (focus=%s)" % _focus_text())
	# Keyboard: Down to Controls, Enter opens it, Esc goes back.
	if await _focus_button("Controls", false):
		await _tap_key(KEY_ENTER)
		await _frames(10)
		_check(title._controls_panel.visible, "title: Enter opens Controls")
		await _shot("title_controls", true)
		await _tap_key(KEY_ESCAPE)
		await _frames(10)
		_check(title._menu.visible and not title._controls_panel.visible, "title: Esc closes Controls")
	else:
		_check(false, "title: arrow keys reach Controls")
	# Pad: D-pad to Controls, A opens, B back.
	if await _focus_button("Controls", true):
		await _tap_joy(JOY_BUTTON_A)
		await _frames(10)
		_check(title._controls_panel.visible, "title: pad A opens Controls")
		await _tap_joy(JOY_BUTTON_B)
		await _frames(10)
		_check(title._menu.visible, "title: pad B closes Controls")
	else:
		_check(false, "title: d-pad reaches Controls")
	# Pad: New Game -> File 1.
	await _focus_button("New Game", true)
	await _tap_joy(JOY_BUTTON_A)
	await _frames(10)
	_check(title._slots_panel.visible, "title: pad A on New Game opens the file picker")
	await _shot("file_select", true)
	await _tap_joy(JOY_BUTTON_B)
	await _frames(6)
	_check(title._menu.visible, "file picker: pad B goes back")
	await _focus_button("New Game", false)
	await _tap_key(KEY_ENTER)
	await _frames(8)
	await _tap_key(KEY_ENTER)   # File 1 (empty)
	_check(await _wait_main("kiana_home", 300), "New Game starts in Kiana's home")
	if is_instance_valid(player):
		await _frames(30)
		await _shot("new_game_home", true)
		await _no_stuck_input("after New Game")


func _home_and_village() -> void:
	# Out of the cottage: centre on the door, walk south.
	await _walk(0, 240)
	_key(KEY_S, true)
	for i in 200:
		await physics_frame
		if main._busy or _in_level("village"):
			break
	_key(KEY_S, false)
	_check(await _wait_main("village"), "walk out of Kiana's home into Willowbrook")
	await _shot("village", true)
	# Walk between screens: try each direction until the room changes, then come back.
	var start_room: Vector2i = main.area.current_room
	var moved := false
	for pair in [[KEY_D, KEY_A], [KEY_S, KEY_W], [KEY_A, KEY_D], [KEY_W, KEY_S]]:
		var from_pos: Vector2 = player.global_position
		await _push_toward(pair[0], func(): return main.area.current_room != start_room or main._busy)
		await _frames(60)
		if not _in_level("village"):
			_note("walking %s left Willowbrook for %s" % [OS.get_keycode_string(pair[0]), main.area.scene_file_path])
			await _wait_main(main.area.scene_file_path.get_file().get_basename())
			await _shot("left_village")
			moved = true
			break
		if main.area.current_room != start_room:
			moved = true
			await _shot("next_screen")
			await _push_toward(pair[1], func(): return main.area.current_room == start_room)
			await _frames(60)
			_check(main.area.current_room == start_room, "walk back to the first village screen")
			break
		player.global_position = from_pos
		await _frames(2)
	_check(moved, "walking reaches another screen")
	await _no_stuck_input("after screen changes")


## Hold `key`; when Kiana stops moving, sidestep (alternating sides, longer each time) and go on.
func _push_toward(key: Key, done: Callable, max_frames := 1500) -> void:
	var side: Array = [KEY_W, KEY_S] if key in [KEY_A, KEY_D] else [KEY_A, KEY_D]
	var last: Vector2 = player.global_position
	var stuck := 0
	var tries := 0
	_key(key, true)
	for i in max_frames:
		await physics_frame
		if done.call():
			break
		stuck = stuck + 1 if player.global_position.distance_to(last) < 0.3 else 0
		last = player.global_position
		if stuck > 12:
			tries += 1
			var s: Key = side[tries % 2]
			_key(key, false)
			_key(s, true)
			await _frames(10 + 12 * tries)
			_key(s, false)
			_key(key, true)
			stuck = 0
	_key(key, false)


func _dialogue() -> void:
	if not _in_level("village"):
		_check(await _go_to("village", &"from_forest"), "back in Willowbrook for dialogue")
	var npc: Node2D = null
	for n in main.area.entities().get_children():
		if n is Node2D and n.has_method(&"interact") and "dialogue_id" in n \
				and not String(n.dialogue_id).contains("shop") and main.area.room_of(n.global_position) == main.area.current_room:
			npc = n
			break
	if not _check(npc != null, "found a villager to talk to"):
		return
	player.global_position = npc.global_position + Vector2(0, 18)
	await _frames(40)   # camera follows the room
	await _tap_key(KEY_W, 2)   # face north
	await _frames(4)
	await _tap_key(KEY_E)
	await _frames(20)
	if not _check(dm.is_active(), "E talks to %s (%s)" % [npc.name, npc.dialogue_id]):
		return
	await _shot("dialogue", true)
	for i in 30:
		if not dm.is_active():
			break
		if i % 2:
			await _tap_joy(JOY_BUTTON_A)
		else:
			await _tap_key(KEY_E)
		await _frames(12)
	_check(not dm.is_active() and not paused, "dialogue closes with A / E and the game resumes")
	await _no_stuck_input("after dialogue")
	await _shop()


## Pip's shop: open it through his dialogue, look, close it with pad B.
func _shop() -> void:
	var pip: Node2D = null
	for n in main.area.entities().get_children():
		if n is Node2D and "dialogue_id" in n and String(n.dialogue_id).contains("shop"):
			pip = n
	if pip == null:
		_note("no shop keeper in this area")
		return
	var shop: Node = get_first_node_in_group(&"shop_menu")
	for dy in [18, 26, 34, 42]:   # he stands behind his counter
		player.global_position = pip.global_position + Vector2(0, dy)
		await _frames(30)
		player.facing4 = Vector2.UP
		player.facing = Vector2.UP
		await _frames(2)
		await _tap_key(KEY_E)
		await _frames(10)
		if dm.is_active():
			break
	for i in 30:   # A pages the lines and picks the first choice, "Let me shop"
		if shop and shop.visible:
			break
		await _tap_joy(JOY_BUTTON_A)
		await _frames(12)
	if not _check(shop != null and shop.visible, "Pip's dialogue opens the shop (dialogue active=%s, shop=%s, kiana=%s, pip=%s)"
			% [dm.is_active(), shop, player.global_position, pip.global_position]):
		for i in 10:
			if not dm.is_active():
				break
			await _tap_key(KEY_E)
		return
	await _shot("shop", true)
	await _tap_joy(JOY_BUTTON_B)
	await _frames(10)
	_check(not shop.visible and not dm.is_active() and not paused, "pad B closes the shop and resumes")
	await _no_stuck_input("after shop (B must not dodge)")


func _go_to(level: String, spawn: StringName) -> bool:
	main.change_area(LEVELS + level + ".tscn", spawn)
	return await _wait_main(level)


func _pause_menu() -> void:
	var pm := get_first_node_in_group(&"pause_menu")
	await _tap_key(KEY_ESCAPE)
	await _frames(6)
	if not _check(pm.is_open() and paused, "Esc opens the pause menu"):
		return
	await _shot("pause", true)
	for page in ["Quests", "Collection", "Settings"]:
		await _focus_button(page, true)
		await _tap_joy(JOY_BUTTON_A)
		await _frames(6)
		_check(pm._current_page == page.to_lower(), "pause: pad A opens " + page)
		await _shot("pause_" + page.to_lower(), true)
		await _tap_joy(JOY_BUTTON_B)
		await _frames(6)
		_check(pm.is_open() and pm._current_page == "main", "pause: pad B goes back from " + page)
	# Keyboard on a sub page: Esc is both `pause` and `ui_cancel`.
	await _focus_button("Quests", false)
	await _tap_key(KEY_ENTER)
	await _frames(6)
	await _tap_key(KEY_ESCAPE)
	await _frames(6)
	if pm.is_open():
		_note("pause: Esc on a sub page goes back to the main page")
	else:
		_note("pause: Esc on a sub page closes the whole menu (pad B goes back one page)")
	if pm.is_open():
		await _tap_joy(JOY_BUTTON_B)
		await _frames(6)
	_check(not pm.is_open() and not paused, "pause: B closes the menu and resumes")
	await _no_stuck_input("after pause menu (B)")
	await _tap_joy(JOY_BUTTON_START)
	await _frames(6)
	_check(pm.is_open(), "pad Start opens the pause menu")
	await _tap_joy(JOY_BUTTON_START)
	await _frames(6)
	_check(not pm.is_open(), "pad Start closes the pause menu")
	await _no_stuck_input("after pause menu (Start)")


func _world_map() -> void:
	var wm := get_first_node_in_group(&"world_map")
	await _tap_key(KEY_M)
	await _frames(6)
	if _check(wm.is_open(), "M opens the world map"):
		await _shot("world_map", true)
		await _tap_key(KEY_M)
		await _frames(6)
		_check(not wm.is_open(), "M closes the world map")
	await _tap_joy(JOY_BUTTON_BACK)
	await _frames(6)
	if _check(wm.is_open(), "pad Back opens the world map"):
		await _tap_joy(JOY_BUTTON_B)
		await _frames(6)
		_check(not wm.is_open() and not paused, "pad B closes the world map")
	await _no_stuck_input("after world map (B must not dodge)")


func _spawn(scene: String, offset: Vector2) -> Node2D:
	var foe: Node2D = load(scene).instantiate()
	main.area.entities().add_child(foe)
	foe.global_position = player.global_position + offset
	return foe


func _fight() -> void:
	await _tap_key(KEY_F9)   # debug builds: warp to the training ground
	if not _check(await _wait_main("training_ground"), "F9 warps to the training ground"):
		return
	await _frames(30)
	player.global_position = main.area.get_node("Spawns/start").global_position + Vector2(0, -60)
	await _frames(30)
	for mode in [["keyboard", false], ["gamepad", true]]:
		gs.heal(99)
		var foe := _spawn("res://scenes/enemies/slime.tscn", Vector2(26, 0))
		await _frames(2)
		if mode[1]:
			await _tap_joy(JOY_BUTTON_DPAD_RIGHT, 2)
		else:
			await _tap_key(KEY_D, 2)
		var hits := 0
		for i in 60:
			if not is_instance_valid(foe) or foe.hp <= 0:
				break
			if is_instance_valid(foe) and absf(foe.global_position.y - player.global_position.y) > 10:
				foe.global_position = player.global_position + Vector2(26, 0)   # keep the dummy in reach
			if mode[1]:
				await _tap_joy(JOY_BUTTON_A)
			else:
				await _tap_key(KEY_J)
			hits += 1
			if i == 0:
				await _shot("fight_" + mode[0], true)
			await _frames(14)
			gs.heal(99)
		_check(not is_instance_valid(foe) or foe.hp <= 0, "%s sword kills a slime (%d swings)" % [mode[0], hits])
		await _frames(30)
	# Dodge and spin.
	await _tap_key(KEY_K)
	await _frames(2)
	_check(player.state == player.State.DASH, "K dodges")
	await _frames(40)
	await _tap_joy(JOY_BUTTON_B)
	await _frames(2)
	_check(player.state == player.State.DASH, "pad B dodges")
	await _frames(40)
	_key(KEY_J, true)   # slash 1 (21 frames) must finish before the 0.55 s charge starts
	await _frames(80)
	_key(KEY_J, false)
	await _frames(4)
	_check(player.state == player.State.CHARGE_SPIN or player.state == player.State.ATTACK,
			"hold J then release spins (state=%s)" % player.State.keys()[player.state])
	await _shot("spin")
	await _frames(60)
	await _no_stuck_input("after fighting")


func _items() -> void:
	gs.give_item(&"shield")
	gs.give_item(&"bow")
	gs.give_item(&"arrows", 10)
	gs.give_item(&"bomb", 5)
	gs.give_item(&"hook")
	await _frames(5)
	# Shield: hold U, then hold LB.
	_key(KEY_U, true)
	await _frames(10)
	_check(player.state == player.State.SHIELD, "hold U raises the shield")
	await _shot("shield")
	_key(KEY_U, false)
	await _frames(10)
	_joy(JOY_BUTTON_LEFT_SHOULDER, true)
	await _frames(10)
	_check(player.state == player.State.SHIELD, "hold LB raises the shield")
	_joy(JOY_BUTTON_LEFT_SHOULDER, false)
	await _frames(40)
	# Bow
	gs.equip_item(&"bow")
	var arrows: int = gs.item_count(&"arrows")
	await _tap_key(KEY_L)
	await _frames(14)
	await _shot("bow")
	await _frames(20)
	_check(gs.item_count(&"arrows") == arrows - 1, "L shoots an arrow (%d -> %d)" % [arrows, gs.item_count(&"arrows")])
	await _frames(20)
	# Tab / RB cycle
	var before: StringName = gs.equipped_item
	await _tap_key(KEY_TAB)
	_check(gs.equipped_item != before, "Tab switches item (%s -> %s)" % [before, gs.equipped_item])
	before = gs.equipped_item
	await _tap_joy(JOY_BUTTON_RIGHT_SHOULDER)
	_check(gs.equipped_item != before, "RB switches item (%s -> %s)" % [before, gs.equipped_item])
	# Bombs with pad X
	gs.equip_item(&"bomb")
	var bombs: int = gs.item_count(&"bomb")
	await _tap_joy(JOY_BUTTON_X)
	await _frames(20)
	_check(gs.item_count(&"bomb") == bombs - 1, "pad X sets a bomb (%d -> %d)" % [bombs, gs.item_count(&"bomb")])
	await _shot("bomb")
	player.global_position += Vector2(-70, 0)
	await _frames(120)
	await _shot("bomb_blast")
	# Sunhook
	gs.equip_item(&"hook")
	await _tap_key(KEY_Q)
	await _frames(3)
	_check(player.state == player.State.HOOK, "Q fires the Sunhook")
	await _shot("hook")
	await _frames(90)
	# Magic: the training ground uses element magic (hold F or Space, tap elements, release)
	player.elements.reset_cooldowns()
	_key(KEY_F, true)
	await _frames(2)
	await _tap_key(KEY_L)
	await _frames(2)
	_key(KEY_F, false)
	await _frames(30)
	_check(player.elements.cooldown_left("F") > 0.0, "hold F, tap L, release casts Fire")
	await _shot("magic")
	await _frames(200)
	await _no_stuck_input("after items")
	await _shot("hud_items", true)


func _save_quit_load() -> void:
	gs.add_glimmers(17)
	var pm := get_first_node_in_group(&"pause_menu")
	await _tap_joy(JOY_BUTTON_START)
	await _frames(6)
	await _focus_button("Save", true)
	await _tap_joy(JOY_BUTTON_A)
	await _frames(10)
	_check(pm._status.text == "Saved!" and sm.has_save(0), "pause Save writes File 1 (%s)" % pm._status.text)
	await _shot("saved", true)
	var saved := _dump_state()
	await _focus_button("Title", true)
	await _tap_joy(JOY_BUTTON_A)
	await _frames(90)
	var on_title := current_scene != null and current_scene.scene_file_path.ends_with("title_screen.tscn")
	_check(on_title, "Title Screen returns to the title")
	if not on_title:
		return
	gs.reset_run()
	await _frames(20)
	await _shot("title_continue", true)
	_check(_focus_text() == "Continue", "title offers Continue after a save (focus=%s)" % _focus_text())
	await _tap_key(KEY_ENTER)
	var level: String = String(saved.get("spawn_area", "")).get_file().get_basename()
	_check(await _wait_main(level, 300), "Continue loads " + level)
	await _frames(30)
	await _shot("continued", true)
	var loaded := _dump_state()
	var diffs: Array = []
	for k in saved:
		if JSON.stringify(saved[k]) != JSON.stringify(loaded.get(k)):
			diffs.append(k)
			if saved[k] is Dictionary and loaded.get(k) is Dictionary:
				var real := false
				for sub in saved[k].keys() + loaded[k].keys():
					if JSON.stringify(saved[k].get(sub)) != JSON.stringify(loaded[k].get(sub)):
						_note("save/load %s.%s: saved %s, loaded %s" % [k, sub, saved[k].get(sub), loaded[k].get(sub)])
						# A flag the area sets again on entering (arena gate, room state) is not a loss.
						real = real or not (k == "flags" and not saved[k].has(sub))
				if not real:
					diffs.erase(k)
	_check(diffs.is_empty(), "loaded state matches the save (different: %s)" % [diffs])
	await _no_stuck_input("after Continue")
