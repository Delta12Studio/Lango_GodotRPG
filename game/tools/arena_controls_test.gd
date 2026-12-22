extends SceneTree
## Every combat control in the arena on a real keyboard, a real gamepad and a real touch screen:
## the bound events are sent, never the actions. Eight directions, walk, run, dash, three-hit
## combo, charged spin, shield, perfect parry, bow, bombs, hook, item switch, casting forward,
## area and infusion, clearing the queue, pause.
##   KIANA_MODE=arena xvfb-run godot --path game --fixed-fps 60 --script res://tools/arena_controls_test.gd -- /tmp/controls
## Prints "ARENA CONTROLS TEST PASS" / "ARENA CONTROLS TEST FAIL: ...".

const DIRS := {
	"east": ["move_right"], "south_east": ["move_right", "move_down"], "south": ["move_down"],
	"south_west": ["move_left", "move_down"], "west": ["move_left"], "north_west": ["move_left", "move_up"],
	"north": ["move_up"], "north_east": ["move_right", "move_up"],
}
const HOME := Vector2(240, 170)
var out_dir := ""
var device := ""                ## "keyboard", "gamepad" or "touch"
var _fails: Array[String] = []
var gs: Node
var main: Node
var hero: Node2D
var _fingers := {}              ## touch: action -> [finger, place]


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
		DirAccess.make_dir_recursive_absolute(out_dir)
	_run.call_deferred()


func _check(ok: bool, what: String) -> bool:
	what = "%s: %s" % [device, what]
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


## Presses or releases whatever this device has bound to an action.
func _send(action: StringName, down: bool) -> void:
	if device == "touch":
		_touch(action, down)
		return
	for bound in InputMap.action_get_events(action):
		var e: InputEvent = bound.duplicate()
		if device == "keyboard" and e is InputEventKey:
			e.pressed = down
			if e.keycode == KEY_NONE:
				e.keycode = e.physical_keycode
		elif device == "gamepad" and e is InputEventJoypadButton and not String(action).begins_with("move_"):
			e.pressed = down
		elif device == "gamepad" and e is InputEventJoypadMotion:
			e.axis_value = signf(e.axis_value) if down else 0.0
		else:
			continue
		if e is not InputEventKey:
			e.device = 0
		Input.parse_input_event(e)
		return
	_check(false, "%s has a binding" % action)


## A finger on the on-screen button; it stays down until the release.
func _touch(action: StringName, down: bool) -> void:
	var pad: Node = get_first_node_in_group(&"touch_controls_test")
	if down:
		for b in pad._buttons:
			if b.action == action and b.node.visible:
				var at: Vector2 = b.node.global_position + Vector2.ONE * (b.radius - 4)
				var finger := 1
				while _fingers.values().any(func(f): return f[0] == finger):
					finger += 1
				_fingers[action] = [finger, at]
		if not _fingers.has(action):
			_check(false, "%s has a button" % action)
			return
	if not _fingers.has(action):
		return
	_finger(_fingers[action][0], _fingers[action][1], down)
	if not down:
		_fingers.erase(action)


func _finger(index: int, at: Vector2, down: bool) -> void:
	var e := InputEventScreenTouch.new()
	e.index = index
	e.position = _on_window(at)
	e.pressed = down
	Input.parse_input_event(e)


## Game pixels to window pixels, which is what a real touch reports.
func _on_window(at: Vector2) -> Vector2:
	return root.get_screen_transform() * at


func _stick(way: Vector2) -> void:
	var base := Vector2(70, 190)
	if way == Vector2.ZERO:
		_finger(0, base, false)
		return
	_finger(0, base, true)
	await _frames(1)
	var e := InputEventScreenDrag.new()
	e.index = 0
	e.position = _on_window(base + way * 30.0)
	Input.parse_input_event(e)


func _move(dir: String, down: bool) -> void:
	if device == "touch":
		var way := Vector2.ZERO
		if down:
			way = Vector2.from_angle(hero.DIRS.find(StringName(dir)) * PI / 4.0)
		await _stick(way)
	else:
		for action in DIRS[dir]:
			_send(action, down)


func _tap(action: StringName, hold := 3, after := 3) -> void:
	_send(action, true)
	await _frames(hold)
	_send(action, false)
	await _frames(after)


## Kiana in the middle, ready, everything topped up.
func _ready_up(facing := Vector2.RIGHT) -> void:
	for i in 120:
		if hero.state == hero.State.MOVE:
			break
		await physics_frame
	hero.global_position = HOME
	hero.velocity = Vector2.ZERO
	hero.facing = facing
	hero.facing4 = facing
	hero.elements.reset_cooldowns()
	hero.elements.queue.clear()
	gs.heal(gs.max_health)
	load("res://scripts/systems/sandbox.gd").refill_ammo()
	await _frames(3)


