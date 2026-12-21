class_name SandScorpion
extends Enemy
## Skarrak, the Sunscar Stinger: boss of the Sunscar Temple.
##
## Its sandstone armour turns every blade, arrow and bomb. The way in is the
## Sunhook: after a tail strike the glowing stinger is buried in the floor for a
## moment. Hook Skarrak then and it is yanked onto its back, belly up, open to
## the sword. Every attack shows a red BossTelegraph on the floor first.
##   Claw snap   - Kiana close in front: the pincers snap shut (red circle).
##   Tail strike - the stinger comes down on the circle in front of its claws,
##                 then sticks there for STUCK_TIME (the opening).
##   Burrow      - (phase 2) dives under the sand, a moving mound hunts Kiana, then
##                 it bursts out (red circle) and throws a ring of sand clods.
## At half health it hisses into phase 2 (faster, burrows) and BossArena sends scarabs.
##
## Combat contract (STUDIO.md "Combat"): its body never hurts on its own. The claw
## snap flashes white: block it, or parry it to throw Skarrak onto its back. The tail
## strike and the eruption flash red: dodge them.
## The art is one 3/4 view facing south-west; it mirrors to face east.

signal health_changed(hp: int, max_hp: int)
signal phase_changed(phase: int)
signal defeated

enum S { DORMANT, CHASE, SNAP, STING, STUCK, FLIPPED, RIGHTING, BURROW_DOWN, UNDER, ERUPT, ROAR, DYING }

const STUCK_TIME := 1.7
const FLIP_TIME := 2.6
const CLOD_SPEED := 110.0

@export var display_name: String = "Skarrak, the Sunscar Stinger"
@export var walk_speed: float = 38.0
@export var snap_damage: int = 2
@export var sting_damage: int = 3
@export var erupt_damage: int = 2
@export var clod_damage: int = 1

var state: S = S.DORMANT
var phase := 1
var _t := 0.0
var _face_right := false
var _stings := 0
var _air_height := 0.0      # BossArena drops it in from above
var _hit_done := false
var _hint_shown := false
var _mound_fx := 0.0
var telegraph: BossTelegraph
var _strike := Vector2.ZERO

@onready var attack_box: Hitbox = $AttackBox
@onready var attack_shape: CollisionShape2D = $AttackBox/Shape
@onready var body_shape: CollisionShape2D = $Body
@onready var shadow: Node2D = $Shadow

const SPRITE_Y := -14.0


func _ready() -> void:
	super()
	auto_flip = false
	heart_drop_chance = 0.0
	glimmer_drop_chance = 0.0
	arrow_drop_chance = 0.0
	knockback_resist = 1.0
	hurtbox.invulnerable_time = 0.2
	attack_shape.shape = attack_shape.shape.duplicate()
	attack_box.source = self
	attack_box.active = false
	contact.active = false
	telegraph = BossTelegraph.new()
	telegraph.visible = false
	add_child(telegraph)
	telegraph.top_level = true
	_play(&"walk")


func is_alive() -> bool:
	return state != S.DYING and hp > 0


func awaken() -> void:
	contact.active = false
	_to_chase(0.8)


func set_room_active(on: bool) -> void:
	super(on)
	set_process(on)


func reset_enemy() -> void:
	_clear_elements()


# ------------------------------------------------------------------ loop

func _physics_process(delta: float) -> void:
	if _tick_elements(delta):
		if hp > 0 and not frozen and phase == 1 and hp <= max_hp / 2:
			_enter_phase_two()
		return
	_t -= delta
	match state:
		S.DORMANT, S.DYING, S.ROAR:
			velocity = Vector2.ZERO
			if state == S.ROAR and _t <= 0.0:
				_to_chase()
		S.CHASE: _state_chase(delta)
		S.SNAP: _state_snap()
		S.STING: _state_sting()
		S.STUCK:
			velocity = Vector2.ZERO
			# the buried stinger pulses so it reads as the opening
			sprite.self_modulate = _base_tint().lerp(Color(1.6, 1.3, 0.8), 0.5 + 0.5 * sin(_t * 18.0))
			if _t <= 0.0:
				sprite.self_modulate = _base_tint()
				_to_chase(0.5)
		S.FLIPPED:
			velocity = Vector2.ZERO
			sprite.position.x = sin(_t * 40.0) * 1.0
			if _t <= 0.0:
				_right_itself()
		S.RIGHTING:
			velocity = Vector2.ZERO
			if _t <= 0.0:
				_to_chase(0.4)
		S.BURROW_DOWN:
			velocity = Vector2.ZERO
			if _t <= 0.0:
				_go_under()
		S.UNDER: _state_under(delta)
		S.ERUPT:
			velocity = Vector2.ZERO
			if _t <= 0.0 and not _hit_done:
				_erupt()
	move_and_slide()


