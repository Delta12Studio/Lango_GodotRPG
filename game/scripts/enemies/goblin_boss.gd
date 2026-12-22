class_name GoblinBoss
extends Enemy
## Gorrak, the goblin chief: boss of Mossroot Shrine.
##
## Attacks (each one is telegraphed by a red floor marker):
##   Club smash  - plants his feet and brings the club down in front of him.
##   Charge      - stomps, then runs straight down a lane. Hitting a wall or a
##                 statue leaves him dazed: the big opening to hit him.
##   Leap slam   - (phase 2) jumps out of view, his shadow hunts Kiana, then he
##                 lands with a shockwave and throws rocks in a ring.
## At half health he roars into phase 2: faster, double smashes, leap slams,
## and the arena (BossArena) calls in bats.
##
## Combat contract (STUDIO.md "Combat"): his body never hurts on its own. The smash
## flashes white (block or parry it: a parry staggers him for 1.2 s). The charge and
## the leap slam flash red (dodge them). In phase 2 the follow-up smash comes after a
## varied delay, so read the raised club, not the rhythm.
##
## Driven by BossArena: it spawns him, plays the intro and calls awaken().

signal health_changed(hp: int, max_hp: int)
signal phase_changed(phase: int)
signal defeated

enum S { DORMANT, CHASE, SMASH, CHARGE_WINDUP, CHARGE, STUNNED, LEAP_UP, LEAP_AIR, LEAP_DOWN, RECOVER, ROAR, DYING }

const ROCK_SPEED := 105.0

@export var display_name: String = "Gorrak the Goblin Chief"
@export var walk_speed: float = 34.0
@export var charge_speed: float = 215.0
@export var smash_damage: int = 3       ## half hearts
@export var charge_damage: int = 3
@export var slam_damage: int = 4
@export var rock_damage: int = 2
@export var smash_reach: float = 30.0   ## club impact point in front of his feet
@export var smash_radius: float = 22.0

var state: S = S.DORMANT
var phase: int = 1
var _t: float = 0.0
var _dir4: Vector2 = Vector2.DOWN
var _lane: Vector2 = Vector2.DOWN
var _smashes_left: int = 0
var _last_attack: S = S.SMASH
var _repeat: int = 0
var _impacted := false
var _air_height: float = 0.0
var _stun_fx: Node2D
var _rock_turn := false
var _chase_time: float = 0.0
var _since_ranged: int = 0   ## smashes since the last charge / leap
var _slam_warned := false

@onready var smash_box: Hitbox = $SmashBox
@onready var smash_shape: CollisionShape2D = $SmashBox/Shape
@onready var body_shape: CollisionShape2D = $Body
@onready var shadow: Node2D = $Shadow
var telegraph: BossTelegraph


func _ready() -> void:
	super()
	heart_drop_chance = 0.0
	knockback_resist = 1.0
	hurtbox.invulnerable_time = 0.2
	smash_shape.shape = smash_shape.shape.duplicate()
	smash_box.source = self
	smash_box.active = false
	contact.active = false
	sprite.frame_changed.connect(_on_frame)
	telegraph = BossTelegraph.new()
	telegraph.visible = false
	add_child(telegraph)
	telegraph.top_level = true
	_face(Vector2.DOWN)
	_play(&"idle")


func is_alive() -> bool:
	return state != S.DYING and hp > 0


## Called by the arena once the intro is over.
func awaken() -> void:
	contact.active = false
	_to_chase(0.6)


func set_room_active(on: bool) -> void:
	super(on)
	set_process(on)


func reset_enemy() -> void:
	_clear_elements()


# ------------------------------------------------------------------ main loop

func _physics_process(delta: float) -> void:
	if _tick_elements(delta):
		if hp > 0 and not frozen and phase == 1 and hp <= max_hp / 2:
			_enter_phase_two()
		return
	_t -= delta
	match state:
		S.DORMANT, S.DYING:
			velocity = Vector2.ZERO
		S.CHASE: _state_chase()
		S.SMASH: _state_smash()
		S.CHARGE_WINDUP: _state_charge_windup()
		S.CHARGE: _state_charge()
		S.STUNNED, S.RECOVER, S.ROAR:
			velocity = Vector2.ZERO
			if _t <= 0.0:
				_end_stun()
				_to_chase()
		S.LEAP_UP: _state_leap_up()
		S.LEAP_AIR: _state_leap_air(delta)
		S.LEAP_DOWN: _state_leap_down()
	move_and_slide()
	if state == S.CHARGE and get_slide_collision_count() > 0:
		_crash()


