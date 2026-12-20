extends RefCounted
## Imbued weapon hits carry ElementHit payloads. Extra hits
## go through Enemy's ordinary damage path but never proc another weapon burst.
const FIELD := preload("res://scripts/items/mayhem_field.gd")
const FX := preload("res://scripts/vfx/mayhem_fx.gd")
const GROUND := {
	"FF": "fire", "II": "ice", "WW": "water", "FW": "steam", "IW": "ice", "EW": "mud",
	"FFF": "fire", "III": "ice", "WWW": "water", "FFL": "fire", "IIL": "ice",
	"FFE": "lava", "FEE": "lava", "IIE": "ice", "IEE": "ice", "FEW": "steam",
	"FFW": "steam", "FWW": "steam", "IIW": "ice", "IWW": "ice", "IEW": "mud",
	"EEW": "mud", "EWW": "mud",
}


static func _key(weapon: Hitbox) -> String:
	var hit := weapon.infusion as ElementHit
	return hit.key if hit and hit.imbue else ""


## Return whether this swing also fires Kiana's crescent, even below full health.
static func swing(hero: Node2D, blade: Hitbox, dir: Vector2, heavy: bool, spin := false) -> bool:
	var key := _key(blade)
	if key.is_empty():
		return false
	blade.add_to_group(&"mayhem_effect")
	blade.set_meta(&"heavy", heavy)
	if spin:
		FX.LAYERS.play(hero, key, dir, "area")
	else:
		FX.LAYERS.slash(hero, key, dir, heavy)
	if key == "FFF":
		return true
	if key == "WWW" or key == "EEE" or (heavy and key == "III"):
		# This attack extends the sword beyond its normal reach. Leave the
		# inner range for the blade itself so it still lands the combo hit.
		blade.set_meta(&"discharged", true)
		var origin := hero.global_position
		var radius := 84.0 if heavy else 60.0
		var center := origin + dir * radius * 0.62
		ElementCaster.zone(hero, origin, radius, dir, 0.62)
		if not FIELD.clear_path(hero, origin, center):
			return false
		var parent := hero.get_parent()
		FX.impact(parent, key, center, dir, heavy)
		var hit := ElementHit.new(key)
		hit.secondary = true
		if key == "WWW":
			hit.knockback = 340.0
		for foe in ElementCaster.foes(hero.get_tree()):
			var offset := foe.global_position - origin
			if offset.length() <= 32.0 or offset.length() > radius:
				continue
			if offset.normalized().dot(dir) >= 0.62 and FIELD.clear_path(hero, origin, foe.global_position):
				hit.strike(foe, 4 if heavy else 2, hero)
		if heavy and GROUND.has(key):
			FIELD.place(hero, center, GROUND[key], 32.0)
	return false


static func wave_launched(wave: EffectHitbox, heavy: bool) -> void:
	var key := _key(wave)
	if key.is_empty():
		return
	wave.add_to_group(&"mayhem_effect")
	if key != "FFF":
		return
	# Only the normal full-health finisher earns a puzzle-capable sword wave.
	if not heavy or GameState.health < GameState.max_health:
		wave.add_to_group(&"mayhem_bonus_wave")
	var origin := wave.global_position
	var dir := Vector2.RIGHT.rotated(wave.global_rotation)
	var query := PhysicsRayQueryParameters2D.create(wave.source.global_position, origin + dir * wave.max_distance, 1 | 32)
	var wall := wave.get_world_2d().direct_space_state.intersect_ray(query)
	if wall:
		wave.max_distance = (Vector2(wall.position) - origin).dot(dir) - 6.0
		if wave.max_distance <= 0.0:
			wave.active = false
			wave.queue_free()
			return
	wave.set_meta(&"heavy", heavy)
	VfxPlus.attach(&"fireball", wave, Vector2.ZERO, 0.32, 0.35)


static func _show(parent: Node, effect: StringName, pos: Vector2, scale: float, angle := 0.0) -> void:
	var sprite := VfxPlus.spawn(effect, pos, scale, 0.2, angle, parent)
	if sprite:
		sprite.add_to_group(&"mayhem_effect")
		sprite.speed_scale = 2.4


