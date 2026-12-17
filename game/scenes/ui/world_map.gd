extends Control
## World map overlay: the `world_map` action (M, Select/Back) opens it and pauses the game.
## M / Back again, Esc / Start (pause) or B (ui_cancel) close it. Left/right flips pages.
## Areas, screens and pages come from WorldMapData (data/world_map.json + the level scenes).
## Visited screens are bright, unvisited ones dim (GameState.visited_rooms, saved with the run).

signal opened()
signal closed()

const PIN := preload("res://assets/ui/min/map_pin.png")
const MAP_MAX := Vector2(420, 150)
## Room under the map for the area-name chips (two staggered rows).
const LABEL_ROWS := 34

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
var _page_label: Label
var _art: Texture2D
var _art_dim: Texture2D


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
	panel.add_theme_stylebox_override(&"panel", UIStyle.panel_box(10, 6))
	center.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	panel.add_child(box)
	var head := HBoxContainer.new()
	box.add_child(head)
	_title = UIStyle.title("")
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_title)
	_page_label = UIStyle.label("", UIStyle.MUTED)
	_page_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	head.add_child(_page_label)
	_canvas = Control.new()
	_canvas.custom_minimum_size = MAP_MAX + Vector2(0, LABEL_ROWS)
	_canvas.draw.connect(_draw_map)
	box.add_child(_canvas)
	box.add_child(UIStyle.divider())
	var where := HBoxContainer.new()
	where.add_theme_constant_override("separation", 6)
	box.add_child(where)
	where.add_child(UIStyle.label("You are here", UIStyle.MUTED))
	_where = UIStyle.label("")
	_where.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	where.add_child(_where)
	_hint = UIStyle.label("", UIStyle.MUTED)
	where.add_child(_hint)


func _show_page() -> void:
	var region: Dictionary = regions[page]
	_title.text = region["name"]
	_where.text = _here_text()
	var pages := _visible_pages()
	_page_label.text = "%d / %d" % [pages.find(page) + 1, pages.size()] if pages.size() > 1 else ""
	_hint.text = ("< >  Page     " if pages.size() > 1 else "") + "M / Back  Close"
	var art: Dictionary = region.get("art", {})
	_art = load(art["image"]) if art.has("image") and ResourceLoader.exists(art["image"]) else null
	_art_dim = load(art["dim"]) if _art and art.has("dim") and ResourceLoader.exists(art["dim"]) else _art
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
## Screen size on the map in pixels. Illustrated pages: the art's own grid (image size / screens).
## Flat pages: the same 30:17 shape as a real screen, as large as fits.
func cell_size() -> Vector2:
	var b: Rect2i = regions[page]["bounds"]
	if _art:
		return (_art.get_size() / Vector2(b.size)).floor()
	var w := minf(MAP_MAX.x / b.size.x, MAP_MAX.y / b.size.y * 30.0 / 17.0)
	w = clampf(floorf(w), 12.0, 64.0)
	return Vector2(w, roundf(w * 17.0 / 30.0))


func _map_origin() -> Vector2:
	var b: Rect2i = regions[page]["bounds"]
	var c := cell_size()
	var used := Vector2(b.size) * c
	return ((MAP_MAX - used) / 2.0).floor() - Vector2(b.position) * c


## Where screen `room` (page coordinates) is drawn inside the canvas.
func cell_rect(room: Vector2i) -> Rect2:
	var c := cell_size()
	if _art:
		return Rect2(_map_origin() + Vector2(room) * c, c)
	return Rect2(_map_origin() + Vector2(room) * c + Vector2.ONE, c - Vector2(2, 2))


func _draw_map() -> void:
	if regions.is_empty():
		return
	var region: Dictionary = regions[page]
	var bob := 1.0 if fmod(_blink, 0.8) < 0.4 else 0.0
	var areas: Array = region["areas"]
	var b: Rect2i = region["bounds"]
	if _art:
		var whole := Rect2(_map_origin() + Vector2(b.position) * cell_size(), _art.get_size())
		_canvas.draw_texture(_art_dim, whole.position)
		_canvas.draw_rect(whole.grow(1), UIStyle.LINE, false, 1.0)
	var here_rect := Rect2()
	var chips: Array = []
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
			if here:
				here_rect = r
			if _art:
				if seen:
					var src := Rect2(r.position - (_map_origin() + Vector2(b.position) * cell_size()), r.size)
					_canvas.draw_texture_rect_region(_art, r, src)
			else:
				UIStyle.draw_frame(_canvas, r, UIStyle.RAISE if seen else UIStyle.INK, UIStyle.TEAL if seen else UIStyle.LINE)
		if areas.size() == 1 and a["name"] == region["name"]:
			continue   # the page title already names it
		chips.append([a["name"] if seen_area else "?", box, a["scene"] == current_scene, seen_area, i])
	# Entrances to places already visited (homes, caves, dungeons).
	for p: Dictionary in region["places"]:
		var inside: bool = p["scene"] == current_scene
		if not inside and not GameState.has_visited(p["scene"]):
			continue
		var r: Rect2 = cell_rect(p["room"])
		var at: Vector2 = (r.position + r.size * (p["at"] as Vector2)).round()
		if inside:
			here_rect = r
		else:
			_canvas.draw_rect(Rect2(at - Vector2(3, 3), Vector2(6, 6)), UIStyle.INK)
			_canvas.draw_rect(Rect2(at - Vector2(2, 2), Vector2(4, 4)), UIStyle.TEAL)
	# Area names: chips under the map, alternating two rows so narrow neighbours never collide.
	var font := UIStyle.BODY_FONT
	var map_bottom := cell_rect(Vector2i(b.position.x, b.end.y - 1)).end.y
	for c: Array in chips:
		var label: String = c[0]
		var w: float = font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, UIStyle.BODY_SIZE).x
		var box: Rect2 = c[1]
		var y: float = map_bottom + 4 + (15 if int(c[4]) % 2 == 1 else 0)
		var x: float = clampf(roundf(box.get_center().x - w / 2.0), 2, MAP_MAX.x - w - 2)
		var chip := Rect2(x - 4, y, w + 8, 14)
		UIStyle.draw_frame(_canvas, chip, UIStyle.RAISE if c[3] else UIStyle.FILL, UIStyle.GOLD if c[2] else UIStyle.LINE)
		UIStyle.draw_text(_canvas, Vector2(x, y + 11), label, UIStyle.CREAM if c[3] else UIStyle.MUTED)
	# You are here: gold frame around the screen and Kiana's pin, gently bobbing.
	if here_rect.size != Vector2.ZERO:
		_canvas.draw_rect(here_rect, UIStyle.GOLD, false, 1.0)
		_canvas.draw_rect(here_rect.grow(-1), UIStyle.INK, false, 1.0)
		var at := (here_rect.position + here_rect.size * player_at).round()
		var inside_place := false
		for p: Dictionary in region["places"]:
			if p["scene"] == current_scene:
				at = (here_rect.position + here_rect.size * (p["at"] as Vector2)).round()
				inside_place = true
		if not inside_place and not _art:
			at = here_rect.get_center().round()
		_canvas.draw_texture(PIN, at - Vector2(4, 11 + bob))
