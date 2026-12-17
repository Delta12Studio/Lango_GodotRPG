extends SceneTree
## World map and menu buttons test (isolated save folder, autosave off):
##   godot --headless --path game --fixed-fps 60 --script res://tools/world_map_test.gd
##   xvfb-run godot --path game --script res://tools/world_map_test.gd -- /tmp/worldmap   (screenshots)
## Prints "WORLD MAP TEST PASS".

const WOODS := "res://scenes/levels/overworld.tscn"
const SHRINE := "res://scenes/levels/dungeon.tscn"
const HOME := "res://scenes/levels/kiana_home.tscn"
## Screens every listed area has today (the woods may grow; it only has to keep at least 4).
const MIN_ROOMS := {"overworld": 6, "village": 4, "desert_pass": 1, "desert": 6, "dungeon": 5, "sunscar_temple": 8}

var gs: Node
var sm: Node
var WorldMapData: GDScript   # loaded at run time: class names need the autoloads first
var main: Node
var player: Node2D
var map: Control
var failed := false
var out_dir := ""


func _initialize() -> void:
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, label: String) -> bool:
	print("WORLD MAP ", "ok   " if ok else "FAIL ", label)
	failed = failed or not ok
	return ok


func _capture(label: String) -> void:
	if out_dir == "":
		return
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	if img and not img.is_empty():
		img.resize(480, 270, Image.INTERPOLATE_NEAREST)
		img.save_png(out_dir.path_join(label + ".png"))


func _joy(button: JoyButton, pressed: bool) -> void:
	var e := InputEventJoypadButton.new()
	e.button_index = button
	e.pressed = pressed
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _key(key: Key, pressed: bool) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = key
	e.keycode = key
	e.pressed = pressed
	Input.parse_input_event(e)
	Input.flush_buffered_events()


func _tap_joy(button: JoyButton) -> void:
	_joy(button, true)
	await _frames(2)
	_joy(button, false)
	await _frames(2)


func _tap_key(key: Key) -> void:
	_key(key, true)
	await _frames(2)
	_key(key, false)
	await _frames(2)


func _has_joy(action: StringName, button: JoyButton) -> bool:
	for e in InputMap.action_get_events(action):
		if e is InputEventJoypadButton and e.button_index == button:
			return true
	return false


func _has_key(action: StringName, key: Key) -> bool:
	for e in InputMap.action_get_events(action):
		if e is InputEventKey and (e.physical_keycode == key or e.keycode == key) \
				and not (e.ctrl_pressed or e.alt_pressed or e.meta_pressed or e.command_or_control_autoremap):
			return true
	return false


func _check_bindings() -> void:
	_check(InputMap.has_action(&"world_map") and _has_key(&"world_map", KEY_M) and _has_joy(&"world_map", JOY_BUTTON_BACK),
			"world_map on M and Joy Back")
	_check(_has_joy(&"ui_accept", JOY_BUTTON_A) and _has_key(&"ui_accept", KEY_ENTER), "ui_accept keeps Enter and adds Joy A")
	_check(_has_joy(&"ui_cancel", JOY_BUTTON_B) and _has_key(&"ui_cancel", KEY_ESCAPE), "ui_cancel keeps Esc and adds Joy B")
	var clashes := []
	for action in InputMap.get_actions():
		if action != &"world_map" and (_has_joy(action, JOY_BUTTON_BACK) or _has_key(action, KEY_M)):
			clashes.append(action)
	_check(clashes.is_empty(), "no other action on M or Back %s" % [clashes])


