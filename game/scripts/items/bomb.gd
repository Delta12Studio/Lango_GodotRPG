class_name Bomb
extends Node2D
## A lit bomb Kiana sets down. After FUSE seconds it explodes: damages enemies
## (damage 4) inside the BLAST ellipse, and calls bomb_blast() on nodes in group
## "bombable" (cracked boulders, cracked walls) within reach.
## Art from tools/make_bomb_art.py: a 20 x 22 bomb, a sparking fuse, and the
## "bomb-explosion" sheet (pixelfx small-explosion at 0.75, MIT, see assets/vfx/pixelfx/NOTICE.md).
## The last WARN seconds the bomb flashes and swells and the blast area shows on the ground.

const FUSE := 1.7
const WARN := 0.6
## Damage area: an ellipse on the ground, sized to the explosion's fireball while the hitbox is live.
const BLAST := Vector2(45, 34)
const BLAST_CENTER := Vector2(0, -6)
const BOMBABLE_REACH := 56.0
const TEXTURE := "res://assets/items/bomb_placed.png"
const FALLBACK_TEXTURE := "res://assets/items/bomb.png"
const SPARK := "res://assets/items/bomb_spark.png"
const SPARK_AT := Vector2(5, -22)      ## fuse tip, relative to the bomb's foot
const EXPLOSION := &"bomb-explosion"

var _t := 0.0
var _spr: Sprite2D
var _spark: Sprite2D


func _ready() -> void:
	add_to_group(&"bomb")
	_spr = Sprite2D.new()
	_spr.texture = load(TEXTURE if ResourceLoader.exists(TEXTURE) else FALLBACK_TEXTURE)
	_spr.centered = false
	_spr.offset = Vector2(-_spr.texture.get_width() / 2, -_spr.texture.get_height() + 1)
	add_child(_spr)
	if ResourceLoader.exists(SPARK):
		_spark = Sprite2D.new()
		_spark.texture = load(SPARK)
		_spark.hframes = 4
		_spark.position = SPARK_AT
		_spr.add_child(_spark)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"dust", global_position, 0.0)


func _physics_process(delta: float) -> void:
	_t += delta
	var left := FUSE - _t
	if _spark:
		_spark.frame = int(_t * 18.0) % 4
	if left <= WARN:
		# warning: fast red/white flash and a swell, blast area flashing on the ground
		var rate := lerpf(10.0, 26.0, 1.0 - left / WARN)
		var on := fmod(_t * rate, 1.0) < 0.5
		_spr.modulate = Color(2.4, 2.4, 2.4) if on else Color(2.2, 0.6, 0.5)
		_spr.scale = Vector2.ONE * (1.0 + 0.12 * (1.0 - left / WARN))
	else:
		var rate := lerpf(3.0, 7.0, _t / (FUSE - WARN))
		_spr.modulate = Color(1.6, 0.9, 0.8) if fmod(_t * rate, 1.0) < 0.25 else Color.WHITE
	queue_redraw()
	if _t >= FUSE:
		_explode()


func _draw() -> void:
	if not is_physics_processing():
		return
	# soft shadow under the bomb
	draw_set_transform(Vector2(0, 0), 0.0, Vector2(1.0, 0.45))
	draw_circle(Vector2.ZERO, 8.0, Color(0, 0, 0, 0.28))
	var left := FUSE - _t
	if left <= WARN:
		# where it will hurt: a flashing ring of the blast ellipse
		var k := 1.0 - left / WARN
		var a := (0.25 + 0.45 * k) * (1.0 if fmod(_t * 12.0, 1.0) < 0.6 else 0.35)
		draw_set_transform(BLAST_CENTER, 0.0, Vector2(1.0, BLAST.y / BLAST.x))
		draw_arc(Vector2.ZERO, BLAST.x, 0.0, TAU, 48, Color(1.0, 0.3, 0.2, a), 1.5)
		draw_circle(Vector2.ZERO, BLAST.x, Color(1.0, 0.3, 0.2, a * 0.18))
	draw_set_transform(Vector2.ZERO)


static func blast_polygon() -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in 24:
		var a := TAU * i / 24.0
		pts.append(BLAST_CENTER + Vector2(cos(a) * BLAST.x, sin(a) * BLAST.y))
	return pts


func _explode() -> void:
	Audio.sfx(&"explosion")
	set_physics_process(false)
	queue_redraw()
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(EXPLOSION if vfx.has_effect(EXPLOSION) else &"small-explosion", global_position, 0.0)
		if vfx.has_method(&"hitstop"):
			vfx.hitstop(0.06)
	var cam := get_viewport().get_camera_2d()
	if cam and cam.has_method(&"shake"):
		cam.shake(5.0, 0.35)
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
	var shape := CollisionPolygon2D.new()
	shape.polygon = blast_polygon()
	hb.add_child(shape)
	add_child(hb)
	_spr.visible = false
	await get_tree().create_timer(0.15).timeout
	queue_free()
