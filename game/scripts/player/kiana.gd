class_name Kiana
extends CharacterBody2D
## Kiana, the player. Top-down 8-way movement, a three-hit sword combo with fixed
## startup and recovery, a charged spin, a dodge roll with i-frames, the Leaf Shield
## with perfect parry, input buffering, block pushing and interaction.
## Frame data and the combat contract: STUDIO.md "Combat".
##
## Animation contract (see STUDIO.md): $Sprite.sprite_frames has animations named
## "<action>_<direction>", e.g. "walk_east", "attack_north", with direction one of
## south, south_east, east, north_east, north, north_west, west, south_west.
## Missing ones fall back to the nearest direction, then to "idle_<dir>".

signal attacked(kind: StringName)

enum State { MOVE, ATTACK, CHARGE_SPIN, DASH, HURT, DEAD, LOCKED, PUSH, SHIELD, BOW, HOOK, CAST }

const DIRS := [&"east", &"south_east", &"south", &"south_west", &"west", &"north_west", &"north", &"north_east"]

@export var speed: float = 92.0
## Holding `run` (Shift / B after dodging / the touch run toggle) multiplies walking speed by this.
@export var run_multiplier: float = 1.6
@export var dash_speed: float = 250.0
@export var spin_charge_time: float = 0.55
@export var hurt_time: float = 0.3
@export var invuln_after_hit: float = 0.6

var state: State = State.MOVE:
	set(next):
		if state == State.ATTACK and next != State.ATTACK:
			_clear_blade()
		if state == State.CHARGE_SPIN and next != state:
			_end_charge()
		if next != State.MOVE and next != State.CAST:
			_pose_left = 0.0
		state = next
var facing: Vector2 = Vector2.DOWN        ## last 8-way movement direction (normalized)
var facing4: Vector2 = Vector2.DOWN       ## cardinal facing for shields and probes
var _t: float = 0.0
var _charge: float = 0.0
var _push_t: float = 0.0
var _knock: Vector2 = Vector2.ZERO
var _ghost_t: float = 0.0
var _anim_time: float = 0.0
var running := false                      ## true while Kiana is actually running (moving + run held)
var _dust_t: float = 0.0
var magic := preload("res://scripts/player/guardian_magic.gd").new()
## Element magic is the default in all areas. Guardian magic is retained for legacy tests.
var elements := ElementMagic.new()
const Arsenal := preload("res://scripts/player/conjured_arsenal.gd")
var arsenal: Arsenal

@onready var sprite: AnimatedSprite2D = $Sprite
@onready var hurtbox: Hurtbox = $Hurtbox
@onready var interact_probe: Area2D = $InteractProbe


const MAGIC_DIRS := ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]
const MAGIC_POSES := preload("res://assets/characters/kiana/directional/magic_poses.tres")


func _ready() -> void:
	# Keep the normal animation library intact for other actors and regular strikes.
	var library := sprite.sprite_frames.duplicate() as SpriteFrames
	for clip in MAGIC_POSES.get_animation_names():
		var action := String(clip).trim_prefix("magic_").rsplit("_", true, 1)
		var dest := clip
		if action[0].begins_with("cast_") or action[0] == "imbue_sword":
			dest = StringName(action[0] + "_" + DIRS[MAGIC_DIRS.find(action[1])])
		if library.has_animation(dest):
			library.remove_animation(dest)
		library.add_animation(dest)
		library.set_animation_speed(dest, MAGIC_POSES.get_animation_speed(clip))
		library.set_animation_loop(dest, MAGIC_POSES.get_animation_loop(clip))
		for i in MAGIC_POSES.get_frame_count(clip):
			library.add_frame(dest, MAGIC_POSES.get_frame_texture(clip, i), MAGIC_POSES.get_frame_duration(clip, i))
	if GameMode.is_arena():
		arsenal = Arsenal.new()
		add_child(arsenal)
		preload("res://scripts/player/arena_hero.gd").install(sprite, library, DIRS, MAGIC_DIRS)
	else:
		preload("res://scripts/player/kiana_equipment.gd").apply(library)
		preload("res://scripts/player/weapon_poses.gd").install(library, MAGIC_POSES, DIRS, MAGIC_DIRS)
		sprite.sprite_frames = library
	sprite.frame_changed.connect(_refresh_edge)
	add_child(magic)
	add_child(elements)
	add_to_group(&"player")
	hurtbox.hurt.connect(_on_hurt)
	hurtbox.evaded.connect(_on_evaded)
	GameState.player_died.connect(_on_died)
	_play(&"idle")


func lock(locked: bool) -> void:
	magic.cancel()
	magic.stop_breath()
	elements.cancel()
	elements.stop_spray()
	## Cutscenes, room transitions and dialogue lock the player.
	if state == State.DEAD:
		return
	if not locked and ItemGet.is_active():
		return   # ItemGet unlocks her itself once she has lowered the item
	state = State.LOCKED if locked else State.MOVE
	velocity = Vector2.ZERO
	_play(&"idle")


func _physics_process(delta: float) -> void:
	_grace = maxf(_grace - delta, 0.0)
	_anim_time += delta
	_pose_left = maxf(_pose_left - delta, 0.0)
	_tick_combat(delta)
	if arsenal:
		arsenal.tick(delta)
	match state:
		State.MOVE: _state_move(delta)
		State.ATTACK:
			if arsenal: arsenal.step(delta)
			else: _state_attack(delta)
		State.CHARGE_SPIN:
			if arsenal: arsenal.step(delta)
			else: _state_charge(delta)
		State.DASH: _state_dash(delta)
		State.HURT: _state_hurt(delta)
		State.PUSH: _state_push(delta)
		State.SHIELD: _state_shield(delta)
		State.BOW: _state_bow(delta)
		State.HOOK: _state_hook(delta)
		State.CAST: _state_cast(delta)
		_: velocity = Vector2.ZERO
	# i-frame flicker
	sprite.visible = not (hurtbox.is_invulnerable() and state != State.DASH and fmod(_anim_time, 0.1) < 0.05)


func _input_dir() -> Vector2:
	return Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")


