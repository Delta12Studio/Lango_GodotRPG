class_name BossTelegraph
extends Node2D
## Ground warning drawn under a boss attack: a red zone that fills up as the
## attack gets closer, so the player can read where and when it lands.
## Lives on the floor (z below characters); one node shows one warning at a time.

enum Kind { NONE, CIRCLE, LINE }

const RED := Color(0.95, 0.18, 0.15)

var kind: Kind = Kind.NONE
var radius: float = 24.0
var dir: Vector2 = Vector2.RIGHT
var length: float = 120.0
var width: float = 22.0
var _time: float = 1.0
var _t: float = 0.0


func _ready() -> void:
	z_index = -5
	z_as_relative = false


## Circle (flattened to look like it lies on the floor) at a global position.
func show_circle(pos: Vector2, r: float, time: float) -> void:
	global_position = pos
	kind = Kind.CIRCLE
	radius = r
	_start(time)


## Lane from `pos` along `direction` (charges).
func show_line(pos: Vector2, direction: Vector2, len: float, w: float, time: float) -> void:
	global_position = pos
	kind = Kind.LINE
	dir = direction.normalized()
	length = len
	width = w
	_start(time)


func clear() -> void:
	kind = Kind.NONE
	visible = false


func _start(time: float) -> void:
	_time = maxf(time, 0.01)
	_t = 0.0
	visible = true
	queue_redraw()


func _process(delta: float) -> void:
	var boss := get_parent() as Enemy
	if kind == Kind.NONE or (boss and boss.frozen):
		return
	_t += delta
	queue_redraw()


func _draw() -> void:
	if kind == Kind.NONE:
		return
	var k := clampf(_t / _time, 0.0, 1.0)
	var blink := 0.5 + 0.5 * sin(_t * (10.0 + 18.0 * k))
	var edge := Color(RED, 0.55 + 0.35 * blink)
	match kind:
		Kind.CIRCLE:
			draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.62))
			draw_circle(Vector2.ZERO, radius, Color(RED, 0.16))
			draw_circle(Vector2.ZERO, radius * k, Color(RED, 0.32))
			draw_arc(Vector2.ZERO, radius, 0.0, TAU, 32, edge, 1.0)
		Kind.LINE:
			draw_set_transform(Vector2.ZERO, dir.angle(), Vector2.ONE)
			var h := width * 0.5
			draw_rect(Rect2(0, -h, length, width), Color(RED, 0.12))
			draw_rect(Rect2(0, -h, length * k, width), Color(RED, 0.22))
			draw_rect(Rect2(0, -h, length, width), edge, false, 1.0)
			# chevrons running toward the end of the lane
			var step := 18.0
			var off := fmod(_t * 60.0, step)
			var x := off
			while x < length - 6.0:
				var c := Color(RED, 0.35 + 0.4 * blink)
				draw_line(Vector2(x, -h + 4), Vector2(x + 5, 0), c, 1.0)
				draw_line(Vector2(x + 5, 0), Vector2(x, h - 4), c, 1.0)
				x += step
