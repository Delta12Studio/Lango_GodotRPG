extends Control
## Title screen: Continue / New Game / Load Game / Controls / Quit, with a 3-slot picker.
## After a slot is chosen it changes to `game_scene`; the world reads SaveManager.checkpoint
## (empty on a new game) to pick the starting room and spawn point.

const GLIMMER := preload("res://assets/ui/glimmer.png")

@export_file("*.tscn") var game_scene: String = "res://scenes/core/main.tscn"

enum PickMode { NEW, LOAD }

var _menu: VBoxContainer
var _slots_panel: PanelContainer
var _slots_box: VBoxContainer
var _slots_title: Label
var _pick_mode: PickMode = PickMode.NEW
var _confirm_slot: int = -1
var _stars: Array = []
var _time: float = 0.0
var _title: Label
var _subtitle: Label
var _controls_panel: PanelContainer

## Shown by the Controls button: action, keyboard, gamepad.
const CONTROLS := [
	["Move", "WASD / Arrows", "Left stick / D-pad"],
	["Run (hold)", "Shift", "B"],
	["Sword (hold: spin)", "J / Z", "A"],
	["Dash", "K / X", "B"],
	["Talk / open", "E / Enter / C", "Y"],
	["Shield (hold)", "U / V", "LB / LT"],
	["Use item", "L / Q", "X"],
	["Switch item", "Tab", "RB"],
	["Hold to queue, release to cast", "F / Space", "RT"],
	["Pause", "Esc / P", "Start"],
	["World map", "M", "Back / Select"],
	["Menus: confirm / back", "Enter / Esc", "A / B"],
]


func _ready() -> void:
	get_tree().paused = false
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in 70:
		_stars.append([Vector2(rng.randf_range(0, 480), rng.randf_range(0, 150)), rng.randf_range(0, TAU), rng.randf_range(0.5, 2.0)])
	_build()
	_show_menu()
	Audio.music(&"title", 1.2)


func _process(delta: float) -> void:
	_time += delta
	_title.position.y = 46 + sin(_time * 1.6) * 2.0
	queue_redraw()


# ------------------------------------------------------------------ background
func _draw() -> void:
	# Dusk sky gradient, banded like pixel art.
	var top := Color(0.13, 0.11, 0.33)
	var mid := Color(0.55, 0.26, 0.55)
	var low := Color(1.0, 0.56, 0.42)
	var bands := 14
	for i in bands:
		var t := float(i) / (bands - 1)
		var c := top.lerp(mid, t * 2.0) if t < 0.5 else mid.lerp(low, (t - 0.5) * 2.0)
		draw_rect(Rect2(0, i * 12, 480, 12), c)
	for s in _stars:
		var a: float = 0.5 + 0.5 * sin(_time * s[2] + s[1])
		if a > 0.25:
			draw_rect(Rect2(s[0].floor(), Vector2.ONE), Color(1, 0.95, 0.85, a))
	# Big moon.
	draw_circle(Vector2(440, 44), 22, Color(1, 0.93, 0.78))
	draw_circle(Vector2(432, 38), 5, Color(0.97, 0.86, 0.7))
	draw_circle(Vector2(447, 52), 3, Color(0.97, 0.86, 0.7))
	# Layered hills / forest silhouettes with gentle parallax.
	_hills(150, 18.0, 0.010, 0.0, Color(0.36, 0.2, 0.46), 0.15)
	_hills(176, 14.0, 0.023, 2.0, Color(0.21, 0.14, 0.36), 0.35)
	_trees(196, Color(0.12, 0.09, 0.24), 0.6)
	draw_rect(Rect2(0, 222, 480, 48), Color(0.08, 0.06, 0.17))
	# Fireflies.
	for i in 12:
		var p := Vector2(fmod(i * 47.0 + _time * (6 + i % 3), 500.0) - 10, 200 + sin(_time * 1.3 + i) * 14 + (i % 4) * 8)
		draw_rect(Rect2(p.floor(), Vector2(1, 1)), Color(0.74, 1, 0.6, 0.6 + 0.4 * sin(_time * 3 + i)))


func _hills(base: float, amp: float, freq: float, phase: float, color: Color, speed: float) -> void:
	var pts := PackedVector2Array()
	var off := _time * speed * 8.0
	for x in range(0, 481, 4):
		var fx := float(x) + off
		pts.append(Vector2(x, floor(base - amp * (0.6 * sin(fx * freq + phase) + 0.4 * sin(fx * freq * 2.3 + phase * 3)))))
	pts.append(Vector2(480, 270))
	pts.append(Vector2(0, 270))
	draw_colored_polygon(pts, color)


