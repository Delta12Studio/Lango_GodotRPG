extends Control
## On-screen controls for phones/tablets: a floating stick on the left half of the screen and
## action buttons on the right. They press the same input actions as the keyboard/gamepad,
## so gameplay code needs no changes (Input.get_vector / is_action_pressed just work).
##
## Shown when the "Touch controls" setting is Auto and the device has a touchscreen, or "On".

const BUTTON_TEX := preload("res://assets/ui/touch_button.png")
const BUTTON_PRESSED_TEX := preload("res://assets/ui/touch_button_pressed.png")
const STICK_BASE := preload("res://assets/ui/touch_stick_base.png")
const STICK_KNOB := preload("res://assets/ui/touch_stick_knob.png")

## Movement actions: left, right, up, down.
@export var move_actions: Array[StringName] = [&"move_left", &"move_right", &"move_up", &"move_down"]
## Buttons: action, label, position from the bottom-right corner, radius scale.
var buttons_layout: Array = [
	{"action": &"attack", "label": "A", "pos": Vector2(-34, -40), "scale": 1.25},
	{"action": &"use_item", "label": "B", "pos": Vector2(-72, -26), "scale": 1.0},
	{"action": &"dash", "label": "»", "pos": Vector2(-70, -66), "scale": 1.0},
	{"action": &"shield", "label": "S", "pos": Vector2(-34, -82), "scale": 1.0},
	{"action": &"interact", "label": "!", "pos": Vector2(-108, -40), "scale": 1.0},
	{"action": &"item_cycle", "label": "<>", "pos": Vector2(-108, -78), "scale": 0.8},
	{"action": &"magic", "label": "M", "pos": Vector2(-146, -74), "scale": 1.0},
	{"action": &"run", "label": "Run", "pos": Vector2(-146, -34), "scale": 0.9, "toggle": true},
	# Holding M replaces the action pad with the element queue, even before obtaining items.
	{"action": &"element_hold", "label": "M", "pos": Vector2(-146, -74), "scale": 1.0},
	{"action": &"element_fire", "label": "F", "pos": Vector2(-34, -40), "scale": 1.0},
	{"action": &"element_ice", "label": "I", "pos": Vector2(-72, -26), "scale": 1.0},
	{"action": &"element_lightning", "label": "L", "pos": Vector2(-70, -66), "scale": 1.0},
	{"action": &"element_earth", "label": "E", "pos": Vector2(-34, -82), "scale": 1.0},
	{"action": &"element_water", "label": "W", "pos": Vector2(-108, -40), "scale": 1.0},
	{"action": &"element_area", "label": "AoE", "pos": Vector2(-108, -82), "scale": 1.0},
	{"action": &"element_imbue", "label": "Imb", "pos": Vector2(-70, -108), "scale": 1.0},
	{"action": &"element_clear", "label": "Clr", "pos": Vector2(-146, -34), "scale": 1.0},
]
const STICK_RADIUS := 24.0
const DEADZONE := 0.2

var _stick_touch: int = -1
var _stick_origin: Vector2
var _stick_base: TextureRect
var _stick_knob: TextureRect
var _buttons: Array = []           # {action, node, radius}
var _button_touches: Dictionary = {}  # touch index -> action
var _pause_button: Button
var _map_button: Button
## Run is a toggle on touch (tap to run, tap again to walk), so one thumb stays on the stick
## and the other is free for the sword. While it is on, the run action is held.
var _run_on := false


func _ready() -> void:
	add_to_group(&"touch_pad")
	process_mode = Node.PROCESS_MODE_ALWAYS
	if not GameMode.is_arena():
		set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	_set_stick_visible(false)
	SaveManager.settings_changed.connect(func(_s): visible = SaveManager.touch_controls_wanted())
	visible = SaveManager.touch_controls_wanted()


func _pause_menu_open() -> bool:
	for group in [&"pause_menu", &"world_map"]:
		var m := get_tree().get_first_node_in_group(group)
		if m != null and m.is_open():
			return true
	return false


func _pause_menu_call(method: StringName) -> void:
	var m := get_tree().get_first_node_in_group(&"pause_menu")
	if m:
		m.call(method)