func _check_data() -> void:
	var json: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(WorldMapData.PATH))
	var regions: Array = WorldMapData.regions()
	_check(regions.size() == json["regions"].size(), "every region loads (%d)" % regions.size())
	for r: Dictionary in json["regions"]:
		for e: Dictionary in r["areas"]:
			var scene := String(e["scene"])
			_check(WorldMapData.region_of(regions, scene) >= 0, "listed on the map: " + scene.get_file())
	var by_id := {}
	for region: Dictionary in regions:
		for a: Dictionary in region["areas"]:
			by_id[a["id"]] = a
			var want: int = MIN_ROOMS.get(String(a["scene"]).get_file().get_basename(), 1)
			_check(a["rooms"].size() >= want and a["name"] != "", "%s: %d screens from the scene" % [a["name"], a["rooms"].size()])
			for room in a["screen_names"]:
				_check(a["rooms"].has(room), "%s names a real screen %s" % [a["name"], room])
	# Roads line the overworld up: woods (2,1) -> village (0,1) -> pass -> desert (0,1).
	_check(by_id["village"]["origin"] == Vector2i(3, 0) and by_id["pass"]["origin"] == Vector2i(5, 1)
			and by_id["desert"]["origin"] == Vector2i(6, 0), "areas joined by their roads (%s %s %s)" % [
				by_id["village"]["origin"], by_id["pass"]["origin"], by_id["desert"]["origin"]])
	var places: Array = regions[0]["places"]
	_check(places.size() == 11, "homes, caves and dungeons sit on the overworld (%d)" % places.size())
	# Missing scenes are skipped, unlisted areas get a page of their own.
	var path := "user://world_map_missing_%d.json" % Time.get_ticks_usec()
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(JSON.stringify({"regions": [{"name": "Test", "areas": [
		{"scene": "res://scenes/levels/no_such_bog.tscn", "pos": [0, 0]},
		{"id": "woods", "scene": WOODS, "east_of": "no_such_bog"},
		{"scene": "res://scenes/levels/no_such_stream.tscn", "inside": "woods"}]}]}))
	f.close()
	var partial: Array = WorldMapData.regions(path)
	_check(partial.size() == 1 and partial[0]["areas"].size() == 1 and partial[0]["places"].is_empty(),
			"missing scenes are skipped")
	DirAccess.remove_absolute(path)
	var fb: Dictionary = WorldMapData.fallback_region("res://scenes/levels/sandbox.tscn", "Sandbox")
	_check(fb["areas"][0]["rooms"].size() >= 1, "unlisted area gets a fallback page")


func _check_map_in_woods() -> void:
	var area: Node2D = main.area
	_check(gs.has_visited(WOODS, area.current_room), "starting screen recorded as visited")
	# Opening with Back does not swing or pause twice.
	await _tap_joy(JOY_BUTTON_BACK)
	_check(map.is_open() and paused, "Joy Back opens the map and pauses")
	_check(player.state != player.State.ATTACK and player.state != player.State.DASH, "opening the map starts no action")
	var regions: Array = map.regions
	_check(map.page == WorldMapData.region_of(regions, WOODS) and map.current_scene == WOODS
			and map.current_room == area.current_room, "map opens on Sunleaf Woods at the current screen")
	_check(map.get_node_or_null(".") and map._where.text.contains("Sunleaf Woods"), "current area named: " + map._where.text)
	await _frames(2)
	await _capture("world_map_start")
	# A does nothing harmful while the map is open.
	await _tap_joy(JOY_BUTTON_A)
	_check(map.is_open(), "A keeps the map open")
	# B (ui_cancel) closes it; holding B and moving must not dodge or sprint.
	Input.action_press(&"move_right")
	_joy(JOY_BUTTON_B, true)
	await _frames(1)
	_check(not map.is_open() and not paused, "B closes the map and resumes")
	await _frames(20)
	_check(player.state != player.State.DASH and not player.running, "held B after closing does not dodge or run")
	_joy(JOY_BUTTON_B, false)
	await _frames(4)
	_joy(JOY_BUTTON_B, true)
	await _frames(3)
	_check(player.state == player.State.DASH, "a fresh B press dodges again")
	_joy(JOY_BUTTON_B, false)
	Input.action_release(&"move_right")
	await _frames(40)
	# M opens and closes; Esc closes without opening the pause menu.
	await _tap_key(KEY_M)
	_check(map.is_open(), "M opens the map")
	await _tap_key(KEY_M)
	_check(not map.is_open() and not paused, "M closes the map")
	await _tap_key(KEY_M)
	await _tap_key(KEY_ESCAPE)
	var pause_menu := get_first_node_in_group(&"pause_menu")
	_check(not map.is_open() and not pause_menu.is_open() and not paused, "Esc closes the map only")
	await _tap_joy(JOY_BUTTON_BACK)
	await _tap_joy(JOY_BUTTON_START)
	_check(not map.is_open() and not pause_menu.is_open(), "Start closes the map")


