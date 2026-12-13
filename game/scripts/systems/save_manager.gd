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


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	DirAccess.make_dir_recursive_absolute(SAVE_DIR)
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
	autosave()


## Saves into the current slot if autosave is on (rate-limited).
func autosave() -> void:
	if not autosave_enabled or current_slot < 0:
		return
	var now := Time.get_ticks_msec()
	if now - _last_autosave_ms < AUTOSAVE_MIN_INTERVAL_MS:
		return
	_last_autosave_ms = now
	save_game()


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
	return "%s/slot_%d.json" % [SAVE_DIR, slot]


func has_save(slot: int) -> bool:
	return FileAccess.file_exists(slot_path(slot))


func has_any_save() -> bool:
	return latest_slot() >= 0


## Most recently written slot, or -1.
func latest_slot() -> int:
	var best := -1
	var best_time := ""
	for i in SLOT_COUNT:
		var at := String(read_slot(i).get("saved_at", ""))
		if at != "" and at > best_time:
			best_time = at
			best = i
	return best


func save_game(slot: int = current_slot) -> bool:
	if slot < 0:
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
	var f := FileAccess.open(slot_path(slot), FileAccess.WRITE)
	if f == null:
		save_failed.emit(slot, error_string(FileAccess.get_open_error()))
		return false
	f.store_string(JSON.stringify(data, "\t"))
	f.close()
	current_slot = slot
	_loaded_providers = providers
	_loaded_nodes = nodes
	saved.emit(slot)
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


## Starts a fresh run in `slot` (written at the first autosave or save).
func new_game(slot: int) -> void:
	current_slot = slot
	_loaded_providers = {}
	_loaded_nodes = {}
	GameState.reset_run()


func delete_save(slot: int) -> void:
	if has_save(slot):
		DirAccess.remove_absolute(slot_path(slot))


func read_slot(slot: int) -> Dictionary:
	if not has_save(slot):
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(slot_path(slot)))
	return parsed if parsed is Dictionary else {}


## Short info for the file picker.
func slot_summary(slot: int) -> Dictionary:
	var d := read_slot(slot)
	if d.is_empty():
		return {"exists": false}
	var state: Dictionary = d.get("state", {})
	return {
		"exists": true,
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
	var v := int(data.get("version", 0))
	# Add migrations here when the format changes: if v < 2: ...
	if v > SAVE_VERSION:
		push_warning("SaveManager: save is from a newer version (%d)" % v)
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