func _state_move(delta: float) -> void:
	var dir := _input_dir()
	if magic.breathing():
		if _buffered(&"dash"):
			magic.stop_breath()
			_take(&"dash")
			_start_dash(dir)
			return
		if _buffered(&"attack"):
			magic.stop_breath()
			_take(&"attack")
			_start_attack()
			return
		if GameState.equipped_item == &"bow" and Input.is_action_just_pressed(&"use_item"):
			if GameState.item_count(&"arrows") > 0:
				magic.stop_breath()
			_start_bow()
			return
		velocity = _strafe_velocity(dir)
		move_and_slide()
		_play(&"walk" if dir.length() > 0.1 else &"idle")
		return
	if elements.spraying() and _buffered(&"dash"):
		elements.stop_spray()   # a dodge cuts the spray short
		_take(&"dash")
		_start_dash(dir)
		return
	if elements.spraying():
		# A spray is held in front of her: strafe slowly, facing locked.
		velocity = _strafe_velocity(dir)
		move_and_slide()
		# Keep the spray locked and move the legs while strafing.
		if arsenal and get_position_delta().length() > 0.01:
			_play(&"walk")
		else:
			_play(_stand_action())
		elements.handle_input()
		return
	if not magic.wheel_open and dir.length() > 0.1:
		# Keep a small margin around the previous sector at analog boundaries.
		if absf(facing.angle_to(dir)) > PI / 8.0 + 0.045:
			facing = _snap8(dir)
		if absf(dir.x) > absf(dir.y) + 0.05:
			facing4 = Vector2(signf(dir.x), 0)
		elif absf(dir.y) > 0.0:
			facing4 = Vector2(0, signf(dir.y))
	var casting_elements := elements.handle_input()
	if ElementMagic.holding and not _was_charging:
		cast_pose(&"cast_raise")
	_was_charging = ElementMagic.holding
	if state != State.MOVE:
		return   # Water + Lightning just zapped her: the stagger owns the sprite
	if not arsenal and not casting_elements and not elements.active() and magic.handle_input(delta, dir):
		velocity = Vector2.ZERO
		running = false
		_play(&"idle")
		return
	if dir.length() > 0.1:
		_pose_left = 0.0   # walking drops a casting pose instead of finishing it late
		# B starts a dodge on press. Only use its held state after the dodge.
		running = GameState.action_pressed(&"run") and not GameState.action_just_pressed(&"dash") \
				and dir.length() > 0.5 and not ElementMagic.holding   # B is Fire while queuing
		var mult := run_multiplier if running else 1.0
		if arsenal:
			mult *= elements.support.speed_scale()
		velocity = dir.normalized() * speed * mult * minf(dir.length() * 1.2, 1.0)
		if arsenal:
			arsenal.locomotion(delta, dir)
			if running:
				_run_dust(delta)
		elif running:
			_play(&"run" if _has_action(&"run") else &"walk")
			sprite.speed_scale = 1.0 if _has_action(&"run") else run_multiplier
			_run_dust(delta)
		else:
			sprite.speed_scale = 1.0
			_play(&"walk")
	else:
		running = false
		sprite.speed_scale = 1.0
		velocity = Vector2.ZERO
		if arsenal:
			arsenal.locomotion(delta, dir)
		else:
			_play(_stand_action())
	move_and_slide()
	if state != State.MOVE or get_real_velocity().length() < 10.0:
		running = false
	_try_push(dir, delta)
	interact_probe.position = facing4 * 14.0 + Vector2(0, -8)
	if casting_elements:
		_buffer.clear()
		return

	if _buffered(&"attack"):
		_take(&"attack")
		_start_attack()
	elif _buffered(&"dash"):
		_take(&"dash")
		_start_dash(dir)
	elif GameState.action_just_pressed(&"interact"):
		_interact()
	elif arsenal:
		return
	elif _wants_shield():
		_start_shield()
	elif InputMap.has_action(&"use_item") and GameState.action_just_pressed(&"use_item"):
		_use_item()


## Small dust puffs behind her feet, one per step while running.
func _run_dust(delta: float) -> void:
	_dust_t -= delta
	if _dust_t > 0.0:
		return
	_dust_t = 0.16
	var side := Vector2(-velocity.y, velocity.x).normalized() * (3.0 if fmod(_anim_time, 0.32) < 0.16 else -3.0)
	_fx(&"run-dust", global_position - velocity.normalized() * 4.0 + side, 0.0)


# --- sword ---------------------------------------------------------------------
# Every swing has the same reach and arc in all eight directions. The hit mask is
# drawn facing east and rotated to the facing, and the effect's own opaque pixels are
# the damage area (EffectHitbox). Timing is in frames at 60 fps (STUDIO.md "Combat").

const F := 1.0 / 60.0
## startup, active, recovery (frames); damage; knockback; lunge speed;
## chain = recovery frame from which the next slash may start (-1: never), dodge =
## the same for a dodge, spell = the same for a linked spell.
const SLASHES := [
	{start = 5, active = 4, rec = 12, dmg = 2, knock = 170.0, lunge = 30.0, chain = 6, dodge = 8, spell = -1},
	{start = 5, active = 4, rec = 14, dmg = 2, knock = 170.0, lunge = 30.0, chain = 6, dodge = 10, spell = 6},
	{start = 9, active = 5, rec = 22, dmg = 4, knock = 260.0, lunge = 80.0, chain = -1, dodge = -1, spell = 12},
]
const SPIN := {start = 4, active = 10, rec = 24, dmg = 4, knock = 320.0}
const COMBO_GRACE := 0.2         ## after a swing ends, a tap still continues the combo
const CHEST := Vector2(0, -14)

## [effect, folder, scale, speed]; the first available entry is used.
const FX_SLASH := [[&"kiana-slash", "res://assets/vfx/kiana/", 1.0, 1.0], [&"sword-slash", "res://assets/vfx/pixelfx/", 0.5, 1.7]]
const FX_SPIN := [[&"spin-hit-kiana", "res://assets/vfx/kiana/", 1.0, 1.0], [&"kiana-spin", "res://assets/vfx/kiana/", 1.0, 1.0], [&"spin-slash", "res://assets/vfx/pixelfx/", 0.75, 1.3]]
const FX_WAVE := [[&"sword-wave", "res://assets/vfx/kiana/", 1.0, 1.0], [&"sword-slash", "res://assets/vfx/pixelfx/", 0.4, 0.9]]
const MAYHEM_WEAPON := preload("res://scripts/items/mayhem_weapon.gd")
const FX_CHARGE := [[&"charge-glow", "res://assets/vfx/kiana/", 1.0, 1.0]]

