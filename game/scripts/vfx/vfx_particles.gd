class_name VfxParticles
extends RefCounted
## Small particle presets drawn with our own tiny textures (res://assets/vfx/particles/).
## CPUParticles2D so they behave the same on PC, web and mobile. Particles are drawn at 1x (no fractional scaling).
## Spawn them through VFX like any sheet: VFX.spawn(&"dust", feet_pos)

const DIR := "res://assets/vfx/particles/"

const PRESETS := {
	# Kiana's feet when she starts a dash or lands
	&"dust": {tex = "puff", amount = 7, life = 0.45, one_shot = true, explosive = 0.9,
		vel = Vector2(14, 30), spread = 180.0, dir = Vector2.UP, gravity = Vector2(0, -12), damping = 50.0,
		scale = Vector2(1, 1), colors = [Color(0.95, 0.9, 0.8, 0.9), Color(0.85, 0.8, 0.7, 0.0)], z = 1},
	# little puffs kicked up behind Kiana's feet while she runs
	&"run-dust": {tex = "puff", amount = 3, life = 0.32, one_shot = true, explosive = 1.0,
		vel = Vector2(6, 16), spread = 70.0, dir = Vector2.UP, gravity = Vector2(0, -10), damping = 40.0,
		rect = Vector2(3, 1), scale = Vector2(1, 1), colors = [Color(0.95, 0.9, 0.8, 0.75), Color(0.85, 0.8, 0.7, 0.0)], z = -1},
	# small metallic sparks: sword on stone, shield blocks
	&"sparks": {tex = "dot2", amount = 10, life = 0.3, one_shot = true, explosive = 1.0,
		vel = Vector2(60, 120), spread = 180.0, gravity = Vector2(0, 260), damping = 60.0,
		scale = Vector2(1, 1), colors = [Color(1, 1, 0.8), Color(1, 0.7, 0.2), Color(1, 0.4, 0.1, 0)], additive = true},
	# cutting bushes and tall grass
	&"grass-cut": {tex = "leaf", amount = 10, life = 0.7, one_shot = true, explosive = 1.0,
		vel = Vector2(30, 70), spread = 180.0, gravity = Vector2(0, 140), damping = 30.0, spin = 360.0,
		scale = Vector2(1, 1), colors = [Color(0.55, 0.85, 0.35), Color(0.35, 0.65, 0.25), Color(0.3, 0.55, 0.2, 0)]},
	# slime/enemy goo splat
	&"goo": {tex = "puff", amount = 9, life = 0.5, one_shot = true, explosive = 1.0,
		vel = Vector2(40, 80), spread = 180.0, gravity = Vector2(0, 200), damping = 20.0,
		scale = Vector2(1, 1), colors = [Color(0.6, 1.0, 0.55), Color(0.35, 0.8, 0.4, 0)]},
	# water drops (stepping in a puddle, splash)
	&"water-drops": {tex = "dot2", amount = 10, life = 0.45, one_shot = true, explosive = 1.0,
		vel = Vector2(40, 80), spread = 60.0, dir = Vector2.UP, gravity = Vector2(0, 300),
		scale = Vector2(1, 1), colors = [Color(0.8, 0.92, 1.0), Color(0.55, 0.75, 1.0, 0)]},
	# sparkle burst for magic casts, item get, chest
	&"sparkle": {tex = "glow5", amount = 14, life = 0.7, one_shot = true, explosive = 0.8,
		vel = Vector2(20, 55), spread = 180.0, gravity = Vector2(0, -20), damping = 40.0,
		scale = Vector2(1, 1), colors = [Color(1, 1, 1), Color(1, 0.9, 0.5), Color(1, 0.6, 1.0, 0)], additive = true},
	# green rising sparkles for healing / fairy
	&"heal-sparkle": {tex = "glow3", amount = 12, life = 0.9, one_shot = true, explosive = 0.3,
		vel = Vector2(10, 25), spread = 30.0, dir = Vector2.UP, gravity = Vector2(0, -30), rect = Vector2(10, 4),
		scale = Vector2(1, 1), colors = [Color(0.7, 1.0, 0.7), Color(0.4, 1.0, 0.6, 0)], additive = true},
	# looping embers above a campfire/brazier (free it yourself)
	&"embers": {tex = "dot2", amount = 8, life = 1.4, one_shot = false,
		vel = Vector2(10, 25), spread = 25.0, dir = Vector2.UP, gravity = Vector2(0, -15), rect = Vector2(6, 2),
		scale = Vector2(1, 1), colors = [Color(1, 0.85, 0.4), Color(1, 0.45, 0.1), Color(0.6, 0.1, 0.0, 0)], additive = true},
	# looping poison bubbles over a poisoned character
	&"poison-bubbles": {tex = "glow3", amount = 5, life = 0.9, one_shot = false,
		vel = Vector2(6, 14), spread = 20.0, dir = Vector2.UP, rect = Vector2(6, 2),
		scale = Vector2(1, 1), colors = [Color(0.7, 1.0, 0.3), Color(0.5, 0.2, 0.8, 0)]},
	# looping burning flicker on a character set on fire
	&"burn": {tex = "glow3", amount = 10, life = 0.5, one_shot = false,
		vel = Vector2(10, 30), spread = 20.0, dir = Vector2.UP, rect = Vector2(6, 3),
		scale = Vector2(1, 1), colors = [Color(1, 1, 0.6), Color(1, 0.55, 0.1), Color(0.8, 0.15, 0.0, 0)], additive = true},
}


static func has_preset(name: StringName) -> bool:
	return PRESETS.has(name)


static func preset_names() -> PackedStringArray:
	var out := PackedStringArray()
	for k in PRESETS:
		out.append(String(k))
	return out


static func make(name: StringName) -> CPUParticles2D:
	var p: Dictionary = PRESETS[name]
	var cp := CPUParticles2D.new()
	cp.name = String(name)
	cp.texture = load(DIR + p.tex + ".png")
	cp.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	cp.amount = p.amount
	cp.lifetime = p.life
	cp.one_shot = p.one_shot
	cp.explosiveness = p.get("explosive", 0.0)
	cp.direction = p.get("dir", Vector2.RIGHT)
	cp.spread = p.get("spread", 45.0)
	cp.gravity = p.get("gravity", Vector2.ZERO)
	cp.initial_velocity_min = p.vel.x
	cp.initial_velocity_max = p.vel.y
	cp.damping_min = p.get("damping", 0.0)
	cp.damping_max = p.get("damping", 0.0)
	cp.scale_amount_min = p.scale.x
	cp.scale_amount_max = p.scale.y
	if p.has("spin"):
		cp.angular_velocity_min = -p.spin
		cp.angular_velocity_max = p.spin
		cp.angle_min = 0.0
		cp.angle_max = 360.0
	if p.has("rect"):
		cp.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
		cp.emission_rect_extents = p.rect
	cp.color_ramp = ramp(p.colors)
	cp.local_coords = false
	cp.z_index = p.get("z", 50)
	if p.get("additive", false):
		var m := CanvasItemMaterial.new()
		m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		cp.material = m
	if cp.one_shot:
		cp.finished.connect(cp.queue_free)
	cp.emitting = true
	return cp


static func ramp(colors: Array) -> Gradient:
	var offs := PackedFloat32Array()
	for i in colors.size():
		offs.append(float(i) / maxf(1.0, colors.size() - 1))
	var g := Gradient.new()
	g.offsets = offs
	g.colors = PackedColorArray(colors)
	return g
