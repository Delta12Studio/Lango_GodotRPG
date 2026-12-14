class_name Arrow
extends Hitbox
## Kiana's arrow. Flies straight, hurts the first enemy it meets (damage 2), cuts
## bushes, and triggers anything with arrow_hit(arrow) (eye targets, ranged switches).
## Trees, rocks and walls stop it; it flies over water.
## Visual: the pixelfx "arrow" projectile sheet (MIT, see assets/vfx/pixelfx/NOTICE.md).

const SPEED := 260.0
const RANGE := 230.0

var direction := Vector2.RIGHT
var shooter: Node2D
var _travelled := 0.0
var _done := false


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
	spr.sprite_frames = SheetFrames.get_frames(&"arrow")
	if spr.sprite_frames:
		spr.offset = SheetFrames.pivot(&"arrow")
		spr.play(&"default")
	add_child(spr)
	landed.connect(func(_h): _stop(false))
	body_shape_entered.connect(_on_body_shape)
	area_entered.connect(_on_area)


func _physics_process(delta: float) -> void:
	if _done:
		return
	var step := SPEED * delta
	global_position += direction * step
	_travelled += step
	if _travelled >= RANGE:
		_stop(false, true)


func _on_body_shape(body_rid: RID, body: Node, _body_shape: int, _local_shape: int) -> void:
	if _done or body == shooter:
		return
	if body is TileMapLayer and _is_water(body, body_rid):
		return
	if body.has_method(&"arrow_hit"):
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
	if _done:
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
	if vfx:
		if spark:
			vfx.spawn(&"hit-spark", global_position, rotation + PI)
		elif fizzle:
			vfx.spawn(&"poof", global_position, 0.0)
	queue_free()
