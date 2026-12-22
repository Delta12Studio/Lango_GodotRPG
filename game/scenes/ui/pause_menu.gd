extends Control
## Pause menu: Resume, Travel (sandbox mode), Quests, Settings, Save, Title screen, Quit (desktop only).
## Opens with the "pause" action (or the touch pause button) while a player is in the scene.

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
var _summary: VBoxContainer
var _was_paused: bool = false
## Combos are always available. Practice tools stay in the training ground.
var _arena_buttons: Array[Button] = []
var _combo_box: VBoxContainer
var _combo_group := 0
const GROUP_COUNTS := [5, 10, 20]
var _group_index := 0
var _preview_mode := 0
var _arena_box: VBoxContainer
var _lab_box: VBoxContainer
var _inspector := preload("res://scripts/systems/animation_inspector.gd").new()
var _spawn_index := 0
## Sandbox mode only (scripts/systems/sandbox.gd): Willowbrook <-> training ground.
var _travel_button: Button
## Arena mode (scripts/systems/arena_mode.gd): its own main page and the five-tab tool menu.
var arena_menu: ArenaMenu
var arena_inspector: AnimationInspector
## Where B goes from a page. Everything else goes back to the main page.
const PARENT_PAGE := {"lab": "arena", "inspector": "arena", "combos": "arena", "inspect": "lab"}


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
	if GameMode.is_arena():
		_show_page("main")
		opened.emit()
		return
	_arena_buttons[0].visible = ElementMagic.world_active(get_tree())
	_arena_buttons[1].visible = ElementMagic.arena_active(get_tree())
	var target := Sandbox.travel_target(_area_path())
	# Not mid screen-scroll: the area cannot change until the slide ends.
	_travel_button.visible = target != "" and not _area_busy()
	_travel_button.text = Sandbox.travel_label(_area_path())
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
	# Esc is bound to both pause and ui_cancel: on a sub-page it goes back one page,
	# like pad B. Start (pause only) still closes the whole menu.
	if visible and _current_page != "main" and event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		_go_back()
		return
	if GameMode.is_arena() and event.is_action_pressed(&"world_map"):
		# No map here: M / Back is the shortcut to the tools, and closes them again.
		get_viewport().set_input_as_handled()
		if visible:
			close()
		else:
			ArenaMode.open_menu(get_tree(), "arena")
		return
	if InputMap.has_action(&"pause") and event.is_action_pressed(&"pause") and (visible or can_open()):
		# Only take the key when the menu can really open or close: during a dialogue
		# Esc (pause and ui_cancel) must reach the dialogue box's choice list.
		get_viewport().set_input_as_handled()
		toggle()
	elif visible and event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		if _current_page == "main":
			close()
		else:
			_go_back()


func _go_back() -> void:
	if GameMode.is_arena():
		_show_page(PARENT_PAGE.get(_current_page, "main"))
	else:
		_show_page("lab" if _current_page == "inspect" else "main")


# ------------------------------------------------------------------ build
func _build() -> void:
	_dim = Panel.new()
	_dim.theme_type_variation = &"DimPanel"
	_dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_dim)

	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	# Main page: the menu on the left, a summary of the run on the right.
	var main := _page("main", "Paused", center)
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 10)
	main.add_child(cols)
	var menu := VBoxContainer.new()
	menu.custom_minimum_size.x = 108
	menu.add_theme_constant_override("separation", 3)
	cols.add_child(menu)
	if GameMode.is_arena():
		_build_arena_main(menu)
	else:
		_build_main(menu)
	var vline := ColorRect.new()
	vline.color = UIStyle.LINE
	vline.custom_minimum_size = Vector2(1, 0)
	cols.add_child(vline)
	_summary = VBoxContainer.new()
	_summary.custom_minimum_size.x = 136
	_summary.add_theme_constant_override("separation", 2)
	cols.add_child(_summary)
	_footer(main, "A  Select     B  Back")
	_status = Label.new()
	_status.add_theme_color_override("font_color", UIStyle.TEAL)
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_status.set_anchors_preset(Control.PRESET_FULL_RECT)
	_status.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	main.get_child(main.get_child_count() - 1).add_child(_status)

	if GameMode.is_arena():
		_build_arena_pages(center)
	else:
		_build_world_pages(center)
	_build_shared_pages(center)


