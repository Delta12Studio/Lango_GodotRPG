extends FuryFoe
## Lamia (from fury-survivors): slow, heavy and patient. Light slashes barely move
## her (poise 3). Two attacks, picked by where Kiana stands:
##   In front: coils back (white, 0.5 s) and strikes with a lunging grab (1.5 hearts).
##   Beside or behind: rears up (red, 0.7 s) and sweeps her tail all round her
##   (1 heart): roll out of the ring.
## After either she needs 0.9 s to gather her coils again.

enum S { IDLE, SLITHER, BITE_WINDUP, BITE, SWEEP_WINDUP, SWEEP, RECOVER }

@export var bite_reach := 38.0
@export var sweep_radius := 40.0

var state: S = S.IDLE
var _dir := Vector2.DOWN
var _sweep: Hitbox


func _ready() -> void:
	super()
	_sweep = Hitbox.new()
	_sweep.collision_layer = 16
	_sweep.collision_mask = 0
	_sweep.damage = 2
	_sweep.knockback = 220.0
	_sweep.hit_once = true
	_sweep.unblockable = true
	_sweep.source = self
	_sweep.active = false
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = sweep_radius
	cs.shape = c
	cs.position = Vector2(0, -6)
	_sweep.add_child(cs)
	add_child(_sweep)


func reset_enemy() -> void:
	super()
	state = S.IDLE
	_sweep.active = false


func _interrupted() -> void:
	_sweep.active = false
	state = S.RECOVER
	_t = 0.6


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
				state = S.SLITHER
		S.SLITHER:
			# turns slowly: she only faces Kiana gradually, so her flank opens up
			var turn := facing.angle() + clampf(angle_difference(facing.angle(), d.angle()), -2.2 * delta, 2.2 * delta)
			facing = Vector2.from_angle(turn)
			steer(facing * move_speed if d.length() > bite_reach - 6.0 else Vector2.ZERO, 200.0, delta)
			_play(&"move" if velocity.length() > 4.0 else &"idle")
			if _t <= 0.0 and d.length() < sweep_radius + 6.0 and request_attack():
				velocity = Vector2.ZERO
				if facing.dot(d.normalized()) > 0.5:
					state = S.BITE_WINDUP
					_t = 0.5
					begin_windup(d, false, 0.5, &"fury_hiss")
				else:
					state = S.SWEEP_WINDUP
					_t = 0.7
					_play(&"windup", true)
					windup(true, 0.7, &"fury_hiss")
		S.BITE_WINDUP:
			velocity = Vector2.ZERO
			if _t <= 0.0:
				_dir = facing
				state = S.BITE
				_t = 0.2
				_play(&"attack", true)
				strike(true, 3, 200.0)
		S.BITE:
			velocity = _dir * 150.0
			if _t <= 0.0:
				strike(false)
				release_attack()
				state = S.RECOVER
				_t = 0.9
		S.SWEEP_WINDUP:
			velocity = Vector2.ZERO
			if _t <= 0.0:
				state = S.SWEEP
				_t = 0.3
				_play(&"attack", true)
				_sweep._hit.clear()
				_sweep.active = true
				VFX.spawn(&"dirt-explosion", global_position)
				Audio.sfx(&"sword_swing_heavy")
		S.SWEEP:
			velocity = Vector2.ZERO
			if _t <= 0.0:
				_sweep.active = false
				end_windup()
				release_attack()
				state = S.RECOVER
				_t = 0.9
		S.RECOVER:
			velocity = velocity.move_toward(Vector2.ZERO, 600.0 * delta)
			_play(&"idle")
			if _t <= 0.0:
				state = S.SLITHER
				_t = 0.5
