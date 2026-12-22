class_name ElementMagic
extends Node
## Kiana carries her spell queue, cooldowns and imbues in every area.
## Hold `element_hold` (Space / F / RT), tap up to three
## elements, release to cast forward. While holding, `element_area` (U / LB) casts around Kiana
## instead and `element_imbue` (H / LT) puts the combo on her sword and bow. Order never
## matters. Opposites cancel (Fire/Ice, Lightning/Earth); Water + Lightning shocks Kiana.
## No mana: every combo has its own cooldown. STUDIO.md "Element magic".
const E := ElementSpells.E
enum Cast { FORWARD, AREA, IMBUE, SELF }
var support := preload("res://scripts/player/arena_support.gd").new()
const ACTIONS := [&"element_fire", &"element_ice", &"element_lightning", &"element_earth", &"element_water"]
## Gameplay actions ignored while element buttons are still held after a release.
const GUARDED: Array[StringName] = [&"attack", &"dash", &"run", &"interact", &"use_item", &"item_cycle", &"shield"]
const POSE_FRAMES := 6

## True while the hold button is down (the HUD and item cycling read it).
static var holding := false
## Practice tools (pause menu "Arena" page).
static var no_cooldowns := false
## Switches element magic off everywhere (tests of the old Guardian magic in the arena).
static var disabled := false

signal cast(key: String, mode: int)
signal queue_changed

var queue: Array[int] = []
var mode := Cast.FORWARD
## combo key -> seconds left
var cooldowns := {}
## Combo keys cast at least once (the pause menu marks them).
static var tried := {}
var imbue_key := ""
var imbue_left := 0.0
var _spray: Node
var _was_holding := false
@onready var player := get_parent() as CharacterBody2D


func _ready() -> void:
	if GameMode.is_arena():
		add_child(support)
	else:
		support.free()
	preload("res://scripts/vfx/magic_sigil.gd").install(self)
	var aura := preload("res://scripts/vfx/weapon_aura.gd").new()
	aura.name = "WeaponAura"
	aura.hero = player
	add_child(aura)


static func world_active(tree: SceneTree) -> bool:
	return not disabled and tree != null and tree.has_group(&"player")


static func arena_active(tree: SceneTree) -> bool:
	return world_active(tree) and tree.has_group(&"element_arena")


func active() -> bool:
	return is_inside_tree() and world_active(get_tree())


func spraying() -> bool:
	return is_instance_valid(_spray)


func stop_spray() -> void:
	if is_instance_valid(_spray):
		if is_instance_valid(_spray.clip):
			_spray.clip.interrupt()
		_spray.queue_free()
	_spray = null


func cancel() -> void:
	queue.clear()
	mode = Cast.FORWARD
	holding = false
	_was_holding = false
	queue_changed.emit()


func reset_cooldowns() -> void:
	cooldowns.clear()


func cooldown_left(key: String) -> float:
	return cooldowns.get(key, 0.0)


func queue_key() -> String:
	return ElementSpells.key_of(queue) if not queue.is_empty() else ""


func _notification(what: int) -> void:
	if what in [NOTIFICATION_PAUSED, NOTIFICATION_EXIT_TREE, NOTIFICATION_APPLICATION_FOCUS_OUT]:
		holding = false
		_was_holding = false


func _physics_process(delta: float) -> void:
	preload("res://scripts/vfx/mayhem_fx.gd").resonate(player, holding and queue.size() == 3 and active(), delta)
	for k in cooldowns.keys():
		cooldowns[k] -= delta
		if cooldowns[k] <= 0.0 or (no_cooldowns and arena_active(get_tree())):
			cooldowns.erase(k)
	if imbue_left > 0.0:
		imbue_left = maxf(0.0, imbue_left - delta)
		if imbue_left <= 0.0:
			imbue_key = ""


## Kiana calls this every frame she can act (MOVE state). Returns true while the hold button
## is down, so her own actions (sword, dodge, items) are skipped.
func handle_input() -> bool:
	if not active():
		holding = false
		return false
	var down := Input.is_action_pressed(&"element_hold")
	if down:
		holding = true
		_was_holding = true
		for i in ACTIONS.size():
			if Input.is_action_just_pressed(ACTIONS[i]):
				add(i)
		if Input.is_action_just_pressed(&"element_area"):
			mode = Cast.SELF if GameMode.is_arena() and mode == Cast.AREA else Cast.AREA
			Audio.sfx(&"ui_move", 0.8)
		elif Input.is_action_just_pressed(&"element_imbue"):
			mode = Cast.IMBUE
			Audio.sfx(&"ui_move", 1.2)
		if Input.is_action_just_pressed(&"element_clear") and not queue.is_empty():
			queue.clear()
			Audio.sfx(&"ui_move", 0.7)
			queue_changed.emit()
		return true
	if _was_holding:
		_was_holding = false
		holding = false
		GameState.guard_actions(GUARDED)
		if not queue.is_empty() or (GameMode.is_arena() and mode == Cast.IMBUE):
			release(mode)
		mode = Cast.FORWARD
		return true
	holding = false
	return false


