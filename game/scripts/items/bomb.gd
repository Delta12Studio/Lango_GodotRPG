class_name Bomb
extends Node2D
## A lit bomb Kiana sets down. After FUSE seconds it explodes: damages enemies
## (damage 4) in BLAST_RADIUS, and calls bomb_blast() on nodes in group
## "bombable" (cracked boulders, cracked walls) within reach.
## Explosion visual: pixelfx "small-explosion" (MIT, see assets/vfx/pixelfx/NOTICE.md).

const FUSE := 1.7
const BLAST_RADIUS := 30.0
const BOMBABLE_REACH := 40.0
const TEXTURE := "res://assets/items/bomb.png"
const FALLBACK_TEXTURE := "res://assets/ui/icons/bomb.png"

var _t := 0.0
var _spr: Sprite2D


func _ready() -> void:
	add_to_group(&"bomb")
	_spr = Sprite2D.new()
	_spr.texture = load(TEXTURE if ResourceLoader.exists(TEXTURE) else FALLBACK_TEXTURE)
	_spr.offset = Vector2(0, -_spr.texture.get_height() * 0.5 + 2)
	add_child(_spr)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"dust", global_position, 0.0)


func _physics_process(delta: float) -> void:
	_t += delta
	# blink faster and faster as the fuse burns down
	var rate := lerpf(5.0, 22.0, _t / FUSE)
	_spr.modulate = Color(2.2, 0.9, 0.7) if fmod(_t * rate, 1.0) < 0.35 else Color.WHITE
	_spr.scale = Vector2.ONE * (1.0 + 0.08 * sin(_t * rate * TAU))
	if _t >= FUSE:
		_explode()


func _explode() -> void:
	Audio.sfx(&"explosion")
	set_physics_process(false)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"small-explosion", global_position, 0.0)
		if vfx.has_method(&"hitstop"):
			vfx.hitstop(0.06)
	var cam := get_viewport().get_camera_2d()
	if cam and cam.has_method(&"shake"):
		cam.shake(4.0, 0.3)
	for n in get_tree().get_nodes_in_group(&"bombable"):
		if n is Node2D and n.global_position.distance_to(global_position) <= BOMBABLE_REACH and n.has_method(&"bomb_blast"):
			n.bomb_blast(self)
	# Short-lived damage area for enemies and bushes.
	var hb := Hitbox.new()
	hb.damage = 4
	hb.knockback = 300.0
	hb.hit_once = true
	hb.collision_layer = 8
	hb.collision_mask = 0
	var shape := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = BLAST_RADIUS
	shape.shape = c
	shape.position = Vector2(0, -6)
	hb.add_child(shape)
	add_child(hb)
	_spr.visible = false
	await get_tree().create_timer(0.15).timeout
	queue_free()
