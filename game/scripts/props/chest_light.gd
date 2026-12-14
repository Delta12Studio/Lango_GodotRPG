class_name ChestLight
extends Node2D
## Light bursting out of a chest as its lid opens: a fan of soft golden rays that
## grow, sway a little and fade. Runs while the game is paused.

const LIFE := 1.3
const RAYS := 7

var _t := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	z_index = 5


func _process(delta: float) -> void:
	_t += delta
	if _t >= LIFE:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	var k := _t / LIFE
	var grow := clampf(_t / 0.25, 0.0, 1.0)
	var fade := 1.0 - clampf((k - 0.45) / 0.55, 0.0, 1.0)
	for i in RAYS:
		var f := (i + 0.5) / RAYS
		var ang := lerpf(-PI * 0.82, -PI * 0.18, f) + sin(_t * 3.0 + i) * 0.04
		var len := (26.0 + 10.0 * sin(i * 2.3)) * grow
		var w := 0.10
		var tip := Vector2.from_angle(ang) * len
		var l := Vector2.from_angle(ang - w) * len
		var r := Vector2.from_angle(ang + w) * len
		var a := 0.55 * fade * (0.7 + 0.3 * sin(_t * 9.0 + i * 1.7))
		draw_colored_polygon(PackedVector2Array([Vector2(-2, 0), l, tip, r, Vector2(2, 0)]), Color(1.0, 0.93, 0.62, a))
	# bright core over the chest mouth
	draw_rect(Rect2(-8, -2, 16, 3), Color(1.0, 0.95, 0.7, 0.55 * fade))
	draw_rect(Rect2(-5, -4, 10, 2), Color(1.0, 0.92, 0.6, 0.35 * fade))
