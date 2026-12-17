class_name WorldMapData
extends RefCounted
## World map data: which areas the map shows, where, and their screens.
##
## data/world_map.json only says WHICH area scenes belong on which map page and how the
## pages fit together. Everything else comes from the level scenes themselves, so a level
## that grows new screens shows them on the map with no data change:
##   * screens  = every 480x272 room with at least one walkable (collision-free) tile in a
##                TileMapLayer; a scene without tile layers (a cottage) is one screen
##   * name     = the area's `area_name` (unless the JSON gives "name")
##   * joins    = the Warp (`target_area`) or door (`interior`) that leads from one area to
##                the next, and the target spawn's room, line neighbouring areas up
## Scenes listed in the JSON that do not exist are skipped with one warning.

const PATH := "res://data/world_map.json"
const DIRS := {"east_of": Vector2i.RIGHT, "west_of": Vector2i.LEFT, "north_of": Vector2i.UP, "south_of": Vector2i.DOWN}

static var _scans: Dictionary = {}   # scene path -> scan (see scan_scene); scenes don't change at runtime
static var _warned: Dictionary = {}


## Map pages, in JSON order:
## [{name, areas: [{id, scene, name, origin, rooms, screen_names}], places: [{id, scene, name, parent, room, at}], bounds}]
## `origin` and `rooms` are in screens, `at` is the entrance position inside its room (0..1).
static func regions(path: String = PATH) -> Array:
	var data := _load_json(path)
	var out: Array = []
	for r: Dictionary in data.get("regions", []):
		var region := {"name": String(r.get("name", "")), "areas": [], "places": [], "bounds": Rect2i(),
				"art": r.get("art", {})}
		var placed: Dictionary = {}   # id -> area
		for e: Dictionary in r.get("areas", []):
			var scene := String(e.get("scene", ""))
			var info := scan_scene(scene)
			if info.is_empty():
				continue
			var id := String(e.get("id", scene.get_file().get_basename()))
			if e.has("inside"):
				var place := _place(id, scene, info, e, placed.get(String(e["inside"]), {}))
				if not place.is_empty():
					region["places"].append(place)
				continue
			var area := {"id": id, "scene": scene, "name": String(e.get("name", info["name"])),
					"rooms": info["rooms"], "screen_names": _screen_names(e.get("screens", {})),
					"origin": _origin(e, info, placed, region)}
			placed[id] = area
			region["areas"].append(area)
			for room: Vector2i in area["rooms"]:
				region["bounds"] = _grow(region["bounds"], area["origin"] + room, region["areas"].size() == 1 and room == area["rooms"][0])
		if not region["areas"].is_empty():
			out.append(region)
	return out


## Index into regions() of the page that holds `scene` (as an area first, else as a place), or -1.
static func region_of(regions_: Array, scene: String) -> int:
	for kind in ["areas", "places"]:
		for i in regions_.size():
			for a: Dictionary in regions_[i][kind]:
				if a["scene"] == scene:
					return i
	return -1


## A one-area page for a level the JSON does not list, so the map always works.
static func fallback_region(scene: String, area_name: String) -> Dictionary:
	var info := scan_scene(scene)
	var rooms: Array = info.get("rooms", [Vector2i.ZERO])
	var area := {"id": scene.get_file().get_basename(), "scene": scene, "name": area_name,
			"rooms": rooms, "screen_names": {}, "origin": Vector2i.ZERO}
	var bounds := Rect2i(rooms[0], Vector2i.ONE)
	for room: Vector2i in rooms:
		bounds = bounds.expand(room).expand(room + Vector2i.ONE)
	return {"name": area_name, "areas": [area], "places": [], "bounds": bounds, "art": {}}


## Reads a level scene once: {name, rooms: Array[Vector2i], spawns: {name: room},
## exits: [{target, spawn, room, at}]}. Empty if the scene does not exist.
static func scan_scene(scene: String) -> Dictionary:
	if _scans.has(scene):
		return _scans[scene]
	if scene == "" or not ResourceLoader.exists(scene):
		if not _warned.has(scene):
			_warned[scene] = true
			push_warning("WorldMapData: skipping missing scene '%s'" % scene)
		return {}
	var packed := load(scene) as PackedScene
	if packed == null:
		return {}
	var root := packed.instantiate()
	var info := {"name": String(root.get("area_name")) if "area_name" in root else scene.get_file().get_basename(),
			"rooms": [], "spawns": {}, "exits": []}
	var rooms: Dictionary = {}
	var has_tiles := false
	for layer: TileMapLayer in root.find_children("*", "TileMapLayer", true, false):
		for cell in layer.get_used_cells():
			has_tiles = true
			var room := Vector2i(floori(cell.x * 16.0 / GameState.ROOM_SIZE.x), floori(cell.y * 16.0 / GameState.ROOM_SIZE.y))
			if rooms.has(room):
				continue
			var td := layer.get_cell_tile_data(cell)
			if td == null or layer.tile_set == null or layer.tile_set.get_physics_layers_count() == 0 \
					or td.get_collision_polygons_count(0) == 0:
				rooms[room] = true
	if not has_tiles:
		rooms[Vector2i.ZERO] = true
	var sorted: Array = rooms.keys()
	sorted.sort_custom(func(a: Vector2i, b: Vector2i): return a.y < b.y or (a.y == b.y and a.x < b.x))
	info["rooms"] = sorted
	var spawns := root.get_node_or_null(^"Spawns")
	if spawns:
		for s in spawns.get_children():
			if s is Node2D:
				info["spawns"][String(s.name)] = GameArea.room_of(_local_pos(s, root))
	for n in root.find_children("*", "", true, false):
		var target := ""
		if "target_area" in n and n.target_area is String:
			target = n.target_area
		elif "interior" in n and n.interior is String:
			target = n.interior
		if target == "" or not n is Node2D:
			continue
		var pos := _local_pos(n, root)
		var room := GameArea.room_of(pos)
		var at := (pos - Vector2(room * GameState.ROOM_SIZE)) / Vector2(GameState.ROOM_SIZE)
		info["exits"].append({"target": target, "spawn": String(n.get("target_spawn")) if "target_spawn" in n else "",
				"room": room, "at": at.clamp(Vector2(0.05, 0.05), Vector2(0.95, 0.95))})
	_free_scanned(root)
	_scans[scene] = info
	return info