func _build_main(menu: VBoxContainer) -> void:
	_menu_button(menu, "Resume", close)
	_travel_button = _menu_button(menu, "Travel", _on_travel)
	_menu_button(menu, "Quests", func(): _show_page("quests"))
	_menu_button(menu, "Collection", func(): _show_page("collection"))
	_menu_button(menu, "Settings", func(): _show_page("settings"))
	_arena_buttons = [_menu_button(menu, "Combos", func(): _show_page("combos")),
			_menu_button(menu, "Arena Tools", func(): _show_page("arena"))]
	_menu_button(menu, "Save", _on_save)
	_menu_button(menu, "Title Screen", _on_title)
	if not OS.has_feature("web") and not OS.has_feature("mobile"):
		_menu_button(menu, "Quit Game", func(): get_tree().quit())


func _build_arena_main(menu: VBoxContainer) -> void:
	_menu_button(menu, "Resume", close)
	_menu_button(menu, "Restart Encounter", restart_encounter)
	_menu_button(menu, "Arena Menu", func(): _show_page("arena"))
	_menu_button(menu, "Controls", func(): _show_page("controls"))
	_menu_button(menu, "Settings", func(): _show_page("settings"))
	_menu_button(menu, "Save", _on_save)
	if not OS.has_feature("web") and not OS.has_feature("mobile"):
		_menu_button(menu, "Quit Game", func(): get_tree().quit())


## Closes the menu and starts the last encounter again (ArenaMode.encounter).
func restart_encounter() -> void:
	close()
	get_tree().get_first_node_in_group(&"main").restart_arena()


func _build_arena_pages(center: CenterContainer) -> void:
	var tools := _page("arena", "Arena Menu", center)
	tools.add_theme_constant_override("separation", 4)
	arena_menu = ArenaMenu.new()
	tools.add_child(arena_menu)
	arena_menu.setup(self)
	_footer(tools, "LB / RB  Tab   Left / Right  Change   A  Select   B  Back")
	var inspector := _page("inspector", "Animation Inspector", center)
	arena_inspector = AnimationInspector.new()
	inspector.add_child(arena_inspector)
	arena_inspector.setup()
	var controls := _page("controls", "Controls", center)
	controls.add_theme_constant_override("separation", 3)
	ControlsList.fill(controls, ControlsList.arena_rows())
	_back_row(controls)


func _build_world_pages(center: CenterContainer) -> void:
	var quests := _page("quests", "Quests", center)
	_quest_list = VBoxContainer.new()
	_quest_list.custom_minimum_size = Vector2(260, 0)
	_quest_list.add_theme_constant_override("separation", 3)
	quests.add_child(_quest_list)
	_back_row(quests)

	var collection := _page("collection", "Collection", center)
	_collection_box = VBoxContainer.new()
	_collection_box.custom_minimum_size = Vector2(280, 0)
	_collection_box.add_theme_constant_override("separation", 2)
	collection.add_child(_collection_box)
	_back_row(collection)

	var arena := _page("arena", "Arena Tools", center)
	_arena_box = VBoxContainer.new()
	_arena_box.add_theme_constant_override("separation", 3)
	arena.add_child(_arena_box)
	_back_row(arena)


func _build_shared_pages(center: CenterContainer) -> void:
	var combos := _page("combos", "Combos", center)
	_combo_box = VBoxContainer.new()
	_combo_box.add_theme_constant_override("separation", 1)
	combos.add_child(_combo_box)
	_back_row(combos)

	var lab_page := _page("lab", "Combat Lab" if GameMode.is_arena() else "Spell Laboratory", center)
	_lab_box = VBoxContainer.new()
	lab_page.add_child(_lab_box)
	_footer(lab_page, "Left / right to browse    F6 Pause    F7 Step    F8 Lab")
	# The arena menu has an inspector for every fighter: this one compares poses beside the lab.
	var inspect_page := _page("inspect", _pose_page_name(), center)
	inspect_page.add_child(_inspector)
	_footer(inspect_page, "Left / right to browse    F6 Play / pause    F7 Next frame")

	var settings := _page("settings", "Settings", center)
	_settings_box = VBoxContainer.new()
	_settings_box.add_theme_constant_override("separation", 3)
	settings.add_child(_settings_box)
	_back_row(settings)


func _pose_page_name() -> String:
	return "Pose Comparison" if GameMode.is_arena() else "Animation Inspector"


