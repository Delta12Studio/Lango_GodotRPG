extends RefCounted
## Training-ground feedback only. Combat timing and hit tests belong to the caster.
## The pictures are the element sheets drawn at game scale by tools/vfx/element_fx.mjs
## (assets/vfx/pixelfx/element/<id>): hit-<key>, area-<key>, spray-<key>, arc-<key>,
## status-<name> and charge-<element>. They play at 1x, never scaled (ART.md).
## Indexed in ElementSpells.E order.
const CAST := [&"fury_foxfire", &"sword_wave", &"parry", &"rock_land", &"splash"]
const CONTACT := [&"explosion_small", &"sword_clang", &"counter_hit", &"rock_break", &"splash"]
const CHARGE := [&"charge-fire", &"charge-ice", &"charge-volt", &"charge-earth", &"charge-water"]
## cast_area's slam lands on its fourth frame (18 fps): area pictures start then.
const SLAM := 3.0 / 18.0
## Where Kiana's casting hand is, from her feet, for each way she faces (cast_forward
## and cast_hold frames: the sprite sits at (0, -22) on a 68 px canvas).
const HAND := {Vector2i(1, 0): Vector2(20, -27), Vector2i(-1, 0): Vector2(-25, -31),
		Vector2i(0, -1): Vector2(-7, -45), Vector2i(0, 1): Vector2(12, -24)}
## The blade or the bow during imbue_sword and imbue_bow.
const BLADE := {Vector2i(1, 0): Vector2(15, -34), Vector2i(-1, 0): Vector2(-15, -34),
		Vector2i(0, -1): Vector2(-14, -16), Vector2i(0, 1): Vector2(0, -32)}
const BOW := {Vector2i(1, 0): Vector2(18, -28), Vector2i(-1, 0): Vector2(-18, -28),
		Vector2i(0, -1): Vector2(-15, -32), Vector2i(0, 1): Vector2(4, -30)}
## area-FFE's meteor lands 0.42 s in (20 fps sheet).
const METEOR_LANDS := 8


static func _way(player: Node2D) -> Vector2i:
	var f = player.get(&"facing4")
	if not f is Vector2 or f == Vector2.ZERO:
		f = player.get(&"facing") if player.get(&"facing") is Vector2 else Vector2.DOWN
	if absf(f.x) >= absf(f.y):
		return Vector2i(int(signf(f.x)), 0)
	return Vector2i(0, int(signf(f.y)))


## Kiana's casting hand, as an offset from her position.
static func hand(player: Node2D) -> Vector2:
	return HAND.get(_way(player), Vector2(0, -12))


static func charge(player: Node2D, key: String, element := -1) -> void:
	if key.is_empty():
		return
	var tier := key.length()
	Audio.sfx(&"sword_charge", 0.9 + tier * 0.21, -13.0 + tier)
	if element < 0:
		element = ElementSpells.dominant(key)
	# the mote gathers on the hand she raises (its sheet pivot sits 12 px under the mote)
	var mote := VfxPlus.native_attach(CHARGE[element], player, hand(player) + Vector2(0, 12))
	if mote:
		mote.z_index = 3   # facing up she holds the weapon out at her side, in view


static func release(player: Node2D, key: String, dir: Vector2, mode := "forward") -> void:
	var tier := key.length()
	var parent := player.get_parent()
	var element := ElementSpells.dominant(key)
	Audio.sfx(CAST[element], 1.35 - tier * 0.16, -8.0 + tier)
	if tier > 1:
		Audio.sfx(&"shield_up" if mode == "imbue" else &"dash", 1.3 - tier * 0.2, -11.0)
	if mode == "imbue":
		imbue(player, key)
	if tier == 3 and mode != "imbue" and key.contains("LL"):
		_storm(parent)


## The imbue lands on the sword or the bow while she raises it (imbue_sword / imbue_bow).
static func imbue(player: Node2D, key: String) -> void:
	var at: Vector2 = (BOW if GameState.equipped_item == &"bow" else BLADE).get(_way(player), Vector2(0, -30))
	var mote := VfxPlus.native_attach(CHARGE[ElementSpells.dominant(key)], player, at + Vector2(0, 12), 0.12)
	if mote:
		mote.z_index = 3   # facing up she holds the weapon out at her side, in view


## The area cast's picture, started on Kiana's slam (delay) when she casts it.
static func area(parent: Node, key: String, at: Vector2, delay := 0.0) -> AnimatedSprite2D:
	var start := 0
	if key == "FFE":
		# the meteor falls at once and lands on the slam (or with the delayed blast)
		start = maxi(0, METEOR_LANDS - roundi((delay if delay > 0.0 else 0.22) * 20.0))
		delay = 0.0
	var node := VfxPlus.native(StringName("area-" + key), at, 0.0, parent, delay, start)
	if node:
		node.z_index = -1
	return node


static func impact(parent: Node, key: String, pos: Vector2, dir := Vector2.ZERO, major := true, burst := true) -> void:
	var tick := Engine.get_physics_frames()
	if not major:
		if tick - int(parent.get_meta(&"mayhem_spark_tick", -10)) >= 5:
			parent.set_meta(&"mayhem_spark_tick", tick)
			VfxPlus.native(StringName("hit-" + key[0]), pos, 0.0, parent)
		return
	var tier := key.length()
	var element := ElementSpells.dominant(key)
	# One accent for a whole chain or volley. Individual targets still get a smaller hit.
	var accent := tick - int(parent.get_meta(&"mayhem_impact_tick", -30)) >= 12
	var shown: AnimatedSprite2D
	if burst:
		if key == "FFE" and accent:
			shown = area(parent, key, pos)
		else:
			shown = VfxPlus.native(StringName("hit-" + (key if accent else key[0])), pos, 0.0, parent)
	var player := parent.get_tree().get_first_node_in_group(&"player") as Node2D
	if shown and player and player.global_position.distance_to(pos) < 22.0:
		shown.z_index = -1
	if not accent:
		return
	parent.set_meta(&"mayhem_impact_tick", tick)
	if key == "FFE" and shown:
		# The landing matches the delayed blast.
		var landing := shown.create_tween()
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
