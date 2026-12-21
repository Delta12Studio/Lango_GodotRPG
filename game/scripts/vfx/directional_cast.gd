extends Node2D
## The cast clock schedules authored parts. Bodies own actual flight and contacts.
const PART := preload("res://scripts/vfx/directional_part.gd")
const MISSILES := ["E", "I", "II", "EE", "EW", "FE", "IE", "EEE", "EEW", "FEE", "FEW", "IEE", "IIE"]
const STORMS := ["LLL", "ILL", "FLL"]
const FRONTS := ["WWW", "IEW", "IWW", "III"]
static var _tracks := {}
var key: String
var mode: String
var direction: Vector2
var source: Node2D
var origin: Vector2
var target: Vector2
var follows := false
var projectile: Node2D
var contact_frame := 0
var frame := 0
var data := {}
var identifier: String
var _time := 0.0
var _pending := []
var _active := []
var _duration := 0.0
var _mask_at := Vector2.INF
var _bounds := Rect2()
var _reach := 158.0
var _missile := false
var _arc := false
var _landed := false
var pulses: Array[float] = []
var _arrival := 0.0
var _front_samples := []


static func play(hero: Node2D, combo: String, dir: Vector2, style: String):
	if _tracks.is_empty():
		_tracks = JSON.parse_string(FileAccess.get_file_as_string(PART.ROOT + "cues.json"))
	var cast = new()
	cast.key = combo
	cast.mode = style
	cast.identifier = combo + "_" + style
	cast.source = hero
	cast.direction = dir.normalized()
	cast.origin = hero.global_position
	cast.target = cast.origin + cast.direction * 96
	hero.get_parent().add_child(cast)
	return cast


func _ready() -> void:
	add_to_group(&"mayhem_effect")
	add_to_group(&"spell_layers")
	var arena = get_tree().get_first_node_in_group(&"element_arena")
	if arena:
		_bounds = Rect2(arena.to_global(arena.floor_rect.position), arena.floor_rect.size)
	if mode == "imbue":
		# WeaponAura owns infuse and subsequent phases.
		_duration = 500
	else:
		_missile = mode == "forward" and key in MISSILES
		_arc = mode == "forward" and key.contains("L") and key not in STORMS
		follows = mode == "forward" and ElementSpells.kind(key) == ElementSpells.Kind.SPRAY and key not in FRONTS and key != "FWW"
		if mode == "forward" and key in FRONTS:
			var wall := get_world_2d().direct_space_state.intersect_ray(PhysicsRayQueryParameters2D.create(origin, origin + direction * 158, 33))
			if wall:
				_reach = maxf(0, origin.distance_to(wall.position) - 1)
		var entries := PART.catalog(key, mode)
		for cue in _tracks[identifier][PART.heading(direction)]:
			var path: String = cue[0]
			var phase := path.get_file()
			if _missile and phase not in ["launch","cast","drop","land","crater","crater_end"]:
				continue
			if _arc and phase not in ["cast","cast_hold","cast_end"]:
				continue
			if mode == "area" and key in ["L","LL","FFL","IIL"] and phase not in ["cast","ring"]:
				continue
			if not entries.has(path):
				push_error("Missing directional part " + identifier + "/" + path)
				continue
			if _missile:
				contact_frame = 1
			var start: float = cue[1]
			var end: float = cue[2]
			if follows:
				var release: float = [660,870,1530][key.length() - 1]
				if phase == "sustain":
					_arrival = release - end
					end = release
				elif start > 0:
					start += _arrival
					end += _arrival
			var spec: Dictionary = entries[path]
			if mode == "area":
				for at_frame in spec.damage_frames:
					var ms := start
					for j in int(at_frame):
						ms += spec.frame_durations_ms[j]
					if not pulses.has(ms):
						pulses.append(ms)
			if spec.has("front_px_per_frame"):
				_front_samples = spec.front_px_per_frame
			_pending.append([path,start,end,Vector2(cue[3][0],cue[3][1]),Vector2(cue[4][0],cue[4][1]),cue[5],cue[6],cue[7]])
			_duration = maxf(_duration, end)
		if _arc:
			_duration = maxf(_duration, 1000)
	pulses.sort()
	data = {"frames": ceili(_duration / 50.0), "ms_per_frame": 50}
	# Preserve Earth's 0.30 s second ring including its hit-stop.
	if key == "EEE" and mode == "area":
		_time = 22.0
		for i in pulses.size():
			pulses[i] -= _time
	_update()


