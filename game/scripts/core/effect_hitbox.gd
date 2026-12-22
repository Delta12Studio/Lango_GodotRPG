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
const STRIP := 16
# Trace at the center of Kiana's 12 × 8 floor collider, not at the bottom
# of the sprite where the adjacent row of props may overlap her feet.
const FOOT_CENTER := Vector2(0, -3)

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
## Physics layers of solid things the blade clangs off (no damage): one spark
## per swing where the effect first touches them, e.g. the push block (32).
@export var clang_mask: int = 0
## Optional: draw this sheet instead of `effect`, frame for frame. The damage area,
## timing and pivot still come from `effect`; the visual is only what you see.
## Same frame size/pivot convention; extra visual frames are ignored.
@export var visual: StringName = &""
@export var visual_root: String = "res://assets/vfx/pixelfx/"

var sprite: AnimatedSprite2D
var visual_sprite: AnimatedSprite2D
var _frame_shapes: Array = []        ## frame -> Array[CollisionPolygon2D]
var _travelled := 0.0
## Melee frames follow simulated time so a slow display cannot skip a hit shape.
var melee_ticks := 0
var _blade_time := 0.0
var _contact_frames := 0
var sword_wave := false
var _origin: Vector2


static func available(name: StringName, dir: String) -> bool:
	return FileAccess.file_exists(dir + String(name) + "/sheet.json")


func can_hit(hurtbox: Area2D) -> bool:
	if is_in_group(&"mayhem_bonus_wave") and not hurtbox.get_parent() is Enemy:
		return false
	if is_queued_for_deletion() or not super(hurtbox):
		return false
	if melee_ticks == 0 and not sword_wave:
		return true
	if not is_instance_valid(source):
		return false
	# Project the contact onto the floor. An attackable solid prop may itself
	# occupy the endpoint, but another solid between it and the blade blocks it.
	var target := hurtbox.get_parent() as Node2D
	if not target:
		return false
	var start := source.global_position + FOOT_CENTER if melee_ticks > 0 else _origin
	# A low hurtbox may overlap the hand even with its feet behind the swing.
	# Spins and traveling waves do not have a forward-only melee arc.
	if melee_ticks > 0 and center_on_axis and (target.global_position - source.global_position).dot(transform.x) < -0.01:
		return false
	var ray := PhysicsRayQueryParameters2D.create(start, target.global_position + FOOT_CENTER, 1 | 32)
	if target is CollisionObject2D:
		ray.exclude = [target.get_rid()]
	return get_world_2d().direct_space_state.intersect_ray(ray).is_empty()


func _ready() -> void:
	super()
	if sword_wave:
		_origin = source.global_position + FOOT_CENTER
	hit_once = true
	monitorable = true
	collision_layer = 8          # player_attack
	collision_mask = clang_mask
	monitoring = clang_mask != 0
	if monitoring:
		body_entered.connect(_on_clang)
	sprite = AnimatedSprite2D.new()
	sprite.use_parent_material = infusion != null
	sprite.name = "Sprite"
	sprite.sprite_frames = SheetFrames.get_frames(effect, root)
	if sprite.sprite_frames == null:
		queue_free()
		return
	sprite.sprite_frames.set_animation_loop(&"default", loop_until_distance)
	sprite.offset = SheetFrames.pivot(effect, root)
	sprite.speed_scale = speed
	add_child(sprite)
	if visual != &"" and available(visual, visual_root):
		visual_sprite = AnimatedSprite2D.new()
		visual_sprite.use_parent_material = infusion != null
		visual_sprite.name = "Visual"
		visual_sprite.sprite_frames = SheetFrames.get_frames(visual, visual_root)
		visual_sprite.offset = SheetFrames.pivot(visual, visual_root)
		add_child(visual_sprite)
		sprite.self_modulate.a = 0.0   # keeps driving frames and timing, drawn invisible
	if flip_v:
		scale.y = -scale.y   # mirror sprite and polygons together around the pivot
	_build_shapes()
	sprite.frame_changed.connect(_on_frame)
	sprite.animation_finished.connect(_on_finished)
	if melee_ticks > 0:
		# Hurtboxes poll the preceding physics step. Advance only after they
		# have consumed its overlaps, before the next broad-phase update.
		process_physics_priority = 100
		for shapes: Array in _frame_shapes:
			if shapes.is_empty():
				break
			_contact_frames += 1
		sprite.frame = 0
	else:
		sprite.play(&"default")
	_on_frame()


