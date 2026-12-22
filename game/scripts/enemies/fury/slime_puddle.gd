extends Node2D
## Sticky green puddle left by the Slime Girl's grab: Kiana moves at 55 % speed
## while she stands in it, in one or several. Dries up after `life` seconds.

var life := 2.5
var radius := 13.0
var _kiana: Node2D


func _ready() -> void:
	add_to_group(&"room_entity")
	add_to_group(&"enemy_projectile")
	z_index = -4
	z_as_relative = false


func _physics_process(delta: float) -> void:
	life -= delta
	var k := get_tree().get_first_node_in_group(&"player") as Node2D
	var inside := k != null and life > 0.0 and ((k.global_position - global_position) * Vector2(1, 2)).length() < radius
	if inside and _kiana == null:
		_kiana = k
		var n: int = k.get_meta(&"puddles", 0)
		if n == 0:
			k.set_meta(&"puddle_base", k.get(&"speed"))
			k.set(&"speed", k.get(&"speed") * 0.55)
		k.set_meta(&"puddles", n + 1)
	elif not inside and _kiana != null:
		_leave()
	modulate.a = clampf(life / 0.6, 0.0, 1.0)
	queue_redraw()
	if life <= 0.0 and _kiana == null:
		queue_free()


func _exit_tree() -> void:
	_leave()


## Her speed comes back when she is out of the last puddle, whichever dries first.
func _leave() -> void:
	if is_instance_valid(_kiana):
		var n: int = _kiana.get_meta(&"puddles", 1) - 1
		_kiana.set_meta(&"puddles", n)
		if n == 0:
			_kiana.set(&"speed", _kiana.get_meta(&"puddle_base"))
	_kiana = null


func _draw() -> void:
	# flat puddle in the slime girl's own greens, outlined in the game's navy
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(1.0, 0.5))
	draw_circle(Vector2.ZERO, radius + 1.0, Color("#0d0c20"))
	draw_circle(Vector2.ZERO, radius, Color("#3f9a2c"))
	draw_circle(Vector2(-2, -2), radius - 4.0, Color("#6fd23e"))
	draw_circle(Vector2(-5, -5), 2.0, Color("#c8f59a"))
