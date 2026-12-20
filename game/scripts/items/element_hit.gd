class_name ElementHit
extends RefCounted
## What an element spell, or a sword or arrow imbued with a combo, does to a foe it hits.
## Enemies call on_hit() after their armour checks (Enemy._spell_damage), like the old
## weapon infusions, so every enemy and boss resolves it the same way.
## Reactions: wet doubles lightning damage, chill on a wet foe freezes it, fire thaws ice and
## dries the wet, water and ice put out burning. STUDIO.md "Element magic".
const E := ElementSpells.E
const TINT := preload("res://scripts/items/infusion.gdshader")
static var _materials := {}

var key: String
var counts: Array[int]
## Imbued sword or bow (false for the spell itself).
var imbue := false
var secondary := false
const FIELD := preload("res://scripts/items/mayhem_field.gd")
## Extra chill stacks (Ice x2 shards freeze in one hit).
var chill := 0
var knockback := 0.0
var stun := 0.0


func _init(combo: String, imbued := false) -> void:
	key = combo
	counts = ElementSpells.counts(combo)
	imbue = imbued
	chill = counts[E.ICE]
	if counts[E.EARTH] > 0:
		knockback = 200.0 + 60.0 * counts[E.EARTH]
		stun = [0.0, 0.0, 0.5, 1.0][counts[E.EARTH]]


## Hitbox carrying this payload, for damage dealt directly by a spell.
func hitbox(damage: int, source: Node2D, at: Vector2) -> Hitbox:
	var hb := Hitbox.new()
	hb.damage = damage
	hb.knockback = knockback if knockback > 0.0 else 60.0
	hb.source = source
	hb.position = at
	hb.infusion = self
	return hb


## Deals `damage` to `foe` through its normal hurt path (armour, flinch, death, boss bar).
func strike(foe: Enemy, damage: int, source: Node2D) -> void:
	if not is_instance_valid(foe) or foe.hp <= 0 or foe.is_queued_for_deletion():
		return
	if not foe.hurtbox.monitoring:
		return
	var hb := hitbox(damage, source, source.global_position if is_instance_valid(source) else foe.global_position)
	foe._on_hurt(hb)
	hb.free()


## Tints the weapon in the combo's main colour while it is imbued.
func apply_to(weapon: Hitbox) -> void:
	weapon.infusion = self
	var e := ElementSpells.dominant(key)
	if not _materials.has(e):
		var material := ShaderMaterial.new()
		material.shader = TINT
		material.set_shader_parameter(&"element", ElementSpells.COLORS[e])
		_materials[e] = material
	weapon.material = _materials[e]


## Called by the enemy after armour and invulnerability. Returns extra damage.
func on_hit(foe: Enemy, weapon: Hitbox, _crystal_scale: float) -> int:
	var status := ElementStatus.of(foe)
	var extra := 0
	var was_frozen := foe.frozen
	var was_wet := status.wet > 0.0
	if not secondary and foe.frozen and (key.contains("F") or key.contains("E") or key.contains("L") or (imbue and weapon.damage >= 4)):
		FIELD.shatter(foe, key.contains("F"), key.contains("L"))
		extra += 3
	if not secondary and key.contains("L") and status.wet > 0.0 and not imbue:
		FIELD.conduct(foe)
	if imbue and counts[E.EARTH] > 0:
		extra += 2
	if counts[E.LIGHTNING] > 0 and status.wet > 0.0:
		extra += weapon.damage + extra   # wet foes take double lightning damage
		status.dry()
		status.number_tag = "x2"
	if counts[E.FIRE] > 0:
		if was_frozen:
			# fire melts the ice at once and sets the foe alight
			status.thaw()
			status.dry()
			if counts[E.WATER] == 0:
				status.ignite(1.0 + 2.0 * counts[E.FIRE])
		elif counts[E.WATER] == 0:
			if status.wet > 0.0:
				status.dry()
			else:
				status.ignite(1.0 + 2.0 * counts[E.FIRE])
	if not secondary and not was_frozen and ((counts[E.WATER] > 0 and status.burning > 0.0) or (counts[E.FIRE] > 0 and was_wet)):
		FIELD.steam(foe)
	if counts[E.WATER] > 0:
		status.soak(6.0)
	if counts[E.ICE] > 0:
		status.put_out()
		status.chill(chill)
	if counts[E.LIGHTNING] > 0:
		status.shock()
		if imbue and key == "L":
			status.jump_from(weapon.source, 2)
	if stun > 0.0 and not ElementStatus.is_boss(foe):
		foe._stun = maxf(foe._stun, stun)
	status.last_element = ElementSpells.dominant(key)
	if not secondary and status.burning > 0.0 and key.contains("F"):
		FIELD.arm(foe)
	if imbue:
		preload("res://scripts/items/mayhem_weapon.gd").impact(weapon, foe, key)
	return extra
