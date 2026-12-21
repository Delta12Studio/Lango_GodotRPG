class_name FuryBoss
extends FuryFoe
## Base for the four fury-survivors bosses (Kitsune Empress, Harpy Queen, Dryad Queen,
## Banshee Reaper), remade for Kiana's combat: every attack is telegraphed (white =
## block or parry, red = dodge, red floor markers for area attacks), patterns are
## readable, and below `rage_at` of her health the boss enrages (shorter cooldowns,
## a little faster, a rage-only attack). Works in a BossArena (signals, awaken(),
## _apply_air()) and in the training ground's trials (starts awake).
##
## Subclasses fill `attacks` ({name, cooldown, rage_only?, min_range?, max_range?})
## and implement `_attack(name)` as a coroutine built from the helpers below. Each
## helper checks `_alive(gen)` so a parry or death cancels the rest of the attack.

signal health_changed(hp: int, max_hp: int)
signal phase_changed(phase: int)
signal defeated

const SPRITE_Y := -39.0

@export var display_name: String = "Boss"
@export var rage_at: float = 0.5
@export var keep_range: float = 70.0

var attacks: Array[Dictionary] = []
var phase := 1
var awake := false
var busy := false
var move_vel := Vector2.ZERO    ## velocity while an attack is running
var _gen := 0
var _cd: Dictionary = {}
var _air_height := 0.0
var _minions: Array = []
var _fade_tween: Tween
var telegraph: BossTelegraph
@onready var shadow: Node2D = get_node_or_null(^"Shadow")


func _ready() -> void:
	super()
	telegraph = BossTelegraph.new()
	add_child(telegraph)
	_reset_cooldowns()


func _reset_cooldowns() -> void:
	for a in attacks:
		_cd[a.name] = randf_range(0.5, 1.5) + a.cooldown * 0.3


func reset_enemy() -> void:
	_interrupted()
	super()
	if phase == 2:
		move_speed /= 1.2
	phase = 1
	_reset_cooldowns()


func awaken() -> void:
	awake = true


func _apply_air() -> void:
	sprite.position.y = SPRITE_Y - _air_height
	if shadow:
		var s := clampf(1.0 - _air_height / 300.0, 0.45, 1.0)
		shadow.scale = Vector2(s, s)


func _alive(gen: int) -> bool:
	return is_instance_valid(self) and is_inside_tree() and gen == _gen and hp > 0


func _wait(t: float) -> void:
	await get_tree().create_timer(t, false, true).timeout


func _interrupted() -> void:
	_gen += 1
	if _fade_tween and _fade_tween.is_valid():
		_fade_tween.kill()
	sprite.modulate.a = 1.0
	hurtbox.set_deferred(&"monitoring", true)
	busy = false
	move_vel = Vector2.ZERO
	telegraph.clear()
	strike(false)


func _on_hurt(hb: Hitbox) -> void:
	super(hb)
	health_changed.emit(maxi(hp, 0), max_hp)
	if hp > 0 and phase == 1 and float(hp) / max_hp <= rage_at:
		phase = 2
		move_speed *= 1.2
		phase_changed.emit(2)
		VFX.spawn(&"exclamation", global_position + Vector2(0, -70))
		Audio.sfx(&"boss_roar")


func _die() -> void:
	_gen += 1
	telegraph.clear()
	for m in _minions:
		if is_instance_valid(m) and m.has_method(&"_die"):
			m.hp = 0
			m._die()
	Audio.sfx(&"boss_defeat")
	VFX.shake(5.0, 0.4)
	defeated.emit()
	super()


func _ai(delta: float) -> void:
	var d := to_player()
	if not awake or d == Vector2.INF:
		velocity = Vector2.ZERO
		_play(&"idle")
		return
	for k in _cd:
		_cd[k] -= delta * (1.35 if phase == 2 else 1.0)
	if busy:
		velocity = move_vel
		return
	# approach to a comfortable range, then strafe
	var want := d - d.normalized() * keep_range
	if want.length() > 10.0:
		walk_towards(want, move_speed, delta, 400.0)
	else:
		walk_towards(d.normalized().orthogonal() * 0.5, move_speed * 0.5, delta, 400.0)
		face(d)
	var choice := _pick(d.length())
	if choice != "":
		_run(choice)


func _pick(dist: float) -> String:
	var ready: Array = []
	for a in attacks:
		if _cd[a.name] > 0.0 or (a.get("rage_only", false) and phase < 2):
			continue
		if dist < a.get("min_range", 0.0) or dist > a.get("max_range", 9999.0):
			continue
		ready.append(a)
	if ready.is_empty():
		return ""
	var a: Dictionary = ready.pick_random()
	return a.name


func _run(attack_name: String) -> void:
	if busy or not request_attack():
		return
	for a in attacks:
		if a.name == attack_name:
			_cd[attack_name] = a.cooldown
	busy = true
	move_vel = Vector2.ZERO
	var gen := _gen
	await _attack(attack_name, gen)
	if _alive(gen):
		busy = false
		move_vel = Vector2.ZERO
		release_attack()
		_play(&"idle")


## Subclasses: the attack itself.
func _attack(_attack_name: String, _gen_id: int) -> void:
	pass


# ------------------------------------------------------------------ attack helpers

## Wind-up pose with a white or red pulse, facing Kiana. Returns false if cancelled.
func tell(red: bool, time: float, sound: StringName = &"", gen := -1) -> bool:
	var d := to_player()
	if d == Vector2.INF:
		return false
	begin_windup(d, red, time, sound)
	await _wait(time)
	return _alive(gen)


