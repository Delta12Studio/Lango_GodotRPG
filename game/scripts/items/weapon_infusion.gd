extends RefCounted
## One charge per successful cast. Each weapon hitbox keeps the charge it launched
## with, so changing spells never changes an arrow already in flight.
enum Element { VERDANT, FIRE, ICE, RADIANCE }
const COLORS := [Color("#80f9a0"), Color("#ff9152"), Color("#80eaff"), Color("#ffe475")]
const SPLASH_RADIUS := 40.0
const BOUNCE_RANGE := 100.0
const TINT := preload("res://scripts/items/infusion.gdshader")
static var _materials := {}

var element: int
var healed := false


func _init(index: int) -> void:
	element = index


func apply_to(weapon: Hitbox) -> void:
	weapon.infusion = self
	if not _materials.has(element):
		var material := ShaderMaterial.new()
		material.shader = TINT
		material.set_shader_parameter(&"element", COLORS[element])
		_materials[element] = material
	weapon.material = _materials[element]


## Called by the enemy only after its armour and invulnerability checks.
func on_hit(foe: Enemy, weapon: Hitbox, crystal_scale: float) -> int:
	var arrow := weapon as Arrow
	var spot := foe.global_position + Vector2.UP * 10
	match element:
		Element.VERDANT:
			if arrow:
				var vines := VFX.spawn(&"thorns", foe.global_position + Vector2.LEFT * 14)
				vines.scale = Vector2.ONE * 0.26
				vines.speed_scale = 2.5
				if not foe.has_signal(&"defeated"):
					foe.thorn_left = 0.85
				return 1
			if not healed and GameState.health < GameState.max_health and GameState.health > 0:
				healed = true
				GameState.heal(1)
				VFX.spawn(&"collect-burst", weapon.source.global_position + Vector2.UP * 15).modulate = COLORS[element]
				Audio.sfx(&"pickup_heart")
		Element.FIRE:
			if arrow:
				var blast := VFX.spawn(&"small-explosion", spot + Vector2.DOWN * 16)
				blast.scale = Vector2.ONE * 0.34
				blast.speed_scale = 4.0
				Audio.sfx(&"explosion_small", 1.4)
				for other in _nearby(foe, SPLASH_RADIUS):
					secondary_hit(other, spot, 2)
				return 1
			foe.ignite()
		Element.ICE:
			if arrow or foe.chill_left > 0.0:
				foe._freeze(crystal_scale)
			else:
				foe.chill_left = 2.0
				VFX.spawn(&"hit-spark", spot).modulate = COLORS[element]
		Element.RADIANCE:
			if arrow:
				var nearest: Enemy
				var best := INF
				for other in _nearby(foe, BOUNCE_RANGE):
					var distance := spot.distance_squared_to(other.global_position)
					if distance < best:
						nearest = other
						best = distance
				if nearest:
					arrow.bounce(foe, nearest)
	return 0


func _nearby(foe: Enemy, radius: float) -> Array[Enemy]:
	var result: Array[Enemy] = []
	var space := foe.get_world_2d().direct_space_state
	for other in foe.get_tree().get_nodes_in_group(&"enemies"):
		if not other is Enemy or other == foe or not other.active or other.hp <= 0:
			continue
		if other.is_queued_for_deletion() or not other.hurtbox.monitoring or other.hurtbox.is_invulnerable():
			continue
		if foe.global_position.distance_to(other.global_position) > radius:
			continue
		var ray := PhysicsRayQueryParameters2D.create(foe.global_position, other.global_position, 1 | 32)
		if space.intersect_ray(ray).is_empty():
			result.append(other)
	return result


## Plain damage, with the target's normal armour, reactions and death handler.
## No player attack layer, puzzle triggers, mana gain or recursive infusions.
static func secondary_hit(foe: Enemy, origin: Vector2, amount: int) -> void:
	var hit := Hitbox.new()
	hit.damage = amount
	hit.knockback = 45.0 if amount > 1 else 0.0
	hit.position = origin
	foe._on_hurt(hit)
	hit.free()
