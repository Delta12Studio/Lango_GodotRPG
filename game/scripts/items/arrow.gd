class_name Arrow
extends Hitbox
## Kiana's arrow. Flies straight, hurts the first enemy it meets (damage 2), cuts
## bushes, and triggers anything with arrow_hit(arrow) (eye targets, ranged switches).
## Trees, rocks and walls stop it; it flies over water.
## Visual: the pixelfx "arrow" projectile sheet (MIT, see assets/vfx/pixelfx/NOTICE.md).

const SPEED := 260.0
const RANGE := 230.0
## Arrow tips relative to Kiana's feet on the full draw frame, clockwise from E.
## These also match bow_release - caster_feet in the directional bow clips.
const RELEASE := [
	Vector2(31, -29), Vector2(21, -14), Vector2(-1, -13), Vector2(-21, -14),
	Vector2(-32, -29), Vector2(-31, -41), Vector2(-1, -51), Vector2(31, -41),
]

var direction := Vector2.RIGHT
var shooter: Node2D
var pierce_left := 0
var is_shard := false
var _travelled := 0.0
var _done := false
var _bounce_from := 0
var _trail_left := 0.0
var _sprite: AnimatedSprite2D
var _release_delta := Vector2.ZERO


func _init() -> void:
	damage = 2
	knockback = 140.0
	hit_once = true
	collision_layer = 8          # player_attack
	collision_mask = 1 | 32 | 64 # world, pushables, triggers (eye targets)
	add_to_group(&"arrow")


func _ready() -> void:
	super()
	source = self
	monitoring = true
	z_index = 2
	rotation = direction.angle()
	var shape := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 3.0
	shape.shape = c
	add_child(shape)
	var spr := AnimatedSprite2D.new()
	_sprite = spr
	spr.visible = not infusion is ElementHit
	spr.use_parent_material = material != null
	spr.sprite_frames = SheetFrames.get_frames(&"arrow")
	if spr.sprite_frames:
		spr.offset = SheetFrames.pivot(&"arrow")
		spr.play(&"default")
	add_child(spr)
	landed.connect(_on_landed)
	body_shape_entered.connect(_on_body_shape)
	area_entered.connect(_on_area)


## Only the main arrow leaves the bow. Ease its art onto the collision line
## over the first part of flight without bypassing point-blank hits or walls.
func align_release(feet: Vector2) -> void:
	var index := wrapi(roundi(direction.angle() * 4.0 / PI), 0, 8)
	_release_delta = feet + RELEASE[index] - global_position
	_sprite.position = launch_offset().rotated(-rotation)


func launch_offset(tip := Vector2.ZERO) -> Vector2:
	return (_release_delta - tip) * maxf(0.0, 1.0 - _travelled / 48.0)


func _on_landed(_hurtbox) -> void:
	if pierce_left > 0:
		pierce_left -= 1
	else:
		_stop(false)


func _physics_process(delta: float) -> void:
	if _done:
		return
	var step := SPEED * delta
	global_position += direction * step
	if infusion is ElementHit:
		ElementCaster.zone(self, global_position, 3.0)
	elif infusion or _bounce_from:
		_trail_left -= delta
		if _trail_left <= 0.0:
			_trail_left = 0.05
			var spark := VFX.spawn(&"hit-spark", global_position - direction * 6, rotation + PI)
			spark.material = material
			spark.scale = Vector2.ONE * 0.12
			spark.speed_scale = 3.0
	_travelled += step
	if _sprite.visible and not _sprite.position.is_zero_approx():
		_sprite.position = launch_offset().rotated(-rotation)
	if _travelled >= (110.0 if _bounce_from else RANGE):
		_stop(false, true)


func bounce(foe: Enemy, target: Enemy) -> void:
	# A single new projectile. It can miss and does not inherit the charge.
	var next := Arrow.new()
	next.shooter = shooter
	next._bounce_from = foe.get_instance_id()
	next.material = material
	next.position = position
	next.direction = global_position.direction_to(target.hurtbox.global_position)
	next.collision_mask = 1 | 32
	get_parent().add_child(next)
	VFX.spawn(&"parry", global_position).scale *= 0.35


func can_hit(hurtbox: Area2D) -> bool:
	if _done:
		return false
	if _bounce_from or is_shard:
		var foe := hurtbox.get_parent()
		if not foe is Enemy or foe.get_instance_id() == _bounce_from:
			return false
	return super(hurtbox)


func _on_body_shape(body_rid: RID, body: Node, _body_shape: int, _local_shape: int) -> void:
	if _done or body == shooter:
		return
	if body is TileMapLayer and _is_water(body, body_rid):
		return
	if not _bounce_from and not is_shard and body.has_method(&"arrow_hit"):
		body.arrow_hit(self)
	_stop(true)


func _is_water(layer: TileMapLayer, _rid: RID) -> bool:
	# Tile collision is merged per physics quadrant, so look up the cell under the tip.
	var cell := layer.local_to_map(layer.to_local(global_position + direction * 4.0))
	var src := layer.get_cell_source_id(cell)
	if src < 0 or layer.tile_set == null:
		return false
	var s := layer.tile_set.get_source(src)
	return s is TileSetAtlasSource and s.texture != null and s.texture.resource_path.contains("water")


func _on_area(a: Area2D) -> void:
	if _done or _bounce_from or is_shard:
		return
	var t: Node = a
	while t != null and not t.has_method(&"arrow_hit"):
		t = t.get_parent() if t.get_parent() is Node2D else null
	if t:
		t.arrow_hit(self)
		_stop(true)


## Shields, armour: the arrow glances off.
func blocked(_by: Node) -> void:
	_stop(true)


func _stop(spark: bool, fizzle := false) -> void:
	if _done:
		return
	_done = true
	set_deferred(&"active", false)
	set_deferred(&"monitoring", false)
	if not fizzle:
		Audio.sfx(&"arrow_hit")
	var vfx := get_node_or_null(^"/root/VFX")
	if spark and infusion is ElementHit and not is_shard:
		preload("res://scripts/vfx/weapon_aura.gd").arrow_hit(self, global_position, true)
	elif vfx:
		if spark:
			vfx.spawn(&"hit-spark", global_position, rotation + PI)
		elif fizzle:
			vfx.spawn(&"poof", global_position, 0.0)
	queue_free()