func _build() -> void:
	_stick_base = _tex(STICK_BASE)
	_stick_knob = _tex(STICK_KNOB)
	add_child(_stick_base)
	add_child(_stick_knob)
	for b in buttons_layout:
		if not InputMap.has_action(b["action"]):
			continue
		var t := _tex(BUTTON_TEX)
		var s: float = b["scale"]
		t.scale = Vector2(s, s)
		t.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
		var radius := 14.0 * s
		t.position = b["pos"] - Vector2(radius, radius)
		if GameMode.is_arena():
			t.position.y -= 16  # leave room for the Combat Lab transport
		var l := Label.new()
		l.text = b["label"]
		l.size = Vector2(28, 28)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		l.position = Vector2(0, -1)
		t.add_child(l)
		add_child(t)
		_buttons.append({"action": b["action"], "node": t, "radius": radius * scale.x + 4, "toggle": b.get("toggle", false)})
	_pause_button = Button.new()
	_pause_button.text = "II"
	_pause_button.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_pause_button.position = Vector2(-30 if GameMode.is_arena() else -74, 6)   # left of the HUD item slot
	_pause_button.focus_mode = Control.FOCUS_NONE
	_pause_button.pressed.connect(func(): _pause_menu_call(&"toggle"))
	add_child(_pause_button)
	_map_button = Button.new()
	_map_button.text = "Arena" if GameMode.is_arena() else "Map"
	_map_button.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_map_button.position = Vector2(-76 if GameMode.is_arena() else -108, 6)   # left of the pause button
	_map_button.focus_mode = Control.FOCUS_NONE
	_map_button.pressed.connect(func():
		if GameMode.is_arena():
			ArenaMode.open_menu(get_tree(), "arena")
			return
		var m := get_tree().get_first_node_in_group(&"world_map")
		if m:
			m.toggle())
	add_child(_map_button)


func _tex(t: Texture2D) -> TextureRect:
	var r := TextureRect.new()
	r.texture = t
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


func _process(_delta: float) -> void:
	# Hide gameplay buttons where they make no sense (title screen, dialogue uses taps).
	var in_game := get_tree().get_first_node_in_group("player") != null
	var hide_buttons := not in_game or DialogueManager.is_active() or _pause_menu_open()
	for b in _buttons:
		b["node"].visible = not hide_buttons and _button_available(b["action"])
	_pause_button.visible = in_game and not DialogueManager.is_active()
	var m := get_tree().get_first_node_in_group(&"pause_menu")
	_map_button.visible = _pause_button.visible and not (m != null and m.is_open())
	if (hide_buttons or not visible) and (_stick_touch != -1 or not _button_touches.is_empty()):
		_release_all()
	_sync_run(not hide_buttons and visible)
	if _stick_touch == -1:
		_set_stick_visible(false)


## Item buttons only show once Kiana has something for them.
func _button_available(action: StringName) -> bool:
	if GameMode.is_arena() and action in [&"shield", &"use_item", &"item_cycle"]:
		return false
	var elements := ElementMagic.world_active(get_tree())
	if action == &"element_hold":
		return elements
	if action == &"magic":
		return not elements
	if String(action).begins_with("element_"):
		return elements and Input.is_action_pressed(&"element_hold")
	if elements and Input.is_action_pressed(&"element_hold"):
		return false
	match action:
		&"shield": return GameState.has_item(&"shield")
		&"use_item": return GameState.equipped_item != &""
		&"item_cycle":
			var n := 0
			for id in GameState.owned_items:
				if GameState.get_item(id).get("equippable", false):
					n += 1
			return n > 1
	return true


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventScreenTouch:
		if event.pressed:
			_on_touch_down(event.index, event.position)
		else:
			_on_touch_up(event.index)
	elif event is InputEventScreenDrag:
		if event.index == _stick_touch:
			_update_stick(event.position)
			get_viewport().set_input_as_handled()
		elif _button_touches.has(event.index):
			if _button_touches[event.index] in [&"magic", &"element_hold"]:
				return  # keep the wheel open while the other thumb steers
			# Sliding a thumb onto another button switches to it.
			var action: Variant = _button_at(event.position)
			if action != null and action != _button_touches[event.index] and not _is_toggle(action):
				_release_action(_button_touches[event.index])
				_press_action(event.index, action)


