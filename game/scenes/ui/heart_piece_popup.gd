class_name HeartPiecePopup
extends Control
## "Piece of Heart!" card: a big heart shows the quarters found so far, the new one pops in.
## Pauses the game until confirmed. Opened by HeartPiece with HeartPiecePopup.show_for().

const THEME := preload("res://scenes/ui/theme/kiana_theme.tres")
const FRAMES := [
	preload("res://assets/ui/secrets/heart_frame_0.png"), preload("res://assets/ui/secrets/heart_frame_1.png"),
	preload("res://assets/ui/secrets/heart_frame_2.png"), preload("res://assets/ui/secrets/heart_frame_3.png"),
	preload("res://assets/ui/secrets/heart_frame_4.png"),
]
const CONFIRM_ACTIONS: Array[StringName] = [&"interact", &"attack", &"ui_accept"]
const SCALE := 3

var total := 1
var _heart: TextureRect
var _text: Label
var _opened_ms := 0
var _was_paused := false


## Shows the card for `total` pieces found. `from` is any node in the game tree.
static func show_for(from: Node, total_found: int) -> HeartPiecePopup:
	var p := HeartPiecePopup.new()
	p.total = total_found
	var main := from.get_tree().get_first_node_in_group(&"main")
	var host: Node = main.get_node_or_null(^"UI") if main else null
	(host if host else from.get_tree().root).add_child(p)
	return p


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	theme = THEME
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_to_group(&"heart_piece_popup")
	_build()
	_opened_ms = Time.get_ticks_msec()
	_was_paused = get_tree().paused
	get_tree().paused = true
	var p := get_tree().get_first_node_in_group(&"player")
	if p and p.has_method(&"lock") and not ItemGet.is_active():
		p.lock(true)
	_animate()


func _build() -> void:
	var dim := ColorRect.new()
	dim.color = Color(0.03, 0.02, 0.08, 0.45)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(dim)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var center := CenterContainer.new()
	add_child(center)
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var panel := PanelContainer.new()
	panel.gui_input.connect(func(e): if e is InputEventMouseButton and e.pressed: _close())
	center.add_child(panel)
	var box := VBoxContainer.new()
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_theme_constant_override("separation", 2)
	panel.add_child(box)
	var title := Label.new()
	title.text = "Piece of Heart!"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 32)
	title.add_theme_color_override("font_color", Color(1, 0.84, 0.36))
	box.add_child(title)
	_heart = TextureRect.new()
	var prev := GameState.HEART_PIECES_PER_HEART if _quarters() == 0 else _quarters()
	_heart.texture = FRAMES[prev - 1]
	_heart.custom_minimum_size = Vector2(FRAMES[0].get_size() * SCALE)
	_heart.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_heart.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_heart.pivot_offset = _heart.custom_minimum_size * 0.5
	box.add_child(_heart)
	_text = Label.new()
	_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.custom_minimum_size = Vector2(250, 0)
	_text.add_theme_color_override("font_color", Color(1, 0.96, 0.86))
	var q := _quarters()
	if q == 0:
		_text.text = "Four pieces make a whole heart! Kiana's life grows by one heart."
	else:
		_text.text = "%d of 4 pieces. Find %d more to make a new heart." % [q, 4 - q]
	box.add_child(_text)


## Quarters of the heart filled after this piece (0 = it just completed a heart).
func _quarters() -> int:
	return total % GameState.HEART_PIECES_PER_HEART


func _animate() -> void:
	await get_tree().create_timer(0.45, true, false, true).timeout
	if not is_inside_tree():
		return
	var q := _quarters()
	_heart.texture = FRAMES[4 if q == 0 else q]
	Audio.sfx(&"heart_container" if q == 0 else &"pickup_heart")
	_heart.scale = Vector2(1.25, 1.25)
	var tw := create_tween()
	tw.tween_property(_heart, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _unhandled_input(event: InputEvent) -> void:
	for a in CONFIRM_ACTIONS:
		if InputMap.has_action(a) and event.is_action_pressed(a):
			get_viewport().set_input_as_handled()
			_close()
			return


func _physics_process(_d: float) -> void:
	# touch buttons press the actions without input events
	for a in CONFIRM_ACTIONS:
		if InputMap.has_action(a) and Input.is_action_just_pressed(a):
			_close()
			return


func _close() -> void:
	if Time.get_ticks_msec() - _opened_ms < 700 or is_queued_for_deletion():
		return
	get_tree().paused = _was_paused
	var p := get_tree().get_first_node_in_group(&"player")
	if p and p.has_method(&"lock"):
		get_tree().create_timer(0.15).timeout.connect(func(): if is_instance_valid(p): p.lock(false))
	queue_free()


## For tests: close now.
func dismiss() -> void:
	_opened_ms = -10000
	_close()
