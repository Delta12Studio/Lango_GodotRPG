extends Beast
## Wolf: hunts in packs. Prowls in a ring around Kiana; one wolf at a time crouches
## (snarl, white flash) and lunges in a straight line, while the rest of the pack
## moves round to her back. After a lunge it skids for a moment: the opening.
## A parry staggers it.
##   wind-up 0.45 s  ->  lunge 0.32 s (1 heart)  ->  skid 0.6 s  ->  back off

enum S { IDLE, PROWL, LUNGE_WINDUP, LUNGE, SKID, BACKOFF }

@export var notice_radius: float = 150.0
@export var prowl_radius: float = 64.0
@export var run_speed: float = 78.0
@export var lunge_speed: float = 230.0
@export var lunge_time: float = 0.32
@export var windup_time: float = 0.45

var state: S = S.IDLE
var _t: float = 0.0
var _spin: float = 1.0
var _lunge_dir: Vector2
## Time left before the prowl may flip its circling direction again. Without it a wolf
## in a pocket (bog on one side, trees on the other) flipped every frame and stood still.
var _flip_cd: float = 0.0
## Packmates this close wake up together when one of them notices Kiana.
const PACK_CALL_RADIUS := 180.0
## Wolves keep this far inside their own screen-room.
const ROOM_MARGIN := 10.0
## Top-left of the screen-room the wolf belongs to: the one it stands in on its first
## physics frame (after spawners have placed it), and again after a reset.
var _room_origin := Vector2.INF


func _ready() -> void:
	super()
	_spin = 1.0 if randf() < 0.5 else -1.0


func reset_enemy() -> void:
	super()
	state = S.IDLE
	_room_origin = Vector2.INF


func _interrupted() -> void:
	state = S.BACKOFF
	_t = 0.5
	sprite.speed_scale = 1.0


## The packmate that is winding up or lunging, if any.
func _pack_attacker() -> Node2D:
	for e in get_tree().get_nodes_in_group(&"enemies"):
		if e != self and e.get_script() == get_script() and e.active and e.state in [S.LUNGE_WINDUP, S.LUNGE]:
			return e
	return null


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
				_notice()
				Audio.sfx(&"wolf_howl")   # the pack's first wolf howls; the gap keeps the rest quiet
				_call_pack()
		S.PROWL:
			var mate := _pack_attacker()
			var v: Vector2
			if mate:
				# Flank: run for the spot behind Kiana, opposite the wolf that attacks.
				var kiana := global_position + d
				var behind := kiana + (kiana - mate.global_position).normalized() * prowl_radius
				v = global_position.direction_to(behind)
			else:
				# Orbit Kiana: tangent + a pull towards the ring.
				var radial := d.normalized()
				var ring := (d.length() - prowl_radius) / prowl_radius
				v = radial.orthogonal() * _spin + radial * clampf(ring * 2.0, -1.0, 1.0)
			velocity = velocity.move_toward(v.normalized() * run_speed, 500.0 * delta)
			_flip_cd -= delta
			if _flip_cd <= 0.0 and blocked_ahead(velocity, 14.0):
				_spin = -_spin
				_flip_cd = 0.6
			face(velocity)
			sprite.speed_scale = 1.0
			_play(&"run")
			if _t <= 0.0 and mate == null and d.length() < prowl_radius * 1.6 and request_attack():
				state = S.LUNGE_WINDUP
				_t = windup_time
				face(d)
				windup(false, windup_time, &"wolf_snarl")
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
				strike(true, contact_damage, 180.0)
		S.LUNGE:
			velocity = _lunge_dir * lunge_speed
			face(_lunge_dir)
			_play(&"attack")
			if _t <= 0.0 or blocked_ahead(_lunge_dir, 12.0):
				strike(false)
				release_attack()
				state = S.SKID
				_t = 0.6
		S.SKID:
			velocity = velocity.move_toward(Vector2.ZERO, 700.0 * delta)
			sprite.speed_scale = 0.0
			if _t <= 0.0:
				state = S.BACKOFF
				_t = 0.5
		S.BACKOFF:
			velocity = velocity.move_toward(-d.normalized() * run_speed * 0.8, 600.0 * delta)
			face(d)
			sprite.speed_scale = 1.0
			_play(&"run")
			if _t <= 0.0:
				state = S.PROWL
				_t = randf_range(1.2, 2.4)
				_spin = -_spin if randf() < 0.4 else _spin


func _physics_process(delta: float) -> void:
	super(delta)
	_keep_in_room()


func _notice() -> void:
	state = S.PROWL
	_t = randf_range(1.0, 2.0)


## Wakes the idle wolves of this pack (same room, close by).
func _call_pack() -> void:
	for e in get_tree().get_nodes_in_group(&"enemies"):
		if e != self and e.get_script() == get_script() and e.active and e.state == S.IDLE \
				and e.global_position.distance_to(global_position) < PACK_CALL_RADIUS:
			e._notice()


## Wolves never chase or back off out of their own screen: clamp to the room the
## wolf started in (rooms are GameState.ROOM_SIZE screens on the area grid).
## Positions are in the area's space (enemies sit in its Entities node at the origin).
func _keep_in_room() -> void:
	var size := Vector2(GameState.ROOM_SIZE)
	if _room_origin == Vector2.INF:
		_room_origin = (position / size).floor() * size
	var room := _room_origin
	var lo := room + Vector2(ROOM_MARGIN, ROOM_MARGIN + 8.0)
	var hi := room + size - Vector2(ROOM_MARGIN, ROOM_MARGIN)
	var clamped := position.clamp(lo, hi)
	if clamped != position:
		position = clamped


func knock_back(dir: Vector2, force: float) -> void:
	super(dir, force)
	release_attack()
	strike(false)
	state = S.BACKOFF
	_t = 0.7
