extends Node2D
## Arena combat uses the hero's existing states and buffer. The sprite, contact
## test, cancel window and gear all read this same normalized attack clock.
const FIELD := preload("res://scripts/items/mayhem_field.gd")
const FX := preload("res://scripts/vfx/mayhem_fx.gd")
const PART := preload("res://scripts/vfx/directional_part.gd")
const NAMES := {"F":"fire","I":"ice","L":"lightning","E":"earth","W":"water"}
# Per-strike frames, damage, world reach, cone dot threshold, lunge.
const MOVES := {
	"F":[[26,3,48,0.28,56],[28,3,50,0.16,42],[34,5,52,0.65,76]],
	"I":[[20,2,59,0.93,58],[22,2,62,0.93,68],[28,3,54,0.16,34]],
	"L":[[15,1,34,0.42,88],[15,1,34,0.42,88],[17,2,37,0.25,74],[22,2,38,0.36,134]],
	"E":[[33,3,46,0.22,40],[34,3,46,0.54,44],[39,4,48,0.35,55]],
	"W":[[22,2,230,1.0,0],[22,2,230,1.0,0],[27,3,230,1.0,0]],
}
const SPECIAL := {
	"F":[39,7,112,0.75,0], "I":[31,5,158,0.88,166], "L":[25,5,86,0.6,0],
	"E":[45,6,78,-1.0,0], "W":[35,5,230,1.0,0],
}
const CHARGE := {"F":0.55,"I":0.45,"L":0.32,"E":0.62,"W":0.46}
const SUMMON := 0.18
const CONTACT := 0.45
const CANCEL := 0.62
const CHAIN := 0.73
var weapon := ""
var previous := ""
var phase := "idle"
var progress := 0.0
var stage := 0
var aim := Vector2.DOWN
var duration := 0.0
var perfect_left := 0.0
var switches := 0
var strikes := 0
var last_attack_seconds := 0.0
var last_switch_seconds := 0.0
var _switch_wait := 0.0
var _timing := 0.0
var _perfect_lock := 0.0
var _connected := false
var _combo_left := 0.0
var _last_heading := Vector2.ZERO
var _travel := 0.0
var _charge_travel := 0.0
var _transition := ""
var _transition_left := 0.0
var _motion := 0.0
var _bonus := 0
var _move: Array
var _held := false
var _pending := ""
var _pending_release := false
@onready var hero := get_parent() as CharacterBody2D


func pose(action: StringName) -> StringName:
	if weapon != "":
		var clip := StringName("arsenal_%s_%s" % [NAMES[weapon], action])
		if hero._has_action(clip):
			return clip
	return action


func _notification(what: int) -> void:
	if what in [NOTIFICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT]:
		_held = false
		_pending_release = false


func tick(delta: float) -> void:
	_combo_left = maxf(0, _combo_left - delta)
	_timing = maxf(0, _timing - delta)
	_perfect_lock = maxf(0, _perfect_lock - delta)
	perfect_left = maxf(0, perfect_left - delta)
	if _pending_release or phase in ["summon","dismiss"]:
		_switch_wait += delta
	if hero.state in [hero.State.ATTACK, hero.State.CHARGE_SPIN]:
		return
	if phase in ["attack","special","charge"]:
		_finish()
	if hero.state != hero.State.MOVE:
		if hero.state in [hero.State.HURT, hero.State.DEAD, hero.State.LOCKED]:
			if ElementMagic.holding:
				hero.elements.cancel()
			perfect_left = 0.0
			_combo_left = 0.0
		_travel = 0
		_transition_left = 0
		_timing = 0.0
	if phase in ["summon","dismiss"]:
		progress = minf(1, progress + delta / SUMMON)
		if progress >= 1.0 or hero.state != hero.State.MOVE:
			last_switch_seconds = _switch_wait
			_switch_wait = 0.0
			phase = "idle"
			previous = ""
	aim = hero.facing