func _speed_mul() -> float:
	return 1.0 if phase == 1 else 1.3


# ------------------------------------------------------------------ chase / choose

func _to_chase(time := -1.0) -> void:
	state = S.CHASE
	_t = time if time >= 0.0 else randf_range(0.8, 1.3) / _speed_mul()
	_chase_time = 0.0
	contact.damage = contact_damage
	contact.knockback = 160.0
	_play(&"walk")


func _state_chase() -> void:
	if ai_frozen:   # arena tool: an attack under way finishes, the next one waits
		velocity = Vector2.ZERO
		_play(&"idle")
		return
	_chase_time += get_physics_process_delta_time()
	var p := player()
	if p == null:
		velocity = Vector2.ZERO
		return
	var to_p := p.global_position - global_position
	var d := to_p.length()
	if d > 34.0:
		velocity = to_p.normalized() * walk_speed * _speed_mul()
		_face(to_p)
		_play(&"walk")
	else:
		velocity = Vector2.ZERO
		_play(&"idle")
	# after two smashes he always goes for a charge or a leap (the big openings)
	if _since_ranged >= 2 and _chase_time > 0.4:
		_start_ranged(to_p)
		return
	# close enough to swing: smash right away (after a short grace)
	if d < smash_reach + smash_radius + 6.0 and _chase_time > 0.35 / _speed_mul():
		_start_smash(to_p)
		return
	if _t <= 0.0:
		_choose_attack(to_p)


func _start_ranged(to_p: Vector2) -> void:
	if phase >= 2 and (_last_attack == S.CHARGE or randf() < 0.5):
		_start_leap()
	else:
		_start_charge_windup(to_p)


func _choose_attack(to_p: Vector2) -> void:
	var options: Array = [S.CHARGE, S.CHARGE]
	if phase >= 2:
		options += [S.LEAP_UP, S.LEAP_UP]
	if to_p.length() < 90.0:
		options.append(S.SMASH)
	# never the same attack three times in a row
	if _repeat >= 1 and options.size() > 1:
		options = options.filter(func(o): return o != _last_attack)
	var pick: S = options.pick_random()
	match pick:
		S.CHARGE: _start_charge_windup(to_p)
		S.LEAP_UP: _start_leap()
		_: _start_smash(to_p)


func _note_attack(a: S) -> void:
	_since_ranged = _since_ranged + 1 if a == S.SMASH else 0
	_repeat = _repeat + 1 if a == _last_attack else 0
	_last_attack = a


# ------------------------------------------------------------------ club smash

func _start_smash(to_p: Vector2) -> void:
	_note_attack(S.SMASH)
	_smashes_left = 2 if phase >= 2 else 1
	_begin_swing(to_p)


func _begin_swing(to_p: Vector2) -> void:
	state = S.SMASH
	_face(to_p)
	_impacted = false
	velocity = Vector2.ZERO
	var windup := 0.72 if phase == 1 else 0.55
	if _smashes_left == 1 and phase >= 2:
		windup = randf_range(0.45, 0.85)   # the follow-up swing: read the club, not the rhythm
	_play(&"attack", true)
	Audio.sfx(&"boss_grunt", 0.9)
	smash_box.unblockable = false
	super.windup(false, windup)
	sprite.speed_scale = 6.0 / (windup * 20.0)   # frames 0-5 are the wind-up (20 fps sheet)
	telegraph.show_circle(_impact_point(), smash_radius, windup)
	_t = 99.0


func _impact_point() -> Vector2:
	return global_position + _dir4 * smash_reach + Vector2(0, -2)


func _on_frame() -> void:
	if state == S.SMASH and not _impacted and sprite.animation.begins_with("attack") and sprite.frame >= 6:
		_smash_impact()


