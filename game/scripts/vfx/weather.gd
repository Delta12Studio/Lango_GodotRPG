class_name Weather
extends CanvasLayer
## Screen-space weather. Add scenes/vfx/weather.tscn to a level and set `mode`, or call set_mode() at runtime.
## Pixelfx weather sheets have a baked background, so weather is all CPU particles (works on web/mobile).
## Note: CPUParticles2D defaults to gravity (0, 980); every emitter here sets its own.
##   forest: LEAVES by day, FIREFLIES at night (auto_fireflies)   desert: SAND   dungeon: DUST
## Emits `thunder` on each STORM lightning flash so audio can play a clap.

signal thunder

enum Mode { CLEAR, RAIN, STORM, LEAVES, PETALS, SNOW, SAND, DUST, FIREFLIES }

@export var mode: Mode = Mode.CLEAR:
	set(v):
		mode = v
		if is_node_ready():
			_rebuild()
## Horizontal wind, -1..1. Tilts rain, snow, leaves and sand.
@export_range(-1.0, 1.0) var wind := 0.25:
	set(v):
		wind = v
		if is_node_ready():
			_rebuild()
## Show fireflies on top of the current mode while a DayNight node says it's night.
@export var auto_fireflies := false
## 0..1 multiplier on particle counts (lower for mobile).
@export_range(0.1, 1.0) var density := 1.0

const DIR := "res://assets/vfx/particles/"

var _root: Node2D
var _glow_root: Node2D
var _overlay: ColorRect
var _flash: ColorRect
var _fireflies: CPUParticles2D
var _storm_timer := 0.0


func _ready() -> void:
	layer = 2
	_root = Node2D.new()
	_root.name = "Particles"
	add_child(_root)
	_glow_root = Node2D.new()
	_glow_root.name = "Glow"
	add_child(_glow_root)
	_overlay = ColorRect.new()
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay.color = Color(0, 0, 0, 0)
	add_child(_overlay)
	_flash = ColorRect.new()
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	_flash.color = Color(1, 1, 1, 0)
	add_child(_flash)
	get_viewport().size_changed.connect(_rebuild)
	_rebuild()


func set_mode(m: Mode, new_wind := wind) -> void:
	wind = new_wind
	mode = m


func _process(delta: float) -> void:
	var dn := get_tree().get_first_node_in_group(&"day_night") as DayNight
	# CanvasModulate doesn't reach CanvasLayers, so tint weather to match the time of day (softer).
	_root.modulate = Color.WHITE.lerp(dn.color, 0.6) if dn else Color.WHITE
	if _fireflies:
		var want := mode == Mode.FIREFLIES or (auto_fireflies and dn != null and dn.is_night())
		if _fireflies.emitting != want:
			_fireflies.emitting = want
	if mode == Mode.STORM:
		_storm_timer -= delta
		if _storm_timer <= 0.0:
			_storm_timer = randf_range(4.0, 10.0)
			lightning()


## One lightning flash (double blink). Also usable by a boss or a spell.
func lightning() -> void:
	thunder.emit()
	var tw := create_tween()
	tw.tween_property(_flash, "color:a", 0.75, 0.04)
	tw.tween_property(_flash, "color:a", 0.1, 0.08)
	tw.tween_property(_flash, "color:a", 0.5, 0.04)
	tw.tween_property(_flash, "color:a", 0.0, 0.35)


func _rebuild() -> void:
	for c in _root.get_children() + _glow_root.get_children():
		c.queue_free()
	_fireflies = null
	var size := get_viewport().get_visible_rect().size
	_overlay.color = Color(0, 0, 0, 0)
	match mode:
		Mode.RAIN:
			_rain(size, 200, Color(0.7, 0.8, 1.0, 0.75))
			_overlay.color = Color(0.1, 0.15, 0.3, 0.12)
		Mode.STORM:
			_rain(size, 360, Color(0.75, 0.85, 1.0, 0.85), 2.0)
			_overlay.color = Color(0.05, 0.08, 0.2, 0.28)
			_storm_timer = 2.0
		Mode.LEAVES:
			_falling(size, "leaf", 34, Vector2(18, 32), 9.0,
				[Color(0.55, 0.8, 0.3), Color(0.85, 0.7, 0.25), Color(0.9, 0.45, 0.2)], 180.0, Vector2(1, 1))
		Mode.PETALS:
			_falling(size, "petal", 26, Vector2(16, 28), 9.0,
				[Color(1.0, 0.8, 0.88), Color(1.0, 0.68, 0.8), Color(1, 0.95, 0.97)], 240.0, Vector2(1, 1))
		Mode.SNOW:
			_falling(size, "snow", 110, Vector2(18, 34), 8.0, [Color(1, 1, 1, 0.9), Color(0.85, 0.9, 1.0, 0.8)], 0.0, Vector2(1, 1))
		Mode.SAND:
			_sand(size)
			_overlay.color = Color(0.85, 0.65, 0.35, 0.14)
		Mode.DUST:
			_motes(size, Color(1.0, 0.92, 0.75, 0.55), 36, Vector2(2, 6), false)
	_fireflies = _motes(size, Color(0.85, 1.0, 0.45), 26, Vector2(4, 12), true)
	_fireflies.emitting = mode == Mode.FIREFLIES