## Fan of bolts aimed at Kiana: `count` over `spread` radians.
func bolt_fan(frames: SpriteFrames, count: int, spread: float, speed: float, dmg: int) -> void:
	var d := to_player()
	if d == Vector2.INF:
		return
	_play(&"attack", true)
	for i in count:
		var a := 0.0 if count == 1 else -spread / 2.0 + spread * i / (count - 1)
		var b := EnemyBolt.create(position + Vector2(0, -6) + d.normalized() * 14.0, d.normalized().rotated(a) * speed, frames, dmg)
		b.life = 4.0
		get_parent().add_child(b)


## Ring of bolts all round, turned by `offset` radians.
func bolt_ring(frames: SpriteFrames, count: int, offset: float, speed: float, dmg: int) -> void:
	_play(&"attack", true)
	for i in count:
		var dir := Vector2.from_angle(offset + TAU * i / count)
		var b := EnemyBolt.create(position + Vector2(0, -6) + dir * 14.0, dir * speed, frames, dmg)
		b.life = 4.0
		get_parent().add_child(b)


## Calls `count` minions around the boss; at most `cap` alive at once.
func summon(scene_path: String, count: int, radius: float, cap: int) -> void:
	_minions = _minions.filter(func(m): return is_instance_valid(m))
	var n := mini(count, cap - _minions.size())
	for i in n:
		var m: Node2D = load(scene_path).instantiate()
		var angle := TAU * i / maxi(n, 1) + randf()
		var at := position   # the boss's own place, when walls are all around
		for turn in 8:
			var way := Vector2.from_angle(angle + TAU * turn / 8.0)
			# 14 px further than the spot, so the whole minion fits in front of the wall.
			if open_spot(global_position, global_position + way * (radius + 14.0)):
				at = position + way * radius
				break
		m.position = at
		get_parent().add_child(m)
		_minions.append(m)
		VFX.spawn(&"poof", m.global_position + Vector2(0, -6))


## Red lane on the floor, then a straight rush along it. Returns false if cancelled.
func dash(time_tell: float, speed: float, time: float, dmg: int, gen: int) -> bool:
	var d := to_player()
	if d == Vector2.INF:
		return false
	var dir := d.normalized()
	telegraph.show_line(global_position, dir, speed * time, 26.0, time_tell)
	if not await tell(true, time_tell, &"", gen):
		return false
	telegraph.clear()
	face(dir)
	_play(&"attack", true)
	strike(true, dmg, 220.0)
	move_vel = dir * speed
	await _wait(time)
	if not _alive(gen):
		return false
	strike(false)
	move_vel = Vector2.ZERO
	return true


## Red circles at Kiana's feet, `count` times; each lands after `delay`.
func slams(count: int, radius: float, delay: float, interval: float, dmg: int, gen: int) -> bool:
	for i in count:
		var p := player()
		if p == null:
			return false
		var at := p.global_position
		var mark := BossTelegraph.new()
		get_parent().add_child(mark)
		mark.show_circle(at, radius, delay)
		face(at - global_position)
		_play(&"windup", true)
		_land_slam.call_deferred(mark, at, radius, delay, dmg, gen)
		await _wait(interval)
		if not _alive(gen):
			return false
	await _wait(delay)
	return _alive(gen)


func _land_slam(mark: BossTelegraph, at: Vector2, radius: float, delay: float, dmg: int, gen: int) -> void:
	await _wait(delay)
	if is_instance_valid(mark):
		mark.queue_free()
	if not _alive(gen):
		return
	_play(&"attack", true)
	VFX.spawn(&"dirt-explosion", at)
	VFX.shake(2.5, 0.15)
	Audio.sfx(&"boss_smash")
	var hb := Hitbox.new()
	hb.collision_layer = 16
	hb.collision_mask = 0
	hb.damage = dmg
	hb.knockback = 180.0
	hb.hit_once = true
	hb.unblockable = true
	hb.source = self
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = radius
	cs.shape = c
	hb.add_child(cs)
	hb.global_position = at
	get_parent().add_child(hb)
	get_tree().create_timer(0.12, false, true).timeout.connect(hb.queue_free)


## True if `spot` is floor that Kiana could walk to in a straight line from `from`.
func open_spot(from: Vector2, spot: Vector2) -> bool:
	var space := get_world_2d().direct_space_state
	var q := PhysicsRayQueryParameters2D.create(from + Vector2(0, -4), spot + Vector2(0, -4), 1 | 32)
	q.exclude = [get_rid()]
	return space.intersect_ray(q).is_empty()


## Fades out and reappears `distance` px from Kiana (behind her if `behind`).
func blink(time: float, distance: float, behind: bool, gen: int) -> bool:
	hurtbox.set_deferred(&"monitoring", false)
	_fade_tween = create_tween()
	_fade_tween.tween_property(sprite, "modulate:a", 0.0, time)
	await _wait(time)
	if not _alive(gen):
		return false
	var p := player()
	if p:
		var back := -(p.get(&"facing4") as Vector2) if behind and p.get(&"facing4") != null else Vector2.from_angle(randf() * TAU)
		for i in 8:
			var dir: Vector2 = back if i == 0 else Vector2.from_angle(randf() * TAU)
			var spot: Vector2 = p.global_position + dir.normalized() * distance
			if open_spot(p.global_position, spot):
				global_position = spot
				break
	face(to_player())
	_fade_tween = create_tween()
	_fade_tween.tween_property(sprite, "modulate:a", 1.0, 0.3)
	hurtbox.set_deferred(&"monitoring", true)
	await _wait(0.3)
	return _alive(gen)