var combo := 0                   ## 1..3 during a combo
var _grace := 0.0
var _swung := false
var _spinning := false
var _move: Dictionary = {}       ## the SLASHES / SPIN entry being performed
var _charge_fx: Node2D
var _charged := false
var _wave: Node2D
var _blade: EffectHitbox
const STEEL := preload("res://scripts/vfx/sword_steel.gd")


func _clear_blade() -> void:
	if is_instance_valid(_blade):
		_blade.hide()
		_blade.queue_free()
	_blade = null
	queue_redraw()


func _sword_aim() -> Vector2:
	if elements.has_meta(&"lab_aim"):
		return _snap8(elements._aim())
	if elements.imbue_left > 0.0 and elements.active():
		var aim := elements.explicit_aim()
		if aim != Vector2.ZERO:
			return _snap8(aim)
	var stick := _input_dir()
	if stick.length() <= 0.1 or absf(facing.angle_to(stick)) <= PI / 8.0 + 0.045:
		return _snap8(facing)
	return _snap8(stick)


func _refresh_edge() -> void:
	if state == State.ATTACK or state == State.CHARGE_SPIN:
		queue_redraw()


func _draw() -> void:
	if arsenal:
		return
	if state != State.CHARGE_SPIN and state != State.ATTACK:
		return
	if elements.imbue_left > 0.0 or not sprite.visible or (is_instance_valid(_blade) and _blade.infusion):
		return
	var edge := STEEL.blade(sprite)
	if edge == Vector4.ZERO:
		return
	var t := _charge / spin_charge_time if state == State.CHARGE_SPIN else _t / F
	var point := Vector2(edge.z, edge.w)
	if state == State.CHARGE_SPIN:
		point = Vector2(edge.x, edge.y).lerp(point, minf(t, 1.0))
		if _charged:
			var pulse := fmod(_charge - spin_charge_time, 0.48)
			if pulse < 0.15:
				draw_rect(Rect2(point.round() - Vector2(3, 0), Vector2(7, 1)), Color("b9dfec"))
				draw_rect(Rect2(point.round() - Vector2(0, 3), Vector2(1, 7)), Color("b9dfec"))
	elif t < _move.start or t >= _move.start + _move.active:
		return
	point = point.round()
	draw_rect(Rect2(point - Vector2.RIGHT, Vector2(3, 1)), Color("fff4d6"))
	draw_rect(Rect2(point - Vector2.DOWN, Vector2(1, 3)), Color.WHITE)


## Frames since the move's recovery began (negative during startup and active).
func recovery_frame() -> float:
	if arsenal:
		return (arsenal.progress - 0.58) * arsenal.duration / F
	return (_t - (_move.start + _move.active) * F) / F


## Free aim for imbued weapons. Keep cardinal facing for shields and probes.
func _weapon_aim() -> Vector2:
	if elements.imbue_left > 0.0 and elements.active():
		return _snap8(elements._aim())
	return _snap8(facing)


func _start_attack() -> void:
	if arsenal:
		arsenal.attack()
		return
	_clear_blade()
	running = false
	if _grace <= 0.0:
		combo = 0
	combo = combo % 3 + 1
	_grace = 0.0
	state = State.ATTACK
	_t = 0.0
	_swung = false
	_spinning = false
	_move = SLASHES[combo - 1]
	facing = _sword_aim()
	velocity = facing * _move.lunge
	_play_weapon("slash_%d" % combo)


func _state_attack(delta: float) -> void:
	queue_redraw()
	_t += delta
	velocity = velocity.move_toward(Vector2.ZERO, 500.0 * delta)
	move_and_slide()
	if not _swung and _t >= _move.start * F:
		_swung = true
		if _spinning:
			_spin_strike()
		else:
			_swing()
	var r := recovery_frame()
	if spell_link_open() and not elements.active() and Input.is_action_just_pressed(&"magic") and magic.cast_linked():
		sprite.speed_scale = 1.0
		state = State.MOVE
		return
	if not _spinning:
		if _move.chain >= 0 and r >= _move.chain and _buffered(&"attack") and combo < 3:
			_take(&"attack")
			_grace = 1.0
			_start_attack()
			return
		if _move.dodge >= 0 and r >= _move.dodge and _buffered(&"dash"):
			_take(&"dash")
			sprite.speed_scale = 1.0
			_start_dash(_input_dir())
			return
	if r >= _move.rec:
		sprite.speed_scale = 1.0
		if not _spinning and Input.is_action_pressed(&"attack") \
				and not (elements.active() and Input.is_action_pressed(&"element_hold")):
			_start_charge()
		else:
			_grace = COMBO_GRACE if combo < 3 and not _spinning else 0.0
			_spinning = false
			state = State.MOVE


## May a spell be linked out of the current swing right now? (GuardianMagic asks.)
func spell_link_open() -> bool:
	if arsenal:
		return state == State.ATTACK and arsenal.progress >= 0.62
	return state == State.ATTACK and not _spinning and _move.spell >= 0 and recovery_frame() >= _move.spell


func _swing() -> void:
	var fx := _make_fx(FX_SLASH)
	if fx == null:
		return
	# Expose the extended arm on the first contact tick. Imbued art follows
	# its own authored frame events, and the backhand starts extended.
	if not fx.infusion and combo != 2:
		sprite.frame = 5 if combo == 1 else 6
	_blade = fx
	fx.melee_ticks = _move.active
	fx.damage = _move.dmg * (2 if _use_counter() else 1)
	fx.knockback = _move.knock
	fx.flip_v = combo == 2          # backhand on the 2nd hit, same arc and reach
	fx.center_on_axis = true
	fx.clang_mask = 32              # sparks off the push block
	fx.position = CHEST
	fx.rotation = facing.angle()
	fx.z_index = -1 if facing.y < 0 else 1
	add_child(fx)
	STEEL.dress(fx, combo, false)
	if combo == 3:
		_fx(&"dust", global_position - facing * 4.0, 0.0)
	if fx.damage > _move.dmg:
		fx.landed.connect(_on_counter_landed)
	Audio.sfx(&"sword_swing_heavy" if combo == 3 else &"sword_swing", 1.0 + 0.07 * (combo - 1))
	attacked.emit(&"slash")
	var crescent := MAYHEM_WEAPON.swing(self, fx, facing, combo == 3)
	var radiant := magic.infusion == magic.Spell.SHIELD
	if crescent or ((radiant or (combo == 3 and GameState.health >= GameState.max_health)) and not is_instance_valid(_wave)):
		_fire_wave()