func _page(id: String, title: String, parent: Control) -> VBoxContainer:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override(&"panel", UIStyle.panel_box(12, 8))
	parent.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 6)
	panel.add_child(box)
	box.add_child(UIStyle.title(title))
	box.add_child(UIStyle.divider())
	_pages[id] = panel
	return box


## Divider and a muted hint line at the bottom of a page.
func _footer(parent: Control, hint: String) -> void:
	parent.add_child(UIStyle.divider())
	var row := Control.new()
	row.custom_minimum_size = Vector2(0, 12)
	parent.add_child(row)
	var l := UIStyle.label(hint, UIStyle.MUTED)
	row.add_child(l)


func _back_row(parent: Control) -> void:
	parent.add_child(UIStyle.divider())
	var row := HBoxContainer.new()
	parent.add_child(row)
	var b := _menu_button(row, "Back", _go_back)
	b.custom_minimum_size.x = 60
	var hint := UIStyle.label("B  Back", UIStyle.MUTED)
	hint.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	row.add_child(hint)


func _area_path() -> String:
	var main := get_tree().get_first_node_in_group(&"main")
	return main.area.scene_file_path if main and main.area else ""


func _area_busy() -> bool:
	var main := get_tree().get_first_node_in_group(&"main")
	return main == null or main.area == null or main.area.is_transitioning()


## Sandbox travel: refills hearts, mana and ammo, then changes area.
func _on_travel() -> void:
	var main := get_tree().get_first_node_in_group(&"main")
	var target := Sandbox.travel_target(_area_path())
	if target == "" or main == null or main.area.is_transitioning():
		return
	close()
	Sandbox.refill()
	Audio.sfx(&"stairs")
	main.change_area(target, Sandbox.TOWN_SPAWN if target == Sandbox.TOWN else &"start")