func _check_pause_buttons() -> void:
	var pause_menu := get_first_node_in_group(&"pause_menu")
	await _tap_joy(JOY_BUTTON_START)
	_check(pause_menu.is_open(), "Start opens the pause menu")
	await _tap_joy(JOY_BUTTON_BACK)
	_check(not map.is_open(), "the map stays shut over the pause menu")
	# A on a sub page button, B back to the main page, B again closes.
	var collection: Button = null
	for b in pause_menu.find_children("*", "Button", true, false):
		if b.text == "Collection":
			collection = b
	collection.grab_focus()
	await _tap_joy(JOY_BUTTON_A)
	_check(pause_menu._current_page == "collection", "A confirms the focused button")
	await _tap_joy(JOY_BUTTON_B)
	_check(pause_menu.is_open() and pause_menu._current_page == "main", "B goes back one page")
	Input.action_press(&"move_left")
	_joy(JOY_BUTTON_B, true)
	await _frames(1)
	_check(not pause_menu.is_open() and not paused, "B closes the pause menu")
	await _frames(20)
	_check(player.state != player.State.DASH and not player.running, "closing pause with B does not dodge or run")
	_joy(JOY_BUTTON_B, false)
	Input.action_release(&"move_left")
	await _frames(10)
	# Resume with A: the release that presses the button must not swing the sword.
	await _tap_joy(JOY_BUTTON_START)
	await _frames(2)
	_joy(JOY_BUTTON_A, true)
	await _frames(2)
	_joy(JOY_BUTTON_A, false)
	await _frames(2)
	_check(not pause_menu.is_open() and player.state != player.State.ATTACK, "A on Resume closes without a swing")


func _check_visits_and_places() -> void:
	var area: Node2D = main.area
	var start: Vector2i = area.current_room
	var next := Vector2i(1 - start.x, start.y)
	player.global_position = Vector2(next * gs.ROOM_SIZE) + Vector2(240, 136)
	await _frames(60)
	_check(area.current_room == next and gs.has_visited(WOODS, next), "walking into a screen marks it visited")
	var saved: Dictionary = gs.to_dict()
	gs.reset_run()
	_check(not gs.has_visited(WOODS), "new run forgets visits")
	gs.from_dict(JSON.parse_string(JSON.stringify(saved)))
	_check(gs.has_visited(WOODS, start) and gs.has_visited(WOODS, next), "visits survive a save round trip")
	await main.change_area(HOME, &"start", false)
	await _frames(10)
	await _tap_key(KEY_M)
	_check(map.is_open() and map.page == WorldMapData.region_of(map.regions, WOODS) and map._where.text.contains("Kiana"),
			"inside a home the map shows the overworld: " + map._where.text)
	await _capture("world_map_home")
	await _tap_key(KEY_M)
	await main.change_area(SHRINE, &"start", false)
	await _frames(10)
	await _tap_key(KEY_M)
	_check(map.is_open() and map.regions[map.page]["name"] == "Mossroot Shrine" and map._where.text.contains("Entrance"),
			"in the shrine the map shows its rooms: " + map._where.text)
	var pages: Array = map._visible_pages()
	_check(pages.size() == 2, "visited pages can be flipped (%d)" % pages.size())
	await _capture("world_map_shrine")
	_key(KEY_RIGHT, true)
	await _frames(2)
	_key(KEY_RIGHT, false)
	_check(map.regions[map.page]["name"] == "Overworld", "right flips to the overworld page")
	await _tap_key(KEY_M)
	# A walk east to the desert, then back in the woods: the overview capture.
	for scene in ["res://scenes/levels/village.tscn", "res://scenes/levels/desert_pass.tscn", "res://scenes/levels/desert.tscn"]:
		for x in 3:
			for y in 2:
				if scene.ends_with("desert.tscn") or x < 2:
					gs.visit_room(scene, Vector2i(x, y))
	gs.visit_room("res://scenes/levels/well_bottom.tscn", Vector2i.ZERO)
	await main.change_area(WOODS, &"from_village", false)
	await _frames(10)
	await _tap_key(KEY_M)
	_check(map.is_open() and map.current_room == main.area.current_room, "back in the woods at the east road")
	await _capture("world_map")
	await _tap_key(KEY_M)


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		out_dir = args[0]
		DirAccess.make_dir_recursive_absolute(out_dir)
	var temp := DirAccess.create_temp("kiana-worldmap-")
	if temp == null:
		print("WORLD MAP TEST FAIL: no isolated storage")
		quit(1)
		return
	gs = root.get_node("GameState")
	sm = root.get_node("SaveManager")
	WorldMapData = load("res://scripts/systems/world_map_data.gd")
	sm._save_dir = temp.get_current_dir()
	sm.autosave_enabled = false
	sm.current_slot = -1
	_check_bindings()
	_check_data()
	gs.reset_run()
	gs.spawn_area = WOODS
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(60)
	main = get_first_node_in_group(&"main")
	player = get_first_node_in_group(&"player")
	map = get_first_node_in_group(&"world_map")
	if not _check(main != null and player != null and map != null, "game and map loaded"):
		quit(1)
		return
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(5)
	await _check_map_in_woods()
	await _check_pause_buttons()
	await _check_visits_and_places()
	print("WORLD MAP TEST FAIL" if failed else "WORLD MAP TEST PASS")
	quit(1 if failed else 0)
