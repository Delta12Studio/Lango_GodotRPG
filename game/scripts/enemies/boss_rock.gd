class_name BossRock
extends Node2D
## Rock thrown out by a boss ground slam. Flies in a straight line along the floor,
## hurts Kiana on touch (enemy_attack layer) and breaks on walls or after `life` s.

var velocity: Vector2 = Vector2.ZERO
var life: float = 1.6
var damage: int = 1
var _spin: float = 0.0
var hitbox: Hitbox
var _reflected := false     ## set by a parry in the same frame as the hit that would break it


func _maybe_break() -> void:
	if _reflected:
		_reflected = false
		return
	_break()


static func create(pos: Vector2, vel: Vector2, dmg := 1) -> BossRock:
	var r := BossRock.new()
	r.position = pos
	r.velocity = vel
	r.damage = dmg
	return r


func _ready() -> void:
	add_to_group(&"enemy_projectile")
	hitbox = Hitbox.new()
	hitbox.collision_layer = 16
	hitbox.collision_mask = 0
	hitbox.damage = damage
	hitbox.knockback = 140.0
	hitbox.hit_once = true
	hitbox.position = Vector2(0, -4)
	var cs := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 5.0
	cs.shape = circle
	hitbox.add_child(cs)
	add_child(hitbox)
	hitbox.landed.connect(func(_h): _maybe_break.call_deferred())


## Kiana parried it: it flies back the way it came and hurts enemies instead.
func reflect(_by: Node, _facing: Vector2) -> void:
	_reflected = true
	velocity = -velocity * 1.4
	life = 1.2
	hitbox.collision_layer = 8          # player_attack
	hitbox.damage = 4
	hitbox._hit.clear()
	hitbox.source = _by as Node2D


func _physics_process(delta: float) -> void:
	life -= delta
	_spin += delta * 14.0
	position += velocity * delta
	queue_redraw()
	if life <= 0.0 or _hits_wall():
		_break()


func _hits_wall() -> bool:
	var q := PhysicsPointQueryParameters2D.new()
	q.position = global_position
	q.collision_mask = 1
	return not get_world_2d().direct_space_state.intersect_point(q, 1).is_empty()


func _break() -> void:
	if is_queued_for_deletion():
		return
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"poof", global_position, 0.0)
	Audio.sfx(&"rock_land")
	queue_free()


func _draw() -> void:
	# shadow, then a small tumbling stone (dark outline, mossy-grey body, light chip)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
	draw_circle(Vector2(0, 2), 4.0, Color(0, 0, 0, 0.3))
	var bob := absf(sin(_spin * 0.5)) * 2.0
	draw_set_transform(Vector2(0, -4 - bob), _spin, Vector2.ONE)
	var pts := PackedVector2Array([Vector2(-4, -2), Vector2(-1, -4), Vector2(3, -3), Vector2(4, 1),
			Vector2(1, 4), Vector2(-3, 3)])
	draw_colored_polygon(pts, Color(0.16, 0.13, 0.16))
	var inner := PackedVector2Array()
	for p in pts:
		inner.append(p * 0.72)
	draw_colored_polygon(inner, Color(0.55, 0.5, 0.45))
	draw_rect(Rect2(-2, -2, 2, 1), Color(0.82, 0.78, 0.68))