func _menu_button(parent: Control, text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.pressed.connect(cb)
	b.mouse_entered.connect(b.grab_focus)
	parent.add_child(b)
	return b


## Left and right walk through a row of buttons. Left to the engine, the nearest button by
## position wins and a short one next to a long one can never be reached on a gamepad.
func _link_row(row: Control) -> void:
	for i in row.get_child_count() - 1:
		var a := row.get_child(i) as Control
		var b := row.get_child(i + 1) as Control
		a.focus_neighbor_right = a.get_path_to(b)
		b.focus_neighbor_left = b.get_path_to(a)


# ------------------------------------------------------------------ main page summary
func _fill_summary() -> void:
	for c in _summary.get_children():
		_summary.remove_child(c)
		c.queue_free()
	if GameMode.is_arena():
		_fill_arena_summary()
		return
	var active := ""
	var step := ""
	for qid in GameState.quests:
		var q: Dictionary = GameState.quests[qid]
		if bool(q["completed"]):
			continue
		var data := GameState.get_quest(StringName(qid))
		active = String(data.get("title", qid))
		var stages: Array = data.get("stages", [])
		if int(q["stage"]) < stages.size():
			step = String(stages[int(q["stage"])].get("text", ""))
		break
	_summary.add_child(UIStyle.label("Active quest", UIStyle.MUTED))
	_summary.add_child(_wrapped(active if active != "" else "None yet. Talk to people!",
			UIStyle.CREAM if active != "" else UIStyle.MUTED))
	if step != "":
		_summary.add_child(_wrapped(step, UIStyle.MUTED))
	var gap := Control.new()
	gap.custom_minimum_size.y = 4
	_summary.add_child(gap)
	var hp: Array = GameState.collection_count("heart_pieces")
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	var heart := TextureRect.new()
	heart.texture = load("res://assets/ui/secrets/heart_frame_%d.png" % GameState.heart_piece_progress())
	heart.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	row.add_child(heart)
	var counts := VBoxContainer.new()
	counts.add_theme_constant_override("separation", 0)
	counts.add_child(UIStyle.label("Heart pieces", UIStyle.MUTED))
	counts.add_child(UIStyle.label("%d of %d" % hp))
	row.add_child(counts)
	_summary.add_child(row)
	var t := int(GameState.play_time)
	var time_row := HBoxContainer.new()
	time_row.add_child(UIStyle.label("Play time", UIStyle.MUTED))
	var tl := UIStyle.label("%d:%02d" % [t / 3600, (t / 60) % 60])
	tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	time_row.add_child(tl)
	_summary.add_child(time_row)


func _fill_arena_summary() -> void:
	var trials := get_tree().get_first_node_in_group(&"combat_trials") as CombatTrials
	if trials == null:
		return
	var what := "Free practice"
	if trials.is_running():
		what = CombatTrials.TRIALS[trials.current].name
	var on := PackedStringArray()
	for tool in [["Invincible", trials.infinite_player], ["Infinite ammunition", trials.infinite_ammo],
			["Infinite enemy health", trials.infinite_enemy], ["Enemy AI frozen", Enemy.ai_frozen],
			["No cooldowns", ElementMagic.no_cooldowns], ["Slow motion", trials.game_speed != 1.0]]:
		if tool[1]:
			on.append(tool[0])
	for pair in [["Encounter", what], ["Enemies left", str(ArenaDiagnostics.enemy_count(get_tree()))],
			["Tools on", "\n".join(on) if not on.is_empty() else "None"]]:
		_summary.add_child(UIStyle.label(pair[0], UIStyle.MUTED))
		_summary.add_child(_wrapped(pair[1], UIStyle.CREAM))


func _wrapped(text: String, color: Color) -> Label:
	var l := UIStyle.label(text, color)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 136
	return l


func _show_page(id: String) -> void:
	_current_page = id
	for p in _pages:
		_pages[p].visible = p == id
	if id == "main":
		_fill_summary()
	elif id == "quests":
		_fill_quests()
	elif id == "settings":
		_fill_settings()
	elif id == "collection":
		_fill_collection()
	elif id == "combos":
		_fill_combos()
	elif id == "arena" and GameMode.is_arena():
		# The lab keeps settings of its own while it runs: the tools here would fight it.
		var trials := get_tree().get_first_node_in_group(&"combat_trials") as CombatTrials
		if trials:
			trials.lab.finish()   # closing the menu with Run or Esc keeps it going
		arena_menu.open()
		return   # it focuses its own first row
	elif id == "inspector":
		arena_inspector.open()
		return
	elif id == "arena":
		_fill_arena()
	elif id == "lab":
		_fill_lab()
	elif id == "inspect":
		var arena := get_tree().get_first_node_in_group(&"combat_trials") as CombatTrials
		if not arena or arena.is_running():
			_show_page("main")
			return
		_inspector.prepare(self, arena.lab)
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
		_quest_list.remove_child(c)   # now, so focus lands on the new buttons
		c.queue_free()
	if GameState.quests.is_empty():
		_quest_list.add_child(_small_label("No quests yet. Talk to people!", UIStyle.MUTED))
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
					UIStyle.MUTED if want_done else UIStyle.CREAM))
			if not want_done:
				var stages: Array = data.get("stages", [])
				var stage := int(q["stage"])
				if stage < stages.size():
					var l := _small_label(String(stages[stage].get("text", "")), UIStyle.MUTED)
					l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
					l.custom_minimum_size.x = 260
					_quest_list.add_child(l)


# ------------------------------------------------------------------ collection page
# Pieces of Heart and secrets (data/secrets.json): the next heart's quarters, totals, and per area.
func _fill_collection() -> void:
	for c in _collection_box.get_children():
		_collection_box.remove_child(c)   # now, so focus lands on the new buttons
		c.queue_free()
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 8)
	top.alignment = BoxContainer.ALIGNMENT_CENTER
	_collection_box.add_child(top)
	var heart := TextureRect.new()
	heart.texture = load("res://assets/ui/secrets/heart_frame_%d.png" % GameState.heart_piece_progress())
	heart.custom_minimum_size = heart.texture.get_size() * 2   # exact 2x, stays crisp
	heart.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	heart.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	top.add_child(heart)
	var hp: Array = GameState.collection_count("heart_pieces")
	var sc: Array = GameState.collection_count("secrets")
	var counts := VBoxContainer.new()
	counts.alignment = BoxContainer.ALIGNMENT_CENTER
	counts.add_child(_small_label("Pieces of Heart: %d of %d" % hp, UIStyle.CREAM))
	counts.add_child(_small_label("Secrets: %d of %d" % sc, UIStyle.TEAL))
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
				UIStyle.GOLD if done else UIStyle.MUTED))


