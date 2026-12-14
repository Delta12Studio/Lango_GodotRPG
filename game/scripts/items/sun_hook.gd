class_name SunHook
extends Area2D
## The Sunhook, Sunscar Temple's treasure: a bronze grappling hook on a chain.
##
## Kiana fires it straight ahead (`use_item` with "hook" equipped). What it does
## depends on what the head touches first:
##   - anything with hook_hit(hook) decides itself, returning one of:
##       LATCH  hook posts: Kiana is reeled across to it, over quicksand and pits
##       DRAG   the target is pulled toward Kiana (mirrors, pots); it moves itself
##       STUN   the target handled the hit (scarabs flip over, the boss's tail...)
##       CLANK  bounces off
##   - other enemies are stunned for a moment (no damage)
##   - pickups (hearts, Glimmers, arrows, keys) are dragged back to Kiana
##   - walls: a clank and the chain reels back in.
## Kiana stays in her HOOK state until `finished` is emitted.

signal finished

enum { CLANK, LATCH, DRAG, STUN }

const SPEED := 330.0
const RETURN_SPEED := 420.0
const RANGE := 170.0
const PULL_SPEED := 300.0
const STUN_TIME := 1.6
const HEAD_TEX := "res://assets/items/hook_head.png"
const LINK_TEX := "res://assets/items/hook_link.png"

var direction := Vector2.RIGHT
var shooter: Node2D           ## Kiana
var origin_offset := Vector2(0, -14)

var _state := 0               # 0 out, 1 back, 2 pulling Kiana, 3 done
var _travelled := 0.0
var _grabbed: Node2D          # a pickup riding back on the head
var _latch_point := Vector2.ZERO
var _land := Vector2.ZERO
var _head: Texture2D
var _link: Texture2D
var _saved_mask := 0


func _init() -> void:
	collision_layer = 0
	collision_mask = 1 | 4 | 32 | 64   # world, enemies, pushables, triggers (posts, pickups)
	monitorable = false
	add_to_group(&"hook")


func _ready() -> void:
	top_level = true
	z_index = 3
	var shape := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 4.0
	shape.shape = c
	add_child(shape)
	_head = load(HEAD_TEX) if ResourceLoader.exists(HEAD_TEX) else null
	_link = load(LINK_TEX) if ResourceLoader.exists(LINK_TEX) else null
	rotation = 0.0
	monitoring = false   # hits come from _sweep()
	Audio.sfx(&"hook_fire")


func _hand() -> Vector2:
	if is_instance_valid(shooter):
		return shooter.global_position + origin_offset + direction * 8.0
	return global_position


func _physics_process(delta: float) -> void:
	match _state:
		0:
			var step := SPEED * delta
			var from := global_position
			global_position += direction * step
			_travelled += step
			_sweep(from, global_position)
			if _state == 0 and _travelled >= RANGE:
				_reel_back()
		1:
			var to := _hand() - global_position
			var step := RETURN_SPEED * delta
			if to.length() <= step + 2.0:
				_finish()
				return
			global_position += to.normalized() * step
			if is_instance_valid(_grabbed):
				_grabbed.global_position = global_position + Vector2(0, 6)
		2:
			_pull_kiana(delta)
	queue_redraw()


## Casts along this frame's path: bodies first (posts, walls, enemies), then
## pickups. Fast enough that the head never skips past a thin post.
func _sweep(from: Vector2, to: Vector2) -> void:
	var space := get_world_2d().direct_space_state
	var ex: Array[RID] = []
	if is_instance_valid(shooter):
		ex.append((shooter as CollisionObject2D).get_rid())
	var side := direction.orthogonal() * 3.0
	# the head flies at chest height; things stand on the floor below it
	var low := Vector2(0, 10) if absf(direction.x) > 0.5 else Vector2.ZERO
	for o in [Vector2.ZERO, side, -side]:
		var off: Vector2 = o + low
		var q := PhysicsRayQueryParameters2D.create(from - direction * 2.0 + off, to + off, 1 | 4 | 32, ex)
		var hit := space.intersect_ray(q)
		if not hit.is_empty():
			var c: Object = hit.collider
			if c is TileMapLayer and _is_open_floor(c as TileMapLayer):
				continue
			global_position = hit.position - low
			_hit(c as Node)
			return
	var pq := PhysicsPointQueryParameters2D.new()
	pq.position = to
	pq.collide_with_areas = true
	pq.collide_with_bodies = false
	pq.collision_mask = 64
	for r in space.intersect_point(pq, 8):
		var a := r.collider as Area2D
		if a and _state == 0:
			_on_area(a)


