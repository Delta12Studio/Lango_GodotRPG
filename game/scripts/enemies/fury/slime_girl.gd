extends FuryFoe
## Slime Girl (from fury-survivors): slow and sticky. Creeps up, rears up with both
## arms high (white, 0.5 s) and lunges into a two-arm grab. The grab leaves a sticky
## puddle that slows Kiana while she stands in it. Splits into two slimes on death.
##   creep -> rear up 0.5 s (white) -> grab 0.22 s (1 heart) -> stuck 0.7 s

signal split_spawned(slime: Node2D)

enum S { IDLE, CREEP, WINDUP, GRAB, STUCK }

const SLIME := "res://scenes/enemies/slime.tscn"
const PUDDLE := preload("res://scripts/enemies/fury/slime_puddle.gd")

@export var reach := 40.0
@export var windup_time := 0.5

var state: S = S.IDLE
var _dir := Vector2.DOWN


func reset_enemy() -> void:
	super()
	state = S.IDLE


func _interrupted() -> void:
	state = S.STUCK
	_t = 0.5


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
				state = S.CREEP
		S.CREEP:
			walk_towards(d, move_speed, delta, 200.0)
			if d.length() < reach and _t <= 0.0 and request_attack():
				state = S.WINDUP
				_t = windup_time
				velocity = Vector2.ZERO
				begin_windup(d, false, windup_time, &"slime_squish")
		S.WINDUP:
			velocity = Vector2.ZERO
			face(d)
			if _t <= 0.0:
				_dir = d.normalized()
				state = S.GRAB
				_t = 0.22
				_play(&"attack", true)
				strike(true, contact_damage, 140.0)
		S.GRAB:
			velocity = _dir * 150.0
			if _t <= 0.0:
				strike(false)
				release_attack()
				var p := PUDDLE.new()
				p.position = position + _dir * 10.0
				get_parent().add_child(p)
				state = S.STUCK
				_t = 0.7
		S.STUCK:
			velocity = velocity.move_toward(Vector2.ZERO, 600.0 * delta)
			if _t <= 0.0:
				state = S.CREEP
				_t = 0.8


func _die() -> void:
	var parent := get_parent()
	var at := position
	if parent != null and ResourceLoader.exists(SLIME):
		for side in [-1.0, 1.0]:
			var s: Node2D = load(SLIME).instantiate()
			s.position = at + Vector2(10.0 * side, 2.0)
			# Count both children before the parent's death can end the wave.
			split_spawned.emit(s)
			parent.call_deferred(&"add_child", s)
	super()