func _smash_impact() -> void:
	_impacted = true
	end_windup()
	sprite.speed_scale = 1.0
	telegraph.clear()
	var at := _impact_point()
	_pulse_hitbox(at - global_position, smash_radius, smash_damage, 230.0)
	_fx(&"dirt-explosion", at + Vector2(0, 4), 0.0)
	Audio.sfx(&"boss_smash")
	_shake(4.0, 0.22)
	_smashes_left -= 1
	_t = 0.55 if _smashes_left <= 0 else 0.2


func _state_smash() -> void:
	velocity = Vector2.ZERO
	if not _impacted or _t > 0.0:
		return
	if _smashes_left > 0:
		var p := player()
		_begin_swing(p.global_position - global_position if p else _dir4)
	else:
		_to_chase()


## Turns on SmashBox for a few frames at `offset` (relative to his feet).
func _pulse_hitbox(offset: Vector2, radius: float, dmg: int, knock: float) -> void:
	(smash_shape.shape as CircleShape2D).radius = radius
	smash_box.position = offset
	smash_box.damage = dmg
	smash_box.knockback = knock
	smash_box._hit.clear()
	smash_box.active = true
	await get_tree().create_timer(0.12, false).timeout
	if is_instance_valid(smash_box):
		smash_box.active = false


# ------------------------------------------------------------------ charge

func _start_charge_windup(to_p: Vector2) -> void:
	_note_attack(S.CHARGE)
	state = S.CHARGE_WINDUP
	_lane = to_p.normalized() if to_p.length() > 1.0 else _dir4
	_face(_lane)
	velocity = Vector2.ZERO
	_t = 0.85 if phase == 1 else 0.7
	_play(&"walk")
	sprite.speed_scale = 2.4   # stamping his feet
	super.windup(true, _t)
	telegraph.show_line(global_position + Vector2(0, -6), _lane, 200.0, 26.0, _t)
	_fx(&"exclamation", global_position + Vector2(0, -66), 0.0)
	Audio.sfx(&"alert")


func _state_charge_windup() -> void:
	velocity = Vector2.ZERO
	# keep aiming during the first half of the wind-up, then commit
	var p := player()
	if p and _t > 0.35:
		_lane = (p.global_position - global_position).normalized()
		_face(_lane)
		telegraph.dir = _lane
	sprite.position.x = roundf(sin(_t * 60.0))
	if _t <= 0.0:
		sprite.position.x = 0.0
		telegraph.clear()
		state = S.CHARGE
		_t = 1.4
		strike(true, charge_damage, 260.0)
		sprite.speed_scale = 2.0
		_fx(&"dirt-explosion", global_position, 0.0)
		Audio.sfx(&"boss_grunt", 1.15)


func _state_charge() -> void:
	velocity = _lane * charge_speed * (1.0 if phase == 1 else 1.15)
	Audio.sfx(&"boss_step")
	if fmod(_t, 0.06) < 0.017:
		var vfx := get_node_or_null(^"/root/VFX")
		if vfx and vfx.has_method(&"afterimage"):
			vfx.afterimage(sprite, Color(0.9, 0.5, 0.3, 0.5), 0.2)
	if _t <= 0.0:   # ran out of steam without hitting anything
		state = S.RECOVER
		_t = 0.45
		velocity = Vector2.ZERO
		sprite.speed_scale = 1.0
		strike(false)
		contact.unblockable = false
		_play(&"idle")


func _crash() -> void:
	velocity = Vector2.ZERO
	strike(false)
	contact.unblockable = false
	sprite.speed_scale = 1.0
	_fx(&"dirt-explosion", global_position + _lane * 14.0, 0.0)
	_fx(&"blunt-hit", global_position + _lane * 14.0 + Vector2(0, -20), _lane.angle())
	Audio.sfx(&"boss_crash")
	_shake(6.0, 0.35)
	# bounce back a little and sit there dazed
	position -= _lane * 4.0
	state = S.STUNNED
	_t = 2.2 if phase == 1 else 1.6
	_play(&"idle")
	sprite.pause()
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		_stun_fx = vfx.attach(&"stunned", self, Vector2(0, -60))


func _end_stun() -> void:
	if is_instance_valid(_stun_fx):
		_stun_fx.queue_free()
	_stun_fx = null
	sprite.play()


# ------------------------------------------------------------------ leap slam

