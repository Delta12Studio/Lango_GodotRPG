class_name Enemy
extends CharacterBody2D
## Base enemy: health, knockback, i-frames, flash, death poof and drops.
## Subclasses override _ai(delta) and set `velocity`; the base handles the rest.
##
## Combat contract (STUDIO.md "Combat"): the Contact hitbox only hurts while an attack
## is out (strike(true)). Every attack is announced by windup(): a held wind-up,
## a pulsing flash (white = block or parry it, red = dodge it) and a cue sound, at
## least 0.4 s before damage. At most MAX_ATTACKERS enemies wind up or attack at
## once (request_attack / release_attack); the rest reposition. A perfect parry calls
## parried(): the enemy is staggered and open.
## Rooms call reset_enemy() when the player re-enters (classic screen-room respawn).
##
## Scene contract: children Sprite (AnimatedSprite2D), Hurtbox (Hurtbox, mask
## player_attack), Contact (Hitbox, layer enemy_attack), Body collision shape.

signal died(enemy: Enemy)

@export var max_hp: int = 2                ## in sword damage units (tap = 2, spin = 4)
@export var contact_damage: int = 1        ## half hearts
@export var heart_drop_chance: float = 0.15
## Chance to drop a Glimmer (1, sometimes 5) when no heart dropped.
@export var glimmer_drop_chance: float = 0.6
## Chance to drop a bundle of 5 arrows (only once Kiana has the bow) when no heart dropped.
@export var arrow_drop_chance: float = 0.15
@export var knockback_resist: float = 0.0  ## 0 = full knockback, 1 = none
@export var death_effect: StringName = &"poof"
@export var auto_flip: bool = true       ## mirror the sprite when moving left (off for 4/8-direction art)
## Hits taken without flinching before poise breaks. 0 = every hit flinches.
@export var poise: int = 0
## How long a perfect parry leaves this enemy open.
@export var parry_stagger: float = 1.0

var hp: int
var home: Vector2
var active: bool = true
var _knock: Vector2 = Vector2.ZERO
var _stun: float = 0.0
const ICE_SHEET := preload("res://assets/vfx/pixelfx/ice-spikes/sheet.png")
var bound_left := 0.0
var chill_left := 0.0
var thorn_left := 0.0
var burn_left := 0.0
var _ember: Node2D
var frozen := false
## Movement multiplier from element statuses (chilled foes are slower). ElementStatus sets it.
var speed_mult := 1.0
var _ice: Sprite2D
var _before_ice_tint: Color
var _before_ice_speed: float
var _before_ice_contact: bool

const MAX_ATTACKERS := 2
static var _attackers: Array = []
## Arena tool: foes stand still and never attack, but still react to hits and statuses.
static var ai_frozen := false
var staggered := 0.0            ## > 0 after a parry: open, cannot attack
var _poise_hits := 0
var _poise_t := 0.0
var _tele: Tween
var _parry_fx: Node2D

@onready var sprite: AnimatedSprite2D = $Sprite
@onready var hurtbox: Hurtbox = $Hurtbox
@onready var contact: Hitbox = $Contact

const HEART_SCENE := "res://scenes/props/heart_pickup.tscn"

static var _arena_material: ShaderMaterial


static func arena_material() -> ShaderMaterial:
	if not _arena_material:
		_arena_material = ShaderMaterial.new()
		_arena_material.shader = load("res://assets/vfx/shaders/arena_enemy.gdshader")
	return _arena_material


func _ready() -> void:
	if GameMode.is_arena() and not sprite.material:
		sprite.material = arena_material()
		preload("res://scripts/enemies/arena_beasts.gd").install(sprite)
	add_to_group(&"enemies")
	add_to_group(&"room_entity")
	hp = max_hp
	home = position
	contact.damage = contact_damage
	contact.source = self
	contact.active = false
	hurtbox.invulnerable_time = 0.25
	hurtbox.hurt.connect(_on_hurt)
	if sprite.sprite_frames and sprite.sprite_frames.has_animation(&"idle"):
		sprite.play(&"idle")


func player() -> Node2D:
	return get_tree().get_first_node_in_group(&"player") as Node2D


