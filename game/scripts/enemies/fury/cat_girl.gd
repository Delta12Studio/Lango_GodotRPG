extends FuryFoe
## Cat Girl (from fury-survivors): quick and smug. Stalks at the edge of reach,
## sometimes feints a step in, then a two-swipe claw combo: each swipe has its own
## short white wind-up (0.35 s, then 0.22 s), so parry the first and the second
## comes anyway. After the second she hops back out of reach.
##   stalk -> wind-up 0.35 (white) -> swipe -> wind-up 0.22 (white) -> swipe -> hop back -> rest 0.6

enum S { IDLE, STALK, FEINT, WINDUP, SWIPE, HOP, REST }

@export var reach := 34.0
@export var lunge_speed := 170.0

var state: S = S.IDLE
var _swipe := 0
var _dir := Vector2.DOWN
var _side := 1.0


func reset_enemy() -> void:
	super()
	state = S.IDLE
	_swipe = 0


func _interrupted() -> void:
	state = S.HOP
	_t = 0.3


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
				state = S.STALK
				_t = randf_range(0.6, 1.2)
		S.STALK:
			# keep just outside reach, circling a little
			var want := d - d.normalized() * (reach + 14.0)
			var v := want.normalized() * move_speed if want.length() > 6.0 else d.normalized().orthogonal() * _side * move_speed * 0.5
			walk_towards(v, v.length(), delta, 700.0)
			face(d)
			if _t <= 0.0 and d.length() < reach + 26.0:
				if randf() < 0.3:
					state = S.FEINT
					_t = 0.25
				elif request_attack():
					_swipe = 0
					_start_swipe(d, 0.35)
		S.FEINT:
			velocity = d.normalized() * lunge_speed * 0.6 if _t > 0.12 else -d.normalized() * lunge_speed * 0.6
			_play(&"move")
			if _t <= 0.0:
				state = S.STALK
				_t = randf_range(0.4, 0.8)
				_side = -_side
		S.WINDUP:
			velocity = Vector2.ZERO
			face(d)
			if _t <= 0.0:
				_dir = d.normalized()
				state = S.SWIPE
				_t = 0.18
				_play(&"attack", true)
				strike(true, contact_damage, 150.0)
		S.SWIPE:
			velocity = _dir * lunge_speed
			if _t <= 0.0:
				strike(false)
				_swipe += 1
				if _swipe < 2:
					_start_swipe(to_player(), 0.22)
				else:
					release_attack()
					state = S.HOP
					_t = 0.3
		S.HOP:
			velocity = -d.normalized() * lunge_speed * 0.8
			face(d)
			_play(&"move")
			if _t <= 0.0:
				state = S.REST
				_t = 0.6
		S.REST:
			velocity = velocity.move_toward(Vector2.ZERO, 800.0 * delta)
			_play(&"idle")
			if _t <= 0.0:
				state = S.STALK
				_t = randf_range(0.6, 1.2)


func _start_swipe(d: Vector2, time: float) -> void:
	state = S.WINDUP
	_t = time
	velocity = Vector2.ZERO
	begin_windup(d, false, time, &"fury_claw")
