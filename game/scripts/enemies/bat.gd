extends Enemy
## Bat: rests until Kiana comes close, then swoops at her in wavy arcs and
## retreats for a moment after each pass.

@export var wake_radius: float = 110.0
@export var fly_speed: float = 75.0
var _awake := false
var _t: float = 0.0
var _retreat: float = 0.0


func reset_enemy() -> void:
	super()
	_awake = false
	_retreat = 0.0


func _ai(delta: float) -> void:
	_t += delta
	var p := player()
	if p == null:
		velocity = Vector2.ZERO
		return
	var to_p := p.global_position + Vector2(0, -14) - global_position
	if not _awake:
		velocity = Vector2.ZERO
		sprite.speed_scale = 0.4
		if to_p.length() < wake_radius:
			_awake = true
			sprite.speed_scale = 1.4
		return
	if _retreat > 0.0:
		_retreat -= delta
		velocity = velocity.move_toward(-to_p.normalized() * fly_speed * 0.8, 300.0 * delta)
		return
	var side := to_p.orthogonal().normalized() * sin(_t * 5.0) * 0.8
	velocity = velocity.move_toward((to_p.normalized() + side).normalized() * fly_speed, 260.0 * delta)
	if to_p.length() < 10.0:
		_retreat = 0.6
