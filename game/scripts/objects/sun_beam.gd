class_name SunBeam
extends Node2D
## A shaft of sunlight falling through a slot in the temple roof (Sunscar Temple).
##
## The beam starts at this node and runs along `direction` until something solid
## stops it (walls, blocks, statues: layers world + pushable). Sun mirrors
## (`SunMirror.reflect()`) turn it 90 degrees; anything with `light_hit(beam)`
## (sun crystals) is told every physics frame the light is on it.
## Kiana and enemies don't block it. Drawn with additive glow, a little shimmer.

@export var direction: Vector2 = Vector2.DOWN
@export var max_length: float = 900.0
@export var on: bool = true
## Draws the light patch on the wall above the start (a sun slot in the roof).
@export var draw_window: bool = true

const MASK := 1 | 32
const LIFT := Vector2(0, -9)        ## the beam runs at waist height, not on the floor
const MAX_BOUNCES := 10

var points: PackedVector2Array = []   ## global, floor level
var _t := 0.0
var _end_hit := false


func _ready() -> void:
	z_index = 1
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	material = m
	add_to_group(&"sun_beam")


## Switch / puzzle API.
func open(_silent := false) -> void:
	on = true


func close() -> void:
	on = false


func _physics_process(delta: float) -> void:
	_t += delta
	points.clear()
	if not on or not is_visible_in_tree():
		queue_redraw()
		return
	var space := get_world_2d().direct_space_state
	var from := global_position
	var dir := direction.normalized()
	var exclude: Array[RID] = []
	points.append(from)
	_end_hit = false
	for i in MAX_BOUNCES:
		var q := PhysicsRayQueryParameters2D.create(from, from + dir * max_length, MASK, exclude)
		q.collide_with_areas = false
		var hit := space.intersect_ray(q)
		if hit.is_empty():
			points.append(from + dir * max_length)
			break
		var c: Object = hit.collider
		if c.has_method(&"reflect"):
			var m := c as Node2D
			# the light bounces off the mirror's centre line
			var centre := m.global_position
			var p := Vector2(centre.x, from.y) if absf(dir.x) > 0.5 else Vector2(from.x, centre.y)
			points.append(p)
			var nd: Vector2 = c.reflect(dir)
			if nd == Vector2.ZERO:
				break
			dir = nd
			from = p
			exclude = [(c as CollisionObject2D).get_rid()]
			continue
		points.append(hit.position)
		_end_hit = true
		if c.has_method(&"light_hit"):
			c.light_hit(self)
		break
	queue_redraw()


func _draw() -> void:
	var pulse := 0.85 + 0.15 * sin(_t * 7.0)
	if draw_window:
		# the light patch where the sun comes in (on the wall face above)
		var w := 14.0
		var top := -30.0
		var poly := PackedVector2Array([Vector2(-w * 0.5, top), Vector2(w * 0.5, top), Vector2(w * 0.7, 0), Vector2(-w * 0.7, 0)])
		draw_colored_polygon(poly, Color(1.0, 0.78, 0.35, 0.22 * pulse))
		draw_rect(Rect2(-5, top - 3, 10, 4), Color(1, 0.95, 0.7, 0.8))
	if points.size() < 2:
		return
	var loc := PackedVector2Array()
	for p in points:
		loc.append(to_local(p) + LIFT)
	# soft outer glow, warm middle, white-hot core
	draw_polyline(loc, Color(1.0, 0.55, 0.15, 0.22 * pulse), 9.0, false)
	draw_polyline(loc, Color(1.0, 0.8, 0.35, 0.45 * pulse), 5.0, false)
	draw_polyline(loc, Color(1.0, 0.97, 0.8, 0.95), 2.0, false)
	# drifting motes along the light
	var total := 0.0
	for i in range(1, loc.size()):
		total += loc[i - 1].distance_to(loc[i])
	var n := int(total / 22.0)
	for k in n:
		var d := fposmod(k * 22.0 + _t * 40.0, total)
		var p := _along(loc, d)
		var s := 1.0 if (k % 3) else 2.0
		draw_rect(Rect2(p + Vector2(sin(_t * 3.0 + k) * 2.0, cos(_t * 2.0 + k) * 2.0), Vector2(s, s)), Color(1, 0.95, 0.75, 0.7))
	# glow where the beam stops
	var end := loc[loc.size() - 1]
	draw_circle(end, 6.0 * pulse, Color(1.0, 0.7, 0.3, 0.3))
	draw_circle(end, 3.0, Color(1.0, 0.95, 0.8, 0.8))
	for i in range(1, loc.size() - 1):
		draw_circle(loc[i], 5.0 * pulse, Color(1.0, 0.85, 0.5, 0.45))


func _along(loc: PackedVector2Array, d: float) -> Vector2:
	for i in range(1, loc.size()):
		var seg := loc[i - 1].distance_to(loc[i])
		if d <= seg:
			return loc[i - 1].lerp(loc[i], d / maxf(seg, 0.001))
		d -= seg
	return loc[loc.size() - 1]
