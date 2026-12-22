extends Node2D
## Ground projection for Kiana's live, sorted queue. Each recipe specifies
## rotational symmetry, spoke shape and how the satellites link to each other.
const INK := Color("171327")
const GLOW := {"F": Color("ff5128"), "I": Color("58f0ff"), "L": Color("b16aff"),
	"E": Color("d48631"), "W": Color("2182ff")}
const FACE := {"F": Color("ffd069"), "I": Color("ecfdff"), "L": Color("fff074"),
	"E": Color("ffe6a1"), "W": Color("6cfff4")}
const RECIPES := {
	"F":[3,"flame",1], "I":[6,"crystal",0], "L":[3,"bolt",0],
	"E":[4,"stone",1], "W":[3,"tide",0],
	"FF":[6,"flame",2], "II":[6,"crystal",2], "LL":[4,"bolt",1],
	"EE":[4,"stone",2], "WW":[4,"tide",0], "FW":[5,"tide",2],
	"IW":[8,"crystal",1], "FL":[5,"bolt",2], "IL":[6,"bolt",1],
	"FE":[3,"stone",1], "IE":[6,"stone",2], "EW":[4,"stone",0],
	"FFF":[9,"flame",3], "III":[12,"crystal",2], "LLL":[8,"bolt",3],
	"EEE":[8,"stone",2], "WWW":[6,"tide",0], "FWW":[5,"tide",1],
	"IWW":[8,"tide",2], "FEE":[6,"stone",1], "IEE":[4,"crystal",1],
	"FEW":[3,"tide",1], "FFL":[6,"flame",1], "FFE":[3,"flame",1],
	"FFW":[4,"flame",1], "FLL":[5,"bolt",1], "IIL":[6,"crystal",0],
	"IIE":[8,"crystal",3], "IIW":[5,"crystal",2], "ILL":[6,"bolt",2],
	"IEW":[3,"crystal",1], "EEW":[5,"stone",2], "EWW":[4,"tide",1],
}
# Paths in local coordinates, with the point of the rune facing east.
const PATHS := {
	"flame":[0,-0.42, 0.63,-0.34, 0.42,-0.63, 1,0, 0.23,0.41, 0.48,0.05, 0,-0.42],
	"crystal":[0,0, 0.58,-0.25, 1,0, 0.58,0.25, 0,0, 1,0],
	"bolt":[0,0.38, 0.58,-0.32, 0.44,0.21, 1,-0.37],
	"stone":[0,-0.3, 0.8,-0.3, 1,-0.13, 1,0.3, 0,0.3, 0,-0.3, 0.37,-0.3, 0.37,0.1],
	"tide":[0,-0.4, 0.42,-0.45, 0.82,-0.25, 1,0.2, 0.85,0.52, 0.57,0.54, 0.48,0.3, 0.67,0.17],
}
const SYMBOL := {"F":"flame","I":"crystal","L":"bolt","E":"stone","W":"tide"}
var magic: Node
var key := ""
var old_key := ""
var time := 0.0
var age := 0.0
var releasing := false
var release_mode := 0
var next_frame := 0.0


static func install(controller: Node) -> void:
	var ring := new()
	ring.magic = controller
	ring.name = "MagicSigil"
	ring.z_as_relative = false
	ring.z_index = -6
	controller.add_child(ring)
	controller.queue_changed.connect(ring._queue_changed)
	controller.cast.connect(ring._release)
	ring.hide()
	ring.set_physics_process(false)


func _queue_changed() -> void:
	var upcoming: String = magic.queue_key()
	if upcoming == key:
		return
	old_key = key
	key = upcoming
	_start(false)


func _release(combo: String, _mode: int) -> void:
	release_mode = _mode if GameMode.is_arena() else 0
	old_key = combo
	key = ""
	_start(true)


func _start(discharge: bool) -> void:
	releasing = discharge
	age = 0.0
	next_frame = 0.0
	set_physics_process(true)
	_update_frame()


func _exit_tree() -> void:
	old_key = ""
	key = ""
	hide()


func _physics_process(delta: float) -> void:
	time += delta
	age += delta
	position = magic.get_parent().global_position.round()
	if key.is_empty() and age >= 0.27:
		old_key = ""
		hide()
		set_physics_process(false)
		return
	next_frame -= delta
	if next_frame <= 0.0:
		_update_frame()


func _update_frame() -> void:
	next_frame = 1.0 / 30.0
	position = magic.get_parent().global_position.round()
	visible = not get_tree().root.get_meta(&"hide_sigils", false)
	queue_redraw()


func _draw() -> void:
	if not old_key.is_empty() and age < 0.27:
		var t := age / 0.27
		var amount := 1.0 - t
		if releasing:
			var size := 1.0 + 0.36*t
			if release_mode == 2:
				size = 1.15 - t*0.9
			elif release_mode == 3:
				size = 1.0 + 0.12*sin(t*PI)
			_seal(old_key, size, amount, 1.0 - smoothstep(0.0, 0.19, age))
		elif key.is_empty() or key.length() < old_key.length():
			_seal(old_key, 1.0 - 0.42 * t, amount, 0.0)
	if key.is_empty():
		return
	var k := smoothstep(0, 0.14, age)
	var lock := 0.0
	if key.length() == 3:
		lock = 1.0 - smoothstep(0, 0.16, absf(age - 0.18))
	_seal(key, 0.72 + 0.28 * k - 0.08 * lock, 0.4 + 0.6 * k, lock * 0.65)


