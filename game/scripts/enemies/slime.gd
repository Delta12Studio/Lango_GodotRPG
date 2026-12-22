extends Enemy
## Slime: hops toward Kiana in short bursts (harmless), then squashes down and pounces
## at the spot where she stood when it started to squash. It is stuck for a moment
## after landing: the opening to punish.
##   wind-up 0.45 s, white flash, wet gurgle  ->  pounce 0.3 s (1 heart)  ->  stuck 0.6 s

enum S { HOP, REST, WINDUP, POUNCE, STUCK }

@export var hop_speed: float = 70.0
@export var hop_time: float = 0.35
@export var rest_time: float = 0.9
@export var pounce_range: float = 72.0
@export var windup_time: float = 0.45
@export var pounce_time: float = 0.3
@export var stuck_time: float = 0.6

var state: S = S.REST
var _timer: float = 0.0
var _target: Vector2
var _pounce_dir: Vector2
var _base_y: float
var _base_scale := Vector2.ONE
var _hop_tw: Tween


func _ready() -> void:
	super()
	_base_y = sprite.position.y
	_base_scale = sprite.scale
	_timer = randf_range(0.3, rest_time)


func reset_enemy() -> void:
	super()
	_reset_pose()
	state = S.REST
	_timer = randf_range(0.3, rest_time)


func _reset_pose() -> void:
	if _hop_tw and _hop_tw.is_valid():
		_hop_tw.kill()
	sprite.scale = _base_scale
	sprite.position.y = _base_y


func _interrupted() -> void:
	_reset_pose()
	state = S.REST
	_timer = rest_time
	velocity = Vector2.ZERO


func _ai(delta: float) -> void:
	_timer -= delta
	var p := player()
	var to_p := p.global_position - global_position if p else Vector2.INF
	match state:
		S.HOP:
			if _timer <= 0.0:
				state = S.REST
				_timer = rest_time * randf_range(0.7, 1.3)
				velocity = Vector2.ZERO
		S.REST:
			velocity = Vector2.ZERO
			if _timer > 0.0:
				return
			if p and to_p.length() < pounce_range and request_attack():
				_start_windup(p.global_position)
			else:
				_hop(to_p)
		S.WINDUP:
			velocity = Vector2.ZERO
			if _timer <= 0.0:
				_pounce_dir = (_target - global_position).normalized()
				if _pounce_dir == Vector2.ZERO:
					_pounce_dir = Vector2.DOWN
				state = S.POUNCE
				_timer = pounce_time
				strike(true, contact_damage, 150.0)
				Audio.sfx(&"slime_hop", 0.8)
				_reset_pose()
				_hop_tw = create_tween()
				_hop_tw.tween_property(sprite, "position:y", _base_y - 9.0, pounce_time * 0.5).set_trans(Tween.TRANS_SINE)
				_hop_tw.tween_property(sprite, "position:y", _base_y, pounce_time * 0.5).set_trans(Tween.TRANS_SINE)
		S.POUNCE:
			var dist := global_position.distance_to(_target)
			velocity = _pounce_dir * minf(160.0, dist / maxf(_timer, 0.05) + 40.0)
			if _timer <= 0.0:
				strike(false)
				release_attack()
				state = S.STUCK
				_timer = stuck_time
				velocity = Vector2.ZERO
				Audio.sfx(&"slime_squish")
				sprite.scale = _base_scale * Vector2(1.25, 0.8)
				_hop_tw = create_tween()
				_hop_tw.tween_property(sprite, "scale", _base_scale, stuck_time)
		S.STUCK:
			velocity = Vector2.ZERO
			if _timer <= 0.0:
				state = S.REST
				_timer = rest_time * randf_range(0.6, 1.1)


func _start_windup(at: Vector2) -> void:
	state = S.WINDUP
	_timer = windup_time
	_target = at
	velocity = Vector2.ZERO
	_reset_pose()
	_hop_tw = create_tween()
	_hop_tw.tween_property(sprite, "scale", _base_scale * Vector2(1.3, 0.7), windup_time * 0.8).set_trans(Tween.TRANS_SINE)
	windup(false, windup_time, &"slime_gurgle")


## A short, harmless hop toward Kiana (or anywhere when she is far).
func _hop(to_p: Vector2) -> void:
	var dir := Vector2.from_angle(randf() * TAU)
	if to_p != Vector2.INF and to_p.length() < 200.0:
		dir = to_p.normalized().rotated(randf_range(-0.6, 0.6))
		# Crowd politely: circle instead of stacking when others hold the attack slots.
		if to_p.length() < pounce_range:
			dir = to_p.normalized().orthogonal() * (1.0 if randf() < 0.5 else -1.0)
	velocity = dir * hop_speed
	state = S.HOP
	_timer = hop_time
	Audio.sfx(&"slime_hop")
	_reset_pose()
	_hop_tw = create_tween()
	_hop_tw.tween_property(sprite, "position:y", _base_y - 5.0, hop_time * 0.5).set_trans(Tween.TRANS_SINE)
	_hop_tw.tween_property(sprite, "position:y", _base_y, hop_time * 0.5).set_trans(Tween.TRANS_SINE)
