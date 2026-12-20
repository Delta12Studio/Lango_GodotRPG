extends RefCounted
## Elemental feedback. Combat timing and hit tests belong to the caster.
## Indexed in ElementSpells.E order.
const CAST := [&"fury_foxfire", &"sword_wave", &"parry", &"rock_land", &"splash"]
const CONTACT := [&"explosion_small", &"sword_clang", &"counter_hit", &"rock_break", &"splash"]
const LAYERS := preload("res://scripts/vfx/spell_layers.gd")


static func charge(player: Node2D, key: String) -> void:
	if key.is_empty():
		return
	var tier := key.length()
	Audio.sfx(&"sword_charge", 0.9 + tier * 0.21, -13.0 + tier)
	var mote := VfxPlus.attach(&"spell-charge", player, Vector2(-4, 0), 0.16 + tier * 0.1, 0.15)
	if mote:
		mote.add_to_group(&"mayhem_effect")
		mote.z_index = -1
		mote.speed_scale = 3.0
		var fade := mote.create_tween()
		fade.tween_interval(0.13)
		fade.tween_property(mote, "modulate:a", 0.0, 0.2)
		fade.tween_callback(mote.queue_free)


static func release(player: Node2D, key: String, dir: Vector2, mode := "forward") -> Node2D:
	var tier := key.length()
	var clip := LAYERS.play(player, key, dir, mode)
	var element := ElementSpells.dominant(key)
	Audio.sfx(CAST[element], 1.35 - tier * 0.16, -8.0 + tier)
	if tier > 1:
		Audio.sfx(&"shield_up" if mode == "imbue" else &"dash", 1.3 - tier * 0.2, -11.0)
	return clip


static func impact(parent: Node, key: String, pos: Vector2, dir := Vector2.ZERO, major := true) -> void:
	var tick := Engine.get_physics_frames()
	if not major:
		if tick - int(parent.get_meta(&"mayhem_spark_tick", -10)) >= 5:
			parent.set_meta(&"mayhem_spark_tick", tick)
			_show(parent, &"hit-spark", pos, 0.17, 0.12, 2.0, dir.angle())
		return
	var tier := key.length()
	var element := ElementSpells.dominant(key)
	# One accent for a whole chain or volley. Individual targets still get contact FX.
	var accent := tick - int(parent.get_meta(&"mayhem_impact_tick", -30)) >= 12
	if accent:
		parent.set_meta(&"mayhem_impact_tick", tick)
		_accent(element, tier, key)


static func _accent(element: int, tier: int, key: String) -> void:
	Audio.sfx(CONTACT[element], 1.28 - 0.14 * tier, -10.0 + tier)
	if tier == 3:
		Audio.sfx(&"boss_crash" if key.contains("E") else &"hit_heavy", 0.83, -10.0)
	if tier > 1:
		VFX.hitstop(0.045 if tier == 3 else 0.022)


static func _show(parent: Node, effect: StringName, pos: Vector2, scale: float, glow: float, speed: float, angle := 0.0) -> AnimatedSprite2D:
	var sprite := VfxPlus.spawn(effect, pos, scale, glow, angle, parent)
	if sprite:
		sprite.add_to_group(&"mayhem_effect")
		sprite.speed_scale = speed
	return sprite