func _start_leap() -> void:
	_note_attack(S.LEAP_UP)
	state = S.LEAP_UP
	velocity = Vector2.ZERO
	_t = 0.35
	_play(&"attack", true)
	sprite.pause()
	sprite.frame = 1
	_fx(&"exclamation", global_position + Vector2(0, -66), 0.0)
	Audio.sfx(&"alert")


func _state_leap_up() -> void:
	velocity = Vector2.ZERO
	if _t > 0.0:
		sprite.position.y = _sprite_base_y() + 2.0   # crouch
		return
	state = S.LEAP_AIR
	_t = 1.25
	_slam_warned = false
	strike(false)
	_fx(&"dirt-explosion", global_position, 0.0)
	Audio.sfx(&"boss_leap")
	var tw := create_tween()
	tw.tween_property(self, "_air_height", 230.0, 0.3).set_ease(Tween.EASE_IN)
	telegraph.show_circle(global_position, 30.0, 1.25)


func _state_leap_air(_delta: float) -> void:
	_apply_air()
	var p := player()
	# the shadow hunts Kiana, then stops for a beat before he drops
	if p and _t > 0.4:
		var to_p := p.global_position - global_position
		velocity = to_p.normalized() * minf(115.0, to_p.length() * 8.0)
	else:
		velocity = Vector2.ZERO
	telegraph.global_position = global_position
	if not _slam_warned and _t <= 0.5:
		_slam_warned = true
		super.windup(true, 0.5)      # red: the landing cannot be blocked
		smash_box.unblockable = true
	if _t <= 0.0:
		state = S.LEAP_DOWN
		_t = 0.16
		var tw := create_tween()
		tw.tween_property(self, "_air_height", 0.0, 0.16).set_ease(Tween.EASE_IN)


func _state_leap_down() -> void:
	velocity = Vector2.ZERO
	_apply_air()
	if _t > 0.0:
		return
	_air_height = 0.0
	_apply_air()
	telegraph.clear()
	_pulse_hitbox(Vector2(0, -4), 30.0, slam_damage, 260.0)
	_fx(&"dirt-explosion", global_position + Vector2(0, 4), 0.0)
	Audio.sfx(&"boss_smash", 0.85)
	_shake(7.0, 0.4)
	_throw_rocks()
	sprite.play()
	state = S.RECOVER
	_t = 0.8


func _apply_air() -> void:
	sprite.position.y = _sprite_base_y() - _air_height
	var s := clampf(1.0 - _air_height / 300.0, 0.45, 1.0)
	shadow.scale = Vector2(s, s)


func _throw_rocks() -> void:
	var n := 8
	var off := (PI / n) if _rock_turn else 0.0
	_rock_turn = not _rock_turn
	# The ring always has a gap: no rock is thrown straight at Kiana.
	var p := player()
	var aim := (p.global_position - global_position).angle() if p else 0.0
	for i in n:
		var a := off + TAU * i / n
		if absf(angle_difference(a, aim)) < PI / n:
			continue
		var v := Vector2.from_angle(a)
		var r := BossRock.create(global_position + v * 18.0, v * ROCK_SPEED, rock_damage)
		get_parent().add_child(r)


func _sprite_base_y() -> float:
	return -38.0


# ------------------------------------------------------------------ damage & phases

func _arena_bonus() -> int:
	return 1 if state == S.STUNNED else 0


func _on_hurt(hb: Hitbox) -> void:
	if state in [S.DORMANT, S.DYING, S.ROAR, S.LEAP_AIR, S.LEAP_DOWN]:
		return
	var dmg := _spell_damage(hb, 0.5)
	if is_instance_valid(hb.source) and hb.source.is_in_group(&"player"):
		GameState.gain_mana(1.0)
	if frozen:
		smash_box.active = false
	if state == S.STUNNED and not get_tree().has_group(&"element_arena"):
		dmg += 1   # a dazed chief takes a little more
	hp = maxi(hp - dmg, 0)
	health_changed.emit(hp, max_hp)
	var away := hb.knock_dir(global_position)
	_flash()
	Audio.sfx(&"hit_heavy" if hb.damage >= 4 else &"hit")
	if hp > 0 and randf() < 0.35:
		Audio.sfx(&"boss_grunt", 1.1)
	_fx(&"hit-spark", global_position + Vector2(0, -22) - away * 10.0, away.angle() + PI)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx and vfx.has_method(&"hitstop"):
		vfx.hitstop(0.12 if hp <= 0 else (0.09 if hb.damage >= 4 else 0.05))
	if hp <= 0:
		_clear_elements()
		_start_dying()
	elif not frozen and phase == 1 and hp <= max_hp / 2:
		_enter_phase_two()


