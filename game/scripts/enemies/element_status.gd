class_name ElementStatus
extends Node
## Wet, burning, chilled, frozen and shocked on one enemy, added the first time an element
## hits it. Freezing uses Enemy._freeze(); after a boss thaws
## it cannot be frozen again for FREEZE_IMMUNITY seconds (chill still slows it).
const INFUSION := preload("res://scripts/items/weapon_infusion.gd")
const REACTION := preload("res://scripts/vfx/directional_reactions.gd")
const WET_TINT := Color(0.62, 0.8, 1.35)
const CHILL_TIME := 3.0
const CHILL_SLOW := 0.6
const FREEZE_TIME := 2.0
const BOSS_FREEZE_TIME := 1.2
const FREEZE_IMMUNITY := 5.0
const SHOCK_TIME := 0.4
const BURN_TICK := 1.0

var foe: Enemy
var wet := 0.0
var burning := 0.0
var bogged := 0.0
var chilled := 0.0
var shocked := 0.0
var immune := 0.0
## Element (ElementSpells.E) of the last element hit, for damage number colours.
var last_element := -1
## Shown next to the next damage number ("x2" for wet + lightning).
var number_tag := ""
var _burn_t := 0.0
var _was_frozen := false
var _stun_next := 0.0
var _fx := {}
var reaction := ""
var reaction_left := 0.0
var heat := 0
var fractured := 0.0
var armor := 0
var profile := "standard"
var resolve := 0.0
var _source_id := 0
var can_spread := false
const PROFILES := {
	"standard": {"armor":0, "cc":1.0, "shock":1.0},
	"swift": {"armor":0, "cc":1.25, "shock":1.0},
	"armored": {"armor":2, "cc":0.65, "shock":0.7},
	"conductive": {"armor":0, "cc":1.0, "shock":1.5},
	"boss": {"armor":2, "cc":0.45, "shock":0.0},
}


func set_profile(kind: String) -> void:
	if kind == "natural":
		var path := foe.scene_file_path.to_lower()
		kind = "standard"
		if is_boss(foe):
			kind = "boss"
		elif "boar" in path or foe.poise > 0:
			kind = "armored"
		elif "wolf" in path:
			kind = "swift"
		elif "slime" in path:
			kind = "conductive"
	profile = kind if PROFILES.has(kind) else "standard"
	armor = PROFILES[profile].armor
	fractured = 0.0


func apply_lab(key: String, hero: Node2D) -> void:
	if not GameMode.is_arena():
		return
	_source_id = hero.get_instance_id()
	match key:
		"F":
			heat = 1
			ignite(4.0)
		"I": chill(1)
		"II":
			immune = 0.0
			chill(2)
		"L": shock()
		"E": armor = 2
		"W": soak(6.0)


func support() -> Node:
	var hero := foe.player()
	if hero and hero.get_instance_id() == _source_id:
		return hero.elements.support
	return null


func credit(source: Node2D) -> void:
	if is_instance_valid(source) and source.is_in_group(&"player"):
		_source_id = source.get_instance_id()
	elif _source_id == 0 and foe.player():
		_source_id = foe.player().get_instance_id()


func trigger(label: String, bonus: int) -> void:
	reaction = label
	number_tag = label
	reaction_left = 0.85
	var buffs := support()
	if buffs:
		buffs.metrics.reactions += 1
		buffs.metrics.bonus += bonus


func stagger_for(duration: float) -> void:
	if resolve > 0 or is_boss(foe) or profile == "boss":
		return
	var hold: float = duration * PROFILES[profile].cc
	stun_for(hold)
	resolve = hold + 0.8
	var buffs := support()
	if buffs:
		buffs.metrics.staggers += 1


static func of(enemy: Enemy) -> ElementStatus:
	var s := enemy.get_node_or_null(^"ElementStatus") as ElementStatus
	if s == null:
		s = ElementStatus.new()
		s.name = "ElementStatus"
		s.foe = enemy
		enemy.add_child(s)
		if GameMode.is_arena():
			s.set_profile("natural")
	return s


static func is_boss(enemy: Node) -> bool:
	return enemy.has_signal(&"defeated")


func soak(time: float) -> void:
	put_out()
	_show("wet_loop")
	wet = maxf(wet, time)
	foe.sprite.self_modulate = WET_TINT if not foe.frozen else foe.sprite.self_modulate


func dry() -> void:
	wet = 0.0
	_hide("wet_loop")
	if not foe.frozen:
		foe.sprite.self_modulate = Color.WHITE


func ignite(time: float) -> void:
	if burning <= 0.0:
		_burn_t = BURN_TICK
	burning = maxf(burning, time)
	_show("burn_loop", "start")


func put_out() -> void:
	burning = 0.0
	heat = 0
	can_spread = false
	_hide("burn_loop")


func chill(stacks: int) -> void:
	if foe.frozen:
		return
	if _was_frozen and is_boss(foe):
		# This same hit just broke the ice: an icy sword must not close it again.
		immune = FREEZE_IMMUNITY
	var freeze := chilled > 0.0 or wet > 0.0 or stacks >= 2
	chilled = CHILL_TIME
	if GameMode.is_arena() and wet <= 0 and not freeze:
		foe.sprite.self_modulate = Color(0.75, 1.1, 1.4)
	if freeze and immune <= 0.0:
		_freeze()


