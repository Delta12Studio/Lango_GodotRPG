extends Node
## SaveManager (autoload): three save slots as JSON in user://saves/, plus player settings.
## On the web build user:// lives in the browser's IndexedDB, so saves persist there too.
##
## A save holds:
##   * GameState.to_dict(): hearts, keys, flags, spawn area/point, Glimmers, items, quests
##   * every registered provider (register_provider), for systems with their own state
##   * every node in group "persist" that has save_data()/load_data() (keyed by `persist_id`)
##
## Autosave: whenever the player walks into a new room of an area (GameArea.room_changed)
## or enters a new area, the current slot is written. Continuing puts Kiana at the spawn
## point she last entered the area from (GameState.spawn_area / spawn_point), like a
## dungeon entrance checkpoint, with all progress kept.

signal saved(slot: int)
signal loaded(slot: int)
signal save_failed(slot: int, reason: String)

const SAVE_DIR := "user://saves"
const SAVE_VERSION := 1
const SLOT_COUNT := 3
const SETTINGS_PATH := "user://settings.cfg"
const AUTOSAVE_MIN_INTERVAL_MS := 2000

const SETTINGS_DEFAULTS := {
	"autosave": true,
	"touch_controls": 0,  # 0 = auto, 1 = on, 2 = off
	"music_volume": 8,
	"sfx_volume": 8,
	"fullscreen": false,
}

signal settings_changed(settings: Dictionary)

## Slot the current run saves into. -1 until a game is started or loaded.
var current_slot: int = -1
var autosave_enabled: bool = true
var settings: Dictionary = {}

var _providers: Dictionary = {}       # key -> {"save": Callable, "load": Callable}
var _loaded_providers: Dictionary = {}
var _loaded_nodes: Dictionary = {}
var _last_autosave_ms: int = -100000
var _save_dir := SAVE_DIR


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if Sandbox.enabled():
		_save_dir = Sandbox.SAVE_DIR   # sandbox runs never touch the real slots
	elif GameMode.is_arena():
		_save_dir = ArenaMode.SAVE_DIR   # nor do arena runs
	DirAccess.make_dir_recursive_absolute(_save_dir)
	settings = SETTINGS_DEFAULTS.duplicate()
	settings.merge(_read_settings(), true)
	apply_settings.call_deferred()
	get_tree().node_added.connect(_on_node_added)


# ------------------------------------------------------------------ autosave hooks
func _on_node_added(node: Node) -> void:
	if node is GameArea:
		node.room_changed.connect(_on_room_changed.bind(node))
	elif node.is_in_group(&"persist"):
		apply_persisted.call_deferred(node)


func _on_room_changed(_room: Vector2i, _area: Node) -> void:
	if GameMode.is_arena():
		return   # one room and no progress: only the Save button writes, never a restart
	autosave()


## Saves into the current slot if autosave is on (rate-limited).
func autosave() -> void:
	if not autosave_enabled or current_slot < 0:
		return
	var now := Time.get_ticks_msec()
	if now - _last_autosave_ms < AUTOSAVE_MIN_INTERVAL_MS:
		return
	if save_game():
		_last_autosave_ms = now


# ------------------------------------------------------------------ providers
## Lets another system add its own data to the save without SaveManager knowing it.
##   SaveManager.register_provider("weather", func(): return {...}, func(d): ...)
func register_provider(key: String, save_fn: Callable, load_fn: Callable) -> void:
	_providers[key] = {"save": save_fn, "load": load_fn}
	if _loaded_providers.has(key):
		load_fn.call(_loaded_providers[key])


func unregister_provider(key: String) -> void:
	_providers.erase(key)


# ------------------------------------------------------------------ slots
func slot_path(slot: int) -> String:
	return "%s/slot_%d.json" % [_save_dir, slot]


## The picker should confirm overwrites even when both copies are damaged.
func has_slot_data(slot: int) -> bool:
	if slot < 0 or slot >= SLOT_COUNT:
		return false
	var path := slot_path(slot)
	return FileAccess.file_exists(path) or FileAccess.file_exists(path + ".bak")