func add(element: int) -> void:
	if ElementSpells.OPPOSITE.has(element):
		var other: int = ElementSpells.OPPOSITE[element]
		var at := queue.find(other)
		if at >= 0:
			queue.remove_at(at)
			Audio.sfx(&"shield_block", 1.6)
			queue_changed.emit()
			return
	if (element == E.WATER and queue.has(E.LIGHTNING)) or (element == E.LIGHTNING and queue.has(E.WATER)):
		_self_shock()
		return
	if queue.size() >= 3:
		Audio.sfx(&"ui_error")
		return
	queue.append(element)
	_pose(&"cast_queue")
	preload("res://scripts/vfx/mayhem_fx.gd").charge(player, queue_key(), element)
	Audio.sfx(&"ui_move", 0.9 + 0.12 * queue.size())
	queue_changed.emit()


## Casts the queued combo. Returns false (queue kept) while it is cooling down.
func release(how: int) -> bool:
	var key := queue_key()
	if GameMode.is_arena() and how == Cast.IMBUE:
		if not player.arsenal.conjure(key):
			return false
		queue.clear()
		queue_changed.emit()
		if key != "":
			cast.emit(key, how)
		return true
	if key == "":
		return false
	if cooldown_left(key) > 0.0:
		Audio.sfx(&"ui_error")
		player._toast("%s ready in %.1f s" % [ElementSpells.spell_name(key), cooldown_left(key)])
		return false
	queue.clear()
	queue_changed.emit()
	if not no_cooldowns or not arena_active(get_tree()):
		cooldowns[key] = ElementSpells.cooldown(key)
	tried[key] = true
	var dir: Vector2 = _aim()
	player.facing = dir
	var clip := preload("res://scripts/vfx/mayhem_fx.gd").release(player, key, dir, ["forward", "area", "imbue", "area"][how])
	match how:
		Cast.SELF:
			_pose(&"cast_area")
			support.cast_buff(key)
		Cast.AREA:
			_pose(&"cast_area")
			ElementCaster.cast_area(key, player, clip.pulses)
		Cast.IMBUE:
			var bow := bool(get_meta(&"lab_bow", GameState.equipped_item == &"bow"))
			_pose(&"imbue_bow" if bow else &"imbue_sword")
			imbue_key = key
			imbue_left = ElementSpells.IMBUE_TIME[key.length() - 1]
			VFX.flash(player.sprite, ElementSpells.COLORS[ElementSpells.dominant(key)], 0.25)
			Audio.sfx(&"charge_ready", 1.2)
		_:
			stop_spray()
			_pose(&"cast_area" if key.contains("LL") else (&"cast_raise" if key == "EEE" else &"cast_forward"))
			var node := ElementCaster.cast_forward(key, player, dir, clip)
			if node is ElementCaster.Spray:
				_spray = node
				node.clip = clip
	if key.length() >= 3 and how != Cast.IMBUE:
		player.begin_cast(POSE_FRAMES)
	player.attacked.emit(&"magic")
	cast.emit(key, how)
	return true


## Right stick if pushed, otherwise the way Kiana faces (8 directions).
func _aim() -> Vector2:
	if has_meta(&"lab_aim") and arena_active(get_tree()):
		return get_meta(&"lab_aim")
	var aim := explicit_aim()
	if aim != Vector2.ZERO:
		return aim
	var f: Vector2 = player.facing
	return f.normalized() if f.length() > 0.1 else Vector2.DOWN


## Separate stick intent from facing so chained strikes can use fresh movement input.
func explicit_aim() -> Vector2:
	var aim := Input.get_vector(&"spell_left", &"spell_right", &"spell_up", &"spell_down")
	return aim.normalized() if aim.length() >= 0.45 else Vector2.ZERO


func _self_shock() -> void:
	queue.clear()
	queue_changed.emit()
	VfxPlus.attach(&"zap-hit", player, Vector2(0, -16), 0.45, 0.6)
	var hb := Hitbox.new()
	hb.set_meta(&"queue_shock", true)
	hb.damage = 1
	hb.knockback = 40.0
	hb.position = player.global_position + player.facing * 4.0
	player._on_hurt(hb)
	hb.free()
	_pose(&"self_shock")
	player._toast("Water and Lightning: zap!")


## Kiana's casting animation for this moment (she plays it only while standing still).
func _pose(action: StringName) -> void:
	if player.has_method(&"cast_pose"):
		player.cast_pose(action)


## Sword swings and arrows carry the imbued combo (Kiana and the bow call this).
func infuse(weapon: Hitbox) -> void:
	if imbue_key != "" and imbue_left > 0.0:
		ElementHit.new(imbue_key, true).apply_to(weapon)
