extends Control
## Pause menu: Resume, Quests, Settings, Save, Title screen, Quit (desktop only).
## Opens with the "pause" action (or the touch pause button) while a player is in the scene.

const CURSOR := preload("res://assets/ui/cursor.png")
const TITLE_SCENE := "res://scenes/ui/title_screen.tscn"

signal opened()
signal closed()

var _dim: Panel
var _pages: Dictionary = {}
var _current_page: String = ""
var _collection_box: VBoxContainer
var _quest_list: VBoxContainer
var _settings_box: VBoxContainer
var _status: Label
var _was_paused: bool = false


func _ready() -> void:
	add_to_group(&"pause_menu")
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_build()
	visible = false


func is_open() -> bool:
	return visible


func can_open() -> bool:
	var map := get_tree().get_first_node_in_group(&"world_map")
	return get_tree().get_first_node_in_group("player") != null and not DialogueManager.is_active() \
			and not (map and map.is_open())


func open() -> void:
	if visible or not can_open():
		return
	_was_paused = get_tree().paused
	get_tree().paused = true
	visible = true
	Audio.sfx(&"pause_open")
	_status.text = ""
	_show_page("main")
	opened.emit()


func close() -> void:
	if not visible:
		return
	visible = false
	Audio.sfx(&"pause_close")
	get_tree().paused = _was_paused
	GameState.guard_menu_input()   # B that closed the menu must not dodge on the way out
	closed.emit()


func toggle() -> void:
	if visible:
		close()
	else:
		open()


func _unhandled_input(event: InputEvent) -> void:
	if InputMap.has_action(&"pause") and event.is_action_pressed(&"pause"):
		get_viewport().set_input_as_handled()
		toggle()
	elif visible and event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		if _current_page == "main":
			close()
		else:
			_show_page("main")


# ------------------------------------------------------------------ build
func _build() -> void:
	_dim = Panel.new()
	_dim.theme_type_variation = &"DimPanel"
	_dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_dim)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var main := _page("main", "Paused", center)
	_menu_button(main, "Resume", close)
	_menu_button(main, "Quests", func(): _show_page("quests"))
	_menu_button(main, "Collection", func(): _show_page("collection"))
	_menu_button(main, "Settings", func(): _show_page("settings"))
	_menu_button(main, "Save", _on_save)
	_menu_button(main, "Title Screen", _on_title)
	if not OS.has_feature("web") and not OS.has_feature("mobile"):
		_menu_button(main, "Quit Game", func(): get_tree().quit())
	_status = Label.new()
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.add_theme_color_override("font_color", Color(0.3, 0.94, 0.82))
	main.add_child(_status)

	var quests := _page("quests", "Quests", center)
	_quest_list = VBoxContainer.new()
	_quest_list.custom_minimum_size = Vector2(260, 0)
	_quest_list.add_theme_constant_override("separation", 4)
	quests.add_child(_quest_list)
	_menu_button(quests, "Back", func(): _show_page("main"))

	var collection := _page("collection", "Collection", center)
	_collection_box = VBoxContainer.new()
	_collection_box.custom_minimum_size = Vector2(280, 0)
	_collection_box.add_theme_constant_override("separation", 1)
	collection.add_child(_collection_box)
	_menu_button(collection, "Back", func(): _show_page("main"))

	var settings := _page("settings", "Settings", center)
	_settings_box = VBoxContainer.new()
	settings.add_child(_settings_box)
	_menu_button(settings, "Back", func(): _show_page("main"))


func _page(id: String, title: String, parent: Control) -> VBoxContainer:
	var panel := PanelContainer.new()
	parent.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 1)
	panel.add_child(box)
	var t := Label.new()
	t.text = title
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.add_theme_font_size_override("font_size", 32)
	t.add_theme_color_override("font_color", Color(1, 0.84, 0.36))
	box.add_child(t)
	_pages[id] = panel
	return box