func _fire_wave() -> void:
	var w := _make_fx(FX_WAVE)
	if w == null:
		return
	w.sword_wave = true
	w.damage = 2
	w.knockback = 120.0
	w.velocity_local = 210.0
	w.max_distance = 120.0
	w.loop_until_distance = w.effect == &"sword-wave"
	w.center_on_axis = true
	w.rotation = facing.angle()
	get_parent().add_child(w)
	w.global_position = global_position + CHEST + facing * 18.0
	MAYHEM_WEAPON.wave_launched(w, combo == 3)
	_wave = w
	Audio.sfx(&"sword_wave")


var _stride := 0.0


func _start_charge() -> void:
	if arsenal:
		arsenal.charge()
		return
	_stride = 0.0
	state = State.CHARGE_SPIN
	_play_body("spin")
	sprite.pause()
	_charge = 0.0
	_charged = false
	Audio.sfx(&"sword_charge")


func _state_charge(delta: float) -> void:
	_charge += delta
	var dir := _input_dir()
	velocity = dir.normalized() * speed * 0.45 if dir.length() > 0.1 else Vector2.ZERO
	move_and_slide()
	_step_charge(get_position_delta())
	queue_redraw()
	var imbued := elements.active() and elements.imbue_left > 0.0
	if not imbued and is_instance_valid(_charge_fx):
		_end_charge()
	if not _charged and _charge >= spin_charge_time:
		_charged = true
		if imbued:
			_fx(&"collect-burst", global_position + CHEST, 0.0)
		Audio.sfx(&"charge_ready")
		var o: Array = FX_CHARGE[0]
		if imbued and EffectHitbox.available(o[0], o[1]):
			var g := AnimatedSprite2D.new()   # visual only, never hits
			g.sprite_frames = SheetFrames.get_frames(o[0], o[1])
			g.sprite_frames.set_animation_loop(&"default", true)
			g.offset = SheetFrames.pivot(o[0], o[1])
			g.z_index = 1
			add_child(g)
			g.play(&"default")
			_charge_fx = g
	# full-charge glow pulse (works with or without the glow sheet)
	sprite.modulate = Color(1.5, 1.6, 2.0) if imbued and _charged and fmod(_anim_time, 0.14) < 0.07 else Color.WHITE
	if _buffered(&"dash"):
		_take(&"dash")
		_start_dash(dir)
		return
	if not Input.is_action_pressed(&"attack"):
		if _charged:
			_start_spin()
		else:
			state = State.MOVE


## Distance drives the boots independently of the locked weapon heading.
func _step_charge(travel: Vector2) -> void:
	if travel.is_zero_approx():
		if sprite.animation.begins_with("charge_walk_"):
			_play_body("spin")
			sprite.pause()
		return
	var clip := StringName("charge_walk_" + _dir_name(facing))
	var count := sprite.sprite_frames.get_frame_count(clip)
	var distance := travel.length() * (-1.0 if travel.dot(facing) < -0.01 else 1.0)
	_stride = fposmod(_stride + distance / 4.0, count)
	sprite.animation = clip
	sprite.frame = floori(_stride + 0.00001) % count


func _end_charge() -> void:
	queue_redraw()
	sprite.modulate = Color.WHITE
	if is_instance_valid(_charge_fx):
		_charge_fx.queue_free()
	_charge_fx = null


func _start_spin() -> void:
	if arsenal:
		arsenal.attack(true)
		return
	state = State.ATTACK
	combo = 3
	_t = 0.0
	_swung = false
	_clear_blade()
	_spinning = true
	_move = SPIN
	velocity = Vector2.ZERO
	_play_weapon("spin")


func _spin_strike() -> void:
	var fx := _make_fx(FX_SPIN)
	if fx:
		if fx.effect == &"spin-hit-kiana" or fx.effect == &"kiana-spin":
			fx.visual = &"spin-slash-kiana"   # pixelfx spin slash; spin-hit-kiana is traced from it
		_blade = fx
		fx.melee_ticks = SPIN.active
		fx.damage = SPIN.dmg * (2 if _use_counter() else 1)
		fx.knockback = SPIN.knock
		fx.clang_mask = 32
		fx.position = Vector2.ZERO
		add_child(fx)
		STEEL.dress(fx, combo, true)
		MAYHEM_WEAPON.swing(self, fx, facing, true, true)
	VFX.hitstop(0.04)
	Audio.sfx(&"spin_attack")
	attacked.emit(&"spin")


func _make_fx(options: Array) -> EffectHitbox:
	for o in options:
		if EffectHitbox.available(o[0], o[1]):
			var fx := EffectHitbox.new()
			fx.effect = o[0]
			fx.root = o[1]
			fx.scale = Vector2(o[2], o[2])
			fx.speed = o[3]
			fx.source = self
			magic.infuse(fx)
			return fx
	return null


## The delivery encodes individual frame durations, including a reversed second slash.
## Run those clips at authored speed from the first tick of the attack.
func _play_body(phase: String) -> void:
	var index := wrapi(roundi(facing.angle() / (PI / 4.0)), 0, 8)
	var pose := "bow" if phase == "charge" else phase
	sprite.stop()
	sprite.speed_scale = 1.0
	sprite.position.y = -22
	sprite.play(StringName("magic_%s_%s" % [pose, MAGIC_DIRS[index]]))


func _play_weapon(phase: String) -> void:
	_play_body(phase)
	if elements.imbue_left > 0.0 and elements.active():
		preload("res://scripts/vfx/weapon_aura.gd").begin(self, phase, facing)


func _play_timed(action: StringName, duration: float) -> void:
	_play(action, true)
	var frames := sprite.sprite_frames
	var n := frames.get_frame_count(sprite.animation)
	var fps := frames.get_animation_speed(sprite.animation)
	sprite.speed_scale = (n / fps) / duration if fps > 0.0 and n > 1 else 1.0