func _on_touch_down(index: int, pos: Vector2) -> void:
	if DialogueManager.is_active() or _pause_menu_open():
		return  # let the dialogue box / menus receive the tap
	if _pause_button.visible and _pause_button.get_global_rect().has_point(pos):
		return
	if GameMode.is_arena() and _map_button.visible and _map_button.get_global_rect().has_point(pos):
		return
	var action: Variant = _button_at(pos)
	if action != null:
		_press_action(index, action)
		get_viewport().set_input_as_handled()
	elif pos.x < size.x * scale.x * 0.5 and _stick_touch == -1 and get_tree().get_first_node_in_group("player"):
		_stick_touch = index
		_stick_origin = pos / scale
		_set_stick_visible(true)
		_update_stick(pos)
		get_viewport().set_input_as_handled()


func _on_touch_up(index: int) -> void:
	if index == _stick_touch:
		_stick_touch = -1
		_set_stick_visible(false)
		for a in move_actions:
			if InputMap.has_action(a):
				Input.action_release(a)
	elif _button_touches.has(index):
		_release_action(_button_touches[index])
		_button_touches.erase(index)


func _button_at(pos: Vector2) -> Variant:
	for b in _buttons:
		var node: TextureRect = b["node"]
		if not node.visible:
			continue
		var center: Vector2 = node.global_position + Vector2(b["radius"] - 4, b["radius"] - 4)
		if pos.distance_to(center) <= b["radius"]:
			return b["action"]
	return null


func _sync_run(active: bool) -> void:
	## Keeps the run action held while the toggle is on (and the game is playable).
	if not InputMap.has_action(&"run"):
		return
	var want := _run_on and active
	if want and not Input.is_action_pressed(&"run"):
		Input.action_press(&"run")
	elif not want and _run_on_pressed:
		Input.action_release(&"run")
	_run_on_pressed = want
	for b in _buttons:
		if b["action"] == &"run":
			b["node"].texture = BUTTON_PRESSED_TEX if _run_on else BUTTON_TEX

var _run_on_pressed := false


func _is_toggle(action: StringName) -> bool:
	for b in _buttons:
		if b["action"] == action:
			return b["toggle"]
	return false


func _press_action(index: int, action: StringName) -> void:
	if _is_toggle(action):
		_run_on = not _run_on
		_sync_run(true)
		return
	_button_touches[index] = action
	Input.action_press(action)
	for b in _buttons:
		if b["action"] == action:
			b["node"].texture = BUTTON_PRESSED_TEX


func _release_action(action: StringName) -> void:
	if _is_toggle(action):
		return
	Input.action_release(action)
	for b in _buttons:
		if b["action"] == action:
			b["node"].texture = BUTTON_TEX


func _release_all() -> void:
	for idx in _button_touches.keys():
		_release_action(_button_touches[idx])
	_button_touches.clear()
	if _stick_touch != -1:
		_on_touch_up(_stick_touch)


func _update_stick(pos: Vector2) -> void:
	pos /= scale
	var offset := pos - _stick_origin
	# Floating stick: drag the base along when the thumb goes past the rim.
	if offset.length() > STICK_RADIUS:
		_stick_origin = pos - offset.limit_length(STICK_RADIUS)
		offset = pos - _stick_origin
	_stick_base.position = _stick_origin - STICK_BASE.get_size() / 2
	_stick_knob.position = _stick_origin + offset - STICK_KNOB.get_size() / 2
	# Preserve full deflection at 24 screen pixels on the doubled Arena canvas.
	var v := (offset * scale / STICK_RADIUS).limit_length(1.0)
	if v.length() < DEADZONE:
		v = Vector2.ZERO
	_set_axis(move_actions[0], move_actions[1], v.x)
	_set_axis(move_actions[2], move_actions[3], v.y)


func _set_axis(neg: StringName, pos: StringName, value: float) -> void:
	if not InputMap.has_action(neg) or not InputMap.has_action(pos):
		return
	if value < 0:
		Input.action_press(neg, -value)
		Input.action_release(pos)
	elif value > 0:
		Input.action_press(pos, value)
		Input.action_release(neg)
	else:
		Input.action_release(neg)
		Input.action_release(pos)


func _set_stick_visible(v: bool) -> void:
	_stick_base.visible = v
	_stick_knob.visible = v
	# Resting hint so players know where the stick lives.
	if not v:
		_stick_base.visible = is_inside_tree() and get_tree().get_first_node_in_group("player") != null and not DialogueManager.is_active()
		_stick_base.position = Vector2(30, size.y - 30) - STICK_BASE.get_size() / 2 + Vector2(10, -10)
		_stick_base.modulate.a = 0.5
		_stick_knob.visible = false
	else:
		_stick_base.modulate.a = 1.0