func _base_tint() -> Color:
	return Color.WHITE if phase == 1 else Color(1.25, 0.85, 0.75)


func _speed_mul() -> float:
	return 1.0 if phase == 1 else 1.35


# ------------------------------------------------------------------ chase / choose

func _to_chase(time := -1.0) -> void:
	state = S.CHASE
	_t = time if time >= 0.0 else randf_range(0.6, 1.1) / _speed_mul()
	attack_box.active = false
	telegraph.clear()
	sprite.self_modulate = _base_tint()
	sprite.position.x = 0.0
	_play(&"walk")


func _strike_point() -> Vector2:
	return global_position + Vector2(26.0 if _face_right else -26.0, 20.0)


func _state_chase(_delta: float) -> void:
	if ai_frozen:   # arena tool: an attack under way finishes, the next one waits
		velocity = Vector2.ZERO
		return
	var p := player()
	if p == null:
		velocity = Vector2.ZERO
		return
	var to := p.global_position - global_position
	if absf(to.x) > 8.0:
		_set_facing(to.x > 0.0)
	# try to bring Kiana onto the strike point in front of the claws
	var want := p.global_position - (_strike_point() - global_position)
	var mv := want - global_position
	velocity = mv.normalized() * walk_speed * _speed_mul() if mv.length() > 6.0 else Vector2.ZERO
	if _t > 0.0:
		return
	var d_strike := p.global_position.distance_to(_strike_point())
	if phase == 2 and _stings >= 2 and randf() < 0.5:
		_stings = 0
		_start_burrow()
	elif d_strike < 34.0 and randf() < 0.35:
		_start_snap()
	elif d_strike < 70.0:
		_start_sting()
	elif phase == 2 and randf() < 0.3:
		_start_burrow()
	else:
		_t = 0.3


func _set_facing(right: bool) -> void:
	_face_right = right
	sprite.flip_h = right


# ------------------------------------------------------------------ claw snap

func _start_snap() -> void:
	state = S.SNAP
	_t = 0.55 / _speed_mul()
	velocity = Vector2.ZERO
	_hit_done = false
	var pt := global_position + Vector2(20.0 if _face_right else -20.0, 14.0)
	telegraph.show_circle(pt, 22.0, _t)
	_play(&"walk")
	sprite.speed_scale = 2.5
	attack_box.unblockable = false
	windup(false, _t, &"scarab_rattle")


func _state_snap() -> void:
	velocity = Vector2.ZERO
	if _t <= 0.0 and not _hit_done:
		_hit_done = true
		telegraph.clear()
		sprite.speed_scale = 1.0
		_pulse(Vector2(20.0 if _face_right else -20.0, 14.0), 22.0, snap_damage, 220.0)
		Audio.sfx(&"sword_clang", 0.7)
		_shake(2.0, 0.15)
	if _t <= -0.25:
		attack_box.active = false
		_to_chase()


# ------------------------------------------------------------------ tail strike

func _start_sting() -> void:
	state = S.STING
	_t = 0.85 / _speed_mul()
	velocity = Vector2.ZERO
	_hit_done = false
	_strike = _strike_point()
	telegraph.show_circle(_strike, 20.0, _t)
	attack_box.unblockable = true
	windup(true, _t)
	_play(&"sting", true)
	sprite.speed_scale = 0.85 * _speed_mul()
	Audio.sfx(&"scorpion_hiss", 1.2, -4.0)


func _state_sting() -> void:
	velocity = Vector2.ZERO
	if _t <= 0.0 and not _hit_done:
		_hit_done = true
		telegraph.clear()
		_pulse(_strike - global_position, 20.0, sting_damage, 240.0)
		_fx(&"dirt-explosion", _strike, 0.0)
		Audio.sfx(&"boss_smash", 1.2)
		_shake(4.0, 0.25)
		_stings += 1
		# the stinger is stuck in the floor: the opening
		state = S.STUCK
		_t = STUCK_TIME
		sprite.pause()
		sprite.frame = mini(6, sprite.sprite_frames.get_frame_count(sprite.animation) - 1)
		if not _hint_shown:
			_hint_shown = true
			_toast("Stinger stuck! Use the hook!")


