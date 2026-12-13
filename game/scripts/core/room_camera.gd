class_name RoomCamera
extends Camera2D
## Screen-by-screen camera: sits on one room; slides to the next when asked.

var room := Vector2i.ZERO
var _shake_amp: float = 0.0
var _shake_t: float = 0.0


func _ready() -> void:
	anchor_mode = Camera2D.ANCHOR_MODE_DRAG_CENTER
	position_smoothing_enabled = false
	process_mode = Node.PROCESS_MODE_ALWAYS


static func room_center(r: Vector2i) -> Vector2:
	var s := Vector2(GameState.ROOM_SIZE)
	return Vector2(r) * s + s * 0.5


func snap_to(r: Vector2i) -> void:
	room = r
	position = room_center(r)


func slide_to(r: Vector2i, time: float = 0.55) -> Tween:
	room = r
	var tw := create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_property(self, "position", room_center(r), time)
	return tw


func shake(amp: float, time: float) -> void:
	_shake_amp = amp
	_shake_t = time


func _process(delta: float) -> void:
	if _shake_t > 0.0:
		_shake_t -= delta
		offset = Vector2(randf_range(-1, 1), randf_range(-1, 1)).round() * _shake_amp * clampf(_shake_t * 8.0, 0.0, 1.0)
	else:
		offset = Vector2.ZERO