## Frees a scanned scene, including nodes its scripts made in member defaults but only
## add to the tree in _ready (which never ran here), e.g. the cottage's hint label.
static func _free_scanned(root: Node) -> void:
	var orphans: Array[Node] = []
	for n in [root] + root.find_children("*", "", true, false):
		for prop in n.get_property_list():
			if prop["usage"] & PROPERTY_USAGE_SCRIPT_VARIABLE:
				var v: Variant = n.get(prop["name"])
				if v is Node and is_instance_valid(v) and (v as Node).get_parent() == null and v != root:
					orphans.append(v)
	root.free()
	for o in orphans:
		if is_instance_valid(o):
			o.free()


static func clear_cache() -> void:
	_scans.clear()


# ------------------------------------------------------------------ internals
static func _origin(e: Dictionary, info: Dictionary, placed: Dictionary, region: Dictionary) -> Vector2i:
	if e.get("pos") is Array and e["pos"].size() == 2:
		return Vector2i(int(e["pos"][0]), int(e["pos"][1]))
	for key in DIRS:
		if not e.has(key):
			continue
		var dir: Vector2i = DIRS[key]
		var parent: Dictionary = placed.get(String(e[key]), {})
		if parent.is_empty():
			break
		# Line the two screens joined by the road up side by side.
		for exit: Dictionary in scan_scene(parent["scene"]).get("exits", []):
			if exit["target"] == e.get("scene") and info["spawns"].has(exit["spawn"]):
				return parent["origin"] + exit["room"] + dir - info["spawns"][exit["spawn"]]
		# No road found: put it next to the parent's outer edge.
		var pb := _area_bounds(parent)
		var size := _area_bounds({"origin": Vector2i.ZERO, "rooms": info["rooms"]}).size
		match dir:
			Vector2i.RIGHT: return Vector2i(pb.end.x, pb.position.y)
			Vector2i.LEFT: return Vector2i(pb.position.x - size.x, pb.position.y)
			Vector2i.UP: return Vector2i(pb.position.x, pb.position.y - size.y)
			_: return Vector2i(pb.position.x, pb.end.y)
	# Nothing given: to the right of everything placed so far.
	var b: Rect2i = region["bounds"]
	return Vector2i(b.end.x + 1, b.position.y) if not region["areas"].is_empty() else Vector2i.ZERO


static func _place(id: String, scene: String, info: Dictionary, e: Dictionary, parent: Dictionary) -> Dictionary:
	if parent.is_empty():
		return {}
	for exit: Dictionary in scan_scene(parent["scene"]).get("exits", []):
		if exit["target"] == scene:
			return {"id": id, "scene": scene, "name": String(e.get("name", info["name"])), "parent": parent["id"],
					"room": parent["origin"] + exit["room"], "at": exit["at"]}
	if e.get("screen") is Array and e["screen"].size() == 2:
		return {"id": id, "scene": scene, "name": String(e.get("name", info["name"])), "parent": parent["id"],
				"room": parent["origin"] + Vector2i(int(e["screen"][0]), int(e["screen"][1])), "at": Vector2(0.5, 0.5)}
	return {}


static func _area_bounds(area: Dictionary) -> Rect2i:
	var r := Rect2i()
	var first := true
	for room: Vector2i in area["rooms"]:
		var cell := Rect2i(area["origin"] + room, Vector2i.ONE)
		r = cell if first else r.merge(cell)
		first = false
	return r


static func _grow(bounds: Rect2i, room: Vector2i, first: bool) -> Rect2i:
	var cell := Rect2i(room, Vector2i.ONE)
	return cell if first else bounds.merge(cell)


static func _screen_names(d: Variant) -> Dictionary:
	var out := {}
	if d is Dictionary:
		for k in d:
			var parts := String(k).split(",")
			if parts.size() == 2:
				out[Vector2i(int(parts[0]), int(parts[1]))] = String(d[k])
	return out


static func _local_pos(n: Node, root: Node) -> Vector2:
	var xf := Transform2D.IDENTITY
	var cur := n
	while cur and cur != root:
		if cur is Node2D:
			xf = (cur as Node2D).transform * xf
		cur = cur.get_parent()
	return xf.origin


static func _load_json(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		push_warning("WorldMapData: %s not found" % path)
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if parsed is Dictionary:
		return parsed
	push_error("WorldMapData: could not parse %s" % path)
	return {}
