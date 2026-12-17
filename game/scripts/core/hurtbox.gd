class_name Hurtbox
extends Area2D
## Receives hits from Hitboxes. Polls overlaps every physics frame so standing
## inside an enemy keeps hurting once invulnerability ends.

signal hurt(hitbox: Hitbox)
## A hitbox touched this hurtbox while it was invulnerable (Kiana's perfect dodge).
signal evaded(hitbox: Hitbox)

@export var invulnerable_time: float = 0.0   ## owner-level i-frames after a hit
var _invuln: float = 0.0
var _recent: Dictionary = {}                 ## hitbox -> time left; one hit per swing
## Hitboxes dodged during invulnerability. While one keeps overlapping (a lunge passing
## through the roll), it cannot hit once the i-frames end: a dodged swing stays dodged.
var _evaded: Dictionary = {}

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
	if not _evaded.is_empty():
		var over := get_overlapping_areas()
		for k in _evaded.keys():
			if not is_instance_valid(k) or not k.active or not over.has(k):
				_evaded.erase(k)
	# Burrowing enemies suspend detection while contact cooldowns keep ticking.
	if not monitoring:
		return
	if _invuln > 0.0:
		if evaded.get_connections().is_empty():
			return
		for a in get_overlapping_areas():
			if a is Hitbox and a.can_hit(self) and not _evaded.has(a):
				_evaded[a] = true
				evaded.emit(a)
		return
	for a in get_overlapping_areas():
		if a is Hitbox and a.can_hit(self) and (a.hit_once or not _recent.has(a)) and not _evaded.has(a):
			if a.hit_once:
				a.register_hit(self)
			else:
				_recent[a] = 0.35
			if invulnerable_time > 0.0:
				_invuln = invulnerable_time
			hurt.emit(a)
			if _invuln > 0.0:
				break
