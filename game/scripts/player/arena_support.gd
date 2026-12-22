extends Node
## Encounter-local boons. Distinct elements coexist. Refreshing a boon replaces
## its rank rather than stacking it. All healing shares one real combat clock.
const FIELD := preload("res://scripts/items/mayhem_field.gd")
const EMPTY := {"F":0.0, "I":0.0, "L":0.0, "E":0.0, "W":0.0}
const ZERO := {"healing":0, "prevented":0, "dot":0, "reactions":0, "bonus":0, "control":0.0, "staggers":0}
var timers := EMPTY.duplicate()
var metrics := ZERO.duplicate()
var _rank := {}
var _pulse := 0.0
var _regen := 0.0
var _bow_lock := 0.0
var _heal_lock := 0.0
var _ward := 0
var _cleanse := false
var _retaliate := 0.0
@onready var hero := get_parent().get_parent() as CharacterBody2D


func clear() -> void:
	timers = EMPTY.duplicate()
	metrics = ZERO.duplicate()
	_rank.clear()
	_pulse = 0.0
	_regen = 0.0
	_bow_lock = 0.0
	_heal_lock = 0.0
	_ward = 0
	_cleanse = false
	_retaliate = 0.0


func cast_buff(key: String) -> void:
	var counts := ElementSpells.counts(key)
	for i in counts.size():
		var rank := counts[i]
		if rank == 0:
			continue
		var letter: String = ElementSpells.LETTERS[i]
		timers[letter] = 2.0 + rank
		_rank[letter] = rank
		match letter:
			"E": _ward = rank
			"W":
				_cleanse = true
				_regen = 1.5
				_restore(1)
	VFX.flash(hero.get_node("Sprite"), ElementSpells.COLORS[ElementSpells.dominant(key)], 0.2)
	Audio.sfx(&"charge_ready", 1.15)


func speed_scale() -> float:
	return 1.0 + (0.12 + 0.06 * _rank.L if timers.L > 0 else 0.0)


func _restore(amount: int) -> void:
	if _heal_lock > 0 or GameState.health <= 0 or GameState.health >= GameState.max_health:
		return
	var before := GameState.health
	GameState.heal(amount)
	metrics.healing += GameState.health - before
	_heal_lock = 0.85
	VFX.spawn(&"heart-pickup", hero.global_position + Vector2.UP * 14)


func siphon(foe: Enemy) -> void:
	if _bow_lock > 0 or foe.is_in_group(&"practice_dummy") or _heal_lock > 0:
		return
	var arena := get_tree().get_first_node_in_group(&"element_arena")
	if arena and arena.infinite_enemy:
		return
	_bow_lock = 5.0
	_restore(1)


func absorb(hit: Hitbox) -> bool:
	# The self-shock from an incompatible queue is the Mage's current affliction.
	if timers.W > 0 and _cleanse and hit.has_meta(&"queue_shock"):
		_cleanse = false
	elif timers.E > 0 and _ward > 0:
		_ward -= 1
		if _ward == 0:
			timers.E = 0.0
	elif timers.I > 0 and hit.source is Enemy and _retaliate <= 0:
		_retaliate = 0.8
		ElementStatus.of(hit.source).chill(_rank.I)
		if _rank.I < 2:
			return false
		timers.I = 0.0
	else:
		return false
	metrics.prevented += hit.damage
	VFX.spawn(&"shield-block", hero.global_position + Vector2.UP * 12)
	Audio.sfx(&"shield_block")
	return true


func _physics_process(delta: float) -> void:
	if GameState.health <= 0:
		return
	_bow_lock = maxf(0, _bow_lock - delta)
	_heal_lock = maxf(0, _heal_lock - delta)
	_retaliate = maxf(0, _retaliate - delta)
	_pulse = maxf(0, _pulse - delta)
	if timers.W > 0:
		_regen -= delta
		if _regen <= 0:
			_restore(1)
			_regen = 1.5
	if timers.F > 0 and _pulse <= 0:
		_pulse = 0.9
		var hit := ElementHit.new("F")
		hit.secondary = true
		var reach: float = 25.0 + 6.0 * _rank.F
		var pos := hero.global_position
		var ring := VfxPlus.spawn(&"fire-ring", pos, 0.24, 0.1, 0, hero.get_parent())
		if ring:
			ring.z_index = -1
		for e in ElementCaster.foes(get_tree()):
			if e.global_position.distance_to(pos) <= reach and FIELD.clear_path(hero, pos, e.global_position):
				hit.strike(e, 1, hero)
	for k in timers:
		timers[k] = maxf(0.0, timers[k] - delta)