func braced() -> bool:
	return weapon == "E" and phase in ["attack", "special"] and progress >= 0.30 and progress <= 0.61


func locomotion(delta: float, dir: Vector2) -> void:
	var moving := dir.length() > 0.1
	var clip: StringName = hero._stand_action()
	if moving:
		if _travel == 0:
			_transition = "start"
			_transition_left = 0.085
		elif absf(_last_heading.angle_to(hero.facing)) > PI * 0.42:
			_transition = "turn"
			_transition_left = 0.05
		_last_heading = hero.facing
		_travel += delta
		_motion += hero.get_position_delta().length()
		clip = &"run" if hero.running else &"walk"
		if hero.running and _travel > 0.28 and weapon == "" and hero._has_action(&"sprint"):
			clip = &"sprint"
	elif _travel > 0:
		_transition = "stop"
		_transition_left = 0.12
		_travel = 0.0
	_transition_left = maxf(0, _transition_left - delta)
	if phase == "summon" and not moving:
		hero._play(pose(&"summon"))
		_frame(progress)
		return
	if weapon == "" and _transition_left > 0 and hero._has_action(_transition) and (moving or clip == &"idle"):
		clip = _transition
	hero.sprite.speed_scale = 1.0
	hero._play(clip)
	if clip in [&"walk",&"run",&"sprint"]:
		var length := 56.0 if hero.running else 42.0
		_frame(fposmod(_motion / length, 1.0))
	aim = hero.facing


func _frame(t: float) -> void:
	var sprite: AnimatedSprite2D = hero.sprite
	sprite.pause()
	var n := sprite.sprite_frames.get_frame_count(sprite.animation)
	sprite.frame = mini(n - 1, floori(n * t))


func conjure(key: String) -> bool:
	if key != "" and not NAMES.has(key):
		hero._toast("Conjure with one element")
		Audio.sfx(&"ui_error")
		return false
	if key == weapon:
		if key != "":
			hero._toast("Already conjured")
		return true
	if hero.state not in [hero.State.MOVE,hero.State.CHARGE_SPIN,hero.State.ATTACK]:
		return false
	if phase in ["attack","special"] and progress < CANCEL:
		_pending = key
		_pending_release = true
		return true
	_finish()
	hero.state = hero.State.MOVE
	hero.elements.stop_spray()
	hero._pose_left = 0.0
	hero._buffer.clear()
	previous = weapon
	weapon = key
	switches += 1
	phase = "dismiss" if key == "" else "summon"
	progress = 0
	stage = 0
	_combo_left = 0
	perfect_left = 0
	if previous != "" and weapon != "" and _timing > 0 and _perfect_lock <= 0:
		perfect_left = 1.25
		_perfect_lock = 1.5
		Audio.sfx(&"perfect_dodge")
		hero._toast("Perfect switch")
	_timing = 0
	aim = hero.facing
	if previous != "":
		PART.play(hero.get_parent(), global_position, previous, "sword", PART.resolve(previous, "sword", aim, "expire"))
	if weapon != "":
		hero._play(pose(&"summon"), true)
		Audio.sfx(FX.CAST[ElementSpells.dominant(weapon)], 1.18, -6.0)
	else:
		hero._play(&"idle", true)
		Audio.sfx(&"ui_move", 0.78)
	return true


func _finish() -> void:
	phase = "idle"
	progress = 0
	_held = false
	_pending_release = false
	hero.sprite.speed_scale = 1
	hero.combo = 0
	hero._spinning = false
	hero.velocity = Vector2.ZERO
	_travel = 0
	_transition_left = 0