func _freeze() -> void:
	var rapid := wet > 0.0
	dry()
	chilled = 0.0
	foe._freeze(0.45)
	foe.bound_left = BOSS_FREEZE_TIME if is_boss(foe) else FREEZE_TIME
	if GameMode.is_arena():
		foe.bound_left = FREEZE_TIME * PROFILES[profile].cc
		immune = foe.bound_left + (FREEZE_IMMUNITY if is_boss(foe) else 1.5)
	_was_frozen = true
	# Enemy keeps its original binding for other freeze sources. Only this
	# status replaces the visual, so the existing thaw logic still owns it.
	if rapid:
		_show("rapid_freeze", "freeze")
	else:
		_show("freeze_loop", "start")
	if is_instance_valid(foe._ice):
		foe._ice.hide()


## Fire on a frozen foe: the ice melts at once.
func thaw() -> void:
	if foe.frozen:
		if is_boss(foe):
			immune = FREEZE_IMMUNITY
		foe._clear_binding()
		_hide("rapid_freeze", "")
		_hide("freeze_loop", "")


func shock() -> void:
	shocked = 1.3 if GameMode.is_arena() else SHOCK_TIME
	_show("shock_loop")
	if is_boss(foe):
		VFX.flash(foe.sprite, Color(1.6, 1.6, 0.8), 0.1)
		return
	if GameMode.is_arena():
		if resolve <= 0.0 and profile != "boss":
			stun_for(SHOCK_TIME * PROFILES[profile].shock)
			resolve = 1.1
	else:
		stun_for(SHOCK_TIME)


## Stuns after the current hit has been resolved (the hit's own flinch would overwrite it).
func stun_for(time: float) -> void:
	_stun_next = maxf(_stun_next, time)


## Imbued lightning: a small arc to the nearest other foe.
func jump_from(source: Node2D, damage: int) -> void:
	var best: Enemy
	var best_d := 56.0
	for e in foe.get_tree().get_nodes_in_group(&"enemies"):
		if e is Enemy and e != foe and e.active and e.hp > 0 and not e.is_queued_for_deletion():
			var d: float = e.global_position.distance_to(foe.global_position)
			if d < best_d and preload("res://scripts/items/mayhem_field.gd").clear_path(foe, foe.global_position, e.global_position):
				best = e
				best_d = d
	if best:
		REACTION.conduct(foe.get_parent(), foe.global_position, best.global_position)
		var hit := ElementHit.new("L")   # the lambda keeps it alive until the deferred call
		hit.secondary = true
		(func():
			if is_instance_valid(best) and best.hp > 0:
				hit.strike(best, damage, source)).call_deferred()


func reset() -> void:
	set_physics_process(false)
	for effect in _fx.keys():
		_hide(effect, "")
	dry()
	foe.speed_mult = 1.0
	queue_free()


func _physics_process(delta: float) -> void:
	if not is_instance_valid(foe) or not foe.active or foe.hp <= 0:
		for effect in _fx.keys():
			_hide(effect, "")
		return
	if _stun_next > 0.0:
		foe._stun = maxf(foe._stun, _stun_next)
		if not GameMode.is_arena():
			foe._knock = Vector2.ZERO
		foe.release_attack()
		foe.end_windup()
		foe.strike(false)
		_stun_next = 0.0
	if GameMode.is_arena():
		resolve = maxf(0, resolve - delta)
		fractured = maxf(0, fractured - delta)
		reaction_left = maxf(0, reaction_left - delta)
		if reaction_left == 0:
			reaction = ""
			number_tag = ""
		if foe.frozen or (resolve > 0 and foe._stun > 0):
			var buffs := support()
			if buffs:
				buffs.metrics.control += delta
	immune = maxf(0.0, immune - delta)
	shocked = maxf(0.0, shocked - delta)
	if shocked <= 0.0:
		_hide("shock_loop")
	if wet > 0.0:
		wet = maxf(0.0, wet - delta)
		if wet <= 0.0:
			dry()
	if chilled > 0.0:
		chilled = maxf(0.0, chilled - delta)
		if GameMode.is_arena() and chilled == 0 and wet == 0 and not foe.frozen:
			foe.sprite.self_modulate = Color.WHITE
	bogged = maxf(0.0, bogged - delta)
	if bogged <= 0.0:
		_hide("mud_formation", "")
	foe.speed_mult = 0.35 if bogged > 0.0 else (CHILL_SLOW if chilled > 0.0 else 1.0)
	if _was_frozen and foe.frozen and _fx.has("rapid_freeze") and not is_instance_valid(_fx.rapid_freeze):
		_fx.erase("rapid_freeze")
		_show("freeze_loop")
	if _was_frozen and not foe.frozen:
		_was_frozen = false
		_hide("rapid_freeze", "")
		_hide("freeze_loop")
		if is_boss(foe):
			immune = FREEZE_IMMUNITY
	if burning > 0.0:
		burning = maxf(0.0, burning - delta)
		_burn_t -= delta
		if _burn_t <= 0.0 or (GameMode.is_arena() and _burn_t <= 0.00001):
			_burn_t = _burn_t + BURN_TICK if GameMode.is_arena() else BURN_TICK
			last_element = ElementSpells.E.FIRE
			if GameMode.is_arena():
				var buffs := support()
				if buffs:
					buffs.metrics.dot += 1
			INFUSION.secondary_hit(foe, foe.global_position, 1)
		if burning <= 0.0:
			put_out()


func show_mud() -> void:
	_show("mud_formation", "bog")


func _show(effect: String, phase := "loop") -> void:
	if not is_instance_valid(_fx.get(effect)):
		_fx[effect] = REACTION.play(foe, foe.global_position, effect, phase)


func _hide(effect: String, ending := "end") -> void:
	if is_instance_valid(_fx.get(effect)):
		_fx[effect].stop(ending)
	_fx.erase(effect)
