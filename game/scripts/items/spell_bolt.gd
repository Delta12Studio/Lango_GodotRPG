extends Hitbox
## A spell occupies a lane on the ground. Fire follows the caster's position,
## while ice grows outward once and remains where it was cast.
const FIRE_TIME := 3.0
# Distinct sections of the PixelFX sheet, with their eruption frame offsets.
const ICE_SECTIONS := [Vector2i(68, 3), Vector2i(106, 5), Vector2i(84, 4),
	Vector2i(137, 8), Vector2i(97, 5), Vector2i(150, 9)]
const MOUTHS := [
	Vector2(7, -33), Vector2(2, -31), Vector2(2, -31), Vector2(-8, -33),
	Vector2(-8, -33), Vector2(0, -35), Vector2(0, -35), Vector2(7, -33)
]
var fire := false
## Linked into a combo: a wider flame whose first burst hits twice as hard.
var linked := false
var direction := Vector2.RIGHT
var elapsed := 0.0
var _fx: AnimatedSprite2D
var _shape := CollisionShape2D.new()
var _lane := RectangleShape2D.new()
var _pulse := 0
var _reach := 142.0


func _ready() -> void:
	super()
	hit_once = true
	collision_layer = 8
	collision_mask = 0
	damage = 1
	knockback = 20.0 if fire else 0.0
	_shape.shape = _lane
	add_child(_shape)
	if fire:
		add_to_group(&"fire_breath")
		_fx = VFX.attach(&"fire-breath", self)
		_aim_fire()
		_set_lane(92, 44 if linked else 30)
		if linked:
			damage = 2
	else:
		add_to_group(&"ice_spikes")
		var ray := PhysicsRayQueryParameters2D.create(global_position, global_position + direction * _reach, 1 | 32)
		var wall := get_world_2d().direct_space_state.intersect_ray(ray)
		if not wall.is_empty():
			_reach = global_position.distance_to(wall.position)
		_fx = VFX.attach(&"ice-spikes", self)
		_fx.speed_scale = 1.5
		_fx.visible = false
		_fx.frame_changed.connect(queue_redraw)
		z_index = -1 if direction.y < -0.1 else 2
		_set_lane(12, 24)


func _set_lane(length: float, width: float) -> void:
	length = minf(length, _reach)
	_lane.size = Vector2(length, width)
	_shape.rotation = direction.angle()
	_shape.position = direction * (length * 0.5)


func _draw() -> void:
	if fire or not is_instance_valid(_fx):
		return
	var frame := _fx.frame
	var frames := _fx.sprite_frames
	# Side casts use the full authored wave, mirrored around its ground pivot.
	var side := -1.0 if direction.x < -0.1 else 1.0
	if absf(direction.y) < 0.1:
		draw_set_transform(Vector2(side * 8, 8), 0, Vector2(side, 1) * 0.75)
		var tex := frames.get_frame_texture(&"default", frame)
		var size := tex.get_size()
		if _reach < 142.0:
			size.x = maxf(0, (_reach - 8) / 0.75 - _fx.offset.x)
		draw_texture_rect_region(tex, Rect2(_fx.offset, size), Rect2(Vector2.ZERO, size))
		return
	# For depth, place upright sections along the lane, farthest from the
	# camera first. Advance the eruption from Kiana out to the tip.
	for j in ICE_SECTIONS.size():
		var i := j if direction.y > 0 else ICE_SECTIONS.size() - 1 - j
		if 18 + i * 23 > _reach:
			continue
		var section: Vector2i = ICE_SECTIONS[i]
		var local_frame := frame - i * 3 + section.y
		if local_frame < section.y or local_frame >= frames.get_frame_count(&"default"):
			continue
		var tex := frames.get_frame_texture(&"default", local_frame)
		var foot := Vector2(0, 8) + direction * (18 + i * 23)
		foot += direction.orthogonal() * (3 if i % 2 else -3)
		var width := 0.46 + i * 0.026
		var mirror := -1.0 if absf(direction.x) < 0.1 and i % 2 else side
		draw_set_transform(foot.round(), 0, Vector2(mirror, 1) * width)
		draw_texture_rect_region(tex, Rect2(-31, -96, 62, 112), Rect2(section.x, 0, 62, 112))


func _aim_fire() -> void:
	var idx := wrapi(roundi(direction.angle() / (PI / 4.0)), 0, 8)
	_fx.global_position = source.global_position + MOUTHS[idx]
	var mirror := -1.0 if direction.x < -0.1 else 1.0
	_fx.scale.y = mirror
	# Compensate for the upward curl and angle toward ground-level enemies.
	_fx.rotation = direction.angle() + mirror * 0.16 + direction.x * 0.21
	_fx.z_index = -1 if direction.y < -0.1 else 2


func _physics_process(delta: float) -> void:
	elapsed += delta
	if fire:
		if elapsed >= FIRE_TIME:
			queue_free()
			return
		# Each enemy can take damage once per pulse, including newly swept targets.
		var pulse := mini(4, int(elapsed / 0.6))
		if pulse != _pulse:
			_hit.clear()
			_pulse = pulse
			damage = 1
	else:
		if not is_instance_valid(_fx):
			queue_free()
			return
		if _fx.frame >= 43:
			active = false
		elif _fx.frame < 18:
			_set_lane(minf(142, 12 + _fx.frame * 8), 24)


func can_hit(target: Area2D) -> bool:
	if is_queued_for_deletion() or not super(target):
		return false
	var ray := PhysicsRayQueryParameters2D.create(global_position, target.global_position, 1 | 32)
	return get_world_2d().direct_space_state.intersect_ray(ray).is_empty()