static func loose(arrow: Arrow) -> void:
	var key := _key(arrow)
	if key.is_empty():
		return
	arrow.add_to_group(&"mayhem_effect")
	var aura := preload("res://scripts/vfx/weapon_aura.gd").new()
	aura.bolt = arrow
	aura.recipe = key
	arrow.add_child(aura)
	if key.length() < 2:
		return
	if key.contains("II"):
		# One arrow from inventory. Outriders cannot activate switches,
		# split again or detonate, even if they land before the main shaft.
		VfxPlus.attach(&"ice-lance", arrow, Vector2.ZERO, 0.36, 0.4)
		var count := 2 if key == "III" else 1
		for side in [-1, 1]:
			for i in range(1, count + 1):
				var shard := Arrow.new()
				shard.is_shard = true
				shard.shooter = arrow.shooter
				shard.direction = arrow.direction.rotated(side * i * 0.30)
				shard.position = arrow.position - arrow.direction * 7.0
				shard.collision_mask = 1 | 32
				shard.damage = 1
				var payload := ElementHit.new(key)
				payload.secondary = true
				payload.apply_to(shard)
				shard.add_to_group(&"mayhem_effect")
				arrow.get_parent().add_child(shard)
				VfxPlus.attach(&"ice-lance", shard, Vector2.ZERO, 0.27, 0.32)
	elif key.contains("EE"):
		arrow.pierce_left = 4 if key == "EEE" else 1
		var stone := Sprite2D.new()
		stone.texture = load("res://assets/vfx/pixelfx/boulder/sheet.png")
		stone.region_enabled = true
		stone.region_rect = Rect2(35, 67, 25, 20)
		stone.scale = Vector2.ONE * (1.1 if key == "EEE" else 0.7)
		arrow.add_child(stone)
	elif key.contains("FF"):
		VfxPlus.attach(&"fireball", arrow, Vector2.ZERO, 0.62 if key == "FFF" else 0.38, 0.5)
	if key.length() == 3:
		arrow.damage += 2
		if key.contains("WW"):
			arrow.knockback = 340.0


## Called after armour. One burst per attack, even in a crowd or on a pierce.
static func impact(weapon: Hitbox, foe: Enemy, key: String) -> void:
	FIELD.react(foe, foe.global_position, 10.0, key)
	if weapon is Arrow and not weapon.has_meta(&"discharged"):
		var effects := [&"small-explosion", &"ice-shatter", &"zap-hit", &"dirt-explosion", &"splash"]
		for i in key.length():
			var element := ElementSpells.LETTERS.find(key[i])
			var offset := Vector2.RIGHT.rotated(i * TAU / key.length()) * (key.length() - 1) * 4
			_show(foe.get_parent(), effects[element], foe.global_position + offset, 0.23 + i * 0.05)
	if key.length() == 1 or weapon.has_meta(&"discharged"):
		return
	var bow := weapon is Arrow
	var heavy := bow or bool(weapon.get_meta(&"heavy", false))
	if not heavy and (key.length() == 2 or key == "FFF"):
		return
	var source: Node2D = weapon.shooter if bow else weapon.source
	if not is_instance_valid(source) or not source.is_inside_tree():
		return
	weapon.set_meta(&"discharged", true)
	var pos := foe.global_position
	var big := key.length() == 3
	var dir := source.global_position.direction_to(pos)
	FX.impact(source.get_parent(), key, pos, dir, heavy)
	if bow and key == "FFF":
		_show(source.get_parent(), &"meteor", pos, 0.66)
	var hit := ElementHit.new(key)
	hit.secondary = true
	if key.contains("L"):
		_chain(source, foe, hit, bow)
		if key.count("L") >= 2 or key.length() == 2:
			return
	var radius := 32.0
	if big:
		radius = 56.0 if heavy else 38.0
	if key.contains("WW"):
		hit.knockback = 300.0
		radius += 12.0
	if GROUND.has(key) and heavy:
		FIELD.place(source, pos, GROUND[key], radius * 0.75)
	ElementCaster.zone(source, pos, radius)
	for other in ElementCaster.foes(source.get_tree()):
		if other == foe or other.global_position.distance_to(pos) > radius:
			continue
		if FIELD.clear_path(source, pos, other.global_position):
			hit.strike(other, 4 if big and heavy else 2, source)


## Swords relay from foe to foe. Arrows fork from the impact point.
static func _chain(source: Node2D, first: Enemy, hit: ElementHit, fork: bool) -> void:
	var candidates := ElementCaster.foes(source.get_tree())
	candidates.erase(first)
	var start := first.global_position
	var at := start
	var links := hit.key.count("L") + (2 if hit.key.length() == 3 else 0)
	for i in links:
		var nearest: Enemy
		var reach := 94.0 if fork else 72.0
		for target in candidates:
			var distance := at.distance_to(target.global_position)
			if distance < reach and FIELD.clear_path(source, at, target.global_position):
				nearest = target
				reach = distance
		if not nearest:
			break
		candidates.erase(nearest)
		var end := nearest.global_position
		ElementCaster.draw_arc(at, end, source.get_parent())
		hit.strike(nearest, 3 if hit.key.length() == 3 else 2, source)
		at = start if fork else end