func _run() -> void:
	gs = root.get_node("GameState")
	change_scene_to_file("res://scenes/core/boot.tscn")
	for i in 240:
		main = get_first_node_in_group(&"main")
		if main and main.player and not main._busy:
			break
		await physics_frame
	hero = main.player
	await _frames(20)
	var touch: Node = main.find_children("*", "Control", true, false).filter(func(n): return "buttons_layout" in n)[0]
	touch.add_to_group(&"touch_controls_test")
	for d in ["keyboard", "gamepad", "touch"]:
		device = d
		touch.visible = d == "touch"
		await _frames(3)
		await _movement()
		await _sword()
		await _guard()
		await _items()
		await _spells()
		await _pause()
		for a in InputMap.get_actions():
			if not String(a).begins_with("ui_") and Input.is_action_pressed(a):
				_check(false, "%s is stuck" % a)
	device = "all"
	if _fails.is_empty():
		print("ARENA CONTROLS TEST PASS")
	else:
		print("ARENA CONTROLS TEST FAIL: " + "; ".join(_fails))
	quit(0 if _fails.is_empty() else 1)


func _movement() -> void:
	for dir in DIRS:
		await _ready_up()
		await _move(dir, true)
		await _frames(20)
		var way: Vector2 = (hero.global_position - HOME).normalized()
		var want := Vector2.from_angle(hero.DIRS.find(StringName(dir)) * PI / 4.0)
		var facing: Vector2 = hero.facing
		await _move(dir, false)
		await _frames(4)
		_check(way.dot(want) > 0.97 and facing.dot(want) > 0.97, "walks %s and faces there (%s)" % [dir, way])
	await _ready_up()
	await _move("east", true)
	await _frames(12)
	var walk: float = hero.velocity.length()
	if device == "touch":
		await _tap(&"run", 3, 12)   # a toggle on touch
	else:
		_send(&"run", true)
		await _frames(30)   # on a pad the same button dashes first
	var run: float = hero.velocity.length()
	_check(run > walk * 1.3 and hero.running, "runs (%d over %d)" % [run, walk])
	if device == "touch":
		await _tap(&"run")
	else:
		_send(&"run", false)
	await _frames(4)
	await _move("east", false)
	await _ready_up()
	await _move("north", true)
	await _frames(3)
	_send(&"dash", true)
	await _frames(3)
	_check(hero.state == hero.State.DASH, "dashes")
	_send(&"dash", false)
	await _move("north", false)
	await _frames(30)


func _sword() -> void:
	await _ready_up()
	var most := 0
	for i in 3:
		_send(&"attack", true)
		await _frames(2)
		_send(&"attack", false)
		for f in 12:
			await physics_frame
			most = maxi(most, hero.combo)
	_check(most == 3, "three-hit combo (%d)" % most)
	await _frames(40)
	await _ready_up()
	_send(&"attack", true)
	await _frames(75)
	_check(hero.state == hero.State.CHARGE_SPIN and hero._charged, "holding the sword charges")
	_send(&"attack", false)
	await _frames(4)
	_check(hero._spinning, "letting go spins")
	await _frames(50)


## Something an enemy would hit with, from the east.
func _strike() -> void:
	var hit: Area2D = load("res://scripts/core/hitbox.gd").new()
	hit.damage = 2
	hit.global_position = hero.global_position + Vector2(14, 0)
	hero._on_hurt(hit)
	hit.free()


func _guard() -> void:
	await _ready_up()
	await _frames(40)   # the parry has its own recharge
	var parries: int = hero.parries
	_send(&"shield", true)
	await _frames(3)
	_check(hero.state == hero.State.SHIELD, "raises the shield")
	_strike()
	_check(hero.parries == parries + 1 and gs.health == gs.max_health, "a hit right away is a perfect parry")
	await _frames(30)   # past the parry window a held shield stops projectiles
	var art: SpriteFrames = hero.sprite.sprite_frames
	var bolt: Node2D = load("res://scripts/enemies/enemy_bolt.gd").create(HOME + Vector2(60, -10), Vector2(-120, 0), art)
	main.area.entities().add_child(bolt)
	var blocked := []
	var note := func(what): blocked.append(what)
	hero.attacked.connect(note)
	await _frames(40)
	hero.attacked.disconnect(note)
	_check(blocked == [&"block"] and gs.health == gs.max_health, "later it blocks a bolt %s" % [blocked])
	_send(&"shield", false)
	await _frames(10)
	_check(hero.state == hero.State.MOVE, "and lowers it")


