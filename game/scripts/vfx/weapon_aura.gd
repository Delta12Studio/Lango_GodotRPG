extends Node2D
## Weapon phases follow real inputs. No sword playback on an arrow or vice versa.
const PART := preload("res://scripts/vfx/directional_part.gd")
const FLAME := preload("res://scripts/player/held_flame.gd")
var hero: Node2D
var bolt: Node2D
var recipe := ""
var active: Node2D
var current := ""
var finishing := false
var aim := Vector2.RIGHT


static func begin(player: Node2D, phase: String, dir: Vector2) -> void:
	var aura = player.elements.get_node_or_null("WeaponAura")
	if aura:
		aura.recipe = player.elements.imbue_key
		aura.finishing = false
		aura.global_position = player.global_position.round()
		aura._switch(phase, dir)
		if phase == "charge":
			aura._align_draw()


func _switch(phase: String, dir: Vector2) -> void:
	if is_instance_valid(active):
		active.hide()
		active.queue_free()
	active = null
	current = phase
	aim = dir
	visible = phase != "" and recipe != ""
	if not visible:
		return
	var mode := "bow" if bolt or phase == "charge" else "sword"
	var path := FLAME.fit(recipe, dir, phase) if mode == "sword" else PART.resolve(recipe, mode, dir, phase)
	active = PART.play(self, global_position, recipe, mode, path)
	if active and phase in FLAME.SWINGS:
		active.led = true


func _ready() -> void:
	top_level = true
	process_priority = 1   # after Kiana's sprite has turned its page
	visible = false
	if bolt:
		_switch("arrow_start", bolt.direction)
		_follow_arrow()


func _follow_arrow() -> void:
	if is_instance_valid(active):
		var tip: Vector2 = active.anchor("projectile_tip") - active.anchor("projectile_center")
		global_position = (bolt.global_position + bolt.launch_offset(tip)).round()


func _align_draw() -> void:
	if not is_instance_valid(active):
		return
	# Imbuing uses draw frames 1,1,2,2,2,1. A shot uses 0,1,2,3.
	var frame: int = hero.sprite.frame
	if hero.state != hero.State.BOW:
		frame = 2 if frame in [2, 3, 4] else 1
	active.visible = frame in [1, 2]
	active.position = active.anchor("bow_hand") - active.anchor("bow_release") if frame == 1 else Vector2.ZERO


## A swing's art and Kiana's body have the same frames. Following her page instead of a second
## clock changes both on the same drawn frame.
func _process(_delta: float) -> void:
	if not bolt and is_instance_valid(active) and active.led and hero.sprite.animation.begins_with("magic_" + current):
		active.show_frame(hero.sprite.frame)


func _physics_process(_delta: float) -> void:
	if bolt:
		if not is_instance_valid(active) and current == "arrow_start":
			_switch("arrow", bolt.direction)
		_follow_arrow()
		return
	global_position = hero.global_position.round()
	var key: String = hero.elements.imbue_key
	var enabled: bool = hero.elements.active() and hero.state != hero.State.DEAD
	# An already released blade carries its payload through the contact window.
	# Expiration during startup still lets the physical swing take over.
	if enabled and key == "" and hero.state == hero.State.ATTACK and is_instance_valid(hero._blade):
		if hero._blade.active and hero._blade.infusion:
			return
	if key == "" or not enabled:
		if recipe != "":
			_switch("", aim)
			recipe = ""
		return
	if recipe != key:
		_switch("", aim)
		recipe = key
	if hero.state == hero.State.ATTACK:
		if current == "slash_3" and not finishing and hero._swung and hero._t >= 0.20:
			finish_at(hero, hero.global_position + aim * 40)
		return
	# An imbue can outlive its weapon pose. Keep its gameplay timer independent
	# of what is actually in Kiana's hands, including interrupted casts.
	var next := ""
	if hero.state == hero.State.BOW and not hero._bow_fired:
		next = "charge"
	elif hero.state == hero.State.CHARGE_SPIN:
		next = "spin_charge"
	elif hero.state in [hero.State.MOVE, hero.State.CAST] and hero._pose_left > 0.0:
		var animation := String(hero.sprite.animation)
		if animation.begins_with("imbue_bow_"):
			next = "charge"
		elif animation.begins_with("imbue_sword_"):
			next = "infuse"
	if current != next or (next != "" and PART.heading(aim) != PART.heading(hero.facing)):
		_switch(next, hero.facing)
	if next == "charge":
		_align_draw()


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