func land(at: Vector2, _reference: float) -> void:
	target = at


func _physics_process(delta: float) -> void:
	if not is_instance_valid(source) or not source.is_inside_tree() or not ElementMagic.world_active(get_tree()) or source.state == source.State.DEAD:
		queue_free()
		return
	if follows:
		origin = source.global_position
	_time += delta * 1000.0
	frame = floori(_time / 50.0)
	_update()
	if _time >= _duration and (not _missile or _landed or not is_instance_valid(projectile)):
		queue_free()


func _update() -> void:
	var refresh := origin.distance_squared_to(_mask_at) > 16
	if refresh:
		_mask_at = origin
	while not _pending.is_empty() and _pending[0][1] <= _time + 0.001:
		var cue: Array = _pending.pop_front()
		if cue[2] <= _time:
			continue
		var part = PART.play(self, origin, key, mode, cue[0])
		if not part:
			continue
		part.manual = true
		var phase: String = cue[0].get_file()
		var mask := phase not in ["cloud","cloud_loop","cloud_end","meteor","drop","cast","strikes","strikes_miss"] and not phase.begins_with("strike_")
		if phase == "advance" and not _front_samples.is_empty() and _reach < _front_samples[0]:
			PART.play(get_parent(), origin + direction * _reach, "I", "forward", PART.resolve("I", "forward", direction, "impact"))
		if mask:
			part.clip_from(origin, INF, 1.0, _bounds)
		_active.append([part, cue, phase, mask])
	for i in range(_active.size() - 1, -1, -1):
		var item: Array = _active[i]
		var part = item[0]
		var c: Array = item[1]
		var phase: String = item[2]
		if _time + 0.001 >= c[2]:
			part.hide()
			part.queue_free()
			_active.remove_at(i)
			continue
		var age: float = _time - c[1]
		var off: Vector2 = c[3] + c[4] * age * 0.001
		if mode == "forward":
			if key in ["FFE","FWW","EWW","FLL"] and phase != "cast":
				if phase == "burrow":
					off = c[3].lerp(target - origin, age / (c[2] - c[1]))
					part.visible = target.distance_to(origin) > c[3].length() + 15
				else:
					off = target - origin
			elif key in ["LLL","ILL"] and not off.is_zero_approx():
				off += target - origin - direction * 90
			elif key in FRONTS:
				off = off.limit_length(_reach)
			elif key == "EEE" and phase != "cast":
				off = target - origin
			if key in ["F","FF","FFF"] and phase in ["start","sustain","interrupt","end"]:
				var hand: Vector2 = part.anchor("emission") - part.anchor("caster_feet")
				var adjust := Vector2.UP * 30 + Vector2(direction.x * 6, minf(0, direction.y * 3)) - hand
				for j in part.sprites.size():
					if part.data.layers[j].depth in ["above_character","behind_character"]:
						part.sprites[j].position = adjust.round()
		if c[6] > 0:
			off.y -= maxf(0, c[6] - c[7] * age * 0.001)
		part.global_position = (origin + off).round()
		if refresh and item[3]:
			part.clip_from(origin, INF, 1.0, _bounds)
		part.seek(age + c[5])
		if phase == "advance" and not _front_samples.is_empty() and _reach < 158:
			var f: int = part.frame
			while f > 0 and _front_samples[f] > _reach:
				f -= 1
			part.seek(f * 45.0)


func interrupt() -> void:
	var path := PART.resolve(key, mode, direction, "interrupt")
	if path != "":
		var tail = PART.play(get_parent(), origin, key, mode, path)
		tail.clip_from(origin, INF, 1.0, _bounds)
	queue_free()


func strike(_at: Vector2) -> void:
	_landed = true
	for item in _active:
		if item[2] == "launch":
			item[0].hide()
