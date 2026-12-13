class_name EffectHitbox
extends Hitbox
## An attack whose visible effect IS its damage area.
##
## Plays a pixelfx-style sheet (sheet.png + sheet.json with meta.pixelfx pivot) and,
## on every frame, enables collision polygons traced from that frame's opaque
## pixels (alpha >= ALPHA_CUT, specks smaller than MIN_AREA ignored). So if the
## drawn effect touches a hurtbox, it hits; if it doesn't, it doesn't. Frames with
## no solid pixels are inactive. Rotate/scale/flip the node: sprite and hitbox follow.

const ALPHA_CUT := 0.5
const MIN_AREA := 10.0
const EPSILON := 1.0

static var _poly_cache: Dictionary = {}   ## key -> Array (per frame) of Array[PackedVector2Array]

@export var effect: StringName = &"sword-slash"
@export var root: String = "res://assets/vfx/pixelfx/"
@export var speed: float = 1.0
@export var flip_v: bool = false
## Move forward (local +x) at this speed; for projectiles like the sword wave.
@export var velocity_local: float = 0.0
@export var max_distance: float = 0.0
@export var loop_until_distance: bool = false
## Shift the effect so its solid pixels are centred on the local x axis, so a
## rotated slash is symmetric about the facing direction.
@export var center_on_axis: bool = false

var sprite: AnimatedSprite2D
var _frame_shapes: Array = []        ## frame -> Array[CollisionPolygon2D]
var _travelled := 0.0


static func available(name: StringName, dir: String) -> bool:
	return FileAccess.file_exists(dir + String(name) + "/sheet.json")


func _ready() -> void:
	super()
	hit_once = true
	monitorable = true
	collision_layer = 8          # player_attack
	collision_mask = 0
	sprite = AnimatedSprite2D.new()
	sprite.name = "Sprite"
	sprite.sprite_frames = SheetFrames.get_frames(effect, root)
	if sprite.sprite_frames == null:
		queue_free()
		return
	sprite.sprite_frames.set_animation_loop(&"default", loop_until_distance)
	sprite.offset = SheetFrames.pivot(effect, root)
	sprite.speed_scale = speed
	add_child(sprite)
	if flip_v:
		scale.y = -scale.y   # mirror sprite and polygons together around the pivot
	_build_shapes()
	sprite.frame_changed.connect(_on_frame)
	sprite.animation_finished.connect(_on_finished)
	sprite.play(&"default")
	_on_frame()


func _physics_process(delta: float) -> void:
	if velocity_local != 0.0:
		var step := velocity_local * delta
		position += Vector2.RIGHT.rotated(rotation) * step
		_travelled += absf(step)
		if max_distance > 0.0 and _travelled >= max_distance:
			queue_free()


func _on_frame() -> void:
	var f := sprite.frame
	var any := false
	for i in _frame_shapes.size():
		var on := i == f
		for cp: CollisionPolygon2D in _frame_shapes[i]:
			cp.disabled = not on
		if on and not _frame_shapes[i].is_empty():
			any = true
	active = any


func _on_finished() -> void:
	queue_free()


func active_polygons() -> Array:
	## Polygons of the current frame in node space (debug drawing / tests).
	var f := sprite.frame if sprite else 0
	return _frame_shapes[f] if f < _frame_shapes.size() else []


func _build_shapes() -> void:
	var key := String(root) + String(effect)
	if not _poly_cache.has(key):
		_poly_cache[key] = _trace(effect, root)
	var pivot := _pivot_px()
	if center_on_axis:
		var lo := INF
		var hi := -INF
		for polys in _poly_cache[key]:
			for poly: PackedVector2Array in polys:
				for p in poly:
					lo = minf(lo, p.y)
					hi = maxf(hi, p.y)
		if lo < hi:
			var shift := (lo + hi) * 0.5 - pivot.y
			pivot.y += shift
			sprite.offset.y -= shift
	for polys in _poly_cache[key]:
		var list: Array = []
		for poly: PackedVector2Array in polys:
			var cp := CollisionPolygon2D.new()
			var pts := PackedVector2Array()
			for p in poly:
				pts.append(p - pivot)
			cp.polygon = pts
			cp.disabled = true
			add_child(cp)
			list.append(cp)
		_frame_shapes.append(list)


func _pivot_px() -> Vector2:
	var f := FileAccess.open(root + String(effect) + "/sheet.json", FileAccess.READ)
	var meta: Dictionary = JSON.parse_string(f.get_as_text()).get("meta", {}).get("pixelfx", {})
	var p: Array = meta.get("pivot", [0, 0])
	return Vector2(p[0], p[1])


static func _trace(name: StringName, dir: String) -> Array:
	var out: Array = []
	var f := FileAccess.open(dir + String(name) + "/sheet.json", FileAccess.READ)
	var data: Dictionary = JSON.parse_string(f.get_as_text())
	var img: Image = (load(dir + String(name) + "/sheet.png") as Texture2D).get_image()
	if img.is_compressed():
		img.decompress()
	var frames = data["frames"]
	if frames is Dictionary:
		frames = frames.values()
	for fr in frames:
		var r: Dictionary = fr["frame"]
		var sub := img.get_region(Rect2i(r["x"], r["y"], r["w"], r["h"]))
		var bm := BitMap.new()
		bm.create_from_image_alpha(sub, ALPHA_CUT)
		var polys: Array = []
		for poly: PackedVector2Array in bm.opaque_to_polygons(Rect2i(0, 0, r["w"], r["h"]), EPSILON):
			if poly.size() >= 3 and absf(_area(poly)) >= MIN_AREA:
				polys.append(poly)
		out.append(polys)
	return out


static func _area(poly: PackedVector2Array) -> float:
	var a := 0.0
	for i in poly.size():
		var p := poly[i]
		var q := poly[(i + 1) % poly.size()]
		a += p.x * q.y - q.x * p.y
	return a * 0.5