# ------------------------------------------------------------------ flipped (the Sunhook)

func hook_hit(hook: Node) -> int:
	if state == S.STUCK:
		_flip_over((hook as Node2D).global_position)
		return SunHook.STUN
	if state == S.FLIPPED:
		return SunHook.STUN
	_clang_fx((hook as Node2D).global_position)
	return SunHook.CLANK


## Kiana parried the claws: Skarrak is thrown onto its back.
func parried(by: Node2D) -> void:
	if state != S.SNAP:
		return
	end_windup()
	_flip_over(by.global_position if by else global_position)


func _flip_over(from: Vector2) -> void:
	state = S.FLIPPED
	_t = FLIP_TIME
	telegraph.clear()
	attack_box.active = false
	contact.active = false
	sprite.self_modulate = _base_tint()
	_play(&"flipped", true)
	Audio.sfx(&"scarab_flip", 0.6)
	Audio.sfx(&"boss_grunt", 1.3)
	_shake(5.0, 0.3)
	_fx(&"dirt-explosion", global_position, 0.0)
	# yanked a little toward Kiana as it goes over
	var pull := (from - global_position)
	pull.y = 0.0
	var tw := create_tween()
	tw.tween_property(sprite, "position:y", SPRITE_Y - 16.0, 0.14).set_ease(Tween.EASE_OUT)
	tw.tween_property(sprite, "position:y", SPRITE_Y, 0.16).set_ease(Tween.EASE_IN)
	if pull.length() > 1.0:
		var target := global_position + pull.normalized() * 10.0
		var tw2 := create_tween()
		tw2.tween_method(func(v: Vector2): move_and_collide(v - global_position), global_position, target, 0.25)


func _right_itself() -> void:
	state = S.RIGHTING
	_t = 0.45
	sprite.position.x = 0.0
	_play(&"walk")
	Audio.sfx(&"scorpion_hiss", 1.0, -3.0)
	var tw := create_tween()
	tw.tween_property(sprite, "position:y", SPRITE_Y - 12.0, 0.15)
	tw.tween_property(sprite, "position:y", SPRITE_Y, 0.15)


# ------------------------------------------------------------------ burrow (phase 2)

func _start_burrow() -> void:
	state = S.BURROW_DOWN
	_t = 0.6
	velocity = Vector2.ZERO
	contact.active = false
	Audio.sfx(&"burrow")
	_fx(&"dirt-explosion", global_position, 0.0)
	var tw := create_tween()
	tw.tween_property(sprite, "modulate:a", 0.0, 0.5)
	tw.parallel().tween_property(sprite, "position:y", SPRITE_Y + 14.0, 0.5)


func _go_under() -> void:
	state = S.UNDER
	_t = 2.2
	hurtbox.set_deferred(&"monitoring", false)
	body_shape.set_deferred(&"disabled", true)
	shadow.visible = false
	_mound_fx = 0.0


func _state_under(delta: float) -> void:
	var p := player()
	if p:
		var to := p.global_position - global_position
		velocity = to.normalized() * 95.0 if to.length() > 4.0 else Vector2.ZERO
	_mound_fx -= delta
	if _mound_fx <= 0.0:
		_mound_fx = 0.12
		_fx(&"dirt-explosion", global_position + Vector2(randf_range(-6, 6), 0), 0.0)
		Audio.sfx(&"sand_sink", 0.7, -6.0)
	if _t <= 0.0:
		state = S.ERUPT
		_t = 0.6
		_hit_done = false
		velocity = Vector2.ZERO
		telegraph.show_circle(global_position, 30.0, _t)
		attack_box.unblockable = true
		Audio.sfx(&"danger")


func _erupt() -> void:
	_hit_done = true
	telegraph.clear()
	body_shape.set_deferred(&"disabled", false)
	hurtbox.set_deferred(&"monitoring", true)
	shadow.visible = true
	sprite.modulate.a = 1.0
	sprite.position.y = SPRITE_Y
	_play(&"walk")
	_pulse(Vector2.ZERO, 30.0, erupt_damage, 260.0)
	_fx(&"dirt-explosion", global_position, 0.0)
	_fx(&"small-explosion", global_position + Vector2(0, -6), 0.0)
	Audio.sfx(&"boss_smash")
	_shake(6.0, 0.4)
	for i in 8:
		var v := Vector2.from_angle(TAU * i / 8.0 + PI / 8.0)
		get_parent().add_child(BossRock.create(global_position + v * 20.0, v * CLOD_SPEED, clod_damage))
	await get_tree().create_timer(0.15, false).timeout
	attack_box.active = false
	_to_chase(0.7)


