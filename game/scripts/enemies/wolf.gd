extends Beast
## Dune wolf: hunts in packs. Prowls in a circle around Kiana at a safe distance,
## then one wolf at a time lunges in a straight line and backs off again.
## Raising the shield against a lunge knocks the wolf back.

enum S { IDLE, PROWL, LUNGE_WINDUP, LUNGE, BACKOFF }

@export var notice_radius: float = 150.0
@export var prowl_radius: float = 64.0
@export var run_speed: float = 78.0
@export var lunge_speed: float = 230.0
@export var lunge_time: float = 0.32

var state: S = S.IDLE
var _t: float = 0.0
var _spin: float = 1.0
var _lunge_dir: Vector2


func _ready() -> void:
	super()
	_spin = 1.0 if randf() < 0.5 else -1.0


func reset_enemy() -> void:
	super()
	state = S.IDLE


func _ai(delta: float) -> void:
	_t -= delta
	var d := to_player()
	if d == Vector2.INF:
		velocity = Vector2.ZERO
		return
	match state:
		S.IDLE:
			velocity = Vector2.ZERO
			sprite.speed_scale = 1.0
			_play(&"idle")
			if d.length() < notice_radius:
				state = S.PROWL
				_t = randf_range(1.2, 2.4)
				Audio.sfx(&"wolf_howl")   # the pack's first wolf howls; the gap keeps the rest quiet
		S.PROWL:
			# Orbit Kiana: tangent + a pull towards the ring.
			var radial := d.normalized()
			var ring := (d.length() - prowl_radius) / prowl_radius
			var v := radial.orthogonal() * _spin + radial * clampf(ring * 2.0, -1.0, 1.0)
			velocity = velocity.move_toward(v.normalized() * run_speed, 500.0 * delta)
			if blocked_ahead(velocity, 14.0):
				_spin = -_spin
			face(velocity)
			sprite.speed_scale = 1.0
			_play(&"run")
			if _t <= 0.0 and d.length() < prowl_radius * 1.6 and _may_lunge():
				state = S.LUNGE_WINDUP
				_t = 0.35
				Audio.sfx(&"wolf_snarl")
				face(d)
		S.LUNGE_WINDUP:
			velocity = -d.normalized() * 20.0   # crouch back
			face(d)
			_play(&"attack", sprite.animation.begins_with("run"))
			sprite.speed_scale = 0.0
			sprite.frame = 0
			if _t <= 0.0:
				_lunge_dir = d.normalized()
				state = S.LUNGE
				_t = lunge_time
				sprite.speed_scale = 1.6
		S.LUNGE:
			velocity = _lunge_dir * lunge_speed
			face(_lunge_dir)
			_play(&"attack")
			if _t <= 0.0 or blocked_ahead(_lunge_dir, 12.0):
				state = S.BACKOFF
				_t = 0.6
		S.BACKOFF:
			velocity = velocity.move_toward(-d.normalized() * run_speed * 0.8, 600.0 * delta)
			face(d)
			sprite.speed_scale = 1.0
			_play(&"run")
			if _t <= 0.0:
				state = S.PROWL
				_t = randf_range(1.4, 2.8)
				_spin = -_spin if randf() < 0.4 else _spin


## Only one wolf of a pack lunges at a time.
func _may_lunge() -> bool:
	for e in get_tree().get_nodes_in_group(&"enemies"):
		if e != self and e.get_script() == get_script() and e.active and e.state in [S.LUNGE_WINDUP, S.LUNGE]:
			return false
	return true


func knock_back(dir: Vector2, force: float) -> void:
	super(dir, force)
	state = S.BACKOFF
	_t = 0.7


func _on_hurt(hb: Hitbox) -> void:
	super(hb)
	if state == S.IDLE or state == S.PROWL:
		state = S.BACKOFF
		_t = 0.4
