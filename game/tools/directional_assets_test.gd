extends SceneTree
## Exhaustively seek the packed sprites through the same component used in combat.
## Check registration against the raw catalog, including transparent holds.
const Part := preload("res://scripts/vfx/directional_part.gd")
const DIRECTIONS := ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]
const REACTIONS := [
	"burn_loop", "charged_water", "combustion", "conductive_chain", "crystal_shatter",
	"electric_shatter", "freeze_loop", "molten_ground", "mud_formation", "rapid_freeze",
	"shock_loop", "steam_explosion", "thermal_shock", "wet_loop"
]
const AT := Vector2(158.25, 117.75)
var parts := 0
var images := 0
var loops := 0
var page_names := {}
var stage: Node2D


func _initialize() -> void:
	_run.call_deferred()


func _part(piece: Node2D, meta: Dictionary, pages: Dictionary) -> bool:
	if piece.global_position != AT.round() or piece.sprites.size() != meta.layers.size():
		return false
	var count := int(meta.frame_count)
	if count < 1 or meta.frame_durations_ms.size() != count or meta.layers.is_empty():
		return false
	for track in meta.anchors_per_frame.values():
		if track.size() != count:
			return false
	for layer in meta.layers:
		if layer.frames.size() != count:
			return false
	var ms := 0
	var times := []
	for i in count:
		times.append(ms)
		piece.seek(ms)
		if piece.frame != i or meta.frame_durations_ms[i] <= 0:
			return false
		var point = meta.anchors.get(meta.origin)
		if meta.anchors_per_frame.has(meta.origin):
			point = meta.anchors_per_frame[meta.origin][i]
		if point == null or point.size() != 2:
			return false
		var anchor := Vector2(point[0], point[1])
		if piece.anchor(meta.origin) != anchor:
			return false
		for j in meta.layers.size():
			images += 1
			var layer: Dictionary = meta.layers[j]
			var tile: Array = layer.frames[i]
			var sprite: Sprite2D = piece.sprites[j]
			if tile.is_empty():
				if sprite.visible:
					return false
				continue
			if tile.size() != 7 or not sprite.visible or not sprite.texture or sprite.centered:
				return false
			var path := Part.ROOT + str(tile[0]) + ".png"
			if sprite.texture.resource_path != path:
				return false
			if not pages.has(path):
				if not ResourceLoader.exists(path) or maxi(sprite.texture.get_width(), sprite.texture.get_height()) > 2048:
					return false
				# Keep this mode's pages resident while walking every frame.
				pages[path] = sprite.texture
				page_names[path] = true
			var region := Rect2(tile[1], tile[2], tile[3], tile[4])
			var offset := Vector2(tile[5], tile[6])
			if not region.has_area() or sprite.region_rect != region or sprite.offset != (offset - anchor).round():
				return false
			if not Rect2(Vector2.ZERO, sprite.texture.get_size()).encloses(region):
				return false
			if not Rect2(0, 0, meta.canvas.width, meta.canvas.height).encloses(Rect2(offset, region.size)):
				return false
			if sprite.texture_filter != CanvasItem.TEXTURE_FILTER_NEAREST:
				return false
			var additive: bool = sprite.material.blend_mode == CanvasItemMaterial.BLEND_MODE_ADD
			if additive != (layer.blend == "additive"):
				return false
		ms += int(meta.frame_durations_ms[i])
	if ms != meta.total_ms:
		return false
	for event in meta.events:
		if event.frame < 0 or event.frame >= count or times[int(event.frame)] != event.time_ms:
			return false
	piece.seek(ms - 0.1)
	if piece.frame != count - 1:
		return false
	piece.seek(ms)
	if meta.loop.enabled:
		loops += 1
		if piece.frame != meta.loop.start_frame or meta.loop.end_frame_inclusive != count - 1:
			return false
	elif piece.frame != count - 1:
		return false
	parts += 1
	return true


func _catalog(key: String, mode: String) -> bool:
	var entries := Part.catalog(key, mode)
	var groups := {}
	var pages := {}
	if entries.is_empty():
		return false
	for path in entries:
		var meta: Dictionary = entries[path]
		var group: String = path.get_slice("/", 0)
		groups[group] = true
		if path != group + "/" + meta.phase:
			return false
		if mode == "":
			if group != meta.spell_id or meta.mode != "reaction":
				return false
		else:
			if meta.spell_id != key or meta.mode != mode:
				return false
			if group == "any":
				for i in 8:
					if Part.resolve(key, mode, Vector2.RIGHT.rotated(i * PI / 4), meta.phase) != path:
						return false
			else:
				var index := DIRECTIONS.find(group)
				if index < 0 or meta.direction != group:
					return false
				if Part.resolve(key, mode, Vector2.RIGHT.rotated(index * PI / 4), meta.phase) != path:
					return false
		var piece = Part.play(stage, AT, key, mode, path)
		if piece == null:
			return false
		var ok := _part(piece, meta, pages)
		if not ok:
			print("FAIL frame ", path, " ", piece.frame)
		piece.free()
		if not ok:
			return false
	for group in (REACTIONS if mode == "" else DIRECTIONS):
		if not groups.has(group):
			return false
	return true


func _run() -> void:
	stage = Node2D.new()
	stage.position = Vector2(31, -5)
	root.add_child(stage)
	if Part.play(stage, AT, "F", "forward", "N/missing") != null or not Part.resolve("missing", "forward", Vector2.UP, "start").is_empty():
		quit(1)
		return
	var spells = load("res://scripts/items/element_spells.gd")
	for key in spells.all_keys():
		for mode in ["forward", "area", "sword", "bow"]:
			if not _catalog(key, mode):
				print("FAIL ", key, " ", mode)
				quit(1)
				return
		await process_frame
	if not _catalog("reactions", ""):
		print("FAIL reactions")
		quit(1)
		return
	var last = Part.play(stage, AT, "F", "forward", "E/end")
	last.elapsed = last.data.total_ms - 1.0
	for i in 3:
		await physics_frame
	if is_instance_valid(last) or has_group(&"directional_part") or stage.get_child_count() != 0:
		print("FAIL cleanup")
		quit(1)
		return
	stage.queue_free()
	print(parts, " parts, ", images, " layer frames, ", loops, " loops, ", page_names.size(), " pages")
	if parts != 7448 or images != 446285 or loops != 1846:
		quit(1)
		return
	print("DIRECTIONAL ASSETS TEST PASS")
	quit()
