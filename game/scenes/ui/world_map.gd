extends Control
## World map overlay: the `world_map` action (M, Select/Back) opens it and pauses the game.
## M / Back again, Esc / Start (pause) or B (ui_cancel) close it. Left/right flips pages.
## Areas, screens and pages come from WorldMapData (data/world_map.json + the level scenes).
## Visited screens are bright, unvisited ones dim (GameState.visited_rooms, saved with the run).

signal opened()
signal closed()

const GOLD := Color(1, 0.84, 0.36)
const CREAM := Color(1, 0.96, 0.77)
const LAVENDER := Color(0.86, 0.84, 1)
const TEAL := Color(0.3, 0.94, 0.82)
const SEEN := Color(0.2, 0.46, 0.47)
const UNSEEN := Color(0.15, 0.13, 0.27)
const SCARF := Color(0.93, 0.27, 0.3)
const MAP_MAX := Vector2(420, 150)

var regions: Array = []
var page := 0
var current_scene := ""
var current_room := Vector2i.ZERO
var player_at := Vector2(0.5, 0.5)    ## Kiana inside her screen, 0..1
var _was_paused := false
var _blink := 0.0
var _title: Label
var _where: Label
var _hint: Label
var _canvas: Control


func _ready() -> void:
	add_to_group(&"world_map")
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_build()
	visible = false


func is_open() -> bool:
	return visible


func can_open() -> bool:
	if get_tree().paused or DialogueManager.is_active():
		return false
	var main := get_tree().get_first_node_in_group(&"main")
	return get_tree().get_first_node_in_group(&"player") != null and main != null \
			and is_instance_valid(main.get(&"area")) and main.area.is_inside_tree()


func open() -> void:
	if visible or not can_open():
		return
	var area: GameArea = get_tree().get_first_node_in_group(&"main").area
	current_scene = area.scene_file_path
	current_room = area.current_room
	var p := get_tree().get_first_node_in_group(&"player") as Node2D
	player_at = ((p.global_position - Vector2(current_room * GameState.ROOM_SIZE)) / Vector2(GameState.ROOM_SIZE)).clamp(Vector2(0.08, 0.1), Vector2(0.92, 0.9))
	regions = WorldMapData.regions()
	page = WorldMapData.region_of(regions, current_scene)
	if page < 0:
		regions.append(WorldMapData.fallback_region(current_scene, area.area_name))
		page = regions.size() - 1
	_was_paused = get_tree().paused
	get_tree().paused = true
	visible = true
	Audio.sfx(&"pause_open")
	_show_page()
	opened.emit()


func close() -> void:
	if not visible:
		return
	visible = false
	Audio.sfx(&"pause_close")
	get_tree().paused = _was_paused
	GameState.guard_menu_input()   # the B that closed the map must not dodge or sprint
	closed.emit()


func toggle() -> void:
	if visible:
		close()
	else:
		open()


func _unhandled_input(event: InputEvent) -> void:
	if InputMap.has_action(&"world_map") and event.is_action_pressed(&"world_map"):
		get_viewport().set_input_as_handled()
		toggle()
	elif not visible:
		return
	elif event.is_action_pressed(&"ui_cancel") or (InputMap.has_action(&"pause") and event.is_action_pressed(&"pause")):
		get_viewport().set_input_as_handled()
		close()
	elif event.is_action_pressed(&"ui_left") or event.is_action_pressed(&"ui_right"):
		get_viewport().set_input_as_handled()
		var pages := _visible_pages()
		if pages.size() > 1:
			var step := -1 if event.is_action_pressed(&"ui_left") else 1
			page = pages[posmod(pages.find(page) + step, pages.size())]
			Audio.sfx(&"ui_move")
			_show_page()
	elif event.is_action_pressed(&"ui_accept"):
		get_viewport().set_input_as_handled()   # nothing to confirm; keep A from reaching anything else


func _process(delta: float) -> void:
	if visible:
		_blink += delta
		_canvas.queue_redraw()


## Pages Kiana has set foot in (plus the one she is on).
func _visible_pages() -> Array:
	var out := []
	for i in regions.size():
		if i == page or _region_seen(regions[i]):
			out.append(i)
	return out


func _region_seen(region: Dictionary) -> bool:
	for kind in ["areas", "places"]:
		for a: Dictionary in region[kind]:
			if GameState.has_visited(a["scene"]):
				return true
	return false


# ------------------------------------------------------------------ build
func _build() -> void:
	var dim := Panel.new()
	dim.theme_type_variation = &"DimPanel"
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var panel := PanelContainer.new()
	center.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 2)
	panel.add_child(box)
	_title = Label.new()
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.add_theme_font_size_override("font_size", 32)
	_title.add_theme_color_override("font_color", GOLD)
	box.add_child(_title)
	_canvas = Control.new()
	_canvas.custom_minimum_size = MAP_MAX + Vector2(0, 36)
	_canvas.draw.connect(_draw_map)
	box.add_child(_canvas)
	_where = Label.new()
	_where.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_where.add_theme_color_override("font_color", CREAM)
	box.add_child(_where)
	_hint = Label.new()
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.add_theme_color_override("font_color", LAVENDER)
	box.add_child(_hint)


