extends FuryFoe
## Harpy (from fury-survivors): fast, fragile flyer that comes in pairs.
## Zigzags round Kiana, flares her wings (white, 0.4 s) and swoops through the
## spot where Kiana stood. A perfect parry knocks her out of the air for 1.5 s.
##   circle -> wing flare 0.4 s (white) -> swoop 0.35 s (1 heart) -> glide off 0.6 s

enum S { IDLE, CIRCLE, WINDUP, SWOOP, GLIDE }

@export var orbit_radius := 72.0
@export var swoop_speed := 250.0
@export var windup_time := 0.4

var state: S = S.IDLE
var _spin := 1.0
var _dir := Vector2.DOWN


func _ready() -> void:
	super()
	_spin = 1.0 if randf() < 0.5 else -1.0
	parry_stagger = 1.5


func reset_enemy() -> void:
	super()
	state = S.IDLE


func _interrupted() -> void:
	state = S.GLIDE
	_t = 0.5


func _ai(delta: float) -> void:
	_t -= delta
	var d := to_player()
	if d == Vector2.INF:
		velocity = Vector2.ZERO
		return
	match state:
		S.IDLE:
			_play(&"idle")
			velocity = Vector2.ZERO
			if d.length() < notice_radius:
				state = S.CIRCLE
				_t = randf_range(1.2, 2.2)
		S.CIRCLE:
			var radial := d.normalized()
			var ring := (d.length() - orbit_radius) / orbit_radius
			var wobble := sin(Time.get_ticks_msec() * 0.008 + get_instance_id()) * 0.7
			var v := radial.orthogonal() * _spin + radial * (clampf(ring * 2.0, -1.0, 1.0) + wobble)
			steer(v.normalized() * move_speed, 600.0, delta)
			face(d)
			_play(&"idle")   # her idle is the hovering flap
			if _t <= 0.0 and d.length() < orbit_radius * 1.7 and request_attack():
				state = S.WINDUP
				_t = windup_time
				velocity = Vector2.ZERO
				begin_windup(d, false, windup_time, &"bat_screech")
		S.WINDUP:
			velocity = -d.normalized() * 15.0
			face(d)
			if _t <= 0.0:
				_dir = d.normalized()
				state = S.SWOOP
				_t = 0.35
				_play(&"attack", true)
				strike(true, contact_damage, 160.0)
		S.SWOOP:
			velocity = _dir * swoop_speed
			if _t <= 0.0:
				strike(false)
				release_attack()
				state = S.GLIDE
				_t = 0.6
		S.GLIDE:
			steer(_dir.rotated(0.9 * _spin) * move_speed, 400.0, delta)
			face(velocity)
			_play(&"idle")
			if _t <= 0.0:
				state = S.CIRCLE
				_t = randf_range(1.4, 2.6)
				if randf() < 0.4:
					_spin = -_spin
