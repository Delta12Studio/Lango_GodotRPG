class_name Enemy
extends CharacterBody2D
## Base enemy: health, knockback, i-frames, flash, death poof and drops.
## Subclasses override _ai(delta) and set `velocity`; the base handles the rest.
## Rooms call reset_enemy() when the player re-enters (classic screen-room respawn).
##
## Scene contract: children Sprite (AnimatedSprite2D), Hurtbox (Hurtbox, mask
## player_attack), Contact (Hitbox, layer enemy_attack), Body collision shape.

signal died(enemy: Enemy)

@export var max_hp: int = 2                ## in sword damage units (tap = 2, spin = 4)
@export var contact_damage: int = 1        ## half hearts
@export var heart_drop_chance: float = 0.3
## Chance to drop a Glimmer (1, sometimes 5) when no heart dropped.
@export var glimmer_drop_chance: float = 0.6
## Chance to drop a bundle of 5 arrows (only once Kiana has the bow) when no heart dropped.
@export var arrow_drop_chance: float = 0.15
@export var knockback_resist: float = 0.0  ## 0 = full knockback, 1 = none
@export var death_effect: StringName = &"poof"
@export var auto_flip: bool = true       ## mirror the sprite when moving left (off for 4/8-direction art)

var hp: int
var home: Vector2
var active: bool = true
var _knock: Vector2 = Vector2.ZERO
var _stun: float = 0.0

@onready var sprite: AnimatedSprite2D = $Sprite
@onready var hurtbox: Hurtbox = $Hurtbox
@onready var contact: Hitbox = $Contact

const HEART_SCENE := "res://scenes/props/heart_pickup.tscn"


func _ready() -> void:
	add_to_group(&"enemies")
	add_to_group(&"room_entity")
	hp = max_hp
	home = position
	contact.damage = contact_damage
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
	position = home
	hp = max_hp
	_knock = Vector2.ZERO
	_stun = 0.0
	velocity = Vector2.ZERO


func _physics_process(delta: float) -> void:
	if _stun > 0.0:
		_stun -= delta
		velocity = _knock
		_knock = _knock.move_toward(Vector2.ZERO, 800.0 * delta)
		move_and_slide()
		return
	_ai(delta)
	move_and_slide()
	if auto_flip and absf(velocity.x) > 1.0:
		sprite.flip_h = velocity.x < 0.0


func _ai(_delta: float) -> void:
	velocity = Vector2.ZERO


## Pushed away without damage (Kiana's shield, explosions' shockwave).
func knock_back(dir: Vector2, force: float) -> void:
	_knock = dir.normalized() * force * (1.0 - knockback_resist)
	_stun = 0.22


func _on_hurt(hb: Hitbox) -> void:
	hp -= hb.damage
	var away := hb.knock_dir(global_position)
	_knock = away * hb.knockback * (1.0 - knockback_resist)
	_stun = 0.18
	_flash()
	Audio.sfx(&"hit_heavy" if hb.damage >= 4 or hp <= 0 else &"hit")
	# spark on the side the blow came from
	_fx(&"hit-spark", global_position + Vector2(0, -8) - away * 6.0, away.angle() + PI)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx and vfx.has_method(&"hitstop"):
		vfx.hitstop(0.09 if hp <= 0 or hb.damage >= 4 else 0.05)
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
	elif randf() < glimmer_drop_chance:
		GlimmerPickup.drop(get_parent(), position, 5 if randf() < 0.2 else 1)
	died.emit(self)
	queue_free()


func _fx(effect: StringName, pos: Vector2, rot: float) -> void:
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(effect, pos, rot)
