extends Enemy
## Bat: rests until Kiana comes close, then circles above her. When it gets an attack
## slot it freezes in the air (screech, white flash) and dives in a straight line, then
## flies off to circle again. A parry knocks it to the ground for 1.5 s.
##   wind-up 0.4 s  ->  dive 0.35 s (1 heart)  ->  recover 0.8 s

enum S { ASLEEP, CIRCLE, HOVER, DIVE, RECOVER }

@export var wake_radius: float = 110.0
@export var fly_speed: float = 75.0
@export var circle_radius: float = 52.0
@export var dive_speed: float = 210.0
@export var windup_time: float = 0.4
@export var dive_time: float = 0.35

var state: S = S.ASLEEP
var _t: float = 0.0
var _clock: float = 0.0
var _spin := 1.0
var _dive_dir := Vector2.DOWN
var _base_y: float


func _ready() -> void:
	super()
	parry_stagger = 1.5
	_base_y = sprite.position.y
	_spin = 1.0 if randf() < 0.5 else -1.0


func reset_enemy() -> void:
	super()
	state = S.ASLEEP
	sprite.position.y = _base_y
	sprite.speed_scale = 0.4


func _interrupted() -> void:
	state = S.RECOVER
	_t = 0.6
	sprite.play(&"idle")


func _on_parried() -> void:
	_interrupted()
	# Knocked out of the air: it sits on the ground while staggered.
	var tw := create_tween()
	tw.tween_property(sprite, "position:y", _base_y + 8.0, 0.15)
	tw.tween_interval(parry_stagger - 0.3)
	tw.tween_property(sprite, "position:y", _base_y, 0.15)


func _ai(delta: float) -> void:
	_t -= delta
	_clock += delta
	var p := player()
	if p == null:
		velocity = Vector2.ZERO
		return
	var to_p := p.global_position + Vector2(0, -14) - global_position
	match state:
		S.ASLEEP:
			velocity = Vector2.ZERO
			sprite.speed_scale = 0.4
			if to_p.length() < wake_radius:
				state = S.CIRCLE
				_t = randf_range(1.0, 2.0)
				sprite.speed_scale = 1.4
				Audio.sfx(&"bat_screech", 1.2, -6.0)
		S.CIRCLE:
			var radial := to_p.normalized()
			var ring := (to_p.length() - circle_radius) / circle_radius
			var wobble := sin(_clock * 5.0) * 0.4
			var v := radial.orthogonal() * -_spin + radial * clampf(ring * 2.0, -1.0, 1.0) + radial.orthogonal() * wobble
			velocity = velocity.move_toward(v.normalized() * fly_speed, 300.0 * delta)
			if _t <= 0.0 and to_p.length() < circle_radius * 1.6 and request_attack():
				state = S.HOVER
				_t = windup_time
				_dive_dir = to_p.normalized()
				windup(false, windup_time, &"bat_screech")
		S.HOVER:
			velocity = velocity.move_toward(-to_p.normalized() * 15.0, 600.0 * delta)
			_dive_dir = to_p.normalized()      # tracks her during the wind-up, then commits
			if _t <= 0.0:
				state = S.DIVE
				_t = dive_time
				strike(true, contact_damage, 140.0)
				sprite.play(&"attack_south" if sprite.sprite_frames.has_animation(&"attack_south") else &"idle")
		S.DIVE:
			velocity = _dive_dir * dive_speed
			if _t <= 0.0 or get_slide_collision_count() > 0:
				strike(false)
				release_attack()
				state = S.RECOVER
				_t = 0.8
				sprite.play(&"idle")
		S.RECOVER:
			velocity = velocity.move_toward(-to_p.normalized() * fly_speed, 300.0 * delta)
			if _t <= 0.0:
				state = S.CIRCLE
				_t = randf_range(1.2, 2.4)
				_spin = -_spin if randf() < 0.4 else _spin
