extends FuryFoe
## Dusk Imp (the Succubus of fury-survivors): hangs back at range and backs off when
## Kiana closes in. Raises a hand to her lips (white, 0.5 s) and blows a slow heart
## that curves after Kiana; every third cast is a fan of three. Block the hearts, or
## parry one to send it back. Two hits in a row and she blinks away.
##   keep 110-150 px -> kiss wind-up 0.5 s (white) -> heart (1 heart) / fan of 3 -> 1.6 s

enum S { IDLE, HOVER, WINDUP, CAST }

const HEART := preload("res://assets/characters/enemies/fury/bolts/heart_frames.tres")

@export var keep_min := 110.0
@export var keep_max := 150.0

var state: S = S.IDLE
var _casts := 0
var _hits := 0
var _hit_t := 0.0


func reset_enemy() -> void:
	super()
	state = S.IDLE
	_casts = 0
	_hits = 0
	_hit_t = 0.0


func _interrupted() -> void:
	state = S.HOVER
	_t = 0.8


func _on_hurt(hb: Hitbox) -> void:
	super(hb)
	_hits = _hits + 1 if _hit_t > 0.0 else 1
	_hit_t = 1.5
	if hp > 0 and _hits >= 2:
		_hits = 0
		_blink.call_deferred()


func _blink() -> void:
	var d := to_player()
	if d == Vector2.INF:
		return
	VFX.spawn(&"smoke-bomb", global_position + Vector2(0, -8))
	Audio.sfx(&"warp")
	var kiana := global_position + d
	for i in 8:
		var spot := kiana + Vector2.from_angle(randf() * TAU) * randf_range(keep_min, keep_max)
		var q := PhysicsRayQueryParameters2D.create(kiana + Vector2(0, -4), spot + Vector2(0, -4), 1 | 32)
		q.exclude = [get_rid()]
		if get_world_2d().direct_space_state.intersect_ray(q).is_empty():
			global_position = spot
			break
	VFX.spawn(&"smoke-bomb", global_position + Vector2(0, -8))
	state = S.HOVER
	_t = 0.9


func _ai(delta: float) -> void:
	_t -= delta
	_hit_t -= delta
	var d := to_player()
	if d == Vector2.INF:
		velocity = Vector2.ZERO
		return
	match state:
		S.IDLE:
			velocity = Vector2.ZERO
			_play(&"idle")
			if d.length() < notice_radius + 40.0:
				state = S.HOVER
				_t = 1.0
		S.HOVER:
			var dist := d.length()
			var v := Vector2.ZERO
			if dist < keep_min:
				v = -d.normalized() * move_speed * 1.2
			elif dist > keep_max:
				v = d.normalized() * move_speed
			else:
				v = d.normalized().orthogonal() * move_speed * 0.4
			steer(v, 400.0, delta)
			face(d)
			_play(&"idle" if v.length() < 30.0 else &"move")
			if _t <= 0.0 and dist < keep_max + 60.0 and request_attack():
				state = S.WINDUP
				_t = 0.5
				velocity = Vector2.ZERO
				begin_windup(d, false, 0.5, &"fury_kiss")
		S.WINDUP:
			velocity = Vector2.ZERO
			face(d)
			if _t <= 0.0:
				_play(&"attack", true)
				_casts += 1
				var angles := [0.0] if _casts % 3 != 0 else [-0.3, 0.0, 0.3]
				for a in angles:
					var b := EnemyBolt.create(position + d.normalized() * 8.0, d.normalized().rotated(a) * 80.0, HEART, 2)
					b.turn = 1.2 if a == 0.0 else 0.0
					b.home_time = 0.7
					b.life = 3.5
					get_parent().add_child(b)
				state = S.CAST
				_t = 0.35
		S.CAST:
			velocity = Vector2.ZERO
			if _t <= 0.0:
				release_attack()
				state = S.HOVER
				_t = randf_range(1.4, 1.9)