func _trees(base: float, color: Color, speed: float) -> void:
	var off := fmod(_time * speed * 8.0, 24.0)
	draw_rect(Rect2(0, base, 480, 30), color)
	for i in 22:
		var x := i * 24.0 - off
		var h := 18.0 + float((i * 7) % 5) * 4.0
		draw_colored_polygon(PackedVector2Array([Vector2(x, base + 1), Vector2(x + 9, base - h), Vector2(x + 18, base + 1)]), color)


# ------------------------------------------------------------------ menu
func _build() -> void:
	_title = Label.new()
	_title.text = "The Legend of Kiana"
	# Round 16 at exactly 2x so it stays pixel-crisp.
	_title.add_theme_font_override("font", UIStyle.TITLE_FONT)
	_title.add_theme_font_size_override("font_size", UIStyle.TITLE_SIZE * 2)
	_title.add_theme_color_override("font_color", UIStyle.GOLD)
	_title.add_theme_color_override("font_shadow_color", UIStyle.INK)
	_title.add_theme_constant_override("shadow_offset_y", 2)
	_title.add_theme_constant_override("shadow_offset_x", 0)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.size = Vector2(480, 40)
	_title.position = Vector2(0, 46)
	add_child(_title)
	_subtitle = Label.new()
	_subtitle.text = "~ a tale of hidden treasures ~"
	_subtitle.add_theme_color_override("font_color", UIStyle.CREAM)
	if Sandbox.enabled():   # scripts/systems/sandbox.gd: town and arena only, all unlocked
		_subtitle.text = "~ combat sandbox ~"
		_subtitle.add_theme_color_override("font_color", UIStyle.TEAL)
	_subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_subtitle.size = Vector2(480, 14)
	_subtitle.position = Vector2(0, 88)
	add_child(_subtitle)

	_menu = VBoxContainer.new()
	_menu.add_theme_constant_override("separation", 3)
	_menu.position = Vector2(186, 128)
	_menu.custom_minimum_size = Vector2(108, 0)
	add_child(_menu)

	_slots_panel = PanelContainer.new()
	_slots_panel.add_theme_stylebox_override(&"panel", UIStyle.panel_box(12, 8))
	_slots_panel.position = Vector2(100, 112)
	_slots_panel.custom_minimum_size = Vector2(280, 0)
	add_child(_slots_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 5)
	_slots_panel.add_child(v)
	_slots_title = UIStyle.title("")
	v.add_child(_slots_title)
	v.add_child(UIStyle.divider())
	_slots_box = VBoxContainer.new()
	_slots_box.add_theme_constant_override("separation", 3)
	v.add_child(_slots_box)
	_build_controls()


func _build_controls() -> void:
	_controls_panel = PanelContainer.new()
	_controls_panel.add_theme_stylebox_override(&"panel", UIStyle.panel_box(12, 7))
	_controls_panel.visible = false
	add_child(_controls_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 4)
	_controls_panel.add_child(v)
	v.add_child(UIStyle.title("Controls"))
	v.add_child(UIStyle.divider())
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 1)
	v.add_child(grid)
	for row in [["", "Keyboard", "Gamepad"]] + CONTROLS:
		for i in 3:
			var l := Label.new()
			l.text = row[i]
			if row[0] == "":
				l.add_theme_color_override("font_color", UIStyle.GOLD)
			elif i == 0:
				l.add_theme_color_override("font_color", UIStyle.MUTED)
			grid.add_child(l)
	v.add_child(UIStyle.divider())
	var touch := UIStyle.label("Hold F, RT or touch M. Add up to three elements.\nArea U / LB    Imbue H / LT    Clear N / R3    Pause for Combos", UIStyle.MUTED)
	touch.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	touch.custom_minimum_size = Vector2(360, 0)
	v.add_child(touch)
	var back := _button(v, "Back", _show_menu)
	back.custom_minimum_size.x = 60
	back.size_flags_horizontal = Control.SIZE_SHRINK_CENTER


func _open_controls() -> void:
	_menu.visible = false
	_title.visible = false
	_subtitle.visible = false
	_controls_panel.visible = true
	_controls_panel.reset_size()
	_controls_panel.position = ((Vector2(480, 270) - _controls_panel.get_combined_minimum_size()) / 2).floor()
	(_controls_panel.get_child(0).get_child(-1) as Button).grab_focus()


