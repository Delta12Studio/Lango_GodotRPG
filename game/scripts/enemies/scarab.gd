class_name Scarab
extends Enemy
## Sand Scarab, the Sunscar Temple's guardian beetle (4 HP).
##
## Its bronze shell turns swords and arrows aside. It wanders the floor; when
## Kiana lines up with it (same row or column, close) it clicks and rushes at her.
## Its rush is announced by a shell rattle and a white flash (0.5 s).
## Flip it on its back to hit the soft belly:
##   - parry the rush with the Leaf Shield (a plain block only stops it),
##   - hook it with the Sunhook,
##   - a spin attack or a bomb.
## On its back it kicks for `flip_time` seconds, then rights itself.
## Seen from above (the art faces south), so the sprite turns in 90 degree steps.

enum S { WANDER, WINDUP, RUSH, FLIPPED, RIGHTING }

@export var walk_speed: float = 30.0
@export var rush_speed: float = 150.0
@export var sight: float = 120.0
@export var flip_time: float = 3.0

var state: S = S.WANDER
var _t := 0.0
var _dir := Vector2.DOWN
var _clang_cd := 0.0


func _ready() -> void:
	super()
	auto_flip = false
	poise = 99
	_play(&"walk")
	_pick_wander()


func reset_enemy() -> void:
	super()
	state = S.WANDER
	_play(&"walk")
	_pick_wander()


func _interrupted() -> void:
	if state == S.WINDUP or state == S.RUSH:
		sprite.speed_scale = 1.0
		sprite.position.x = 0.0
		state = S.WANDER
		_t = 0.6


func _ai(delta: float) -> void:
	_t -= delta
	_clang_cd = maxf(_clang_cd - delta, 0.0)
	match state:
		S.WANDER:
			velocity = _dir * walk_speed
			if _t <= 0.0 or (get_slide_collision_count() > 0 and _t < 1.2):
				_pick_wander()
			_look_for_kiana()
		S.WINDUP:
			velocity = Vector2.ZERO
			sprite.position.x = (1.0 if int(_t * 30.0) % 2 == 0 else -1.0)
			if _t <= 0.0:
				sprite.position.x = 0.0
				state = S.RUSH
				_t = 0.9
				sprite.speed_scale = 2.5
				strike(true, contact_damage, 160.0)
		S.RUSH:
			velocity = _dir * rush_speed
			if _t <= 0.0 or get_slide_collision_count() > 0:
				strike(false)
				release_attack()
				sprite.speed_scale = 1.0
				state = S.WANDER
				_t = 0.6
				velocity = Vector2.ZERO
		S.FLIPPED:
			velocity = Vector2.ZERO
			if _t <= 0.0:
				_right_itself()
		S.RIGHTING:
			velocity = Vector2.ZERO
			if _t <= 0.0:
				state = S.WANDER
				_play(&"walk")
				_pick_wander()


func _pick_wander() -> void:
	var dirs := [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]
	var to_home := home - position
	if to_home.length() > 70.0:
		_face(to_home)
	else:
		_face(dirs[randi() % 4])
	_t = randf_range(1.0, 2.2)


func _look_for_kiana() -> void:
	var p := player()
	if p == null:
		return
	var to := p.global_position - global_position
	if to.length() > sight:
		return
	if (absf(to.x) < 10.0 or absf(to.y) < 10.0) and request_attack():
		_face(to)
		state = S.WINDUP
		_t = 0.5
		windup(false, 0.5, &"scarab_rattle")


func _face(v: Vector2) -> void:
	if absf(v.x) >= absf(v.y):
		_dir = Vector2.RIGHT if v.x > 0.0 else Vector2.LEFT
	else:
		_dir = Vector2.DOWN if v.y > 0.0 else Vector2.UP
	sprite.rotation = _dir.angle() - PI * 0.5


func _play(anim: StringName) -> void:
	var a := StringName(String(anim) + "_south")
	if sprite.sprite_frames and sprite.sprite_frames.has_animation(a):
		sprite.play(a)


# ------------------------------------------------------------------ flipping

func is_flipped() -> bool:
	return state == S.FLIPPED or state == S.RIGHTING


func flip_over(from: Vector2 = Vector2.ZERO) -> void:
	if is_flipped():
		_t = flip_time    # still on its back: the clock starts again
		return
	state = S.FLIPPED
	_t = flip_time
	strike(false)
	release_attack()
	end_windup()
	sprite.speed_scale = 1.0
	sprite.position.x = 0.0
	_play(&"flipped")
	Audio.sfx(&"scarab_flip")
	_fx(&"hit-spark", global_position + Vector2(0, -8), 0.0)
	# a little hop as it goes over
	var tw := create_tween()
	tw.tween_property(sprite, "position:y", sprite.position.y - 8.0, 0.1).set_ease(Tween.EASE_OUT)
	tw.tween_property(sprite, "position:y", sprite.position.y, 0.14).set_ease(Tween.EASE_IN)
	if from != Vector2.ZERO:
		_knock = (global_position - from).normalized() * 90.0
		_stun = 0.15


func _right_itself() -> void:
	state = S.RIGHTING
	_t = 0.3
	_play(&"walk")
	Audio.sfx(&"scarab_click")
	var tw := create_tween()
	tw.tween_property(sprite, "position:y", sprite.position.y - 6.0, 0.12)
	tw.tween_property(sprite, "position:y", sprite.position.y, 0.12)


## A perfect parry turns a rushing scarab over.
func parried(by: Node2D) -> void:
	flip_over(by.global_position if by else Vector2.ZERO)


## Shoves (bomb shockwave, Divine Shield burst): a rushing scarab goes over.
func knock_back(dir: Vector2, force: float) -> void:
	if state == S.RUSH or state == S.WINDUP:
		flip_over(global_position - dir * 10.0)
		return
	super(dir, force)


func hook_hit(hook: Node) -> int:
	flip_over((hook as Node2D).global_position)
	return SunHook.STUN


func _on_hurt(hb: Hitbox) -> void:
	if is_flipped():
		_t = maxf(_t, 0.6)
		super(hb)
		return
	var from := hb.source.global_position if is_instance_valid(hb.source) else hb.global_position
	if hb.damage >= 4 or hb.is_in_group(&"bomb_blast"):
		flip_over(from)
		return
	# the shell turns the blow aside
	if hb.has_method(&"blocked"):
		hb.blocked(self)
	if _clang_cd > 0.0:
		return
	_clang_cd = 0.2
	Audio.sfx(&"sword_clang")
	var away := hb.knock_dir(global_position)
	_fx(&"hit-spark", global_position + Vector2(0, -6) - away * 8.0, away.angle() + PI)
	_knock = away * 110.0
	_stun = 0.12