func _small_label(text: String, color: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_color_override("font_color", color)
	return l


# ------------------------------------------------------------------ settings page
func _fill_settings() -> void:
	for c in _settings_box.get_children():
		_settings_box.remove_child(c)   # now, so focus lands on the new buttons
		c.queue_free()
	var s: Dictionary = SaveManager.settings
	if not GameMode.is_arena():   # nothing to lose there: Save writes on request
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


# ------------------------------------------------------------------ element combos (training ground)
const ELEMENT_ICONS := [
	preload("res://assets/ui/elements/fire.png"), preload("res://assets/ui/elements/ice.png"),
	preload("res://assets/ui/elements/lightning.png"), preload("res://assets/ui/elements/earth.png"),
	preload("res://assets/ui/elements/water.png"),
]


## Five pages that fit the 480x270 screen: singles, pairs (two pages), triples (two pages).
func _combo_pages() -> Array:
	var by_size := [[], [], []]
	for k in ElementSpells.all_keys():
		by_size[k.length() - 1].append(k)
	return [by_size[0], by_size[1].slice(0, 6), by_size[1].slice(6), by_size[2].slice(0, 12), by_size[2].slice(12)]


func _fill_combos() -> void:
	for c in _combo_box.get_children():
		_combo_box.remove_child(c)   # now, so focus lands on the new buttons
		c.queue_free()
	var pages := _combo_pages()
	_combo_group = clampi(_combo_group, 0, pages.size() - 1)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 6)
	_combo_box.add_child(top)
	var titles := ["1 element", "2 elements", "2 elements", "3 elements", "3 elements"]
	var group := _menu_button(top, "%s  %d/%d  >" % [titles[_combo_group], _combo_group + 1, pages.size()], func():
		_combo_group = (_combo_group + 1) % pages.size()
		_fill_combos()
		_first_button(_combo_box).grab_focus())
	group.custom_minimum_size.x = 110
	var mode := _menu_button(top, "", func(): pass)
	var refresh := func(): mode.text = "Cast: %s  >" % ["Forward", "Around", "Conjure" if GameMode.is_arena() else "Imbue", "Self"][_preview_mode]
	refresh.call()
	mode.pressed.connect(func():
		_preview_mode = (_preview_mode + 1) % (4 if GameMode.is_arena() else 3)
		refresh.call())
	top.add_child(_small_label("* = cast at least once", UIStyle.MUTED))
	var keys: Array = pages[_combo_group]
	var wide := _combo_group < 3
	var grid := GridContainer.new()
	grid.columns = 1 if wide else 2
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 1)
	_combo_box.add_child(grid)
	for k: String in keys:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 3)
		grid.add_child(row)
		var icons := HBoxContainer.new()
		icons.add_theme_constant_override("separation", 0)
		icons.custom_minimum_size.x = 48
		row.add_child(icons)
		for e in ElementSpells.elements_of(k):
			var t := TextureRect.new()
			t.texture = ELEMENT_ICONS[e]
			t.stretch_mode = TextureRect.STRETCH_KEEP
			icons.add_child(t)
		var name := _menu_button(row, ("* " if ElementMagic.tried.has(k) else "") + ElementSpells.spell_name(k),
				_preview_spell.bind(k))
		name.add_theme_color_override("font_color", ElementSpells.COLORS[ElementSpells.dominant(k)])
		name.custom_minimum_size.x = 117
		name.clip_text = true
		var cd := _small_label("%s s" % str(ElementSpells.cooldown(k)), UIStyle.CREAM)
		cd.custom_minimum_size.x = 28
		row.add_child(cd)
		if wide:
			row.add_child(_small_label(ElementSpells.describe(k), UIStyle.MUTED))
	_combo_box.add_child(_small_label("Select a spell to cast. Hold Space/F/RT to build your own.", UIStyle.MUTED))


func _preview_spell(key: String) -> void:
	var magic := _arena_magic()
	if magic == null or not magic.active():
		return
	if magic.player.state != magic.player.State.MOVE:
		# Casting sets her state: it must not interrupt a swing or a fade, or revive her.
		Audio.sfx(&"ui_error")
		return
	var trials := get_tree().get_first_node_in_group(&"combat_trials") as CombatTrials
	if trials != null and not trials.is_running():
		magic.cooldowns.erase(key)   # free previews are for practice, not for heart piece trials
	elif magic.cooldown_left(key) > 0.0:
		Audio.sfx(&"ui_error")
		return
	magic.cancel()
	magic.stop_spray()
	magic.queue.assign(ElementSpells.elements_of(key))
	close()
	magic.release(_preview_mode)


