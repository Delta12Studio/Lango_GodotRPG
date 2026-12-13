class_name BossBar
extends CanvasLayer
## Boss health bar along the bottom of the screen: name plate + bar with a
## white "recent damage" chunk that drains after each hit. Built in code so any
## boss can use it: BossBar.new(), add it, then show_for(name, hp, max_hp).

const THEME := preload("res://scenes/ui/theme/kiana_theme.tres")
const BAR_SIZE := Vector2(220, 7)
const FRAME := Color(0.08, 0.07, 0.16)
const TRIM := Color(0.91, 0.76, 0.36)
const FILL := Color(0.86, 0.22, 0.2)
const FILL_HI := Color(1.0, 0.45, 0.35)
const FILL_RAGE := Color(0.95, 0.42, 0.12)
const LAG := Color(1.0, 0.95, 0.85)

var _root: Control
var _bar: Control
var _name: Label
var _ratio: float = 1.0
var _lag: float = 1.0
var _lag_wait: float = 0.0
var _rage := false
var _blink: float = 0.0


func _init() -> void:
	layer = 9


func _ready() -> void:
	_root = Control.new()
	_root.theme = THEME
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.modulate.a = 0.0
	add_child(_root)
	_name = Label.new()
	_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_name.add_theme_color_override(&"font_color", Color(1, 0.96, 0.82))
	_name.add_theme_color_override(&"font_outline_color", FRAME)
	_name.add_theme_constant_override(&"outline_size", 4)
	_name.anchor_left = 0.5
	_name.anchor_right = 0.5
	_name.anchor_top = 1.0
	_name.anchor_bottom = 1.0
	_name.offset_left = -120
	_name.offset_right = 120
	_name.offset_top = -34
	_name.offset_bottom = -16
	_root.add_child(_name)
	_bar = Control.new()
	_bar.anchor_left = 0.5
	_bar.anchor_right = 0.5
	_bar.anchor_top = 1.0
	_bar.anchor_bottom = 1.0
	_bar.offset_left = -BAR_SIZE.x * 0.5
	_bar.offset_right = BAR_SIZE.x * 0.5
	_bar.offset_top = -16
	_bar.offset_bottom = -16 + BAR_SIZE.y
	_bar.draw.connect(_draw_bar)
	_root.add_child(_bar)


func show_for(title: String, hp: int, max_hp: int) -> void:
	_name.text = title
	_ratio = float(hp) / max_hp
	_lag = _ratio
	_bar.queue_redraw()
	var tw := create_tween()
	_root.position.y = 12
	tw.tween_property(_root, "modulate:a", 1.0, 0.4)
	tw.parallel().tween_property(_root, "position:y", 0.0, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func set_health(hp: int, max_hp: int) -> void:
	var r := clampf(float(hp) / max_hp, 0.0, 1.0)
	if r < _ratio:
		_lag_wait = 0.45
		_blink = 0.15
	_ratio = r
	_bar.queue_redraw()


func set_rage(on: bool) -> void:
	_rage = on
	_blink = 0.6
	_bar.queue_redraw()


func hide_bar() -> void:
	var tw := create_tween()
	tw.tween_interval(0.6)
	tw.tween_property(_root, "modulate:a", 0.0, 0.5)


func _process(delta: float) -> void:
	if _blink > 0.0:
		_blink -= delta
		_bar.queue_redraw()
	if _lag > _ratio:
		if _lag_wait > 0.0:
			_lag_wait -= delta
		else:
			_lag = maxf(_ratio, _lag - delta * 0.6)
		_bar.queue_redraw()


func _draw_bar() -> void:
	var w := BAR_SIZE.x
	var h := BAR_SIZE.y
	# frame: dark border with a gold trim line
	_bar.draw_rect(Rect2(-2, -2, w + 4, h + 4), FRAME)
	_bar.draw_rect(Rect2(-1, -1, w + 2, h + 2), TRIM, false, 1.0)
	_bar.draw_rect(Rect2(0, 0, w, h), Color(0.2, 0.1, 0.14))
	var lag_w := roundf(w * _lag)
	var fill_w := roundf(w * _ratio)
	if lag_w > fill_w:
		_bar.draw_rect(Rect2(fill_w, 0, lag_w - fill_w, h), LAG)
	var col := FILL_RAGE if _rage else FILL
	if _blink > 0.0 and fmod(_blink, 0.1) > 0.05:
		col = Color.WHITE
	_bar.draw_rect(Rect2(0, 0, fill_w, h), col)
	_bar.draw_rect(Rect2(0, 0, fill_w, 2), FILL_HI if not _rage else Color(1.0, 0.7, 0.35))
	# half-way tick: where he gets angry
	_bar.draw_rect(Rect2(roundf(w * 0.5), 0, 1, h), Color(FRAME, 0.6))