func _has_action(action: StringName) -> bool:
	return sprite.sprite_frames.has_animation(StringName(String(action) + "_south"))


# --- dodge roll ----------------------------------------------------------------
# 2 frames of startup, 10 of invulnerability, 8 of recovery (slow, still vulnerable).
# An attack that would have hit in the first 5 invulnerable frames is a perfect dodge.

const DODGE := {start = 2, iframes = 10, rec = 8}
const PERFECT_DODGE_FRAMES := 5
const DODGE_CANCEL := 4            ## recovery frame from which a slash may start


func _start_dash(dir: Vector2) -> void:
	running = false
	_pose_left = 0.0
	state = State.DASH
	_t = 0.0
	var d := dir.normalized() if dir.length() > 0.1 else facing
	facing = _snap8(d)
	if absf(d.x) > absf(d.y) + 0.05:
		facing4 = Vector2(signf(d.x), 0)
	elif absf(d.y) > 0.0:
		facing4 = Vector2(0, signf(d.y))
	velocity = d * dash_speed
	_ghost_t = 0.0
	_play(&"dash", true)
	_fx(&"dust", global_position, 0.0)
	Audio.sfx(&"dash")
	attacked.emit(&"dash")


func _state_dash(delta: float) -> void:
	_t += delta
	var frame := snappedf(_t / F, 0.00001)
	var rolling := frame < DODGE.start + DODGE.iframes
	if rolling:
		if frame >= DODGE.start:
			# Hurtbox subtracts delta before polling overlaps later this tick.
			hurtbox.set_invulnerable(delta + 0.00001)
		_ghost_t -= delta
		if _ghost_t <= 0.0:
			_ghost_t = 0.035
			_spawn_ghost()
	else:
		velocity = velocity.move_toward(Vector2.ZERO, 1400.0 * delta)
		var r := frame - DODGE.start - DODGE.iframes
		if r >= DODGE_CANCEL and _buffered(&"attack"):
			_take(&"attack")
			_grace = 0.0
			state = State.MOVE
			_start_attack()
			return
	move_and_slide()
	if frame >= DODGE.start + DODGE.iframes + DODGE.rec:
		velocity = Vector2.ZERO
		state = State.MOVE


## An enemy attack passed through Kiana during her roll's invulnerability.
func _on_evaded(_hb: Hitbox) -> void:
	if state != State.DASH:
		return
	var frame := floori(snappedf(_t / F, 0.00001))
	if frame < DODGE.start or frame >= DODGE.start + DODGE.iframes:
		return
	last_evade_frame = frame + 1
	if frame >= DODGE.start + PERFECT_DODGE_FRAMES:
		attacked.emit(&"evade")
		return
	perfect_dodges += 1
	_counter_t = COUNTER_WINDOW
	GameState.gain_mana(5.0)
	hurtbox.set_invulnerable(0.25)
	VFX.slowmo(0.4, 0.5)
	VFX.flash(sprite, Color(0.6, 0.9, 1.0), 0.3)
	VFX.afterimage(sprite, Color(0.5, 0.8, 1.0, 0.9), 0.5)
	Audio.sfx(&"perfect_dodge")
	attacked.emit(&"perfect_dodge")


func _spawn_ghost() -> void:
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx and vfx.has_method(&"afterimage"):
		vfx.afterimage(sprite)
		return
	var g := Sprite2D.new()
	g.texture = sprite.sprite_frames.get_frame_texture(sprite.animation, sprite.frame)
	g.global_position = sprite.global_position
	g.offset = sprite.offset
	g.scale = sprite.scale
	g.flip_h = sprite.flip_h
	g.modulate = Color(0.55, 0.85, 1.0, 0.55)
	g.z_index = -1
	get_parent().add_child(g)
	var tw := g.create_tween()
	tw.tween_property(g, "modulate:a", 0.0, 0.22)
	tw.tween_callback(g.queue_free)


func _on_hurt(hb: Hitbox) -> void:
	if state == State.DEAD or state == State.LOCKED or pulled:
		return
	GameState.mark_combat()
	if arsenal and elements.support.absorb(hb):
		return
	if magic.absorb(hb):
		return
	magic.cancel()
	magic.stop_breath()
	elements.stop_spray()
	if state == State.SHIELD and _blocks(hb) and _block(hb):
		return
	cancel_hook()
	sprite.speed_scale = 1.0
	GameState.damage(hb.damage)
	if state == State.DEAD:
		return
	hurtbox.set_invulnerable(invuln_after_hit)
	var from := hb.global_position
	if not arsenal or not arsenal.braced():
		_stagger(hb, hurt_time, 1.3)
	Audio.sfx(&"kiana_hurt")
	Audio.sfx(&"hit_heavy" if hb.damage >= 3 else &"hit", 0.9)
	_fx(&"hit-spark", global_position + Vector2(0, -14), (from - global_position).angle())
	VFX.flash(sprite, Color(1.0, 0.35, 0.3), 0.18)
	VFX.hitstop(0.08)
	VFX.shake(3.0, 0.2)


## Knocked back and unable to act for `time` (hit, or guard broken).
func _stagger(hb: Hitbox, time: float, push: float) -> void:
	_knock = (global_position - hb.global_position).normalized() * hb.knockback * push
	if _knock == Vector2.ZERO:
		_knock = -facing * hb.knockback
	state = State.HURT
	_t = time
	combo = 0
	_grace = 0.0
	sprite.modulate = Color.WHITE
	_play(&"hurt", true)


func _state_hurt(delta: float) -> void:
	_t -= delta
	velocity = _knock
	_knock = _knock.move_toward(Vector2.ZERO, 900.0 * delta)
	move_and_slide()
	if _t <= 0.0:
		state = State.MOVE


func _on_died() -> void:
	magic.cancel()
	magic.stop_breath()
	elements.cancel()
	elements.stop_spray()
	state = State.DEAD
	velocity = Vector2.ZERO
	if GameMode.is_arena():
		_play(&"death", true)
		return
	_play(&"hurt", true)
	var tw := create_tween()
	tw.tween_property(sprite, "rotation", PI * 0.5, 0.4)
	tw.parallel().tween_property(sprite, "modulate", Color(1, 0.5, 0.5, 0.0), 0.8)