func _spawn(trials: CombatTrials, count: int, mixed := false, dummy := false) -> void:
	if trials.is_running():
		_status_note("Finish the trial first")
		return
	if count == 1 and not dummy:
		trials.spawn_practice(_spawn_index)
	elif not mixed and not dummy and CombatTrials.PRACTICE[_spawn_index][0].ends_with("(boss)"):
		_status_note("Bosses spawn individually. Choose Spawn it.")
		return
	elif not trials.spawn_group(0 if dummy else _spawn_index, count, mixed, dummy):
		_status_note("Clear the arena to make room.")
		return
	close()


func _arena_magic() -> ElementMagic:
	var p := get_tree().get_first_node_in_group(&"player")
	return p.get(&"elements") if p else null


func _fill_arena() -> void:
	for c in _arena_box.get_children():
		_arena_box.remove_child(c)   # now, so focus lands on the new buttons
		c.queue_free()
	var trials := get_tree().get_first_node_in_group(&"combat_trials") as CombatTrials
	if trials == null:
		return
	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation", 12)
	_arena_box.add_child(columns)
	var left := VBoxContainer.new()
	var right := VBoxContainer.new()
	for column in [left, right]:
		column.add_theme_constant_override("separation", 2)
		columns.add_child(column)
	left.custom_minimum_size.x = 192
	var pick := _menu_button(left, "", func(): pass)
	var label := func(): pick.text = "< %s >" % CombatTrials.PRACTICE[_spawn_index][0]
	label.call()
	pick.pressed.connect(func():
		_spawn_index = (_spawn_index + 1) % CombatTrials.PRACTICE.size()
		label.call())
	pick.gui_input.connect(func(ev: InputEvent):
		var step := int(ev.is_action_pressed(&"ui_right")) - int(ev.is_action_pressed(&"ui_left"))
		if step != 0:
			_spawn_index = wrapi(_spawn_index + step, 0, CombatTrials.PRACTICE.size())
			label.call()
			pick.accept_event())
	_menu_button(left, "Spawn it", func(): _spawn(trials, 1))
	var group := _menu_button(left, "", func(): pass)
	var refresh := func(): group.text = "Group size    %d  >" % GROUP_COUNTS[_group_index]
	group.pressed.connect(func():
		_group_index = (_group_index + 1) % GROUP_COUNTS.size()
		refresh.call())
	refresh.call()
	_menu_button(left, "Spawn group", func(): _spawn(trials, GROUP_COUNTS[_group_index]))
	_menu_button(left, "Spawn mixed group", func(): _spawn(trials, GROUP_COUNTS[_group_index], true))
	_menu_button(left, "Spawn dummy", func(): _spawn(trials, 1, false, true))
	_menu_button(left, "Clear the arena", func():
		if trials.is_running():
			_status_note("Finish the trial first")
			return
		trials.clear_practice()
		_status_note("Arena cleared"))
	if not trials.is_running():
		_menu_button(left, "Spell Laboratory", func(): _show_page("lab"))
	else:
		_menu_button(left, "Preview spells", func(): _show_page("combos"))
	_settings_box_target(right)
	if not trials.is_running():
		_toggle_row("Infinite player health", trials.infinite_player, func(v): trials.infinite_player = v)
		_toggle_row("Infinite enemy health", trials.infinite_enemy, func(v): trials.infinite_enemy = v)
	_toggle_row("No cooldowns", ElementMagic.no_cooldowns, func(v):
		ElementMagic.no_cooldowns = v
		var m := _arena_magic()
		if m and v:
			m.reset_cooldowns())
	_toggle_row("Damage numbers", DamageNumbers.enabled, func(v):
		DamageNumbers.enabled = v
		SaveManager.set_setting("arena_damage_numbers", v))
	_toggle_row("Show DPS", trials.show_dps, func(v): trials.show_dps = v)
	_option_row("Camera shake", ["Off", "50%", "100%", "150%"], roundi(trials.shake_scale * 2),
			func(i): trials.shake_scale = i * 0.5)
	_settings_box_target(null)
	_menu_button(right, "Reset spell queue", func():
		_arena_magic().cancel()
		_status_note("Spell queue cleared"))
	_menu_button(right, "Reset all cooldowns", func():
		_arena_magic().reset_cooldowns()
		_status_note("Cooldowns reset"))
	_arena_note = _small_label("", UIStyle.TEAL)
	_arena_box.add_child(_arena_note)


