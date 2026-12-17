extends Node2D
## VFX gallery / test bench. Run scenes/vfx/vfx_gallery.tscn (F6 in the editor).
##   Left/Right  pick effect        Space / click  play it (click plays at the mouse)
##   1..9        weather: clear, rain, storm, leaves, petals, snow, sand, dust, fireflies
##   T           fast-forward time of day      F  flash the dummy     K  shake + hitstop
##   D           dash trail demo               A  auto-showcase on/off

var effects: PackedStringArray
var index := 0
var auto := false
var _auto_t := 0.0
var _dash_t := -1.0

@onready var label: Label = $UI/Label
@onready var dummy: Sprite2D = $Dummy
@onready var weather: Weather = $Weather
@onready var day_night: DayNight = $DayNight
@onready var center: Vector2 = Vector2(240, 150)


func _ready() -> void:
	effects = VFX.list_effects()
	auto = "--showcase" in OS.get_cmdline_user_args()
	day_night.global_clock = false
	day_night.running = false
	_refresh()
	# A few placed loops along the bottom to show lights at night.
	for i in 4:
		var fx: FxLoop = preload("res://scenes/vfx/fx_loop.tscn").instantiate()
		fx.effect = [&"torch", &"campfire", &"brazier", &"candle"][i]
		fx.embers = fx.effect != &"torch" and fx.effect != &"candle"
		fx.position = Vector2(60 + i * 120, 250)
		add_child(fx)


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		_play(get_global_mouse_position())
	if not (e is InputEventKey and e.pressed and not e.echo):
		return
	var k := (e as InputEventKey).keycode
	match k:
		KEY_LEFT: index = posmod(index - 1, effects.size()); _play(center)
		KEY_RIGHT: index = posmod(index + 1, effects.size()); _play(center)
		KEY_SPACE: _play(center)
		KEY_T: day_night.time_of_day = fposmod(day_night.time_of_day + 3.0, 24.0)
		KEY_F: VFX.flash(dummy)
		KEY_K: VFX.shake(4.0, 0.25); VFX.hitstop(0.08)
		KEY_D: _dash_t = 0.0
		KEY_A: auto = not auto
		_:
			if k >= KEY_1 and k <= KEY_9:
				weather.set_mode(k - KEY_1 as Weather.Mode)
	_refresh()


func _process(delta: float) -> void:
	if auto:
		_auto_t -= delta
		if _auto_t <= 0.0:
			_auto_t = maxf(1.2, VFX.duration(StringName(effects[index])) + 0.2)
			_play(center)
			index = (index + 1) % effects.size()
	if _dash_t >= 0.0:
		_dash_t += delta
		dummy.position.x = 120 + _dash_t * 900.0
		VFX.afterimage(dummy)
		if _dash_t > 0.27:
			_dash_t = -1.0
			dummy.position.x = 240
	_refresh()


func _play(pos: Vector2) -> void:
	var n := StringName(effects[index])
	var fx := VFX.spawn(n, pos)
	if fx and (fx is AnimatedSprite2D and fx.sprite_frames.get_animation_loop(&"default") or fx is CPUParticles2D and not fx.one_shot):
		get_tree().create_timer(2.0).timeout.connect(fx.queue_free)


func _refresh() -> void:
	label.text = "%s  (%d/%d)   weather: %s   %02d:00\n<- -> effect  space play  1-9 weather  T time  F flash  K shake  D dash  A auto" % [
		effects[index], index + 1, effects.size(), Weather.Mode.keys()[weather.mode], int(day_night.time_of_day)]