func _items() -> void:
	for item in [[&"bow", &"arrows"], [&"bomb", &"bomb"]]:
		await _ready_up()
		gs.equip_item(item[0])
		await _frames(2)
		var had: int = gs.item_count(item[1])
		await _tap(&"use_item", 3, 35)
		_check(gs.item_count(item[1]) == had - 1, "uses the %s" % item[0])
		await _frames(20)
	await _ready_up()
	gs.equip_item(&"hook")
	await _frames(2)
	_send(&"use_item", true)
	await _frames(4)
	_check(hero.state == hero.State.HOOK, "throws the Sunhook")
	_send(&"use_item", false)
	await _frames(60)
	var now: StringName = gs.equipped_item
	await _tap(&"item_cycle")
	_check(gs.equipped_item != now, "switches item (%s to %s)" % [now, gs.equipped_item])


func _spells() -> void:
	var magic: Node = hero.elements
	for i in 5:
		await _ready_up()
		_send(&"element_hold", true)
		await _frames(3)
		await _tap([&"element_fire", &"element_ice", &"element_lightning", &"element_earth", &"element_water"][i])
		_check(magic.queue == [i], "queues %s" % magic.queue_key())
		_send(&"element_hold", false)
		await _frames(4)
		_check(magic.cooldown_left("FILEW"[i]) > 0.0, "and casts it")
		await _frames(25)
	await _ready_up()
	_send(&"element_hold", true)
	await _frames(3)
	for a in [&"element_fire", &"element_fire", &"element_earth"]:
		await _tap(a)
	_check(magic.queue_key() == "FFE", "queues three elements (%s)" % magic.queue_key())
	if device == "touch":
		await _shot("touch_queue")
	await _tap(&"element_clear")
	_check(magic.queue.is_empty(), "clears the queue")
	await _tap(&"element_fire")
	await _tap(&"element_fire")
	await _tap(&"element_area")
	_check(magic.mode == magic.Cast.AREA, "area cast")
	_send(&"element_hold", false)
	await _frames(4)
	_check(magic.cooldown_left("FF") > 0.0, "area spell cast")
	await _frames(50)
	await _ready_up()
	_send(&"element_hold", true)
	await _frames(3)
	await _tap(&"element_ice")
	await _tap(&"element_imbue")
	_send(&"element_hold", false)
	await _frames(8)
	_check(magic.imbue_key == "I" and magic.imbue_left > 0.0, "infuses the weapons")
	await _frames(40)
	magic.imbue_key = ""
	magic.imbue_left = 0.0


func _pause() -> void:
	var menu := get_first_node_in_group(&"pause_menu")
	if device == "touch":
		var pad: Node = get_first_node_in_group(&"touch_controls_test")
		await _shot("touch")
		for pair in [[pad._pause_button, "main"], [pad._map_button, "arena"]]:
			var at: Vector2 = pair[0].get_global_rect().get_center()
			for down in [true, false]:
				_finger(0, at, down)
				var e := InputEventMouseButton.new()   # what the engine makes of a tap
				e.button_index = MOUSE_BUTTON_LEFT
				e.position = _on_window(at)
				e.global_position = e.position
				e.pressed = down
				Input.parse_input_event(e)
				await _frames(3)
			_check(menu.is_open() and menu._current_page == pair[1], "the button opens the %s page" % pair[1])
			menu.close()
			await _frames(5)
		return
	await _tap(&"pause")
	_check(menu.is_open() and paused, "pauses")
	await _tap(&"pause")
	_check(not menu.is_open() and not paused, "resumes")
	await _frames(5)
	if device == "gamepad":
		menu.open()
		for page in ["lab", "inspect", "inspector"]:
			menu._show_page(page)
			await _frames(5)
			var missed := _unreachable(menu)
			_check(missed.is_empty(), "every button on the %s page can be reached %s" % [page, missed])
		menu.close()
		await _frames(5)


## The visible buttons the directions never get to from the one that has the focus.
func _unreachable(menu: Control) -> Array:
	var seen := [root.gui_get_focus_owner()]
	if seen[0] == null:
		return ["nothing has the focus"]
	for at in seen:   # grows while it is walked
		var sides := [SIDE_TOP, SIDE_BOTTOM]
		if not (at is Button and at.text.begins_with("<")):   # those change their value sideways
			sides += [SIDE_LEFT, SIDE_RIGHT]
		for side in sides:
			var to: Control = at.find_valid_focus_neighbor(side)
			if to and to not in seen:
				seen.append(to)
	return menu.find_children("*", "Button", true, false).filter(func(b):
		return b.is_visible_in_tree() and b.focus_mode == Control.FOCUS_ALL and b not in seen
	).map(func(b): return b.text)