# ------------------------------------------------------------------ damage

func _on_hurt(hb: Hitbox) -> void:
	if state in [S.DORMANT, S.DYING, S.ROAR, S.UNDER, S.BURROW_DOWN]:
		return
	if state != S.FLIPPED:
		# armour: blades, arrows and bombs glance off
		if hb.has_method(&"blocked"):
			hb.blocked(self)
		_clang_fx(hb.source.global_position if is_instance_valid(hb.source) else hb.global_position)
		return
	if is_instance_valid(hb.source) and hb.source.is_in_group(&"player"):
		GameState.gain_mana(1.0)
	hp = maxi(hp - _spell_damage(hb, 0.5), 0)
	health_changed.emit(hp, max_hp)
	var away := hb.knock_dir(global_position)
	_flash()
	Audio.sfx(&"hit_heavy" if hb.damage >= 4 else &"hit")
	if hp > 0 and randf() < 0.3:
		Audio.sfx(&"boss_grunt", 1.2)
	_fx(&"hit-spark", global_position + Vector2(0, -12) - away * 12.0, away.angle() + PI)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx and vfx.has_method(&"hitstop"):
		vfx.hitstop(0.12 if hp <= 0 else (0.09 if hb.damage >= 4 else 0.05))
	if hp <= 0:
		_clear_elements()
		_start_dying()
	elif not frozen and phase == 1 and hp <= max_hp / 2:
		_enter_phase_two()


var _clang_cd := 0.0


func _clang_fx(from: Vector2) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if now - _clang_cd < 0.15:
		return
	_clang_cd = now
	Audio.sfx(&"sword_clang", 0.8)
	var away := (global_position - from).normalized()
	_fx(&"hit-spark", global_position + Vector2(0, -12) - away * 16.0, away.angle() + PI)


func _enter_phase_two() -> void:
	phase = 2
	state = S.ROAR
	_t = 1.4
	telegraph.clear()
	attack_box.active = false
	velocity = Vector2.ZERO
	sprite.position = Vector2(0, SPRITE_Y)
	_play(&"sting", true)
	sprite.speed_scale = 0.5
	_fx(&"exclamation", global_position + Vector2(0, -60), 0.0)
	Audio.sfx(&"scorpion_hiss", 0.8)
	Audio.sfx(&"boss_roar", 1.2)
	_shake(5.0, 0.8)
	contact.active = true
	var tw := create_tween()
	tw.tween_property(sprite, "self_modulate", _base_tint(), 0.5)
	phase_changed.emit(2)


func _start_dying() -> void:
	state = S.DYING
	telegraph.clear()
	velocity = Vector2.ZERO
	attack_box.active = false
	contact.active = false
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
		_fx(&"small-explosion", global_position + Vector2(randf_range(-26, 26), randf_range(-34, 4)), 0.0)
		Audio.sfx(&"explosion_small")
		_shake(3.0, 0.15)
	_fx(&"small-explosion", global_position + Vector2(0, -12), 0.0)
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

func _pulse(offset: Vector2, radius: float, dmg: int, knock: float) -> void:
	(attack_shape.shape as CircleShape2D).radius = radius
	attack_shape.position = offset
	attack_box.damage = dmg
	attack_box.knockback = knock
	attack_box._hit.clear()
	attack_box.active = true
	await get_tree().create_timer(0.1, false).timeout
	if is_instance_valid(attack_box):
		attack_box.active = false


## BossArena's drop-in intro.
func _apply_air() -> void:
	sprite.position.y = SPRITE_Y - _air_height
	var s := clampf(1.0 - _air_height / 300.0, 0.45, 1.0)
	shadow.scale = Vector2(s, s)


func _play(action: StringName, restart := false) -> void:
	var anim := StringName("%s_south_west" % action)
	if not sprite.sprite_frames.has_animation(anim):
		anim = &"walk_south_west"
	if action == &"attack":
		anim = &"sting_south_west"
	if restart or sprite.animation != anim:
		sprite.play(anim)
		if restart:
			sprite.frame = 0
	sprite.speed_scale = _speed_mul()


func _toast(text: String) -> void:
	var hud := get_tree().get_first_node_in_group(&"hud")
	if hud and hud.has_method(&"toast"):
		hud.toast(text)


func _shake(strength: float, time: float) -> void:
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.shake(strength, time)