func _show_menu() -> void:
	_slots_panel.visible = false
	_controls_panel.visible = false
	_title.visible = true
	_subtitle.visible = true
	_menu.visible = true
	for c in _menu.get_children():
		_menu.remove_child(c)
		c.queue_free()
	var latest := SaveManager.latest_slot()
	if latest >= 0:
		_button(_menu, "Continue", func(): _start_from_slot(latest))
	_button(_menu, "New Game", func(): _open_slots(PickMode.NEW))
	if latest >= 0:
		_button(_menu, "Load Game", func(): _open_slots(PickMode.LOAD))
	_button(_menu, "Controls", _open_controls)
	if not OS.has_feature("web") and not OS.has_feature("mobile"):
		_button(_menu, "Quit", func(): get_tree().quit())
	(_menu.get_child(0) as Button).grab_focus()


func _open_slots(mode: PickMode) -> void:
	_pick_mode = mode
	_confirm_slot = -1
	_menu.visible = false
	_slots_panel.visible = true
	_slots_title.text = "Choose a file" if mode == PickMode.NEW else "Load which file?"
	_fill_slots()


func _fill_slots() -> void:
	for c in _slots_box.get_children():
		_slots_box.remove_child(c)
		c.queue_free()
	var first: Button = null
	for i in SaveManager.SLOT_COUNT:
		var info := SaveManager.slot_summary(i)
		var protected_slot := SaveManager.is_slot_protected(i)
		var text := "File %d   " % (i + 1)
		if protected_slot:
			text += "- newer version -"
		elif info["exists"]:
			text += "%s   %s Glimmers" % [_format_time(info["play_time"]), info["glimmers"]]
			if info.get("recovered", false):
				text += " (backup)"
		elif SaveManager.has_slot_data(i):
			text += "- unreadable -"
		else:
			text += "- empty -"
		if _confirm_slot == i:
			text = "Overwrite File %d?  Press again" % (i + 1)
		var b := _button(_slots_box, text, _on_slot_pressed.bind(i))
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		if protected_slot or (_pick_mode == PickMode.LOAD and not info["exists"]):
			b.disabled = true
			b.theme_type_variation = &"DisabledButton"
		if first == null and not b.disabled:
			first = b
		if _confirm_slot == i:
			first = b
	var back := _button(_slots_box, "Back", _show_menu)
	if first:
		first.grab_focus()
	else:
		back.grab_focus()


func _on_slot_pressed(slot: int) -> void:
	if SaveManager.is_slot_protected(slot):
		_slots_title.text = "File %d needs a newer game" % (slot + 1)
		return
	if _pick_mode == PickMode.LOAD:
		_start_from_slot(slot)
		return
	if SaveManager.has_slot_data(slot) and _confirm_slot != slot:
		_confirm_slot = slot
		_fill_slots()
		return
	# Keep the old checkpoint until the replacement has been written successfully.
	SaveManager.new_game(slot)
	_go_to_game()


func _start_from_slot(slot: int) -> void:
	if SaveManager.load_game(slot):
		_go_to_game()
	else:
		_open_slots(PickMode.LOAD)
		_slots_title.text = "Could not load File %d" % (slot + 1)
		Audio.sfx(&"ui_error")


func _go_to_game() -> void:
	Audio.sfx(&"start_game")
	Audio.stop_music(0.4)
	_menu.visible = false
	_slots_panel.visible = false
	var fade := ColorRect.new()
	fade.color = Color(0.05, 0.04, 0.08, 0.0)
	fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(fade)
	var tw := create_tween()
	tw.tween_property(fade, "color:a", 1.0, 0.3)
	await tw.finished
	get_tree().change_scene_to_file(game_scene)


func _unhandled_input(event: InputEvent) -> void:
	if (_slots_panel.visible or _controls_panel.visible) and event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		if _slots_panel.visible and _confirm_slot >= 0:
			# B on "Overwrite File N?" cancels just the prompt and keeps the cursor on that file.
			var slot := _confirm_slot
			_confirm_slot = -1
			_fill_slots()
			(_slots_box.get_child(slot) as Button).grab_focus()
			return
		_show_menu()


func _button(parent: Control, text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.pressed.connect(cb)
	b.mouse_entered.connect(func(): if not b.disabled: b.grab_focus())
	parent.add_child(b)
	return b


func _format_time(seconds: float) -> String:
	var s := int(seconds)
	return "%d:%02d" % [s / 3600, (s / 60) % 60]
