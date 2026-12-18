extends RefCounted
## Training-ground feedback only. Combat timing and hit tests belong to the caster.
## Indexed in ElementSpells.E order.
const CAST := [&"fury_foxfire", &"sword_wave", &"parry", &"rock_land", &"splash"]
const CONTACT := [&"explosion_small", &"sword_clang", &"counter_hit", &"rock_break", &"splash"]
const BURST := [&"small-explosion", &"ice-shatter", &"zap-hit", &"dirt-explosion", &"splash"]
const SPEED := [6.8, 4.0, 1.8, 4.6, 3.2]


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


static func release(player: Node2D, key: String, dir: Vector2, mode := "forward") -> void:
	var tier := key.length()
	var parent := player.get_parent()
	var pos := player.global_position
	var element := ElementSpells.dominant(key)
	Audio.sfx(CAST[element], 1.35 - tier * 0.16, -8.0 + tier)
	if tier > 1:
		Audio.sfx(&"shield_up" if mode == "imbue" else &"dash", 1.3 - tier * 0.2, -11.0)
	if tier == 3:
		var circle := _show(parent, &"magic-circle-cast", pos, 0.44, 0.15, 4.5)
		if circle:
			circle.z_index = -1
		if mode != "imbue" and key.contains("LL"):
			_storm(parent)
	if mode == "forward" and tier > 1:
		var puff := _show(parent, &"poof", pos - dir * 8.0, tier * 0.085, 0, 3.8)
		if puff:
			puff.z_index = -1
			puff.create_tween().tween_property(puff, "position", -dir * 13.0, 0.28).as_relative()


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
	var scale := (0.09 + tier * 0.085) * (1.0 if accent else 0.65)
	var burst: AnimatedSprite2D
	if key == "FFE" and accent:
		burst = _show(parent, &"meteor", pos, 0.65, 0.18, 3.2)
	else:
		var angle := dir.angle() if element == ElementSpells.E.LIGHTNING else 0.0
		burst = _show(parent, BURST[element], pos, scale, 0.0 if element == ElementSpells.E.EARTH else 0.14, SPEED[element], angle)
	var player := parent.get_tree().get_first_node_in_group(&"player") as Node2D
	if burst and player and player.global_position.distance_to(pos) < 22.0:
		burst.z_index = -1
	if not accent:
		return
	parent.set_meta(&"mayhem_impact_tick", tick)
	if key == "FFE" and burst:
		# The meteor lands ~21 frames into its sheet, matching the delayed blast.
		var landing := burst.create_tween()
		landing.tween_interval(0.22)
		landing.tween_callback(_accent.bind(element, tier, key))
	else:
		_accent(element, tier, key)


static func _accent(element: int, tier: int, key: String) -> void:
	Audio.sfx(CONTACT[element], 1.28 - 0.14 * tier, -10.0 + tier)
	if tier == 3:
		Audio.sfx(&"boss_crash" if key.contains("E") else &"hit_heavy", 0.83, -10.0)
	if tier > 1:
		VFX.shake(2.6 if tier == 3 else 1.1, 0.15 if tier == 3 else 0.08)
		VFX.hitstop(0.045 if tier == 3 else 0.022)


static func _show(parent: Node, effect: StringName, pos: Vector2, scale: float, glow: float, speed: float, angle := 0.0) -> AnimatedSprite2D:
	var sprite := VfxPlus.spawn(effect, pos, scale, glow, angle, parent)
	if sprite:
		sprite.add_to_group(&"mayhem_effect")
		sprite.speed_scale = speed
	return sprite


static func _storm(parent: Node) -> void:
	# Dim the arena floor alone. Enemies, Kiana and HUD retain full contrast.
	if parent.has_node("StormShade"):
		return
	var shade := ColorRect.new()
	shade.name = "StormShade"
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.z_index = -2
	shade.color = Color(0.05, 0.07, 0.21, 0)
	shade.position = Vector2(-8, -8)
	shade.size = Vector2(496, 288)
	parent.add_child(shade)
	shade.add_to_group(&"mayhem_effect")
	var tween := shade.create_tween()
	tween.tween_property(shade, "color:a", 0.32, 0.08)
	tween.tween_interval(0.1)
	tween.tween_property(shade, "color:a", 0.0, 0.42)
	tween.tween_callback(shade.queue_free)
