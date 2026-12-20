class_name ElementStatus
extends Node
## Wet, burning, chilled, frozen and shocked on one enemy, added the first time an element
## hits it (training ground element magic). Freezing uses Enemy._freeze(); after a boss thaws
## it cannot be frozen again for FREEZE_IMMUNITY seconds (chill still slows it).
const INFUSION := preload("res://scripts/items/weapon_infusion.gd")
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


static func of(enemy: Enemy) -> ElementStatus:
	var s := enemy.get_node_or_null(^"ElementStatus") as ElementStatus
	if s == null:
		s = ElementStatus.new()
		s.name = "ElementStatus"
		s.foe = enemy
		enemy.add_child(s)
	return s


static func is_boss(enemy: Node) -> bool:
	return enemy.has_signal(&"defeated")


func soak(time: float) -> void:
	put_out()
	if wet <= 0.0:
		VfxPlus.spawn(&"splash", foe.global_position, 0.45, 0.3)
	wet = maxf(wet, time)
	foe.sprite.self_modulate = WET_TINT if not foe.frozen else foe.sprite.self_modulate


func dry() -> void:
	wet = 0.0
	if not foe.frozen:
		foe.sprite.self_modulate = Color.WHITE


func ignite(time: float) -> void:
	if burning <= 0.0:
		_burn_t = BURN_TICK
	burning = maxf(burning, time)
	_show(&"burning", 0.6, 0.45)


func put_out() -> void:
	if burning > 0.0:
		VfxPlus.spawn(&"poof", foe.global_position + Vector2(0, -10), 0.6)
	burning = 0.0
	_hide(&"burning")


func chill(stacks: int) -> void:
	if foe.frozen:
		return
	if _was_frozen and is_boss(foe):
		# This same hit just broke the ice: an icy sword must not close it again.
		immune = FREEZE_IMMUNITY
	var freeze := chilled > 0.0 or wet > 0.0 or stacks >= 2
	chilled = CHILL_TIME
	if freeze and immune <= 0.0:
		_freeze()


func _freeze() -> void:
	dry()
	chilled = 0.0
	foe._freeze(0.45)
	foe.bound_left = BOSS_FREEZE_TIME if is_boss(foe) else FREEZE_TIME
	_was_frozen = true
	_show(&"frozen", 0.65, 0.3)


## Fire on a frozen foe: the ice melts at once.
func thaw() -> void:
	if foe.frozen:
		if is_boss(foe):
			immune = FREEZE_IMMUNITY
		foe._clear_binding()


func shock() -> void:
	shocked = SHOCK_TIME
	_show(&"electrified", 0.6, 0.6)
	if is_boss(foe):
		VFX.flash(foe.sprite, Color(1.6, 1.6, 0.8), 0.1)
		return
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
		ElementCaster.draw_arc(foe.global_position + Vector2(0, -10), best.global_position + Vector2(0, -10), foe.get_parent())
		var hit := ElementHit.new("L")   # the lambda keeps it alive until the deferred call
		(func():
			if is_instance_valid(best) and best.hp > 0:
				hit.strike(best, damage, source)).call_deferred()


func reset() -> void:
	set_physics_process(false)
	for effect in _fx.keys():
		_hide(effect)
	dry()
	foe.speed_mult = 1.0
	queue_free()


func _physics_process(delta: float) -> void:
	if not is_instance_valid(foe) or not foe.active or foe.hp <= 0:
		return
	if _stun_next > 0.0:
		foe._stun = maxf(foe._stun, _stun_next)
		foe._knock = Vector2.ZERO
		foe.release_attack()
		foe.end_windup()
		foe.strike(false)
		_stun_next = 0.0
	immune = maxf(0.0, immune - delta)
	shocked = maxf(0.0, shocked - delta)
	if shocked <= 0.0:
		_hide(&"electrified")
	if wet > 0.0:
		wet = maxf(0.0, wet - delta)
		if wet <= 0.0:
			dry()
	if chilled > 0.0:
		chilled = maxf(0.0, chilled - delta)
	bogged = maxf(0.0, bogged - delta)
	foe.speed_mult = 0.35 if bogged > 0.0 else (CHILL_SLOW if chilled > 0.0 else 1.0)
	if _was_frozen and not foe.frozen:
		_was_frozen = false
		_hide(&"frozen")
		VfxPlus.spawn(&"ice-shatter", foe.global_position + Vector2(-8, 0), 0.4, 0.35)
		if is_boss(foe):
			immune = FREEZE_IMMUNITY
	if burning > 0.0:
		burning = maxf(0.0, burning - delta)
		_burn_t -= delta
		if _burn_t <= 0.0:
			_burn_t = BURN_TICK
			last_element = ElementSpells.E.FIRE
			INFUSION.secondary_hit(foe, foe.global_position, 1)
		if burning <= 0.0:
			_hide(&"burning")


func _show(effect: StringName, scale: float, glow: float) -> void:
	if is_instance_valid(_fx.get(effect)):
		return
	var node := VfxPlus.attach(effect, foe, Vector2.ZERO, scale, glow)
	if node:
		_fx[effect] = node


func _hide(effect: StringName) -> void:
	var node: Node = _fx.get(effect)
	if is_instance_valid(node):
		node.queue_free()
	_fx.erase(effect)