func _try_push(dir: Vector2, delta: float) -> void:
	## Pushing: keep walking straight into a pushable for a moment.
	var col := get_last_slide_collision()
	if col == null or dir.length() < 0.5:
		_push_t = 0.0
		return
	var other := col.get_collider()
	if other and other.has_method(&"push"):
		var card := Vector2(signf(dir.x), 0) if absf(dir.x) > absf(dir.y) else Vector2(0, signf(dir.y))
		if card.dot(-col.get_normal()) > 0.7:
			_push_t += delta
			_play(&"push")
			if _push_t > 0.3:
				_push_t = 0.0
				if other.push(card):
					Audio.sfx(&"push_block")
					# walk along with the block so we never overlap it mid-slide
					state = State.PUSH
					_t = other.push_time
					velocity = card * (other.step / other.push_time) * 0.92
			return
	_push_t = 0.0


func _state_push(delta: float) -> void:
	_t -= delta
	_play(&"push")
	move_and_slide()
	if _t <= 0.0:
		velocity = Vector2.ZERO
		state = State.MOVE


func _interact() -> void:
	var found: Array[Node] = []
	found.append_array(interact_probe.get_overlapping_bodies())
	found.append_array(interact_probe.get_overlapping_areas())
	for n in found:
		var target: Node = n
		while target and not target.has_method(&"interact"):
			target = target.get_parent() if target.get_parent() is Node2D else null
		if target:
			target.interact(self)
			return


# --- item get (see ItemGet) -----------------------------------------------------
## Frames of `item_get_south` are taller than the 48 px canvas (raised arms); this
## lifts them so her feet stay on the same spot.
const ITEM_GET_OFFSET := Vector2(0, -16)


## Driven by ItemGet while the game is paused: "turn" (face the camera), "raise"
## (both hands up over her head, held on the last frame), "lower", "done" (unlock).
func item_get_pose(stage: StringName) -> void:
	sprite.process_mode = Node.PROCESS_MODE_ALWAYS
	sprite.visible = true
	sprite.speed_scale = 1.0
	match stage:
		&"turn":
			cancel_hook()
			state = State.LOCKED
			velocity = Vector2.ZERO
			running = false
			facing = Vector2.DOWN
			facing4 = Vector2.DOWN
			sprite.offset = Vector2.ZERO
			_play(&"idle", true)
		&"raise":
			if sprite.sprite_frames.has_animation(&"item_get_south"):
				sprite.offset = Vector2.ZERO if GameMode.is_arena() else ITEM_GET_OFFSET
				sprite.play(&"item_get_south")
		&"lower":
			if sprite.animation == &"item_get_south":
				sprite.play_backwards(&"item_get_south")
				sprite.speed_scale = 2.0
		&"done":
			sprite.offset = Vector2.ZERO
			sprite.speed_scale = 1.0
			sprite.process_mode = Node.PROCESS_MODE_INHERIT
			lock(false)


# --- animation ----------------------------------------------------------------

func _snap8(v: Vector2) -> Vector2:
	var a := snappedf(v.angle(), PI / 4.0)
	return Vector2.from_angle(a)


func _dir_name(v: Vector2) -> StringName:
	var i := wrapi(roundi(v.angle() / (PI / 4.0)), 0, 8)
	return DIRS[i]


func _play(action: StringName, restart := false) -> void:
	if arsenal and action in [&"idle", &"run", &"walk", &"dash"]:
		action = arsenal.pose(action)
	var dir_idx := wrapi(roundi(facing.angle() / (PI / 4.0)), 0, 8)
	var frames := sprite.sprite_frames
	var name := _pick(frames, action, dir_idx)
	if name == &"":
		name = _pick(frames, &"idle", dir_idx)
	if name == &"":
		return
	if sprite.animation != name or restart:
		if name.begins_with("cast_") or name.begins_with("imbue_"):
			sprite.speed_scale = 1.0
			sprite.stop()
		var stride := not restart and action in [&"walk", &"run"] and (
			sprite.animation.begins_with("walk_") or sprite.animation.begins_with("run_"))
		var phase := 0.0
		if stride:
			phase = (sprite.frame + sprite.frame_progress) / frames.get_frame_count(sprite.animation)
		sprite.play(name)
		if stride:
			var step := phase * frames.get_frame_count(name)
			sprite.set_frame_and_progress(floori(step), fmod(step, 1.0))
	# Procedural bob until real walk cycles exist.
	var has_walk := frames.has_animation(StringName("walk_" + DIRS[dir_idx])) or frames.has_animation(&"walk_south")
	if action == &"walk" and not has_walk:
		sprite.position.y = -22 - absf(sin(_anim_time * 14.0)) * 1.5
	else:
		sprite.position.y = -22


func _pick(frames: SpriteFrames, action: StringName, dir_idx: int) -> StringName:
	# exact, then neighbours outward (so a 4-direction walk still works in 8 directions)
	for off in [0, 1, -1, 2, -2, 3, -3, 4]:
		var n := StringName(String(action) + "_" + String(DIRS[wrapi(dir_idx + off, 0, 8)]))
		if frames.has_animation(n):
			return n
	return &""


func _fx(effect: StringName, pos: Vector2, rot: float) -> void:
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(effect, pos, rot)


# --- shield, bow and items (see STUDIO.md "Items") -------------------------------
# Shield: hold the `shield` action (needs the "shield" item). Kiana strafes slowly,
# keeps her facing and blocks every hit that comes from the front half.
# Items: `use_item` uses GameState.equipped_item (bow, bomb, ...).

const SHIELD_SPEED := 0.45          ## of normal speed while guarding
const SHIELD_ARC := 0.25            ## dot(facing, to attacker) above this is blocked
const PARRY_FRAMES := 8             ## a hit this soon after raising the shield is parried
const PARRY_RECHARGE := 0.5         ## after lowering, the next raise only blocks until this passes
const BOW_TIME := 0.36
const BOW_RELEASE := 0.2
const ARROW_SCRIPT := "res://scripts/items/arrow.gd"
const BOMB_SCRIPT := "res://scripts/items/bomb.gd"

var _shield_push := Vector2.ZERO
var _bow_fired := false
var _shield_t := 0.0
var _parry_armed := false
var _parry_cd := 0.0


