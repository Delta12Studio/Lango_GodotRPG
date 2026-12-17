class_name Dart
extends Node2D
## A blunt training dart from a guardian dart statue. Flies straight, knocks Kiana
## back (and hurts by `damage` half hearts, 0 in the first lane), breaks on walls,
## push blocks and her raised shield (Kiana._block calls blocked()).

var velocity := Vector2.ZERO
var damage := 0
var life := 3.0
var ignore: RID
var hitbox: Hitbox


func _ready() -> void:
	z_index = 2
	hitbox = Hitbox.new()
	hitbox.collision_layer = 16      # enemy_attack
	hitbox.collision_mask = 0
	hitbox.damage = damage
	hitbox.knockback = 150.0
	hitbox.hit_once = true
	hitbox.source = self
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 3.0
	cs.shape = c
	hitbox.add_child(cs)
	add_child(hitbox)
	hitbox.landed.connect(func(_h): _break())


func _physics_process(delta: float) -> void:
	life -= delta
	position += velocity * delta
	if life <= 0.0 or _hits_wall():
		_break()


func _hits_wall() -> bool:
	var q := PhysicsPointQueryParameters2D.new()
	q.position = global_position
	q.collision_mask = 1 | 32
	if ignore.is_valid():
		q.exclude = [ignore]
	return not get_world_2d().direct_space_state.intersect_point(q, 1).is_empty()


func _break() -> void:
	if is_queued_for_deletion():
		return
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"hit-spark", global_position, velocity.angle() + PI)
	queue_free()


func _draw() -> void:
	var d := velocity.normalized()
	var n := Vector2(-d.y, d.x)
	draw_line(-d * 5.0, d * 3.0, Color(0.2, 0.14, 0.1), 3.0)
	draw_line(-d * 5.0, d * 3.0, Color(0.85, 0.75, 0.55), 1.0)
	draw_line(-d * 5.0 + n * 2.0, -d * 3.0, Color(0.9, 0.9, 0.95), 1.0)
	draw_line(-d * 5.0 - n * 2.0, -d * 3.0, Color(0.9, 0.9, 0.95), 1.0)


## Kiana's raised shield calls this on the hitbox's source.
func knock_back(_dir: Vector2, _force: float) -> void:
	_break()