## Kiana parried the club: he reels, open for 1.2 s.
func parried(_by: Node2D) -> void:
	if state != S.SMASH:
		return
	end_windup()
	telegraph.clear()
	smash_box.active = false
	_smashes_left = 0
	state = S.STUNNED
	_t = 1.2
	velocity = Vector2.ZERO
	_play(&"idle")
	sprite.pause()
	if not is_instance_valid(_stun_fx):
		_stun_fx = VFX.attach(&"stunned", self, Vector2(0, -60))
	Audio.sfx(&"boss_grunt", 1.25)


func _enter_phase_two() -> void:
	phase = 2
	_end_stun()
	telegraph.clear()
	smash_box.active = false
	state = S.ROAR
	_t = 1.3
	velocity = Vector2.ZERO
	_face(Vector2.DOWN)
	_play(&"attack", true)
	sprite.speed_scale = 0.5
	_fx(&"exclamation", global_position + Vector2(0, -66), 0.0)
	Audio.sfx(&"boss_roar", 0.92)
	_shake(5.0, 0.8)
	var tw := create_tween()
	tw.tween_property(sprite, "self_modulate", Color(1.35, 0.72, 0.66), 0.5)
	phase_changed.emit(2)


func _start_dying() -> void:
	state = S.DYING
	_end_stun()
	telegraph.clear()
	velocity = Vector2.ZERO
	smash_box.active = false
	contact.active = false
	_air_height = 0.0
	_apply_air()
	_face(Vector2.DOWN)
	_play(&"idle")
	sprite.pause()
	Audio.sfx(&"boss_defeat")
	var vfx := get_node_or_null(^"/root/VFX")
	for i in 9:
		await get_tree().create_timer(0.17, false).timeout
		if not is_inside_tree():
			return
		sprite.position.x = (2.0 if i % 2 == 0 else -2.0)
		if vfx:
			vfx.flash(sprite, Color(1, 0.9, 0.7), 0.1)
		_fx(&"small-explosion", global_position + Vector2(randf_range(-18, 18), randf_range(-40, 0)), 0.0)
		Audio.sfx(&"explosion_small")
		_shake(3.0, 0.15)
	_fx(&"small-explosion", global_position + Vector2(0, -16), 0.0)
	_fx(&"dirt-explosion", global_position, 0.0)
	Audio.sfx(&"explosion")
	_shake(8.0, 0.5)
	var tw := create_tween()
	tw.tween_property(sprite, "modulate:a", 0.0, 0.35)
	tw.parallel().tween_property(shadow, "modulate:a", 0.0, 0.35)
	await tw.finished
	defeated.emit()
	died.emit(self)
	queue_free()


# ------------------------------------------------------------------ helpers

func _face(v: Vector2) -> void:
	if v.length() < 0.01:
		return
	if absf(v.x) >= absf(v.y):
		_dir4 = Vector2.RIGHT if v.x > 0.0 else Vector2.LEFT
	else:
		_dir4 = Vector2.DOWN if v.y > 0.0 else Vector2.UP


func _dir_name() -> String:
	if _dir4 == Vector2.RIGHT:
		return "east"
	if _dir4 == Vector2.LEFT:
		return "west"
	return "north" if _dir4 == Vector2.UP else "south"


func _play(action: StringName, restart := false) -> void:
	var anim := StringName("%s_%s" % [action, _dir_name()])
	if not sprite.sprite_frames.has_animation(anim):
		anim = StringName("idle_" + _dir_name())
	if restart or sprite.animation != anim:
		sprite.play(anim)
		if restart:
			sprite.frame = 0
	if action != &"attack" and state != S.CHARGE_WINDUP and state != S.CHARGE:
		sprite.speed_scale = _speed_mul()


func _shake(strength: float, time: float) -> void:
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.shake(strength, time)
