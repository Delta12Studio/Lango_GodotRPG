extends Node
## Tap to cast. Holding enters focus and releasing only equips the selection.
## Spells are combat-only. Cast on its own, a spell has a short exposed cast pose.
## Linked out of a slash's recovery (Kiana.spell_link_open), it costs LINK_COST, has
## no cast pose and gets a bonus: wider Fire Breath with a stronger first burst,
## Healing Bloom +1 after a parry or perfect dodge, a Divine Shield that bursts.
const BOLT := preload("res://scripts/items/spell_bolt.gd")
const HOLD := 0.23
const COST := 10.0
const LINK_COST := 7.0
const INFUSION := preload("res://scripts/items/weapon_infusion.gd")
const INFUSION_DURATION := 5.0
var _charge: INFUSION
var infusion_left := 0.0
var infusion: int:
	get:
		return _charge.element if _charge else -1
const WARD_BURST_RADIUS := 40.0
enum Spell { BLOOM, FIRE, ICE, SHIELD }

var wheel_open := false
var selection := 0
var _held := -1.0
var _cooldown := 0.0
var _ward: Node2D
var _ward_left := 0.0
var _breath: Node2D
var _ward_burst := false
## Linked casts so far (tests and the practice post).
var links := 0
@onready var player := get_parent() as CharacterBody2D


func _notification(what: int) -> void:
	if what in [NOTIFICATION_PAUSED, NOTIFICATION_EXIT_TREE, NOTIFICATION_APPLICATION_FOCUS_OUT]:
		cancel()


func cancel() -> void:
	_held = -1.0
	if wheel_open:
		wheel_open = false
		VFX.spell_focus(false)


func stop_breath() -> void:
	if is_instance_valid(_breath):
		_breath.queue_free()
		_breath = null


func _physics_process(delta: float) -> void:
	if _charge:
		infusion_left = maxf(0.0, infusion_left - delta)
		if infusion_left <= 0.00001:
			_charge = null
			infusion_left = 0.0
	_cooldown = maxf(0, _cooldown - delta)
	if is_instance_valid(_ward):
		_ward_left -= delta
		_ward.modulate.a = clampf(_ward_left * 4.0, 0.0, 1.0)
		if _ward_left <= 0.0:
			_ward.queue_free()
			_ward = null


func breathing() -> bool:
	return is_instance_valid(_breath)


func infuse(weapon: Hitbox) -> void:
	if player.elements.active():
		player.elements.infuse(weapon)
		return
	if _charge:
		_charge.apply_to(weapon)


func handle_input(delta: float, movement: Vector2) -> bool:
	if Input.is_action_just_pressed(&"magic"):
		_held = 0.0
		selection = GameState.equipped_spell
	if _held < 0:
		return false
	if not Input.is_action_pressed(&"magic"):
		if wheel_open:
			GameState.equipped_spell = selection
			Audio.sfx(&"ui_select")
		else:
			_cast()
		cancel()
		return true
	_held += delta
	if _held >= HOLD:
		if not wheel_open:
			wheel_open = true
			VFX.spell_focus(true)
		var aim := Input.get_vector("spell_left", "spell_right", "spell_up", "spell_down")
		if aim.length() < 0.45:
			aim = movement
		if aim.length() >= 0.45:
			var next := wrapi(roundi(aim.angle() / (PI / 2)) + 1, 0, 4)
			if next != selection:
				selection = next
				Audio.sfx(&"ui_move")
	return true


## A spell linked into a combo (Kiana calls this from a slash's recovery).
func cast_linked() -> bool:
	return _cast(true)


func _cast(linked := false) -> bool:
	var spell := GameState.equipped_spell
	if _cooldown > 0.0:
		return false
	if spell == Spell.SHIELD and is_instance_valid(_ward):
		player._toast("Shield active")
		return false
	var cost := LINK_COST if linked else COST
	if not GameState.spend_mana(cost):
		player._toast("Need %d mana" % int(cost))
		Audio.sfx(&"ui_error")
		return false
	_cooldown = 0.42
	_charge = INFUSION.new(spell)
	infusion_left = INFUSION_DURATION
	if linked:
		links += 1
		VFX.flash(player.sprite, Color(0.7, 0.8, 1.0), 0.15)
	else:
		player.begin_cast()
	match spell:
		Spell.BLOOM:
			var spot: Vector2 = player.global_position + player.facing * 32
			var flower := VFX.spawn(&"healing-bloom", spot, 0.0, player.get_parent()) as AnimatedSprite2D
			flower.speed_scale = 1.6
			flower.z_index = -1 if player.facing.y < -0.1 else 2
			GameState.heal(3 if player.counter_open() else 2)
			VFX.flash(player.sprite, Color("#93ffb5"), 0.28)
			Audio.sfx(&"charge_ready", 1.35)
		Spell.SHIELD:
			_ward = VFX.attach(&"divine-shield", player)
			_ward.z_index = 2
			_ward_left = 5.0
			_ward_burst = linked
			_ward.scale = Vector2.ONE * 0.5
			_ward.create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT).tween_property(_ward, "scale", Vector2.ONE, 0.24)
			Audio.sfx(&"charge_ready", 1.2)
		Spell.FIRE, Spell.ICE:
			var bolt := BOLT.new()
			bolt.fire = spell == Spell.FIRE
			bolt.linked = linked
			bolt.source = player
			bolt.direction = player.facing
			bolt.position = Vector2(0, -8)
			if bolt.fire:
				_breath = bolt
				player.add_child(bolt)
				Audio.sfx(&"explosion_small", 0.7)
			else:
				bolt.position += player.position
				player.get_parent().add_child(bolt)
				Audio.sfx(&"sword_wave", 1.45)
	player.attacked.emit(&"magic")
	return true


func release_ward() -> bool:
	if not is_instance_valid(_ward):
		return false
	_ward.queue_free()
	_ward = null
	if _ward_burst:
		_ward_burst = false
		for e in player.get_tree().get_nodes_in_group(&"enemies"):
			if e is Enemy and e.active and e.global_position.distance_to(player.global_position) <= WARD_BURST_RADIUS:
				e.parried(player)
		VFX.spawn(&"mana-burst", player.global_position + Vector2(0, -12))
	VFX.spawn(&"parry", player.global_position + Vector2(0, -16)).scale *= 0.5
	Audio.sfx(&"shield_block", 1.3)
	return true


func absorb(hit: Hitbox) -> bool:
	if not release_ward():
		return false
	player.hurtbox.set_invulnerable(0.5)
	var attacker := hit.source if is_instance_valid(hit.source) else hit.get_parent()
	if attacker is Enemy:
		var away := player.global_position.direction_to(attacker.global_position)
		attacker.knock_back(away if not away.is_zero_approx() else player.facing, 240.0)
	if hit.has_method(&"blocked"):
		hit.blocked(player)
	return true