func has_save(slot: int) -> bool:
	return not read_slot(slot).is_empty()


## Never replace a newer checkpoint, even if it is currently the fallback copy.
func is_slot_protected(slot: int) -> bool:
	if slot < 0 or slot >= SLOT_COUNT:
		return true
	var path := slot_path(slot)
	return _future_save(_read_json(path)) or _future_save(_read_json(path + ".bak"))


func has_any_save() -> bool:
	return latest_slot() >= 0


## Most recently written slot, or -1.
func latest_slot() -> int:
	var best := -1
	var best_time := ""
	for i in SLOT_COUNT:
		if is_slot_protected(i):
			continue
		var data := read_slot(i)
		if data.is_empty():
			continue
		var at := String(data.get("saved_at", ""))
		if best == -1 or at > best_time:
			best_time = at
			best = i
	return best


func save_game(slot: int = current_slot) -> bool:
	if slot < 0 or slot >= SLOT_COUNT:
		save_failed.emit(slot, "no slot selected")
		return false
	var providers := _loaded_providers.duplicate(true)
	for key in _providers:
		providers[key] = _providers[key]["save"].call()
	var nodes := _loaded_nodes.duplicate(true)
	for node in get_tree().get_nodes_in_group(&"persist"):
		if node.has_method(&"save_data"):
			nodes[_persist_id(node)] = node.save_data()
	var data := {
		"version": SAVE_VERSION,
		"saved_at": Time.get_datetime_string_from_system(false, true),
		"state": GameState.to_dict(),
		"providers": providers,
		"nodes": nodes,
	}
	var error := _commit_slot(slot, JSON.stringify(data, "\t"))
	if error != OK:
		save_failed.emit(slot, error_string(error))
		return false
	current_slot = slot
	_loaded_providers = providers
	_loaded_nodes = nodes
	saved.emit(slot)
	return true