func set_room_active(on: bool) -> void:
	active = on
	visible = on or visible
	set_physics_process(on)


func reset_enemy() -> void:
	_clear_elements()
	var status := get_node_or_null(^"ElementStatus") as ElementStatus
	if status:
		status.reset()
	release_attack()
	end_windup()
	strike(false)
	_end_stagger()
	_poise_hits = 0
	position = home
	hp = max_hp
	_knock = Vector2.ZERO
	_stun = 0.0
	velocity = Vector2.ZERO


func _physics_process(delta: float) -> void:
	if _tick_elements(delta):
		return
	_poise_t -= delta
	if _poise_t <= 0.0:
		_poise_hits = 0
	if staggered > 0.0:
		staggered -= delta
		velocity = _knock
		_knock = _knock.move_toward(Vector2.ZERO, 600.0 * delta)
		move_and_slide()
		sprite.rotation = sin(staggered * 30.0) * 0.06
		if staggered <= 0.0:
			_end_stagger()
		return
	if thorn_left > 0.0:
		velocity = Vector2.ZERO
		return
	if _stun > 0.0:
		_stun -= delta
		velocity = _knock
		_knock = _knock.move_toward(Vector2.ZERO, 800.0 * delta)
		move_and_slide()
		return
	if ai_frozen:
		velocity = Vector2.ZERO
		return
	_ai(delta)
	if speed_mult != 1.0:
		velocity *= speed_mult
	move_and_slide()
	if auto_flip and absf(velocity.x) > 1.0:
		sprite.flip_h = velocity.x < 0.0


func _ai(_delta: float) -> void:
	velocity = Vector2.ZERO


# --- combat contract ----------------------------------------------------------------

## Asks for one of the room's attack slots. Hold it from wind-up to recovery.
func request_attack() -> bool:
	_attackers = _attackers.filter(func(e): return is_instance_valid(e) and e.is_inside_tree() \
			and e.active and e.hp > 0 and not e.frozen and e.staggered <= 0.0)
	if self in _attackers:
		return true
	if _attackers.size() >= MAX_ATTACKERS:
		return false
	_attackers.append(self)
	return true


func release_attack() -> void:
	_attackers.erase(self)


## Turns the arena's AI freeze on or off. Attacks under way are dropped, not held.
static func freeze_ai(tree: SceneTree, on: bool) -> void:
	ai_frozen = on
	if not on:
		return
	for e in tree.get_nodes_in_group(&"enemies"):
		if e is Enemy and not e.is_queued_for_deletion():
			e.release_attack()
			e.end_windup()
			e.strike(false)
			e._interrupted()
	# Bolts and thrown rocks already in the air would still land.
	tree.call_group(&"enemy_projectile", &"queue_free")


static func attackers() -> int:
	return _attackers.filter(func(e): return is_instance_valid(e)).size()


## Wind-up: a pulsing flash on the held pose and its cue sound. red = unblockable.
func windup(red: bool, time: float, sound: StringName = &"") -> void:
	end_windup()
	contact.unblockable = red
	if red:
		Audio.sfx(&"danger")
	if sound != &"":
		Audio.sfx(sound)
	var hot := Color(2.4, 0.55, 0.45) if red else Color(2.2, 2.2, 2.2)
	var pulses := maxi(2, int(time / 0.16))
	_tele = create_tween()
	for i in pulses:
		_tele.tween_property(sprite, "modulate", hot, time / pulses * 0.35)
		_tele.tween_property(sprite, "modulate", Color.WHITE, time / pulses * 0.65)


func end_windup() -> void:
	if _tele and _tele.is_valid():
		_tele.kill()
	_tele = null
	if is_instance_valid(sprite):
		sprite.modulate = Color.WHITE


## Turns the attack hitbox on or off. Damage and knockback stay as set unless given.
func strike(on: bool, dmg := -1, knock := -1.0) -> void:
	if dmg >= 0:
		contact.damage = dmg
	if knock >= 0.0:
		contact.knockback = knock
	contact._hit.clear()
	contact.active = on and not frozen


