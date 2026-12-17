extends Node2D
## A rope ladder hauled up to a ledge or the top of a tower. open() (from a cut
## rope) lets it fall; the warp below it then works (its required_flag is `flag`).

@export var flag: StringName = &""
@export var drop := 56.0                  ## how far the ladder hangs once down

var down := false
var _len := 0.0


func _ready() -> void:
	z_index = 1
	down = GameState.get_flag(flag)
	_len = drop if down else 0.0


func open(silent := false) -> void:
	if down:
		return
	down = true
	GameState.set_flag(flag)
	if silent:
		_len = drop
		queue_redraw()
		return
	Audio.sfx(&"door_open")
	var tw := create_tween()
	tw.tween_method(func(v: float): _len = v; queue_redraw(), 0.0, drop, 0.5).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)


func _draw() -> void:
	var rope := Color(0.6, 0.45, 0.25)
	var dark := Color(0.25, 0.16, 0.1)
	if _len < 2.0:
		# Rolled up at the lip.
		draw_rect(Rect2(-9, -4, 18, 8), dark)
		draw_rect(Rect2(-8, -3, 16, 6), rope)
		for x in range(-6, 8, 4):
			draw_line(Vector2(x, -3), Vector2(x, 3), dark, 1.0)
		return
	for x in [-6.0, 6.0]:
		draw_line(Vector2(x, 0), Vector2(x, _len), dark, 3.0)
		draw_line(Vector2(x, 0), Vector2(x, _len), rope, 1.0)
	var y := 6.0
	while y < _len:
		draw_line(Vector2(-6, y), Vector2(6, y), dark, 2.0)
		y += 7.0
