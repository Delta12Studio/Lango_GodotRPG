extends Enemy
## Slime: waits, then hops toward Kiana in short bursts.

@export var hop_speed: float = 70.0
@export var hop_time: float = 0.35
@export var rest_time: float = 0.9
var _timer: float = 0.0
var _hopping := false


func _ready() -> void:
	super()
	_timer = randf_range(0.3, rest_time)


func reset_enemy() -> void:
	super()
	_hopping = false
	_timer = randf_range(0.3, rest_time)


func _ai(delta: float) -> void:
	_timer -= delta
	if _hopping:
		if _timer <= 0.0:
			_hopping = false
			_timer = rest_time * randf_range(0.7, 1.3)
			velocity = Vector2.ZERO
		return
	velocity = Vector2.ZERO
	if _timer <= 0.0:
		var p := player()
		var dir := Vector2.from_angle(randf() * TAU)
		if p and p.global_position.distance_to(global_position) < 200.0:
			dir = (p.global_position - global_position).normalized().rotated(randf_range(-0.4, 0.4))
		velocity = dir * hop_speed
		_hopping = true
		Audio.sfx(&"slime_hop")
		_timer = hop_time
		var tw := create_tween()
		tw.tween_property(sprite, "position:y", sprite.position.y - 5.0, hop_time * 0.5).set_trans(Tween.TRANS_SINE)
		tw.tween_property(sprite, "position:y", sprite.position.y, hop_time * 0.5).set_trans(Tween.TRANS_SINE)