func _on_area(a: Area2D) -> void:
	if _state != 0:
		return
	# hook posts and receivers are bodies; areas are pickups and quest items
	var t: Node = a
	while t != null and not t.has_method(&"hook_hit"):
		t = t.get_parent() if t.get_parent() is Node2D else null
	if t:
		_hit(t)
		return
	if a is Pickup or a is GlimmerPickup or a is ItemPickup:
		_grabbed = a
		Audio.sfx(&"hook_clank", 1.4)
		_reel_back()


func _hit(body: Node) -> void:
	if body.has_method(&"hook_hit"):
		match int(body.hook_hit(self)):
			LATCH: _latch(body as Node2D)
			DRAG, STUN:
				Audio.sfx(&"hook_clank", 0.8)
				_reel_back()
			_: _clank()
		return
	if body is Enemy:
		var e := body as Enemy
		e.knock_back(Vector2.ZERO, 0.0)
		e.set(&"_stun", STUN_TIME)
		e.velocity = Vector2.ZERO
		var vfx := get_node_or_null(^"/root/VFX")
		if vfx:
			vfx.flash(e.sprite)
			vfx.spawn(&"hit-spark", global_position, direction.angle() + PI)
		Audio.sfx(&"hook_clank", 0.8)
		_reel_back()
		return
	if body is TileMapLayer and _is_open_floor(body as TileMapLayer):
		return   # e.g. water: fly over it
	_clank()


func _is_open_floor(layer: TileMapLayer) -> bool:
	var cell := layer.local_to_map(layer.to_local(global_position + direction * 4.0))
	var src := layer.get_cell_source_id(cell)
	if src < 0 or layer.tile_set == null:
		return false
	var s := layer.tile_set.get_source(src)
	return s is TileSetAtlasSource and s.texture != null and s.texture.resource_path.contains("water")


func _clank() -> void:
	Audio.sfx(&"hook_clank")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"hit-spark", global_position, direction.angle() + PI)
	_reel_back()


func _reel_back() -> void:
	_state = 1
	set_deferred(&"monitoring", false)


## Latched onto a post: Kiana flies along the chain to it.
func _latch(post: Node2D) -> void:
	_state = 2
	set_deferred(&"monitoring", false)
	_latch_point = global_position
	Audio.sfx(&"hook_latch")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"hit-spark", global_position, direction.angle() + PI)
	# land just in front of the post, on Kiana's side
	var stop: float = post.get(&"landing_gap") if post.get(&"landing_gap") != null else 14.0
	_land = post.global_position - direction * stop
	if direction.y < 0.0:
		_land.y = post.global_position.y + stop
	if is_instance_valid(shooter):
		_saved_mask = (shooter as CollisionObject2D).collision_mask
		(shooter as CollisionObject2D).collision_mask = 0
		var hb := shooter.get_node_or_null(^"Hurtbox")
		if hb and hb.has_method(&"set_invulnerable"):
			hb.set_invulnerable(0.6)
		shooter.set(&"pulled", true)


func _pull_kiana(delta: float) -> void:
	if not is_instance_valid(shooter):
		_finish()
		return
	var to := _land - shooter.global_position
	var step := PULL_SPEED * delta
	var hb := shooter.get_node_or_null(^"Hurtbox")
	if hb and hb.has_method(&"set_invulnerable") and not hb.is_invulnerable():
		hb.set_invulnerable(0.3)
	if to.length() <= step:
		shooter.global_position = _land
		_finish()
		return
	shooter.global_position += to.normalized() * step


func _finish() -> void:
	if _state == 3:
		return
	var was_pulling := _state == 2
	_state = 3
	if is_instance_valid(shooter):
		if was_pulling:
			(shooter as CollisionObject2D).collision_mask = _saved_mask
			shooter.set(&"pulled", false)
			Audio.sfx(&"land")
		if is_instance_valid(_grabbed):
			_grabbed.global_position = shooter.global_position   # touching her collects it
	finished.emit()
	queue_free()


## Cancel (Kiana got hurt, a room changed...).
func cancel() -> void:
	_finish()


func _draw() -> void:
	var from := to_local(_hand())
	var to := Vector2.ZERO
	var d := from.distance_to(to)
	var n := int(d / 5.0)
	for i in range(1, n):
		var p := from.lerp(to, float(i) / n).round()
		if _link:
			draw_texture(_link, p - _link.get_size() / 2.0)
		else:
			draw_rect(Rect2(p - Vector2(1, 1), Vector2(2, 2)), Color(0.75, 0.52, 0.25))
	if _head:
		draw_set_transform(Vector2.ZERO, direction.angle(), Vector2.ONE)
		draw_texture(_head, -_head.get_size() / 2.0)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	else:
		draw_circle(Vector2.ZERO, 3.0, Color(0.9, 0.7, 0.3))
