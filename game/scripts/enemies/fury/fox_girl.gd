extends FuryFoe
## Fox Girl (from fury-survivors): keeps her distance and mixes two attacks.
##   Foxfire: raises her flame (white, 0.45 s) and throws a slow blue bolt that
##            curves after Kiana for a moment. Block it, or parry to throw it back.
##   Pounce:  crouches and wiggles her tail (red, 0.55 s), then leaps through the
##            spot (1 heart) and lands open for 0.7 s. Roll through it.

enum S { IDLE, PACE, FIRE_WINDUP, POUNCE_WINDUP, POUNCE, LANDED }

const FOXFIRE := preload("res://assets/characters/enemies/fury/bolts/foxfire_frames.tres")

@export var keep := 90.0
@export var pounce_speed := 240.0

var state: S = S.IDLE
var _dir := Vector2.DOWN
var _side := 1.0
var _fires := 0


func reset_enemy() -> void:
	super()
	state = S.IDLE
	_fires = 0


func _interrupted() -> void:
	state = S.LANDED
	_t = 0.4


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
				state = S.PACE
				_t = randf_range(0.8, 1.4)
		S.PACE:
			var want := d - d.normalized() * keep
			var v := want.normalized() * move_speed if want.length() > 10.0 else d.normalized().orthogonal() * _side * move_speed * 0.6
			walk_towards(v, v.length(), delta, 500.0)
			face(d)
			if blocked_ahead(velocity, 12.0):
				_side = -_side
			if _t <= 0.0 and request_attack():
				velocity = Vector2.ZERO
				if d.length() < 140.0 and (_fires >= 1 or d.length() < 70.0):
					_fires = 0
					state = S.POUNCE_WINDUP
					_t = 0.55
					begin_windup(d, true, 0.55)
				else:
					_fires += 1
					state = S.FIRE_WINDUP
					_t = 0.45
					begin_windup(d, false, 0.45)
		S.FIRE_WINDUP:
			velocity = Vector2.ZERO
			face(d)
			if _t <= 0.0:
				_play(&"attack", true)
				var b := EnemyBolt.create(position + d.normalized() * 8.0, d.normalized() * 85.0, FOXFIRE, 2)
				b.turn = 1.6
				b.home_time = 0.8
				b.life = 3.5
				get_parent().add_child(b)
				Audio.sfx(&"fury_foxfire")
				release_attack()
				state = S.PACE
				_t = randf_range(1.0, 1.6)
		S.POUNCE_WINDUP:
			velocity = Vector2.ZERO
			face(d)
			if _t <= 0.0:
				_dir = d.normalized()
				state = S.POUNCE
				_t = 0.35
				_play(&"attack", true)
				strike(true, contact_damage, 180.0)
		S.POUNCE:
			velocity = _dir * pounce_speed
			if _t <= 0.0 or blocked_ahead(_dir, 12.0):
				strike(false)
				release_attack()
				state = S.LANDED
				_t = 0.7
		S.LANDED:
			velocity = velocity.move_toward(Vector2.ZERO, 900.0 * delta)
			_play(&"idle")
			if _t <= 0.0:
				state = S.PACE
				_t = randf_range(0.8, 1.4)