func _show_page() -> void:
	var region: Dictionary = regions[page]
	_title.text = region["name"]
	_where.text = "You are here: " + _here_text()
	var pages := _visible_pages()
	_hint.text = ("< >  Map  %d/%d     " % [pages.find(page) + 1, pages.size()] if pages.size() > 1 else "") \
			+ "M / Back: Close"
	_canvas.queue_redraw()


func _here_text() -> String:
	for region: Dictionary in regions:
		for a: Dictionary in region["areas"]:
			if a["scene"] == current_scene:
				var screen: String = a["screen_names"].get(current_room, "")
				return a["name"] + ("  -  " + screen if screen != "" else "")
	for region: Dictionary in regions:
		for p: Dictionary in region["places"]:
			if p["scene"] == current_scene:
				return p["name"]
	return regions[page]["name"]


# ------------------------------------------------------------------ drawing
## Screen size on the map in pixels (same 30:17 shape as a real screen).
func cell_size() -> Vector2:
	var b: Rect2i = regions[page]["bounds"]
	var w := minf(MAP_MAX.x / b.size.x, MAP_MAX.y / b.size.y * 30.0 / 17.0)
	w = clampf(floorf(w), 12.0, 64.0)
	return Vector2(w, roundf(w * 17.0 / 30.0))


func _map_origin() -> Vector2:
	var b: Rect2i = regions[page]["bounds"]
	var c := cell_size()
	var used := Vector2(b.size) * c
	return ((_canvas.size - Vector2(0, 36)) - used) / 2.0 + Vector2(0, 18) - Vector2(b.position) * c


## Where screen `room` (page coordinates) is drawn inside the canvas.
func cell_rect(room: Vector2i) -> Rect2:
	var c := cell_size()
	return Rect2(_map_origin() + Vector2(room) * c + Vector2.ONE, c - Vector2(2, 2))


func _draw_map() -> void:
	if regions.is_empty():
		return
	var region: Dictionary = regions[page]
	var font := get_theme_default_font()
	var blink_on := fmod(_blink, 0.8) < 0.5
	var areas: Array = region["areas"]
	for i in areas.size():
		var a: Dictionary = areas[i]
		var seen_area: bool = GameState.has_visited(a["scene"]) or a["scene"] == current_scene
		for p: Dictionary in region["places"]:
			seen_area = seen_area or (p["parent"] == a["id"] and GameState.has_visited(p["scene"]))
		var box := Rect2()
		for room: Vector2i in a["rooms"]:
			var r: Rect2 = cell_rect(a["origin"] + room)
			box = r if box.size == Vector2.ZERO else box.merge(r)
			var here: bool = a["scene"] == current_scene and room == current_room
			var seen: bool = here or GameState.has_visited(a["scene"], room)
			_canvas.draw_rect(r, SEEN if seen else UNSEEN)
			_canvas.draw_rect(r, Color(LAVENDER, 0.5 if seen else 0.18), false, 1.0)
			if here:
				_canvas.draw_rect(r.grow(1), GOLD if blink_on else CREAM, false, 2.0)
				var at := r.position + r.size * player_at
				_canvas.draw_circle(at, 3.0, Color(0.08, 0.06, 0.16))
				_canvas.draw_circle(at, 2.0, SCARF if blink_on else CREAM)
		if areas.size() == 1 and a["name"] == region["name"]:
			continue   # the page title already names it
		# Name above (odd) or below (even) the block, so narrow neighbours don't collide.
		var label: String = a["name"] if seen_area else "?"
		var w: float = font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
		var y: float = box.end.y + 13 if i % 2 == 0 else box.position.y - 4
		var pos: Vector2 = Vector2(box.get_center().x - w / 2.0, y)
		_canvas.draw_string_outline(font, pos, label, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, 4, Color(0.08, 0.06, 0.16))
		_canvas.draw_string(font, pos, label, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, GOLD if a["scene"] == current_scene else LAVENDER)
	# Entrances to places already visited (homes, caves, dungeons).
	for p: Dictionary in region["places"]:
		var here: bool = p["scene"] == current_scene
		if not here and not GameState.has_visited(p["scene"]):
			continue
		var r: Rect2 = cell_rect(p["room"])
		var at: Vector2 = (r.position + r.size * (p["at"] as Vector2)).round()
		if here:
			# Kiana is inside: outline the screen with the entrance and mark the door.
			_canvas.draw_rect(r.grow(1), GOLD if blink_on else CREAM, false, 2.0)
			_canvas.draw_rect(Rect2(at - Vector2(4, 4), Vector2(8, 8)), Color(0.08, 0.06, 0.16))
			_canvas.draw_rect(Rect2(at - Vector2(3, 3), Vector2(6, 6)), SCARF if blink_on else CREAM)
		else:
			_canvas.draw_rect(Rect2(at - Vector2(3, 3), Vector2(6, 6)), Color(0.08, 0.06, 0.16))
			_canvas.draw_rect(Rect2(at - Vector2(2, 2), Vector2(4, 4)), TEAL)