func _menu_button(parent: Control, text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.pressed.connect(cb)
	b.mouse_entered.connect(b.grab_focus)
	parent.add_child(b)
	return b


func _show_page(id: String) -> void:
	_current_page = id
	for p in _pages:
		_pages[p].visible = p == id
	if id == "quests":
		_fill_quests()
	elif id == "settings":
		_fill_settings()
	elif id == "collection":
		_fill_collection()
	var first := _first_button(_pages[id])
	if first:
		first.grab_focus()


func _first_button(node: Node) -> Control:
	for c in node.get_children():
		if c is BaseButton or c is Slider:
			return c
		var found := _first_button(c)
		if found:
			return found
	return null


# ------------------------------------------------------------------ quests page
func _fill_quests() -> void:
	for c in _quest_list.get_children():
		c.queue_free()
	if GameState.quests.is_empty():
		_quest_list.add_child(_small_label("No quests yet. Talk to people!", Color(0.7, 0.68, 0.85)))
		return
	# Active first, then completed.
	for want_done in [false, true]:
		for qid in GameState.quests:
			var q: Dictionary = GameState.quests[qid]
			if bool(q["completed"]) != want_done:
				continue
			var data := GameState.get_quest(StringName(qid))
			var title := String(data.get("title", qid))
			_quest_list.add_child(_small_label(("(done) " if want_done else "") + title,
					Color(0.6, 0.6, 0.7) if want_done else Color(1, 0.96, 0.77)))
			if not want_done:
				var stages: Array = data.get("stages", [])
				var stage := int(q["stage"])
				if stage < stages.size():
					var l := _small_label(String(stages[stage].get("text", "")), Color(0.86, 0.84, 1))
					l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
					l.custom_minimum_size.x = 260
					_quest_list.add_child(l)


# ------------------------------------------------------------------ collection page
# Pieces of Heart and secrets (data/secrets.json): the next heart's quarters, totals, and per area.
func _fill_collection() -> void:
	for c in _collection_box.get_children():
		c.queue_free()
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 8)
	top.alignment = BoxContainer.ALIGNMENT_CENTER
	_collection_box.add_child(top)
	var heart := TextureRect.new()
	heart.texture = load("res://assets/ui/secrets/heart_frame_%d.png" % GameState.heart_piece_progress())
	heart.custom_minimum_size = heart.texture.get_size() * 2
	heart.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	heart.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	top.add_child(heart)
	var hp: Array = GameState.collection_count("heart_pieces")
	var sc: Array = GameState.collection_count("secrets")
	var counts := VBoxContainer.new()
	counts.alignment = BoxContainer.ALIGNMENT_CENTER
	counts.add_child(_small_label("Pieces of Heart: %d of %d" % hp, Color(1, 0.96, 0.77)))
	counts.add_child(_small_label("Secrets: %d of %d" % sc, Color(0.31, 0.94, 0.82)))
	top.add_child(counts)
	var areas: Array[String] = []
	for kind in ["heart_pieces", "secrets"]:
		for e in GameState.secret_db.get(kind, []):
			if not areas.has(String(e.get("area", ""))):
				areas.append(String(e.get("area", "")))
	for area in areas:
		var h := [0, 0]
		var k := [0, 0]
		for e in GameState.secret_db.get("heart_pieces", []):
			if String(e.get("area", "")) == area:
				h[1] += 1
				h[0] += int(GameState.has_heart_piece(StringName(e.get("id", ""))))
		for e in GameState.secret_db.get("secrets", []):
			if String(e.get("area", "")) == area:
				k[1] += 1
				k[0] += int(GameState.is_secret_found(StringName(e.get("id", ""))))
		var done: bool = h[0] == h[1] and k[0] == k[1]
		_collection_box.add_child(_small_label("%s:  hearts %d/%d,  secrets %d/%d%s" % [area, h[0], h[1], k[0], k[1], "  (all found!)" if done else ""],
				Color(1, 0.84, 0.36) if done else Color(0.86, 0.84, 1)))


func _small_label(text: String, color: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_color_override("font_color", color)
	return l


# ------------------------------------------------------------------ settings page
func _fill_settings() -> void:
	for c in _settings_box.get_children():
		c.queue_free()
	var s: Dictionary = SaveManager.settings
	_toggle_row("Autosave", s.get("autosave", true), func(v): SaveManager.set_setting("autosave", v))
	_option_row("Touch controls", ["Auto", "On", "Off"], int(s.get("touch_controls", 0)),
			func(i): SaveManager.set_setting("touch_controls", i))
	_volume_row("Music", "music_volume", "Music")
	_volume_row("Sounds", "sfx_volume", "SFX")
	if not OS.has_feature("web") and not OS.has_feature("mobile"):
		_toggle_row("Fullscreen", s.get("fullscreen", false), func(v): SaveManager.set_setting("fullscreen", v))


func _row(text: String) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.custom_minimum_size = Vector2(220, 0)
	var l := Label.new()
	l.text = text
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(l)
	_settings_box.add_child(row)
	return row


func _toggle_row(text: String, value: bool, cb: Callable) -> void:
	var row := _row(text)
	var b := Button.new()
	b.toggle_mode = true
	b.button_pressed = value
	b.text = "On" if value else "Off"
	b.custom_minimum_size.x = 56
	b.toggled.connect(func(on): b.text = "On" if on else "Off"; cb.call(on))
	b.mouse_entered.connect(b.grab_focus)
	row.add_child(b)


func _option_row(text: String, options: Array, index: int, cb: Callable) -> void:
	var row := _row(text)
	var b := Button.new()
	b.custom_minimum_size.x = 56
	b.text = options[index]
	b.set_meta("i", index)
	b.pressed.connect(func():
		var i: int = (int(b.get_meta("i")) + 1) % options.size()
		b.set_meta("i", i)
		b.text = options[i]
		cb.call(i))
	b.mouse_entered.connect(b.grab_focus)
	row.add_child(b)


func _volume_row(text: String, key: String, bus: String) -> void:
	if AudioServer.get_bus_index(bus) == -1:
		return
	var row := _row(text)
	var slider := HSlider.new()
	slider.min_value = 0
	slider.max_value = 10
	slider.step = 1
	slider.custom_minimum_size = Vector2(80, 12)
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	slider.value = float(SaveManager.settings.get(key, 8))
	slider.value_changed.connect(func(v): SaveManager.set_setting(key, int(v)))
	row.add_child(slider)


# ------------------------------------------------------------------ actions
func _on_save() -> void:
	var slot := SaveManager.current_slot
	if slot < 0:
		# Direct scene launches have no selected file. Never overwrite an existing run.
		for i in SaveManager.SLOT_COUNT:
			if not SaveManager.has_slot_data(i):
				slot = i
				break
		if slot < 0:
			_status.text = "No empty save file."
			Audio.sfx(&"ui_error")
			return
	var ok: bool = SaveManager.save_game(slot)
	_status.text = "Saved!" if ok else "Could not save."
	Audio.sfx(&"save_chime" if ok else &"ui_error")


func _on_title() -> void:
	close()
	get_tree().paused = false
	get_tree().change_scene_to_file(TITLE_SCENE)
