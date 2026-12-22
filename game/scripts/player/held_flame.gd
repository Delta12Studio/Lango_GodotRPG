extends RefCounted
## Fits an infused sword's art to the pose Kiana really holds.
## weapon_poses.gd swaps some exposures for the right-handed drawing of a neighbouring heading,
## and each sheet covers the blade of its own heading only. The layers on the blade are taken from
## the heading whose pose is on screen. Swing arcs, sparks, ground light, timing and hits stay put.
const PART := preload("res://scripts/vfx/directional_part.gd")
const POSES := preload("res://scripts/player/weapon_poses.gd")
const ON_BLADE := ["cast", "cast_back"]
const SWINGS := ["slash_1", "slash_2", "slash_3", "spin"]
## The held charge is the pose of the first three spin frames. Its own loop was drawn on the idle
## pose, so the blade wears those spin frames and the energy around it moves to the blade.
const CHARGE_LOOP := [0, 1, 2, 1]
const FITTED := "held/"


## The path to play for this phase. Fits the part the first time and keeps it in the catalog.
static func fit(key: String, dir: Vector2, phase: String) -> String:
	var path := PART.resolve(key, "sword", dir, phase)
	if path == "" or (phase not in SWINGS and phase != "spin_charge"):
		return path
	var entries := PART.catalog(key, "sword")
	if not entries.has(FITTED + path):
		var heading := PART.heading(dir)
		entries[FITTED + path] = _charge(entries, heading) if phase == "spin_charge" else _swing(entries, heading, phase)
	return FITTED + path


static func _source(heading: String, phase: String, frame: int) -> String:
	return String(POSES.source_clip(StringName("magic_%s_%s" % [phase, heading]), frame)).get_slice("_", 2 if phase == "spin" else 3)


static func _feet(part: Dictionary) -> Vector2:
	var at: Array = part.anchors[part.origin]
	return Vector2(at[0], at[1])


static func _layer(part: Dictionary, id: String) -> Dictionary:
	for layer in part.layers:
		if layer.id == id:
			return layer
	return {}


## A trimmed frame of one part, placed for another part's canvas.
static func _moved(frame: Array, by: Vector2) -> Array:
	if frame.is_empty():
		return frame
	var out := frame.duplicate()
	out[5] += by.x
	out[6] += by.y
	return out


static func _swing(entries: Dictionary, heading: String, phase: String) -> Dictionary:
	var own: Dictionary = entries[heading + "/" + phase]
	var fitted := own.duplicate()
	fitted.layers = own.layers.filter(func(layer): return layer.id not in ON_BLADE)
	var sources: Array[Dictionary] = []
	for frame in int(own.frame_count):
		sources.append(entries[_source(heading, phase, frame) + "/" + phase])
	for id in ON_BLADE:
		var layer := {}
		for source in sources:
			if layer.is_empty():
				layer = _layer(source, id).duplicate()
		if layer.is_empty():
			continue
		layer.frames = []
		for frame in sources.size():
			var from := _layer(sources[frame], id)
			layer.frames.append([] if from.is_empty() else _moved(from.frames[frame], _feet(own) - _feet(sources[frame])))
		fitted.layers.append(layer)
	fitted.anchors_per_frame = own.anchors_per_frame.duplicate()
	for id in ["sword_grip", "sword_tip"]:
		var track := []
		for frame in sources.size():
			var at: Array = sources[frame].anchors_per_frame[id][frame]
			var by := _feet(own) - _feet(sources[frame])
			track.append([at[0] + by.x, at[1] + by.y])
		fitted.anchors_per_frame[id] = track
	return fitted


static func _charge(entries: Dictionary, heading: String) -> Dictionary:
	var held := _source(heading, "spin", 0)
	var own: Dictionary = entries[held + "/spin_charge"]
	var spin: Dictionary = entries[held + "/spin"]
	var fitted: Dictionary = entries[heading + "/spin_charge"].duplicate()
	var by := _feet(own) - _feet(spin)
	fitted.anchors = own.anchors.duplicate()
	var drift := Vector2.ZERO
	for id in ["sword_grip", "sword_tip"]:
		var at: Array = spin.anchors_per_frame[id][0]
		var spot := Vector2(at[0], at[1]) + by
		drift += (spot - Vector2(own.anchors[id][0], own.anchors[id][1])) / 2.0
		fitted.anchors[id] = [spot.x, spot.y]
	drift = drift.round()
	fitted.layers = []
	for layer: Dictionary in own.layers:
		var moved := layer.duplicate()
		if layer.id == "cast":
			var cover := _layer(spin, "cast")
			moved.frames = range(layer.frames.size()).map(func(i): return _moved(cover.frames[CHARGE_LOOP[i % 4]], by))
		else:   # the light stays on the ground
			var shift := Vector2(drift.x, 0) if layer.id == "light" else drift
			moved.frames = layer.frames.map(func(frame): return _moved(frame, shift))
		fitted.layers.append(moved)
	# Facing west the blade is over her shoulder: its cover is drawn behind the body.
	var behind := _layer(spin, "cast_back")
	if not behind.is_empty():
		var cover: Array = behind.frames
		behind = behind.duplicate()
		behind.frames = range(int(own.frame_count)).map(func(i): return _moved(cover[CHARGE_LOOP[i % 4]], by))
		fitted.layers.append(behind)
	return fitted
