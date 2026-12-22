extends Node2D
## A registered stack of trimmed frames. Lifetime belongs to its playback owner.
const ROOT := "res://assets/vfx/mayhem/directional/"
const HEADINGS := ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]
const BUDGET := 24000000
static var _pages := {}
static var _pixels := 0
static var _catalogs := {}
static var _materials := {}
static var _mask_tick := -1
static var _rays := {}
var data: Dictionary
var path: String
var frame := -1
var elapsed := 0.0
var manual := false
var led := false   ## the owner turns the pages (show_frame); the clock only ends the part
var sprites: Array[Sprite2D] = []
var _mask: Dictionary
var _hidden_light := false


static func heading(dir: Vector2) -> String:
	return HEADINGS[posmod(roundi(dir.angle() * 4.0 / PI), 8)]


static func catalog(key: String, mode: String) -> Dictionary:
	var id := key if mode == "" else key + "_" + mode
	if _catalogs.has(id):
		return _catalogs[id]
	var file := ROOT + id + ".json"
	if not FileAccess.file_exists(file):
		return {}
	var entries = JSON.parse_string(FileAccess.get_file_as_string(file))
	if not entries is Dictionary:
		push_error("Invalid directional catalog " + file)
		return {}
	if _catalogs.size() >= 16:
		_catalogs.erase(_catalogs.keys()[0])
	_catalogs[id] = entries
	return entries


static func resolve(key: String, mode: String, dir: Vector2, phase: String) -> String:
	var entries := catalog(key, mode)
	var wanted := heading(dir) + "/" + phase
	if entries.has(wanted):
		return wanted
	return "any/" + phase if entries.has("any/" + phase) else ""


## Practice resets end a cast's lifetime. Keep shared status art warm while
## dropping the cache's references to large, recipe-specific texture pages.
## Visible parts still own their textures until their own teardown.
static func reset_encounter() -> void:
	for id: String in _pages.keys():
		if not id.begins_with("reactions_"):
			var page: Texture2D = _pages[id]
			_pixels -= page.get_width() * page.get_height()
			_pages.erase(id)
	_rays.clear()


static func _page(id: String) -> Texture2D:
	var page: Texture2D = _pages.get(id)
	if page:
		_pages.erase(id)
	else:
		page = load(ROOT + id + ".png")
		if not page:
			return null
		_pixels += page.get_width() * page.get_height()
		while _pixels > BUDGET and not _pages.is_empty():
			var first: String = _pages.keys()[0]
			_pixels -= _pages[first].get_width() * _pages[first].get_height()
			_pages.erase(first)
	_pages[id] = page
	return page


static func play(parent: Node, at: Vector2, key: String, mode: String, part_path: String):
	var meta: Dictionary = catalog(key, mode).get(part_path, {})
	if meta.is_empty():
		return null
	var piece = new()
	piece.data = meta
	piece.path = part_path
	parent.add_child(piece)
	piece.global_position = at.round()
	piece.seek(0)
	return piece


static func _material(add: bool) -> CanvasItemMaterial:
	if not _materials.has(add):
		var mat := CanvasItemMaterial.new()
		mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
		mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD if add else CanvasItemMaterial.BLEND_MODE_MIX
		_materials[add] = mat
	return _materials[add]


func _ready() -> void:
	add_to_group(&"mayhem_effect")
	add_to_group(&"directional_part")
	for layer in data.layers:
		var s := Sprite2D.new()
		s.centered = false
		s.region_enabled = true
		s.region_filter_clip_enabled = true
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		s.z_index = {"ground":-10, "ground_shadow":-9, "ground_light":-8, "residue":-7,
				"behind_character":-2, "above_character":3, "y_sorted":0}.get(layer.depth, 0)
		if layer.id == "shadow":
			s.z_index = -9
		if layer.id == "trail":
			s.z_index -= 1
		s.material = _material(layer.blend == "additive")
		add_child(s)
		if layer.depth in ["above_character", "behind_character", "y_sorted"]:
			s.set_instance_shader_parameter(&"raised", true)
		sprites.append(s)


func clip_from(at: Vector2, radius := INF, squash := 1.0, bounds := Rect2()) -> void:
	var tick := Engine.get_physics_frames()
	if tick != _mask_tick:
		_rays.clear()
		_mask_tick = tick
	var center := at.round()
	if not _rays.has(center):
		var edges := PackedFloat32Array()
		var space := get_world_2d().direct_space_state
		for i in 48:
			var end := center + Vector2.RIGHT.rotated(TAU * i / 48) * 256
			var wall := space.intersect_ray(PhysicsRayQueryParameters2D.create(center, end, 1 | 32))
			edges.append(512.0 if wall.is_empty() else center.distance_to(wall.position))
		_rays[center] = edges
	if not bounds.has_area():
		bounds = Rect2(-100000, -100000, 200000, 200000)
	if _mask.is_empty():
		for i in sprites.size():
			var add: bool = data.layers[i].blend == "additive"
			if not _mask.has(add):
				var mat := ShaderMaterial.new()
				mat.shader = preload("res://assets/vfx/shaders/directional_light.gdshader") if add else preload("res://assets/vfx/shaders/directional.gdshader")
				_mask[add] = mat
			sprites[i].material = _mask[add]
	for mat in _mask.values():
		mat.set_shader_parameter(&"origin", center)
		mat.set_shader_parameter(&"limits", _rays[center])
		mat.set_shader_parameter(&"bounds", Vector4(bounds.position.x, bounds.position.y, bounds.end.x, bounds.end.y))
		mat.set_shader_parameter(&"extent", Vector2(minf(10000, radius), squash))


func anchor(id: String) -> Vector2:
	var a = data.anchors.get(id)
	if data.anchors_per_frame.has(id):
		var sample = data.anchors_per_frame[id][maxi(0, frame)]
		if sample != null:
			a = sample
	return Vector2(a[0], a[1]) if a != null else Vector2.ZERO


func seek(ms: float) -> void:
	var durations: Array = data.frame_durations_ms
	var loop: Dictionary = data.loop
	if loop.enabled and ms >= data.total_ms:
		var prefix := 0.0
		var cycle := 0.0
		for i in int(loop.end_frame_inclusive) + 1:
			if i < loop.start_frame:
				prefix += durations[i]
			else:
				cycle += durations[i]
		ms = prefix + fposmod(ms - prefix, cycle)
	var index := 0
	while index < durations.size() - 1 and ms >= durations[index]:
		ms -= durations[index]
		index += 1
	show_frame(index)


func show_frame(index: int) -> void:
	index = clampi(index, 0, data.frame_durations_ms.size() - 1)
	var hidden := bool(get_tree().root.get_meta(&"hide_spell_light", false))
	if index == frame and hidden == _hidden_light:
		return
	frame = index
	_hidden_light = hidden
	var pivot := anchor(data.origin)
	for i in sprites.size():
		var layer: Dictionary = data.layers[i]
		var r: Array = layer.frames[frame]
		var s := sprites[i]
		s.visible = not r.is_empty() and not (hidden and layer.blend == "additive")
		if s.visible:
			s.texture = _page(r[0])
			s.region_rect = Rect2(r[1], r[2], r[3], r[4])
			s.offset = (Vector2(r[5], r[6]) - pivot).round()


func _physics_process(delta: float) -> void:
	if manual:
		return
	elapsed += delta * 1000.0
	if not data.loop.enabled and elapsed >= data.total_ms:
		queue_free()
	elif not led:
		seek(elapsed)
