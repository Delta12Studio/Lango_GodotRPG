extends VillageProp
## The two straw posts take real sword and spell hits without becoming enemies.
var hits := 0
var _wobble: Tween


func _ready() -> void:
	super()
	add_to_group(&"spell_post")
	var target := Hurtbox.new()
	target.collision_layer = 0
	target.collision_mask = 8
	target.invulnerable_time = 0.25
	var shape := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = Vector2(18, 30)
	shape.shape = box
	shape.position = Vector2(0, -16)
	target.add_child(shape)
	target.hurt.connect(_on_hit)
	add_child(target)


func spell_contact(origin: Vector2, key: String) -> void:
	var hit := ElementHit.new(key).hitbox(1, null, origin)
	_on_hit(hit)
	hit.free()


func _on_hit(hit: Hitbox) -> void:
	hits += 1
	var sprite := $Sprite as Sprite2D
	VFX.spawn(&"hit-spark", global_position + Vector2.UP * 21)
	Audio.sfx(&"hit")
	if _wobble and _wobble.is_valid():
		_wobble.kill()
	var lean := -0.22 if hit.knock_dir(global_position).x < 0 else 0.22
	sprite.rotation = lean
	_wobble = create_tween()
	_wobble.tween_property(sprite, "rotation", -lean * 0.45, 0.12)
	_wobble.tween_property(sprite, "rotation", 0.0, 0.14)
