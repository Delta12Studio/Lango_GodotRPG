extends Beast
## Boar: wanders, and when Kiana lines up with it (same row or column, within range)
## it paws the ground (grunt, RED flash: the shield cannot stop it) and charges in a
## straight line. A charge that ends in a wall or rock leaves it dazed: free hits.
## Up close it tosses its tusks instead (white flash: block or parry it).
## Poise 2: the first two hits in a row do not interrupt it.
##   charge: wind-up 0.6 s  ->  charge up to 1.3 s (1.5 hearts)  ->  wall: dazed 1.4 s
##   toss:   wind-up 0.4 s  ->  swipe 0.15 s (1 heart)  ->  recovery 0.5 s

enum S { WANDER, WINDUP, CHARGE, DAZED, REST, TOSS_WINDUP, TOSS }

@export var walk_speed: float = 30.0
@export var charge_speed: float = 185.0
@export var sight: float = 170.0
@export var line_tolerance: float = 18.0
@export var windup_time: float = 0.6
@export var charge_time: float = 1.3
@export var daze_time: float = 1.4
@export var toss_range: float = 30.0
@export var toss_damage: int = 2

var state: S = S.WANDER
var _t: float = 0.0
var _dir: Vector2 = Vector2.ZERO
var _sprite_y: float


func _ready() -> void:
	super()
	poise = 2
	_sprite_y = sprite.position.y
	_pick_wander()


func reset_enemy() -> void:
	super()
	state = S.WANDER
	sprite.position = Vector2(0, _sprite_y)
	sprite.rotation = 0.0
	_pick_wander()


func _interrupted() -> void:
	sprite.position.x = 0.0
	if state != S.DAZED:
		state = S.REST
		_t = 0.5


func _pick_wander() -> void:
	_t = randf_range(0.8, 1.8)
	_dir = Vector2.ZERO if randf() < 0.35 else Vector2.from_angle(randi_range(0, 3) * PI / 2.0)


func _ai(delta: float) -> void:
	_t -= delta
	match state:
		S.WANDER:
			velocity = _dir * walk_speed
			if _dir != Vector2.ZERO:
				face(_dir)
				if blocked_ahead(_dir):
					_dir = -_dir
			_play(&"run" if _dir != Vector2.ZERO else &"idle")
			sprite.speed_scale = 0.5
			if _t <= 0.0:
				_pick_wander()
			_look_for_kiana()
		S.WINDUP:
			velocity = Vector2.ZERO
			sprite.speed_scale = 1.6
			_play(&"run")
			sprite.position.x = sin(_t * 70.0) * 1.0   # pawing shudder
			if _t <= 0.0:
				sprite.position.x = 0.0
				state = S.CHARGE
				_t = charge_time
				strike(true, 3, 260.0)
				_fx(&"dirt-explosion", global_position, 0.0)
		S.CHARGE:
			velocity = _dir * charge_speed
			sprite.speed_scale = 2.0
			_play(&"run")
			if blocked_ahead(_dir, 16.0):
				_crash()
			elif _t <= 0.0:
				_end_attack(0.6)
		S.DAZED:
			velocity = Vector2.ZERO
			sprite.speed_scale = 0.0
			sprite.rotation = sin(_t * 18.0) * 0.08
			if _t <= 0.0:
				sprite.rotation = 0.0
				state = S.REST
				_t = 0.5
		S.REST:
			velocity = velocity.move_toward(Vector2.ZERO, 600.0 * delta)
			sprite.speed_scale = 0.6
			_play(&"idle")
			if _t <= 0.0:
				state = S.WANDER
				_pick_wander()
		S.TOSS_WINDUP:
			velocity = Vector2.ZERO
			sprite.speed_scale = 0.0
			sprite.position.y = _sprite_y + 1.0     # head lowered
			if _t <= 0.0:
				sprite.position.y = _sprite_y - 2.0
				state = S.TOSS
				_t = 0.15
				velocity = _dir * 90.0
				strike(true, toss_damage, 200.0)
				Audio.sfx(&"boar_grunt", 1.3)
		S.TOSS:
			velocity = velocity.move_toward(Vector2.ZERO, 900.0 * delta)
			if _t <= 0.0:
				sprite.position.y = _sprite_y
				_end_attack(0.5)


func _end_attack(rest: float) -> void:
	strike(false)
	release_attack()
	contact.unblockable = false
	state = S.REST
	_t = rest


func _look_for_kiana() -> void:
	var d := to_player()
	if d == Vector2.INF or d.length() > sight:
		return
	if d.length() < toss_range:
		if request_attack():
			_dir = d.normalized()
			face(d)
			state = S.TOSS_WINDUP
			_t = 0.4
			windup(false, 0.4, &"boar_grunt")
		return
	var axis := Vector2.ZERO
	if absf(d.y) < line_tolerance and absf(d.x) > 20.0:
		axis = Vector2(signf(d.x), 0)
	elif absf(d.x) < line_tolerance and absf(d.y) > 20.0:
		axis = Vector2(0, signf(d.y))
	if axis == Vector2.ZERO or not request_attack():
		return
	_dir = axis
	face(axis)
	state = S.WINDUP
	_t = windup_time
	windup(true, windup_time, &"boar_grunt")


func _crash() -> void:
	strike(false)
	release_attack()
	state = S.DAZED
	_t = daze_time
	velocity = Vector2.ZERO
	Audio.sfx(&"rock_land", 0.8)
	_fx(&"hit-spark", global_position + Vector2(0, -10) + _dir * 12.0, _dir.angle())
	VFX.shake(2.0, 0.15)


func _on_parried() -> void:
	_interrupted()


func _arena_bonus() -> int:
	return 2 if state == S.DAZED else 0


func _on_hurt(hb: Hitbox) -> void:
	if state == S.DAZED:
		if not get_tree().has_group(&"element_arena"):
			hp -= 2
		_poise_hits = poise + 1
	super(hb)
	if state == S.WANDER or state == S.REST:
		# Got hit while not charging: turn to face Kiana and line up soon.
		var d := to_player()
		if d != Vector2.INF:
			face(d)
