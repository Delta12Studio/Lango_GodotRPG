class_name Hurtbox
extends Area2D
## Receives hits from Hitboxes. Polls overlaps every physics frame so standing
## inside an enemy keeps hurting once invulnerability ends.

signal hurt(hitbox: Hitbox)

@export var invulnerable_time: float = 0.0   ## owner-level i-frames after a hit
var _invuln: float = 0.0
var _recent: Dictionary = {}                 ## hitbox -> time left; one hit per swing

func _ready() -> void:
	monitoring = true
	monitorable = false
	add_to_group(&"debug_hurtbox")

func set_invulnerable(t: float) -> void:
	_invuln = maxf(_invuln, t)

func is_invulnerable() -> bool:
	return _invuln > 0.0

func _physics_process(delta: float) -> void:
	_invuln = maxf(_invuln - delta, 0.0)
	for k in _recent.keys():
		_recent[k] -= delta
		if _recent[k] <= 0.0 or not is_instance_valid(k):
			_recent.erase(k)
	# Burrowing enemies suspend detection while contact cooldowns keep ticking.
	if not monitoring or _invuln > 0.0:
		return
	for a in get_overlapping_areas():
		if a is Hitbox and a.can_hit(self) and (a.hit_once or not _recent.has(a)):
			if a.hit_once:
				a.register_hit(self)
			else:
				_recent[a] = 0.35
			if invulnerable_time > 0.0:
				_invuln = invulnerable_time
			hurt.emit(a)
			if _invuln > 0.0:
				break
