extends FuryFoe
## Bunny Girl (from fury-survivors): never walks. Bounds in with two short hops,
## crouches (red, 0.45 s) and launches a flying drop kick through the spot. She
## lands hard and stays open for 0.8 s: roll through the kick and punish.
##   hop, hop -> crouch 0.45 s (red) -> drop kick 0.4 s (1 heart) -> landed 0.8 s

enum S { IDLE, HOP, PAUSE, WINDUP, KICK, LANDED }

@export var hop_speed := 120.0
@export var kick_speed := 210.0

var state: S = S.IDLE
var _hops := 0
var _dir := Vector2.DOWN


func reset_enemy() -> void:
	super()
	state = S.IDLE
	_hops = 0


func _interrupted() -> void:
	state = S.LANDED
	_t = 0.5


func _ai(delta: float) -> void:
	_t -= delta
	var d := to_player()
	if d == Vector2.INF:
		velocity = Vector2.ZERO
		return
	match state:
		S.IDLE:
			velocity = Vector2.ZERO
			_play(&"idle")
			if d.length() < notice_radius:
				state = S.PAUSE
				_t = 0.4
		S.HOP:
			face(velocity)
			_play(&"move")
			if _t <= 0.0:
				state = S.PAUSE
				_t = 0.22
		S.PAUSE:
			velocity = velocity.move_toward(Vector2.ZERO, 900.0 * delta)
			face(d)
			_play(&"idle")
			if _t <= 0.0:
				if _hops >= 2 and d.length() < 110.0 and request_attack():
					_hops = 0
					state = S.WINDUP
					_t = 0.45
					velocity = Vector2.ZERO
					begin_windup(d, true, 0.45)
				else:
					_hops += 1
					var off := d.normalized().orthogonal() * randf_range(-0.6, 0.6)
					velocity = (d.normalized() + off).normalized() * hop_speed * (1.0 if d.length() > 50.0 else -0.6)
					state = S.HOP
					_t = 0.28
					Audio.sfx(&"slime_hop")
		S.WINDUP:
			velocity = Vector2.ZERO
			face(d)
			if _t <= 0.0:
				_dir = d.normalized()
				state = S.KICK
				_t = 0.4
				_play(&"attack", true)
				strike(true, contact_damage, 190.0)
		S.KICK:
			velocity = _dir * kick_speed
			if _t <= 0.0 or blocked_ahead(_dir, 12.0):
				strike(false)
				release_attack()
				VFX.spawn(&"dirt-explosion", global_position)
				state = S.LANDED
				_t = 0.8
		S.LANDED:
			velocity = velocity.move_toward(Vector2.ZERO, 1200.0 * delta)
			_play(&"idle")
			if _t <= 0.0:
				state = S.PAUSE
				_t = 0.3