func attack(special := false, forced_stage := -1) -> void:
	if weapon.is_empty():
		hero._toast("Queue one element and use Imbue")
		return
	var steps: Array = MOVES[weapon]
	stage = (stage + 1) % steps.size() if _combo_left > 0 and not special else 0
	if forced_stage >= 0:
		stage = clampi(forced_stage, 0, steps.size() - 1)
	_combo_left = 0
	_move = SPECIAL[weapon] if special else steps[stage]
	duration = float(_move[0]) / 60.0
	last_attack_seconds = duration
	if phase == "summon":
		last_switch_seconds = _switch_wait
		_switch_wait = 0.0
	progress = 0
	_connected = false
	_held = GameState.action_pressed(&"attack") and not special
	_bonus = 1 if perfect_left > 0 else 0
	perfect_left = 0
	if phase != "charge":
		var stick: Vector2 = hero._input_dir()
		var heading: Vector2 = hero.elements._aim()
		if stick.length() > 0.1 and hero.elements.explicit_aim().is_zero_approx() and not hero.elements.has_meta(&"lab_aim"):
			heading = stick
		aim = hero._snap8(heading)
	hero.facing = aim
	hero.running = false
	hero.state = hero.State.ATTACK
	hero.combo = stage + 1
	hero._spinning = special
	hero._t = 0.0
	hero.velocity = Vector2.ZERO
	phase = "special" if special else "attack"
	hero._play(pose(&"release" if special else StringName("strike%d" % (stage + 1))), true)
	_frame(0.0)
	if weapon == "W":
		Audio.sfx(&"bow_draw", 1.25)


func charge() -> void:
	if weapon == "":
		return
	phase = "charge"
	progress = 0
	hero.state = hero.State.CHARGE_SPIN
	hero._charge = 0
	hero._charged = false
	hero._play(pose(&"charge"), true)
	Audio.sfx(&"bow_draw" if weapon == "W" else &"sword_charge")


func _charge_step(delta: float) -> void:
	var dir: Vector2 = hero._input_dir()
	if hero._buffered(&"dash"):
		hero._take(&"dash")
		_finish()
		hero._start_dash(dir)
		return
	if not GameState.action_pressed(&"attack"):
		if progress >= 1:
			attack(true)
		else:
			_finish()
			hero.state = hero.State.MOVE
		return
	hero._charge += delta
	progress = minf(1, hero._charge / CHARGE[weapon])
	if progress >= 1 and not hero._charged:
		hero._charged = true
		Audio.sfx(&"charge_ready")
	hero.velocity = hero._strafe_velocity(dir) * hero.elements.support.speed_scale()
	hero.move_and_slide()
	var dist := hero.get_position_delta()
	if dist.is_zero_approx():
		hero._play(pose(&"charge"))
		_frame(progress)
	else:
		_charge_travel += dist.length() * (-1 if dist.dot(aim) < 0 else 1)
		hero._play(pose(&"charge_walk"))
		_frame(fposmod(_charge_travel / 42, 1.0))


func step(delta: float) -> void:
	var down := Input.is_action_pressed(&"element_hold")
	if down or ElementMagic.holding:
		_held = false
		hero._buffer.clear()
		if phase == "charge" or progress >= CANCEL:
			_finish()
			hero.state = hero.State.MOVE
			hero.elements.handle_input()
			return
		if down:
			hero.elements.handle_input()
			if hero.state != hero.State.ATTACK:
				return
	if phase == "charge":
		_charge_step(delta)
		return
	if not GameState.action_pressed(&"attack"):
		_held = false
	hero._t += delta
	progress = minf(1, hero._t / duration)
	_frame(progress)
	var leap := phase == "special" and weapon == "L"
	hero.velocity = Vector2.ZERO
	if leap and progress >= 0.23 and progress <= 0.69:
		hero.velocity = aim * 430.0
	elif progress >= 0.28 and progress <= 0.55:
		hero.velocity = aim * _move[4]
	hero.move_and_slide()
	if not _connected and progress >= (0.23 if leap else CONTACT):
		_connected = true
		_contact()
	if progress >= CANCEL:
		if _pending_release:
			conjure(_pending)
			return
		if hero._buffered(&"dash"):
			hero._take(&"dash")
			_finish()
			hero._start_dash(hero._input_dir())
			return
	if progress >= CHAIN and phase == "attack" and stage < MOVES[weapon].size() - 1 and hero._buffered(&"attack"):
		hero._take(&"attack")
		_combo_left = 0.25
		attack()
		return
	if progress >= 1:
		if _held:
			charge()
			return
		_combo_left = 0.32 if phase == "attack" else 0.0
		_finish()
		hero.state = hero.State.MOVE