func _base(tex: String, amount: int, life: float) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.texture = load(DIR + tex + ".png")
	p.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	p.amount = maxi(1, int(amount * density))
	p.lifetime = life
	p.preprocess = life  # screen is already full when the weather starts
	p.local_coords = false
	p.gravity = Vector2.ZERO  # CPUParticles2D defaults to (0, 980)
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	_root.add_child(p)
	return p


func _rain(size: Vector2, amount: int, color: Color, wind_mul := 1.0) -> void:
	var dir := Vector2(clampf(wind * wind_mul, -1.0, 1.0) * 0.45, 1.0).normalized()
	var p := _base("rain", amount, 0.7)
	# emit from a strip above the screen, widened so wind doesn't leave a gap
	p.position = Vector2(size.x * 0.5 - dir.x * size.y * 0.5, -10)
	p.emission_rect_extents = Vector2(size.x * 0.5 + absf(dir.x) * size.y, 4)
	p.direction = dir
	p.spread = 2.0
	p.initial_velocity_min = 380.0
	p.initial_velocity_max = 460.0
	p.particle_flag_align_y = true
	p.color = color
	# ground splashes scattered across the screen
	var s := _base("splash", int(amount * 0.3), 0.22)
	s.position = size * 0.5
	s.emission_rect_extents = size * 0.5
	s.color_ramp = VfxParticles.ramp([Color(0.8, 0.9, 1.0, 0.8), Color(0.8, 0.9, 1.0, 0.0)])
	s.scale_amount_min = 1.0
	s.scale_amount_max = 1.0


func _falling(size: Vector2, tex: String, amount: int, vel: Vector2, life: float, colors: Array, spin: float, scl: Vector2) -> void:
	var p := _base(tex, amount, life)
	var dir := Vector2(wind * 1.2, 1.0).normalized()
	p.position = Vector2(size.x * 0.5 - dir.x * size.y * 0.5, -8)
	p.emission_rect_extents = Vector2(size.x * 0.5 + absf(dir.x) * size.y, 4)
	p.direction = dir
	p.spread = 15.0
	p.initial_velocity_min = vel.x
	p.initial_velocity_max = vel.y
	p.gravity = Vector2(0, 0)
	p.angle_min = 0.0
	p.angle_max = 360.0
	p.angular_velocity_min = -spin
	p.angular_velocity_max = spin
	p.scale_amount_min = scl.x
	p.scale_amount_max = scl.y
	# a little sway: tangential accel around the (far away) emitter reads as drifting
	p.tangential_accel_min = -4.0
	p.tangential_accel_max = 4.0
	p.color_initial_ramp = VfxParticles.ramp(colors)
	p.color_ramp = VfxParticles.ramp([Color(1, 1, 1, 0), Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)])


func _sand(size: Vector2) -> void:
	var dir := Vector2(1.0 if wind >= 0 else -1.0, 0.12).normalized()
	for spec in [["rain", 90, Vector2(260, 340), Color(1.0, 0.9, 0.7, 0.55)], ["dot2", 160, Vector2(170, 240), Color(0.78, 0.58, 0.32, 1.0)], ["pixel", 260, Vector2(120, 180), Color(1.0, 0.92, 0.72, 1.0)]]:
		var p := _base(spec[0], spec[1], 2.6)
		p.position = Vector2(size.x * 0.5 - dir.x * 160.0, size.y * 0.5)
		p.emission_rect_extents = Vector2(size.x * 0.5 + 160.0, size.y * 0.6)
		p.color_ramp = VfxParticles.ramp([Color(1, 1, 1, 0), Color.WHITE, Color.WHITE, Color(1, 1, 1, 0)])
		p.direction = dir
		p.spread = 6.0
		p.initial_velocity_min = spec[2].x
		p.initial_velocity_max = spec[2].y
		p.color = spec[3]
		p.particle_flag_align_y = spec[0] == "rain"


func _motes(size: Vector2, color: Color, amount: int, vel: Vector2, additive: bool) -> CPUParticles2D:
	var p := _base("glow3" if additive else "dot2", amount, 6.0)
	if additive:  # glowing things ignore the night tint
		p.reparent(_glow_root, false)
	p.position = size * 0.5
	p.emission_rect_extents = size * 0.5
	p.direction = Vector2.UP
	p.spread = 180.0
	p.initial_velocity_min = vel.x
	p.initial_velocity_max = vel.y
	var c0 := Color(color, 0.0)
	p.color_ramp = VfxParticles.ramp([c0, color, Color(color, color.a * 0.3), color, c0])
	if additive:
		var m := CanvasItemMaterial.new()
		m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		p.material = m
	return p
