extends Control
## Dialogue box at the bottom of the screen. Driven entirely by DialogueManager's signals.
## Confirm (interact / attack / ui_accept, or a tap) finishes the typing, then advances.

const NEXT_ARROW := preload("res://assets/ui/min/next.png")

const CHARS_PER_SECOND := 45.0
const BOX_HEIGHT := 60
const CONFIRM_ACTIONS: Array[StringName] = [&"interact", &"attack", &"ui_accept"]

var _panel: PanelContainer
var _text: RichTextLabel
var _name_plate: MarginContainer
var _portrait_frame: PanelContainer
var _name_label: Label
var _portrait: TextureRect
var _next: TextureRect
var _choices_panel: PanelContainer
var _choices_box: VBoxContainer
var _typing: bool = false
var _type_progress: float = 0.0
var _has_choices: bool = false
var _opened_at: int = 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	visible = false
	DialogueManager.dialogue_started.connect(_on_started)
	DialogueManager.line_shown.connect(_on_line)
	DialogueManager.choices_shown.connect(_on_choices)
	DialogueManager.dialogue_ended.connect(_on_ended)


func _build() -> void:
	_panel = PanelContainer.new()
	_panel.add_theme_stylebox_override(&"panel", UIStyle.panel_box(6, 5))
	_panel.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_panel.offset_left = 8
	_panel.offset_right = -8
	_panel.offset_top = -BOX_HEIGHT - 6
	_panel.offset_bottom = -6
	_panel.gui_input.connect(_on_panel_input)
	add_child(_panel)

	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel.add_child(row)
	# Portrait in a small raised frame (NPC canvases are 48 px; the frame shows the head and chest).
	_portrait_frame = PanelContainer.new()
	_portrait_frame.add_theme_stylebox_override(&"panel", UIStyle.raised_box(0, 0))
	_portrait_frame.custom_minimum_size = Vector2(44, 50)
	_portrait_frame.clip_contents = true
	_portrait_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(_portrait_frame)
	_portrait = TextureRect.new()
	_portrait.custom_minimum_size = Vector2(48, 48)
	_portrait.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	_portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_portrait_frame.add_child(_portrait)

	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 1)
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(col)
	# Speaker name inline above the text (teal), no separate plate.
	_name_plate = MarginContainer.new()
	_name_plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_child(_name_plate)
	_name_label = Label.new()
	_name_label.theme_type_variation = &"NameLabel"
	_name_plate.add_child(_name_label)

	_text = RichTextLabel.new()
	_text.bbcode_enabled = true
	_text.scroll_active = false
	_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_text.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_text.visible_characters_behavior = TextServer.VC_CHARS_AFTER_SHAPING
	col.add_child(_text)

	_next = TextureRect.new()
	_next.texture = NEXT_ARROW
	_next.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_next)   # not inside the PanelContainer, which would stretch it

	_choices_panel = PanelContainer.new()
	_choices_panel.add_theme_stylebox_override(&"panel", UIStyle.panel_box(4, 4))
	_choices_panel.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_choices_panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_choices_panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_choices_panel.offset_right = -12
	_choices_panel.offset_bottom = -BOX_HEIGHT - 10
	add_child(_choices_panel)
	_choices_box = VBoxContainer.new()
	_choices_box.add_theme_constant_override("separation", 2)
	_choices_panel.add_child(_choices_box)
	_choices_panel.visible = false


func _process(delta: float) -> void:
	if not visible:
		return
	if _typing:
		_type_progress += CHARS_PER_SECOND * delta
		if int(_type_progress) / 2 != _text.visible_characters / 2:
			Audio.sfx(&"text_blip")
		_text.visible_characters = int(_type_progress)
		if _text.visible_characters >= _text.get_total_character_count():
			_finish_typing()
	# Bob the "next" arrow.
	_next.position = _panel.position + _panel.size - Vector2(13, 8 - (1 if (Time.get_ticks_msec() / 300) % 2 == 0 else 0))


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	for action in CONFIRM_ACTIONS:
		if InputMap.has_action(action) and event.is_action_pressed(action):
			get_viewport().set_input_as_handled()
			_confirm()
			return
	if _has_choices and _choices_panel.visible and event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		_cancel_choice()


## B on a choice list moves the cursor to the choice marked "cancel" in the dialogue
## data ("Back", "Leave", "Not now"); B again on it picks it. A list without such a
## choice (every option is a topic) ignores B.
func _cancel_choice() -> void:
	var target: Button = null
	for b in _choices_box.get_children():
		if b.get_meta(&"cancel", false):
			target = b
	if target == null:
		return
	if get_viewport().gui_get_focus_owner() == target:
		target.pressed.emit()
	else:
		target.grab_focus()
		Audio.sfx(&"ui_move")


func _on_panel_input(event: InputEvent) -> void:
	var tapped: bool = (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT) \
			or (event is InputEventScreenTouch and event.pressed)
	if tapped:
		accept_event()
		_confirm()


func _confirm() -> void:
	# Ignore the same press that opened the box.
	if Time.get_ticks_msec() - _opened_at < 120:
		return
	if _typing:
		_finish_typing()
	elif not _has_choices:
		Audio.sfx(&"dialogue_next")
		DialogueManager.advance()
	else:
		var focused := get_viewport().gui_get_focus_owner()
		if focused is Button and focused.get_parent() == _choices_box:
			focused.pressed.emit()


func _finish_typing() -> void:
	_typing = false
	_text.visible_characters = -1
	_next.visible = not _has_choices
	if _has_choices:
		_choices_panel.visible = true
		_focus_first_choice()


# ------------------------------------------------------------------ signals
func _on_started(_id: String) -> void:
	visible = true
	_opened_at = Time.get_ticks_msec()
	_panel.scale = Vector2(1, 0.2)
	_panel.pivot_offset = Vector2(_panel.size.x / 2, _panel.size.y)
	create_tween().tween_property(_panel, "scale", Vector2.ONE, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _on_line(speaker: String, text: String, portrait: String) -> void:
	_clear_choices()
	_name_plate.visible = speaker != ""
	_name_label.text = speaker
	var has_portrait := portrait != "" and ResourceLoader.exists(portrait)
	_portrait_frame.visible = has_portrait
	_portrait.texture = load(portrait) if has_portrait else null
	_text.text = text
	_text.visible_characters = 0
	_type_progress = 0.0
	_typing = true
	_next.visible = false


func _on_choices(choices: Array) -> void:
	_has_choices = true
	for c in choices:
		var b := Button.new()
		b.text = c["text"]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.pressed.connect(_on_choice_pressed.bind(int(c["index"])))
		b.set_meta(&"cancel", bool(c.get("cancel", false)))
		b.mouse_entered.connect(b.grab_focus)
		_choices_box.add_child(b)
	# A node with no lines shows its choices at once.
	if not _typing:
		_finish_typing()


func _on_choice_pressed(index: int) -> void:
	_clear_choices()
	DialogueManager.choose(index)


func _on_ended(_id: String) -> void:
	_clear_choices()
	visible = false


func _clear_choices() -> void:
	_has_choices = false
	_choices_panel.visible = false
	for c in _choices_box.get_children():
		_choices_box.remove_child(c)
		c.queue_free()


func _focus_first_choice() -> void:
	if _choices_box.get_child_count() > 0:
		(_choices_box.get_child(0) as Button).grab_focus()
