extends Node2D
## Weapon phases follow real inputs. No sword playback on an arrow or vice versa.
const PART := preload("res://scripts/vfx/directional_part.gd")
var hero: Node2D
var bolt: Node2D
var recipe := ""
var active: Node2D
var current := ""
var bow_ready := false
var finishing := false
var aim := Vector2.RIGHT


static func begin(player: Node2D, phase: String, dir: Vector2) -> void:
	var aura = player.elements.get_node_or_null("WeaponAura")
	if aura:
		aura.recipe = player.elements.imbue_key
		aura.bow_ready = phase == "charge"
		aura.finishing = false
		aura._switch(phase, dir)


func _switch(phase: String, dir: Vector2) -> void:
	if is_instance_valid(active):
		active.hide()
		active.queue_free()
	current = phase
	aim = dir
	if phase == "" or recipe == "":
		return
	var mode := "bow" if bolt or phase == "charge" else "sword"
	var path := PART.resolve(recipe, mode, dir, phase)
	active = PART.play(self, global_position, recipe, mode, path)


func _ready() -> void:
	top_level = true
	if bolt:
		global_position = bolt.global_position.round()
		_switch("arrow_start", bolt.direction)


func _physics_process(_delta: float) -> void:
	if bolt:
		global_position = bolt.global_position.round()
		if not is_instance_valid(active) and current == "arrow_start":
			_switch("arrow", bolt.direction)
		return
	global_position = hero.global_position.round()
	var key: String = hero.elements.imbue_key
	visible = hero.elements.active() and hero.state != hero.State.DEAD
	# An already released blade carries its payload through the contact window.
	# Expiration during startup still lets the physical swing take over.
	if visible and key == "" and hero.state == hero.State.ATTACK and is_instance_valid(hero._blade):
		if hero._blade.active and hero._blade.infusion:
			return
	if key == "" or not visible:
		if recipe != "":
			_switch("expire" if visible and hero.elements.imbue_left <= 0.0 else "", aim)
			recipe = ""
		return
	if recipe != key:
		recipe = key
		_switch("charge" if bow_ready else "infuse", hero.facing)
	if hero.state == hero.State.ATTACK:
		if current == "slash_3" and not finishing and hero._swung and hero._t >= 0.20:
			finish_at(hero, hero.global_position + aim * 40)
		return
	if hero.state == hero.State.BOW:
		if hero._bow_fired and current == "charge":
			_switch("", aim)
		return
	if current == "infuse" and is_instance_valid(active):
		return
	var next := "spin_charge" if hero.state == hero.State.CHARGE_SPIN else ("charge" if bow_ready else "aura")
	if current != next or PART.heading(aim) != PART.heading(hero.facing) or not is_instance_valid(active):
		_switch(next, hero.facing)


static func finish_at(player: Node2D, at: Vector2) -> void:
	var aura = player.elements.get_node_or_null("WeaponAura")
	if not aura or aura.finishing or aura.current != "slash_3":
		return
	aura.finishing = true
	var path := PART.resolve(aura.recipe, "sword", aura.aim, "finisher")
	var part = PART.play(player.get_parent(), at, aura.recipe, "sword", path)
	if part:
		part.clip_from(player.global_position)


static func arrow_hit(arrow: Node2D, at: Vector2, wall: bool) -> void:
	var key: String = arrow.infusion.key
	var path := PART.resolve(key, "bow", arrow.direction, "impact_wall" if wall else "impact")
	var hit = PART.play(arrow.get_parent(), at, key, "bow", path)
	if not hit or wall:
		return
	var residue := PART.resolve(key, "bow", arrow.direction, "residue")
	if residue == "":
		return
	var mark = PART.play(arrow.get_parent(), at, key, "bow", residue)
	if mark:
		mark.clip_from(at)
		mark.create_tween().tween_callback(_end_mark.bind(mark, key, arrow.direction)).set_delay(0.7)


static func _end_mark(mark: Node2D, key: String, dir: Vector2) -> void:
	PART.play(mark.get_parent(), mark.global_position, key, "bow", PART.resolve(key, "bow", dir, "residue_end"))
	mark.queue_free()