## Kiana's perfect parry: the attack stops, the enemy reels and stays open.
func parried(by: Node2D) -> void:
	release_attack()
	end_windup()
	strike(false)
	_on_parried()
	staggered = parry_stagger
	var away := (global_position - by.global_position).normalized() if by else Vector2.ZERO
	_knock = away * 140.0 * (1.0 - knockback_resist)
	if not is_instance_valid(_parry_fx):
		_parry_fx = VFX.attach(&"stunned", self, Vector2(0, -22))


func _end_stagger() -> void:
	staggered = 0.0
	sprite.rotation = 0.0
	if is_instance_valid(_parry_fx):
		_parry_fx.queue_free()
	_parry_fx = null


## Subclasses: drop the current attack (wind-up interrupted, parried, frozen).
func _interrupted() -> void:
	pass


## Subclasses: extra reaction to a parry (default: same as an interruption).
func _on_parried() -> void:
	_interrupted()


## Pushed away without damage (Kiana's shield, explosions' shockwave).
func knock_back(dir: Vector2, force: float) -> void:
	_knock = dir.normalized() * force * (1.0 - knockback_resist)
	_stun = 0.22


func _freeze(crystal_scale: float) -> void:
	chill_left = 0.0
	bound_left = 2.0
	if frozen:
		return
	frozen = true
	release_attack()
	end_windup()
	_interrupted()
	_before_ice_tint = sprite.self_modulate
	_before_ice_speed = sprite.speed_scale
	_before_ice_contact = contact.active
	sprite.self_modulate = Color(0.45, 1.5, 2.0)
	sprite.speed_scale = 0.0
	contact.active = false
	_ice = Sprite2D.new()
	_ice.texture = ICE_SHEET
	_ice.region_enabled = true
	_ice.region_rect = Rect2(93, 352, 78, 88)
	_ice.centered = false
	_ice.offset = Vector2(-39, -80)
	_ice.scale = Vector2.ONE * crystal_scale
	_ice.modulate.a = 0.9
	_ice.z_index = 1
	add_child(_ice)


func ignite() -> void:
	if burn_left > 0.0:
		return
	burn_left = 0.60
	_ember = VFX.attach(&"campfire", self, Vector2(0, -5))
	_ember.scale = Vector2.ONE * 0.38
	_ember.z_index = 2


func _clear_elements() -> void:
	_clear_binding()
	chill_left = 0.0
	thorn_left = 0.0
	burn_left = 0.0
	if is_instance_valid(_ember):
		_ember.queue_free()
		_ember = null


func _tick_elements(delta: float) -> bool:
	chill_left = maxf(0.0, chill_left - delta)
	thorn_left = maxf(0.0, thorn_left - delta)
	if burn_left > 0.0:
		# A follow-up hit can overlap the due tick. Keep one pending tick
		# until ordinary damage immunity ends, without stacking more burns.
		burn_left = maxf(0.0, burn_left - delta)
		if burn_left == 0.0 and hurtbox.is_invulnerable():
			burn_left = delta
		if burn_left == 0.0:
			_ember.queue_free()
			_ember = null
			if hp > 0 and hurtbox.monitoring:
				preload("res://scripts/items/weapon_infusion.gd").secondary_hit(self, global_position, 1)
				if hp <= 0:
					return true
	if not frozen:
		return false
	bound_left -= delta
	if bound_left <= 0.00001:
		_clear_binding()
	return true


func _clear_binding() -> void:
	if not frozen:
		return
	bound_left = 0.0
	frozen = false
	sprite.self_modulate = _before_ice_tint
	sprite.speed_scale = _before_ice_speed
	contact.active = false
	_ice.queue_free()
	_ice = null


func _arena_bonus() -> int:
	return 0