func is_shielding() -> bool:
	return state == State.SHIELD


func _wants_shield() -> bool:
	return InputMap.has_action(&"shield") and GameState.action_pressed(&"shield") \
		and GameState.has_item(&"shield")


func _start_shield() -> void:
	if arsenal:
		return
	state = State.SHIELD
	facing = facing4
	_shield_push = Vector2.ZERO
	_shield_t = 0.0
	_parry_armed = _parry_cd <= 0.0
	_play(&"shield", true)
	Audio.sfx(&"shield_up")


func _strafe_velocity(dir: Vector2) -> Vector2:
	return dir.normalized() * speed * SHIELD_SPEED if dir.length() > 0.1 else Vector2.ZERO


func _state_shield(delta: float) -> void:
	_shield_t += delta
	if not _wants_shield():
		_parry_cd = PARRY_RECHARGE
		state = State.MOVE
		if GameMode.is_arena():
			cast_pose(&"shield_lower")
		return
	var dir := _input_dir()
	velocity = _strafe_velocity(dir)
	velocity += _shield_push
	_shield_push = _shield_push.move_toward(Vector2.ZERO, 600.0 * delta)
	move_and_slide()
	facing = facing4
	if sprite.is_playing() and (sprite.animation.begins_with("parry_") or sprite.animation.begins_with("shield_hit_")):
		pass # let impact finish while retaining movement and cancel windows
	elif dir.length() > 0.1 and _has_action(&"shield_walk"):
		_play(&"shield_walk")      # shield stays raised, legs walk
	elif sprite.animation.begins_with("shield_walk"):
		_play(&"shield", true)
		sprite.frame = sprite.sprite_frames.get_frame_count(sprite.animation) - 1   # already raised
	else:
		_play(&"shield" if _has_action(&"shield") else &"idle")
	interact_probe.position = facing4 * 14.0 + Vector2(0, -8)
	if _buffered(&"attack"):
		_take(&"attack")
		_parry_cd = PARRY_RECHARGE
		state = State.MOVE
		_start_attack()
	elif _buffered(&"dash"):
		_take(&"dash")
		_parry_cd = PARRY_RECHARGE
		state = State.MOVE
		_start_dash(dir)


func _blocks(hb: Hitbox) -> bool:
	if hb.unblockable:
		return false
	var from := hb.source.global_position if is_instance_valid(hb.source) else hb.global_position
	var to := from - global_position
	if to.length() < 0.5:
		return true
	return to.normalized().dot(facing4) > SHIELD_ARC


## Projectiles (bolts, thrown rocks) are the only hits a held shield blocks.
static func is_projectile(hb: Hitbox) -> bool:
	var p := hb.get_parent()
	return p is EnemyBolt or p is BossRock


## A hit on the raised shield. Parried inside the window; after it, only projectiles
## are blocked. Returns false when the hit gets through (a late melee hit).
func _block(hb: Hitbox) -> bool:
	var front := global_position + CHEST + facing4 * 12.0
	var attacker := hb.source if is_instance_valid(hb.source) else hb.get_parent()
	last_guard_frame = int(_shield_t / F) if _parry_armed else -1
	if _parry_armed and _shield_t <= PARRY_FRAMES * F:
		_parry(hb, attacker, front)
		return true
	if not is_projectile(hb):
		attacked.emit(&"late_parry")
		return false
	_fx(&"hit-spark", front, facing4.angle() + PI)
	if GameMode.is_arena():
		_play(&"shield_hit", true)
	Audio.sfx(&"shield_block")
	if facing4.x != 0.0:
		var dome: Node2D = VFX.spawn_dir(&"shield-block", global_position, facing4)
		if dome:
			dome.scale *= 0.5
	VFX.hitstop(0.05)
	VFX.shake(1.5, 0.12)
	_shield_push = -facing4 * (90.0 + hb.knockback * 0.4)
	if hb.has_method(&"blocked"):
		hb.blocked(self)        # projectiles bounce off / break
	elif attacker and attacker.has_method(&"blocked"):
		attacker.blocked(self)
	attacked.emit(&"block")
	return true


## Perfect parry: the attacker reels, projectiles fly back, riposte opens.
func _parry(hb: Hitbox, attacker: Node, front: Vector2) -> void:
	if GameMode.is_arena():
		_play(&"parry", true)
	parries += 1
	_counter_t = COUNTER_WINDOW
	GameState.gain_mana(5.0)
	hurtbox.set_invulnerable(0.2)
	var ring: Node2D = VFX.spawn(&"parry", front, 0.0)
	if ring:
		ring.scale *= 0.75
	_fx(&"crit-hit", front, facing4.angle())
	VFX.flash(sprite, Color(1.0, 0.95, 0.6), 0.2)
	VFX.hitstop(0.13)
	VFX.shake(2.5, 0.15)
	Audio.sfx(&"parry")
	if attacker and attacker.has_method(&"parried"):
		attacker.parried(self)
	elif attacker and attacker.has_method(&"knock_back"):
		attacker.knock_back(facing4, 240.0)
	var p := hb.get_parent()
	if p and p.has_method(&"reflect"):
		p.reflect(self, facing4)
	elif hb.has_method(&"blocked"):
		hb.blocked(self)
	attacked.emit(&"parry")


# --- input buffer, counters ------------------------------------------------------

const BUFFER_TIME := 0.15          ## 9 frames: inputs pressed this early still count
const BUFFERED: Array[StringName] = [&"attack", &"dash"]
const COUNTER_WINDOW := 0.6        ## after a parry or perfect dodge, the next hit deals double

## Counters for tests and the arena's practice post.
var parries := 0
var perfect_dodges := 0
var counters := 0
## Frames between raising the shield and the last blocked hit (-1: parry not armed),
## and the roll frame of the last evaded hit. The arena's readout shows them.
var last_guard_frame := 0
var last_evade_frame := 0

var _buffer: Dictionary = {}
var _counter_t := 0.0


func _tick_combat(delta: float) -> void:
	# While the element hold is down its buttons mean elements, not sword or dodge.
	var element_hold := elements.active() and Input.is_action_pressed(&"element_hold")
	for a in BUFFERED:
		if GameState.action_just_pressed(a) and not element_hold:
			_buffer[a] = BUFFER_TIME
		elif _buffer.has(a):
			_buffer[a] -= delta
			if _buffer[a] <= 0.0:
				_buffer.erase(a)
	_parry_cd = maxf(_parry_cd - delta, 0.0)
	_counter_t = maxf(_counter_t - delta, 0.0)