var _arena_note: Label


func _lab_pick(column: VBoxContainer, lab: Node, field: String, choices: Array) -> void:
	var button := _menu_button(column, "", func(): pass)
	var change := func(step: int):
		var i := wrapi(int(lab.get(field)) + step, 0, choices.size())
		lab.set(field, i)
		button.text = "< %s >" % choices[i]
	change.call(0)
	button.pressed.connect(change.bind(1))
	button.gui_input.connect(func(event: InputEvent):
		var step := int(event.is_action_pressed(&"ui_right")) - int(event.is_action_pressed(&"ui_left"))
		if step != 0:
			change.call(step)
			button.accept_event())


func _fill_lab() -> void:
	for c in _lab_box.get_children():
		_lab_box.remove_child(c)
		c.queue_free()
	var arena := get_tree().get_first_node_in_group(&"combat_trials") as CombatTrials
	if not arena or arena.is_running():
		return
	var lab := arena.lab
	lab.prepare(self)
	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation", 10)
	_lab_box.add_child(columns)
	var left := VBoxContainer.new()
	var right := VBoxContainer.new()
	for column in [left, right]:
		column.add_theme_constant_override("separation", 2)
		columns.add_child(column)
	left.custom_minimum_size.x = 197
	var names := []
	for key in lab.keys:
		names.append("%s   %s" % [key, ElementSpells.spell_name(key)])
	_lab_pick(left, lab, "spell", names)
	_lab_pick(left, lab, "mode", lab.ARSENAL_MODES if GameMode.is_arena() else lab.MODES)
	_lab_pick(left, lab, "aim", lab.DIRECTIONS)
	_lab_pick(left, lab, "cycle", lab.LOOPS)
	_lab_pick(left, lab, "speed", ["Speed 25%", "Speed 50%", "Speed 75%", "Speed 100%"])
	_menu_button(left, "Run selection", lab.run)
	var targets := HBoxContainer.new()
	left.add_child(targets)
	_menu_button(targets, "+ Dummy", func(): _spawn(arena, 1, false, true))
	_menu_button(targets, "+ Moving", func(): _spawn(arena, 1, true))
	_link_row(targets)
	_menu_button(left, "Reset effects and targets", func():
		arena.clear_practice()
		_arena_magic().reset_cooldowns())
	var tools := HBoxContainer.new()
	left.add_child(tools)
	_menu_button(tools, _pose_page_name(), func(): _show_page("inspect"))
	_menu_button(tools, "End lab", func():
		lab.finish()
		_show_page("arena"))
	_link_row(tools)
	_settings_box_target(right)
	_toggle_row("Infinite player health", arena.infinite_player, func(v): arena.infinite_player = v)
	_toggle_row("Infinite enemy health", arena.infinite_enemy, func(v): arena.infinite_enemy = v)
	_toggle_row("No cooldowns", ElementMagic.no_cooldowns, func(v):
		ElementMagic.no_cooldowns = v
		if v:
			_arena_magic().reset_cooldowns())
	_toggle_row("Hitboxes", HitboxDebug.enabled, func(v): HitboxDebug.enabled = v)
	_toggle_row("Damage areas", lab.zones, func(v): lab.zones = v; lab.queue_redraw())
	_toggle_row("Frame counter", lab.frames, func(v): lab.frames = v)
	_toggle_row("Sigils", not get_tree().root.get_meta(&"hide_sigils", false),
		func(v): get_tree().root.set_meta(&"hide_sigils", not v))
	_toggle_row("Lighting", not get_tree().root.get_meta(&"hide_spell_light", false),
		func(v): get_tree().root.set_meta(&"hide_spell_light", not v))
	_toggle_row("Camera shake", arena.shake_scale > 0, func(v): arena.shake_scale = 1.0 if v else 0.0)
	_settings_box_target(null)


func _status_note(text: String) -> void:
	Audio.sfx(&"ui_select")
	if is_instance_valid(_arena_note):
		_arena_note.text = text


## _toggle_row() adds rows to the settings box; point it at another box for a moment.
var _row_target: VBoxContainer


func _settings_box_target(box: VBoxContainer) -> void:
	if box == null:
		_settings_box = _row_target if _row_target else _settings_box
		_row_target = null
		return
	_row_target = _settings_box
	_settings_box = box