## Only promote verified files. A crash between renames leaves a readable .bak.
## A damaged primary must never replace a good backup.
func _commit_slot(slot: int, payload: String) -> Error:
	if is_slot_protected(slot):
		return ERR_UNAVAILABLE
	var path := slot_path(slot)
	var temp := path + ".tmp"
	var backup := path + ".bak"
	if DirAccess.dir_exists_absolute(temp) or DirAccess.dir_exists_absolute(path):
		return ERR_FILE_CANT_WRITE
	var file := FileAccess.open(temp, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	var written := file.store_string(payload)
	file.flush()
	var error := file.get_error()
	file.close()
	if not written or error != OK or FileAccess.get_file_as_string(temp) != payload \
			or not _valid_save(_read_json(temp)):
		DirAccess.remove_absolute(temp)
		return ERR_FILE_CANT_WRITE
	var rotate := _valid_save(_read_json(path))
	if rotate:
		if DirAccess.dir_exists_absolute(backup):
			error = ERR_FILE_CANT_WRITE
		else:
			error = DirAccess.rename_absolute(path, backup)
	if error == OK:
		error = DirAccess.rename_absolute(temp, path)
		if error != OK and rotate:
			# If rollback itself fails, read_slot still finds the backup.
			DirAccess.rename_absolute(backup, path)
	if error != OK:
		DirAccess.remove_absolute(temp)
	return error


func _read_json(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var json := JSON.new()
	if json.parse(file.get_as_text()) == OK and json.data is Dictionary:
		return _relocate_removed_area(json.data)
	return {}


## Interiors removed with the overworld puzzles (2026-12-17). A save made inside one
## continues just outside, where its entrance used to be.
const REMOVED_AREAS := {
	"res://scenes/levels/well_bottom.tscn": ["res://scenes/levels/village.tscn", "from_well"],
	"res://scenes/levels/mossy_hollow.tscn": ["res://scenes/levels/overworld.tscn", "start"],
	"res://scenes/levels/watchtower.tscn": ["res://scenes/levels/overworld.tscn", "from_dungeon"],
}


func _relocate_removed_area(data: Dictionary) -> Dictionary:
	var state: Variant = data.get("state")
	if state is Dictionary and REMOVED_AREAS.has(state.get("spawn_area", "")):
		var to: Array = REMOVED_AREAS[state.spawn_area]
		state.spawn_area = to[0]
		state.spawn_point = to[1]
	return data


func _number(value: Variant) -> bool:
	return value is int or (value is float and is_finite(value))


func _future_save(data: Dictionary) -> bool:
	return _number(data.get("version")) and data.version > SAVE_VERSION


## Validate the fields consumed by GameState.from_dict before changing live state.
## Older checkpoints may lack inventory, quests, providers or timestamp.
func _valid_save(data: Dictionary) -> bool:
	var version: Variant = data.get("version", 0)
	if not _number(version) or version < 0 or version > SAVE_VERSION or int(version) != version:
		return false
	if not data.get("saved_at", "") is String or not data.get("state") is Dictionary:
		return false
	if not data.get("providers", {}) is Dictionary or not data.get("nodes", {}) is Dictionary:
		return false
	var state: Dictionary = data.state
	if not state.has("health") and not state.has("spawn_area"):
		return false
	for field in ["health", "max_health", "keys", "glimmers", "max_glimmers", "heart_pieces"]:
		var value: Variant = state.get(field, 0)
		if not _number(value) or value < 0 or value != int(value):
			return false
	if state.get("max_health", 6) <= 0 or state.get("health", 0) > state.get("max_health", 6):
		return false
	if not _number(state.get("play_time", 0)) or state.get("play_time", 0) < 0:
		return false
	for field in ["spawn_area", "spawn_point", "equipped_item"]:
		if not state.get(field, "") is String:
			return false
	var area: String = state.get("spawn_area", GameState.START_AREA)
	if area.get_base_dir() != "res://scenes/levels" or not area.ends_with(".tscn") \
			or not ResourceLoader.exists(area, "PackedScene"):
		return false
	for field in ["flags", "item_counts", "quests"]:
		if not state.get(field, {}) is Dictionary:
			return false
	if not state.get("owned_items", []) is Array:
		return false
	for item in state.get("owned_items", []):
		if not item is String:
			return false
	for count in state.get("item_counts", {}).values():
		if not _number(count):
			return false
	for entry in state.get("quests", {}).values():
		if not entry is Dictionary or not _number(entry.get("stage", 0)) \
				or not entry.get("completed", false) is bool:
			return false
	return true


## Restores a slot into GameState. Then change to the main scene: it spawns Kiana at
## GameState.spawn_area / spawn_point.
func load_game(slot: int) -> bool:
	var data := read_slot(slot)
	if data.is_empty():
		save_failed.emit(slot, "empty or unreadable save")
		return false
	data = _migrate(data)
	current_slot = slot
	_last_autosave_ms = -AUTOSAVE_MIN_INTERVAL_MS
	_loaded_providers = data.get("providers", {})
	_loaded_nodes = data.get("nodes", {})
	GameState.from_dict(data.get("state", {}))
	for key in _providers:
		if _loaded_providers.has(key):
			_providers[key]["load"].call(_loaded_providers[key])
	for node in get_tree().get_nodes_in_group(&"persist"):
		apply_persisted(node)
	loaded.emit(slot)
	return true


## load_game() for a slot that may well be empty: no "could not load" message.
func load_game_quietly(slot: int) -> bool:
	return has_save(slot) and load_game(slot)


## Starts a fresh run in `slot` (written at the first autosave or save).
func new_game(slot: int) -> void:
	if slot < 0 or slot >= SLOT_COUNT:
		return
	current_slot = slot
	_last_autosave_ms = -AUTOSAVE_MIN_INTERVAL_MS
	_loaded_providers = {}
	_loaded_nodes = {}
	GameState.reset_run()
	GameState.spawn_area = "res://scenes/levels/kiana_home.tscn"
	if Sandbox.enabled():
		Sandbox.start_run()
	elif GameMode.is_arena():
		ArenaMode.unlock_all()


func delete_save(slot: int) -> void:
	if slot < 0 or slot >= SLOT_COUNT:
		return
	var path := slot_path(slot)
	for file in [path + ".tmp", path + ".bak", path]:
		if FileAccess.file_exists(file):
			var error := DirAccess.remove_absolute(file)
			if error != OK:
				save_failed.emit(slot, error_string(error))
				return
	if current_slot == slot:
		current_slot = -1
		_loaded_nodes.clear()
		_loaded_providers.clear()


func read_slot(slot: int) -> Dictionary:
	return _slot_copy(slot).get("data", {})


func _slot_copy(slot: int) -> Dictionary:
	if not has_slot_data(slot):
		return {}
	var path := slot_path(slot)
	var data := _read_json(path)
	if _valid_save(data):
		return {"data": data, "recovered": false}
	if not _future_save(data):
		data = _read_json(path + ".bak")
		if _valid_save(data):
			return {"data": data, "recovered": true}
	return {}


## Short info for the file picker.
func slot_summary(slot: int) -> Dictionary:
	var copy := _slot_copy(slot)
	var d: Dictionary = copy.get("data", {})
	if d.is_empty():
		return {"exists": false, "recovered": false}
	var state: Dictionary = d.get("state", {})
	return {
		"exists": true,
		"recovered": copy.recovered,
		"play_time": float(state.get("play_time", 0.0)),
		"glimmers": int(state.get("glimmers", 0)),
		"hearts": int(state.get("max_health", 6)) / 2,
		"saved_at": String(d.get("saved_at", "")),
	}


## Restores the saved state of a "persist" node. Called automatically when one enters the tree.
func apply_persisted(node: Node) -> void:
	if not is_instance_valid(node):
		return
	var id := _persist_id(node)
	if _loaded_nodes.has(id) and node.has_method(&"load_data"):
		node.load_data(_loaded_nodes[id])


func _persist_id(node: Node) -> String:
	if "persist_id" in node and String(node.persist_id) != "":
		return String(node.persist_id)
	return String(node.get_path())


func _migrate(data: Dictionary) -> Dictionary:
	# Don't inherit the previous run's location when loading an older file.
	if not data.state.has("spawn_area"):
		data.state.spawn_area = GameState.START_AREA
	# Willowbrook now connects the woods to Dunegate. Its own from_dunegate is still valid.
	if data.state.spawn_area == "res://scenes/levels/overworld.tscn" and data.state.get("spawn_point") == "from_dunegate":
		data.state.spawn_point = "from_village"
	return data


# ------------------------------------------------------------------ settings (shared by all slots)
func set_setting(key: String, value: Variant) -> void:
	settings[key] = value
	apply_settings()
	var cfg := ConfigFile.new()
	for k in settings:
		cfg.set_value("settings", k, settings[k])
	cfg.save(SETTINGS_PATH)


func apply_settings() -> void:
	autosave_enabled = bool(settings["autosave"])
	_set_bus_volume("Music", int(settings["music_volume"]))
	_set_bus_volume("SFX", int(settings["sfx_volume"]))
	var desktop := not OS.has_feature("web") and not OS.has_feature("mobile") \
			and DisplayServer.get_name() != "headless"
	if desktop:
		var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
		if bool(settings["fullscreen"]) != full:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if settings["fullscreen"]
					else DisplayServer.WINDOW_MODE_WINDOWED)
	settings_changed.emit(settings)


## Touch controls on screen? Auto = when the device has a touchscreen.
func touch_controls_wanted() -> bool:
	match int(settings["touch_controls"]):
		1: return true
		2: return false
	return DisplayServer.is_touchscreen_available() or OS.has_feature("mobile") \
			or OS.has_feature("web_android") or OS.has_feature("web_ios")


func _set_bus_volume(bus: String, level: int) -> void:
	var i := AudioServer.get_bus_index(bus)
	if i == -1:
		return
	AudioServer.set_bus_mute(i, level <= 0)
	AudioServer.set_bus_volume_db(i, linear_to_db(level / 10.0))


func _read_settings() -> Dictionary:
	var cfg := ConfigFile.new()
	var out := {}
	if cfg.load(SETTINGS_PATH) == OK:
		for k in cfg.get_section_keys("settings"):
			out[k] = cfg.get_value("settings", k)
	return out