func _buffered(action: StringName) -> bool:
	return _buffer.has(action)


func _take(action: StringName) -> void:
	_buffer.erase(action)


## A parry or perfect dodge just happened (Healing Bloom heals more inside it).
func counter_open() -> bool:
	return _counter_t > 0.0


## An unlinked spell: 12 frames standing still, open to hits.
const CAST_FRAMES := 12


var _cast_frames := CAST_FRAMES


func begin_cast(frames := CAST_FRAMES) -> void:
	state = State.CAST
	_cast_frames = frames
	_t = 0.0
	velocity = Vector2.ZERO
	_play(_stand_action())


func _state_cast(delta: float) -> void:
	_t += delta
	velocity = Vector2.ZERO
	_play(_stand_action())
	if _t >= _cast_frames * F:
		state = State.MOVE


# --- casting poses (element magic, training ground) ------------------------------
# Poses never lock Kiana: they show while she stands still, walking plays her walk
# cycle over them, and a roll ends them. While the hold is down she shows the charge
# loop; a spray holds the thrust. Frame rates: tools/build_sprite_frames.gd.

var _pose := &""
var _pose_left := 0.0
var _was_charging := false


## Plays a casting pose (cast_raise, cast_queue, cast_forward, cast_area, imbue_sword,
## imbue_bow, self_shock) for its own length. Missing animations are skipped.
func cast_pose(action: StringName) -> void:
	if not _has_action(action):
		return
	var frames := sprite.sprite_frames
	var anim := StringName(String(action) + "_south")
	_pose = action
	_pose_left = frames.get_frame_count(anim) / frames.get_animation_speed(anim)
	# A stagger shows at once (the knockback slides her); other poses wait until she stands.
	if state == State.HURT or (state in [State.MOVE, State.CAST] and get_real_velocity().length() < 10.0):
		_play(action, true)


## What she shows standing still: a pose still playing, the spray hold, the charge
## loop while the element hold is down, or idle.
func _stand_action() -> StringName:
	if _pose_left > 0.0:
		return _pose
	if elements.spraying() and _has_action(&"cast_hold"):
		return &"cast_hold"
	if ElementMagic.holding and elements.active() and _has_action(&"cast_charge"):
		return &"cast_charge"
	return &"idle"


func _use_counter() -> bool:
	if _counter_t <= 0.0:
		return false
	_counter_t = 0.0
	return true


func _on_counter_landed(_hurt: Area2D) -> void:
	counters += 1
	Audio.sfx(&"counter_hit")
	VFX.hitstop(0.1)


func _use_item() -> void:
	if arsenal:
		return
	match GameState.equipped_item:
		&"bow": _start_bow()
		&"bomb": _place_bomb()
		&"hook": _start_hook()


func _toast(text: String) -> void:
	var hud := get_tree().get_first_node_in_group(&"hud")
	if hud and hud.has_method(&"toast"):
		hud.toast(text)


func _start_bow() -> void:
	if arsenal:
		return
	if GameState.item_count(&"arrows") <= 0:
		_toast("No arrows")
		Audio.sfx(&"ui_error")
		return
	state = State.BOW
	_t = 0.0
	_bow_fired = false
	facing = _weapon_aim()
	velocity = Vector2.ZERO
	if elements.imbue_left > 0.0 and elements.active():
		_play_weapon("charge")
	else:
		_play_body("charge")
	Audio.sfx(&"bow_draw")


func _state_bow(delta: float) -> void:
	_t += delta
	velocity = Vector2.ZERO
	if not _bow_fired and _t >= BOW_RELEASE:
		_bow_fired = true
		if GameState.consume_item(&"arrows"):
			var a: Node2D = load(ARROW_SCRIPT).new()
			a.direction = facing
			a.shooter = self
			magic.infuse(a)
			get_parent().add_child(a)
			a.global_position = global_position + CHEST + facing * 8.0
			a.align_release(global_position)
			MAYHEM_WEAPON.loose(a)
			Audio.sfx(&"arrow_shoot")
			attacked.emit(&"arrow")
	if _t >= BOW_TIME:
		sprite.speed_scale = 1.0
		state = State.MOVE


func _place_bomb() -> void:
	if get_tree().get_nodes_in_group(&"bomb").size() >= 2:
		return
	if not GameState.consume_item(&"bomb"):
		_toast("No bombs")
		Audio.sfx(&"ui_error")
		return
	var b: Node2D = load(BOMB_SCRIPT).new()
	get_parent().add_child(b)
	b.global_position = global_position + facing4 * 16.0
	Audio.sfx(&"bomb_place")
	attacked.emit(&"bomb")


# --- Sunhook (Sunscar Temple's item, scripts/items/sun_hook.gd) --------------------

const HOOK_SCRIPT := "res://scripts/items/sun_hook.gd"

var pulled := false            ## true while the Sunhook reels her across to a post
var _hook: Node2D


func _start_hook() -> void:
	if is_instance_valid(_hook):
		return
	state = State.HOOK
	_t = 0.0
	facing = facing4
	velocity = Vector2.ZERO
	_play(&"hook" if _has_action(&"hook") else &"idle", true)
	var h: Node2D = load(HOOK_SCRIPT).new()
	h.direction = facing4
	h.shooter = self
	get_parent().add_child(h)
	h.global_position = global_position + CHEST + facing4 * 10.0
	h.finished.connect(_on_hook_done)
	_hook = h
	attacked.emit(&"hook")


func _state_hook(delta: float) -> void:
	_t += delta
	velocity = Vector2.ZERO
	if _has_action(&"hook") and sprite.animation.begins_with("hook") and not sprite.is_playing():
		pass   # hold the last (arms out) frame while the chain is out
	if not is_instance_valid(_hook) and _t > 0.1:
		state = State.MOVE


func _on_hook_done() -> void:
	_hook = null
	if state == State.HOOK:
		state = State.MOVE
		_play(&"idle")


func cancel_hook() -> void:
	if is_instance_valid(_hook) and _hook.has_method(&"cancel"):
		_hook.cancel()
