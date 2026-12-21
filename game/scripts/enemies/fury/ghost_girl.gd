extends FuryFoe
## Ghost Girl (from fury-survivors): drifts towards Kiana, faded and untouchable.
## She turns solid, locks on (red glow, 0.6 s) and rushes straight through the
## locked spot: the shield cannot stop her, so roll. After the rush she stays solid
## for 1.1 s: that is the only time a sword can touch her.
##   faded drift -> solid lock-on 0.6 s (red) -> rush 0.45 s (1 heart) -> solid 1.1 s -> fade

enum S { IDLE, DRIFT, WINDUP, RUSH, SOLID }

const FADED_ALPHA := 0.60

@export var rush_speed := 230.0
@export var windup_time := 0.6

var state: S = S.IDLE
var _dir := Vector2.DOWN
var _fade_tween: Tween


func _ready() -> void:
	super()
	_fade(true, true)
	if ai_frozen:
		_interrupted()


func _interrupted() -> void:
	state = S.SOLID
	_t = 0.8
	if ai_frozen:
		_fade(false)   # the arena's freeze: she must be hittable


func reset_enemy() -> void:
	super()
	state = S.IDLE
	_fade(true, true)


func _fade(on: bool, immediate := false) -> void:
	hurtbox.set_deferred(&"monitoring", not on)
	if _fade_tween:
		_fade_tween.kill()
	var alpha := FADED_ALPHA if on else 1.0
	if immediate:
		sprite.self_modulate.a = alpha
		return
	_fade_tween = create_tween()
	_fade_tween.tween_property(sprite, "self_modulate:a", alpha, 0.25)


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
				state = S.DRIFT
				_t = randf_range(1.6, 2.4)
		S.DRIFT:
			var want := d - d.normalized() * 70.0
			walk_towards(want, move_speed if want.length() > 8.0 else 0.0, delta, 150.0)
			face(d)
			if _t <= 0.0 and request_attack():
				state = S.WINDUP
				_t = windup_time
				velocity = Vector2.ZERO
				_fade(false)
				begin_windup(d, true, windup_time, &"fury_wail")
		S.WINDUP:
			velocity = Vector2.ZERO
			face(d)
			if _t <= 0.0:
				_dir = d.normalized()
				state = S.RUSH
				_t = 0.45
				_play(&"attack", true)
				strike(true, contact_damage, 150.0)
		S.RUSH:
			velocity = _dir * rush_speed
			if _t <= 0.0:
				strike(false)
				release_attack()
				state = S.SOLID
				_t = 1.1
		S.SOLID:
			velocity = velocity.move_toward(Vector2.ZERO, 500.0 * delta)
			_play(&"idle")
			if _t <= 0.0:
				_fade(true)
				state = S.DRIFT
				_t = randf_range(1.8, 2.6)