func _motion(letter: String) -> float:
	match letter:
		"F": return time * 0.53 + 0.04 * sin(time * 16)
		"I": return time * -0.22
		"L": return time * 0.32 + 0.06 * pow(absf(sin(time * 11)), 12)
		"E": return (floorf(time) + smoothstep(0.0, 0.42, fmod(time, 1.0))) * PI / 8.0
		_: return time * -0.54


func _seal(combo: String, factor: float, opacity: float, flash: float) -> void:
	var tier := combo.length()
	var radius: float = [22.0, 35.0, 51.0][tier - 1] * factor
	var spec: Array = RECIPES[combo]
	var count: int = spec[0]
	var pitch := TAU / count
	var phase := _motion(combo[0])
	var inner: float = radius * [0.82, 0.72, 0.67][tier - 1]
	draw_set_transform(Vector2.ZERO, 0, Vector2(1.0, 0.61))
	draw_circle(Vector2.ZERO, radius + 1.0, Color(INK, 0.60 * opacity))
	draw_circle(Vector2.ZERO, radius * 0.94, Color(GLOW[combo[0]], 0.18 * opacity))
	for ring in tier:
		var letter := combo[ring]
		var track := radius - ring * 7.0 * factor
		var spin := _motion(letter) * (1.0 if ring % 2 == 0 else -1.6)
		var pulse := 0.75 + 0.25 * sin(spin * 8.0)
		if letter == "L":
			pulse = 0.56 + 0.44 * pow(absf(sin(time * 9.0)), 4)
		var ink := Color(GLOW[letter], opacity * pulse)
		var accent := Color(FACE[letter], opacity).lerp(Color(1,1,1,opacity), flash)
		draw_arc(Vector2.ZERO, track, 0, TAU, 56, Color(ink, opacity * 0.24), 5.0)
		draw_arc(Vector2.ZERO, track, 0, TAU, 56, ink, 2.0)
		for j in count:
			var a := spin + pitch * j
			draw_arc(Vector2.ZERO, track, a, a + pitch * 0.56, 8, accent, -1.0)
			var tip := Vector2.from_angle(a)
			draw_circle(tip * track, 1.9, accent)
			if ring == 0 and tier == 3:
				var jewel := tip * (track + 1)
				draw_line(jewel - 5 * tip, jewel + 5 * tip, Color(ink, opacity), 3)
				draw_line(jewel - 3 * tip, jewel + 4 * tip, accent, -1.0)
				draw_circle(jewel, 1.4, Color(1,1,1,opacity))
			if ring > 0:
				_rune(SYMBOL[letter], a + pitch * 0.76, track + 1.0, 5.0, accent)
		if GameMode.is_arena():
			# Alternating breaks and radial hatch marks read at native scale.
			for i in count*3:
				var v := Vector2.from_angle(spin+(i+0.5)*pitch/3)
				var h := 3.0 if i%3==0 else 1.4
				draw_line(v*(track-h),v*(track-0.5),accent,0.5)
				if i%3 == 0:
					_rune(SYMBOL[letter],v.angle(),track+2.0,4.0,accent)
	# Emblem, woven chords and flowing beads use a different clock from the rim.
	var link: int = spec[2]
	var base := -PI / 2.0 - phase * 0.47
	for i in count:
		var a := base + pitch * i
		var letter := combo[i % tier]
		var bright := Color(FACE[letter], opacity).lerp(Color(1,1,1,opacity), flash)
		var glow := Color(GLOW[letter], opacity)
		var unit := Vector2.from_angle(a)
		if link:
			var start := unit * inner
			var end := Vector2.from_angle(a + pitch * link) * inner
			draw_line(start, end, Color(glow, 0.9 * opacity), -1.0)
			if tier == 3:
				draw_circle(start.lerp(end, fmod(time * 0.68, 1.0)), 1.3, bright)
		var width := inner * (0.46 if count > 6 else 0.64)
		_rune(spec[1], a, inner - width, width, bright)
		if flash > 0:
			draw_line(unit * radius, unit * radius * (1.0 + flash * 0.3), bright)
	for i in tier:
		var a := PI * 0.5 + TAU * i / tier
		_rune(SYMBOL[combo[i]], a, 1.0, 9.0 * factor, Color(FACE[combo[i]], opacity))
	draw_set_transform(Vector2.ZERO)


func _rune(shape: String, angle: float, start: float, size: float, col: Color) -> void:
	var path: Array = PATHS[shape]
	var unit := Vector2.from_angle(angle)
	var points := PackedVector2Array()
	for i in range(0, path.size(), 2):
		points.append(unit * (start + path[i] * size) + unit.orthogonal() * path[i + 1] * size)
	if size >= 10:
		draw_polyline(points, Color(col, col.a * 0.28), 3.0)
	draw_polyline(points, col, -1.0)