func _contact() -> void:
	strikes += 1
	var special := phase == "special"
	var heavy: bool = special or stage == MOVES[weapon].size() - 1
	var power := int(_move[1]) + _bonus
	var hit := ElementHit.new(weapon, true)
	hit.heavy = heavy
	hero.attacked.emit(&"conjured")
	if weapon == "W":
		_loose(hit, power, special)
		return
	Audio.sfx(&"sword_swing_heavy" if heavy or weapon == "E" else &"sword_swing",
		{"F":0.95,"I":1.13,"L":1.44,"E":0.78}[weapon])
	if special:
		preload("res://scripts/player/conjured_wave.gd").launch(hero, global_position, aim, weapon, power)
		return
	var radius: float = _move[2]
	var cone: float = _move[3]
	ElementCaster.zone(hero, global_position, radius, aim, cone)
	ElementCaster.posts(hero, weapon, global_position, radius, {}, aim, cone)
	var landed := false
	for foe in ElementCaster.foes(get_tree()):
		var offset := foe.global_position - global_position
		if offset.length() > radius + 5.0 or offset.dot(aim) < -2:
			continue
		if offset.length() > 12 and offset.normalized().dot(aim) < cone:
			continue
		if not FIELD.clear_path(hero, global_position, foe.global_position):
			continue
		var hp := foe.hp
		hit.strike(foe, power, hero)
		if foe.hp < hp or foe.is_in_group(&"practice_dummy"):
			landed = true
	if landed:
		_timing = 0.38
		VFX.hitstop({"F":0.037,"I":0.025,"L":0.014,"E":0.049}[weapon])
		if heavy:
			VFX.shake(1.35, 0.11)
			var point := global_position + aim * radius * 0.65
			if FIELD.clear_path(hero, global_position, point):
				PART.play(hero.get_parent(), point, weapon, "sword", PART.resolve(weapon, "sword", aim, "finisher"))
				if weapon == "F":
					FIELD.place(hero, point, "fire", 18.0)


func _loose(hit: ElementHit, power: int, special: bool) -> void:
	var arrow := Arrow.new()
	arrow.shooter = hero
	arrow.direction = aim
	arrow.damage = power
	arrow.position = hero.position + Vector2.UP * 8
	arrow.collision_mask = 1 | 32
	arrow.pierce_left = 2 if stage == 2 and not special else 0
	arrow.infusion = hit
	hero.get_parent().add_child(arrow)
	arrow.source = hero
	# Start at the drawn arrow tip, preserving the underlying short-range sweep.
	const GEAR := preload("res://scripts/player/arena_gear.gd")
	var clip := "arsenal_water_release" if special else "arsenal_water_strike%d" % (stage + 1)
	var row := wrapi(roundi(aim.angle() * 4.0 / PI), 0, 8)
	var tip := GEAR.grip(clip, row, 4) + (aim * Vector2(1,0.55)).normalized() * 14
	arrow.align_release(hero.global_position + tip - Arrow.RELEASE[row])
	arrow.landed.connect(_splash.bind(arrow, special))
	preload("res://scripts/items/mayhem_weapon.gd").loose(arrow)
	Audio.sfx(&"arrow_shoot")


func _splash(target: Area2D, arrow: Arrow, special: bool) -> void:
	_timing = 0.38
	preload("res://scripts/vfx/weapon_aura.gd").arrow_hit(arrow, arrow.global_position, false)
	if special:
		preload("res://scripts/player/conjured_wave.gd").launch(hero, arrow.global_position,
			arrow.direction, "W", 3, target.get_parent().get_instance_id())