func _physics_process(delta: float) -> void:
	if melee_ticks > 0:
		_blade_time += delta
		var progress := _blade_time * 60.0 / melee_ticks
		var frame := floori(progress * _contact_frames + 0.00001)
		if frame >= _frame_shapes.size() or _contact_frames == 0:
			queue_free()
		else:
			sprite.frame = frame
		return
	if velocity_local != 0.0:
		var step := velocity_local * delta
		var travel := Vector2.RIGHT.rotated(rotation) * step
		if sword_wave:
			var ray := PhysicsRayQueryParameters2D.create(_origin, global_position + travel + Vector2(0, 14) + FOOT_CENTER, 1 | 32)
			if not get_world_2d().direct_space_state.intersect_ray(ray).is_empty():
				queue_free()
				return
		position += travel
		_travelled += absf(step)
		if max_distance > 0.0 and _travelled >= max_distance:
			queue_free()


func _on_frame() -> void:
	var f := sprite.frame
	if visual_sprite:
		visual_sprite.frame = mini(f, visual_sprite.sprite_frames.get_frame_count(&"default") - 1)
	var any := false
	for i in _frame_shapes.size():
		var on := i == f
		for cp: CollisionPolygon2D in _frame_shapes[i]:
			cp.disabled = not on
		if on and not _frame_shapes[i].is_empty():
			any = true
	active = any


var _clanged := false

func _on_clang(body: Node2D) -> void:
	if _clanged or not active:
		return
	_clanged = true
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx == null:
		return
	var from := source.global_position if is_instance_valid(source) else global_position
	var hit_at := from.lerp(body.global_position, 0.6) + Vector2(0, -8)
	vfx.spawn(&"blunt-hit" if vfx.has_effect(&"blunt-hit") else &"hit-spark", hit_at)
	vfx.hitstop(0.035)


func _on_finished() -> void:
	queue_free()


func active_polygons() -> Array:
	## Polygons of the current frame in node space (debug drawing / tests).
	var f := sprite.frame if sprite else 0
	return _frame_shapes[f] if f < _frame_shapes.size() else []


## Traces an effect's hit polygons ahead of its first use.
static func prepare(name: StringName, dir: String) -> void:
	var key := dir + String(name)
	if not _poly_cache.has(key):
		_poly_cache[key] = _trace(name, dir)
	SheetFrames.get_frames(name, dir)


func _build_shapes() -> void:
	var key := String(root) + String(effect)
	prepare(effect, root)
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
		# Bridge the gap between Kiana's hand and the outer crescent during
		# contact. This stays inside the slash's existing forward reach.
		if melee_ticks > 0 and center_on_axis and not list.is_empty():
			var base := CollisionPolygon2D.new()
			base.polygon = PackedVector2Array([Vector2(4, -6), Vector2(18, -7), Vector2(18, 7), Vector2(4, 6)])
			base.disabled = true
			add_child(base)
			list.append(base)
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
		# Collision polygons can't have holes, so a ring (spin) would become a filled
		# disc. Cutting the mask into 16 px columns (1 px seams) keeps every piece
		# hole-free while staying within a pixel of the drawn shape.
		for x in range(STRIP, int(r["w"]), STRIP):
			for y in int(r["h"]):
				bm.set_bit(x, y, false)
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