## Only called after armour and invulnerability checks.
func _spell_damage(hb: Hitbox, crystal_scale := 0.45) -> int:
	GameState.mark_combat()
	var damage := hb.damage
	var arena := get_tree().get_first_node_in_group(&"element_arena")
	if arena:
		damage += _arena_bonus()
	if frozen and not hb.infusion and hb.damage >= 4 and ElementMagic.world_active(get_tree()):
		preload("res://scripts/items/mayhem_field.gd").shatter(self, false)
		damage += 3
	if hb.is_in_group(&"ice_spikes"):
		_freeze(crystal_scale)
	# At full health the sword wave can reach a foe before the blade.
	elif frozen and hb is EffectHitbox and is_instance_valid(hb.source) and hb.source.is_in_group(&"player"):
		_clear_binding()
		VFX.spawn(&"crit-hit", global_position + Vector2.UP * 8).modulate = Color.SKY_BLUE
		damage += 2
	if hb.infusion:
		damage += hb.infusion.on_hit(self, hb, crystal_scale)
	if arena and arena.damage_dealt != 1.0:
		damage = maxi(1, roundi(damage * arena.damage_dealt))
	if DamageNumbers.enabled:
		DamageNumbers.show(self, damage)
	if arena:
		arena.record_damage(damage)
		if arena.infinite_enemy or is_in_group(&"practice_dummy"):
			return 0
	return damage


func _on_hurt(hb: Hitbox) -> void:
	var dmg := _spell_damage(hb)
	hp -= dmg
	var away := hb.knock_dir(global_position)
	if is_instance_valid(hb.source) and hb.source.is_in_group(&"player"):
		GameState.gain_mana(1.0)
	var heavy := dmg >= 4 or hp <= 0
	# Poise: big enemies shrug off the first hits, then flinch (and drop their attack).
	_poise_t = 2.0
	_poise_hits += 1
	var flinch := poise <= 0 or _poise_hits > poise or staggered > 0.0 or thorn_left > 0.0
	if flinch:
		_poise_hits = 0
		_knock = away * hb.knockback * (1.0 - knockback_resist)
		_stun = 0.0 if frozen else 0.18
		if staggered <= 0.0:
			release_attack()
			end_windup()
			strike(false)
			_interrupted()
	else:
		_knock = away * hb.knockback * 0.15
		_stun = 0.04
	_flash()
	Audio.sfx(&"hit_heavy" if heavy else &"hit")
	var effect := &"crit-hit" if dmg >= 4 else &"hit-spark"
	if hb is EffectHitbox and hb.melee_ticks > 0:
		# Sword impacts rotate about the flash core, not the sheet's floor pivot.
		var at := global_position + Vector2(0, -8)
		for child in hurtbox.get_children():
			if child is CollisionShape2D and not child.disabled and child.shape:
				var bounds: Rect2 = child.shape.get_rect()
				at = child.to_global(bounds.get_center() - away * bounds.size * 0.35)
				break
		var spark := VFX.spawn(effect, at.round(), away.angle() + PI)
		if spark is AnimatedSprite2D:
			spark.offset = Vector2(-87, -80) if dmg >= 4 else Vector2(-45, -45)
	else:
		_fx(effect, global_position + Vector2(0, -8) - away * 6.0, away.angle() + PI)
	VFX.hitstop(0.1 if heavy else 0.05)
	if heavy:
		VFX.shake(1.5, 0.12)
	if hp <= 0:
		_die()


func _flash() -> void:
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx and vfx.has_method(&"flash"):
		vfx.flash(sprite)
	else:
		sprite.modulate = Color(3, 3, 3)
		create_tween().tween_property(sprite, "modulate", Color.WHITE, 0.15)


func _die() -> void:
	_clear_elements()
	release_attack()
	_end_stagger()
	_fx(death_effect, global_position + Vector2(0, -6), 0.0)
	Audio.sfx(&"enemy_die")
	if randf() < heart_drop_chance and ResourceLoader.exists(HEART_SCENE):
		var h: Node2D = load(HEART_SCENE).instantiate()
		h.position = position
		get_parent().call_deferred(&"add_child", h)
	elif randf() < arrow_drop_chance and GameState.has_item(&"bow"):
		var p := ItemPickup.new()
		p.item_id = &"arrows"
		p.count = 5
		p.lifetime = 12.0
		p.position = position
		get_parent().call_deferred(&"add_child", p)
	elif randf() < glimmer_drop_chance and not GameMode.is_arena():   # no money there
		GlimmerPickup.drop(get_parent(), position, 5 if randf() < 0.2 else 1)
	died.emit(self)
	queue_free()


func _fx(effect: StringName, pos: Vector2, rot: float) -> void:
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(effect, pos, rot)
