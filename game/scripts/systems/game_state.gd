extends Node
## Global run state (autoload "GameState").
##
## Health is counted in HALF hearts: max_health = 6 means 3 hearts on the HUD.
## Anything that changes the run (hearts, keys, flags) goes through here so the
## HUD and the save system only have to listen to these signals.

signal health_changed(health: int, max_health: int)
signal keys_changed(keys: int)
signal flag_changed(flag: StringName, value: Variant)
signal player_died
signal message(text: String)   ## short toast / dialogue line for the UI to show
# --- UI & systems additions (currency, items, quests) ---
signal glimmers_changed(amount: int)
signal items_changed
signal item_equipped(item_id: StringName)
signal quest_updated(quest_id: StringName, stage: int, completed: bool)
# --- Overworld rewards: heart pieces and secrets (data/secrets.json) ---
signal heart_piece_found(total: int)
signal secret_found(secret_id: StringName)
## Day and night: one shared clock for every area (hours, 0-24).
signal night_changed(night: bool)

const ROOM_SIZE := Vector2i(480, 272)   ## one screen = 30 x 17 tiles of 16 px
const TILE := 16
const MAX_MANA := 60.0
## Secrets that raise maximum mana. frost_isle and shrine_embers were spell secrets in
## earlier builds: kept so slots that found them keep their bonus.
const MANA_SECRETS := [&"hunter_cache", &"guardian_store", &"frost_isle", &"shrine_embers"]
const COMBAT_SECONDS := 4.0
const COMBAT_REGEN := 2.0
const EXPLORATION_REGEN := 8.0

var mana := MAX_MANA
var equipped_spell := 0
var _combat_left := 0.0

var max_health: int = 6
var health: int = 6
var keys: int = 0                      ## small keys, per dungeon in later milestones
var flags: Dictionary = {}             ## persistent world state: chests opened, doors unlocked, ...

## Where to put the player when an area loads (set by warps / save system).
const START_AREA := "res://scenes/levels/overworld.tscn"
var spawn_area: String = START_AREA
var spawn_point: StringName = &"start"

## Glimmers: the currency. The wallet can grow with upgrades.
var glimmers: int = 0
var max_glimmers: int = 99
## Item ids from data/items.json the player owns, in pickup order.
var owned_items: Array[StringName] = []
## Stack counts for ammo / consumables (bombs, arrows, potions).
var item_counts: Dictionary = {}
## The item on the item button (shown in the HUD slot).
var equipped_item: StringName = &""
## quest_id -> {"stage": int, "completed": bool}; quest text lives in data/quests.json.
var quests: Dictionary = {}
## Seconds played (save slot summaries).
var play_time: float = 0.0
## Pieces of Heart found so far (every HEART_PIECES_PER_HEART of them add a heart).
var heart_pieces: int = 0
## The world clock (hours). DayNight nodes read and advance it.
var clock_hour: float = 8.0
const DAY_START := 6.0
const NIGHT_START := 19.5
const HEART_PIECES_PER_HEART := 4
## Screens Kiana has stood in, for the world map: area scene path -> ["x,y", ...].
var visited_rooms: Dictionary = {}
## Gameplay actions on menu buttons (A, B, Enter). Held when a menu closes, they stay
## ignored until released, so closing a menu never swings, dodges or sprints.
const MENU_GUARDED: Array[StringName] = [&"attack", &"dash", &"run", &"interact"]
var _menu_held: Dictionary = {}

const ITEMS_PATH := "res://data/items.json"
const QUESTS_PATH := "res://data/quests.json"
const SECRETS_PATH := "res://data/secrets.json"
var item_db: Dictionary = {}
var quest_db: Dictionary = {}
var secret_db: Dictionary = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_input()
	item_db = _load_json_dict(ITEMS_PATH)
	quest_db = _load_json_dict(QUESTS_PATH)
	secret_db = _load_json_dict(SECRETS_PATH)


func _process(delta: float) -> void:
	for a: StringName in _menu_held.keys():
		if not Input.is_action_pressed(a) and not Input.is_action_just_pressed(a):
			_menu_held.erase(a)
	if get_tree().paused:
		return
	play_time += delta
	if health <= 0 or DialogueManager.is_active() or not get_tree().has_group(&"player"):
		return
	var rate := COMBAT_REGEN if _combat_left > 0.0 else EXPLORATION_REGEN
	_combat_left = maxf(0.0, _combat_left - delta)
	mana = minf(mana_capacity(), mana + rate * delta)


func is_night() -> bool:
	return clock_hour >= NIGHT_START or clock_hour < DAY_START


## Moves the world clock. Emits night_changed when it crosses dusk or dawn.
func set_clock(hour: float) -> void:
	var was := is_night()
	clock_hour = fposmod(hour, 24.0)
	if is_night() != was:
		night_changed.emit(is_night())


func mark_combat() -> void:
	_combat_left = COMBAT_SECONDS


func spend_mana(cost: float) -> bool:
	if not is_finite(cost) or cost <= 0.0 or mana < cost:
		return false
	mana -= cost
	mark_combat()
	return true


func mana_capacity() -> float:
	var capacity := MAX_MANA
	for id in MANA_SECRETS:
		if is_secret_found(id):
			capacity += 10.0
	return capacity


func award_mana_secret(id: StringName) -> bool:
	if not id in MANA_SECRETS or not find_secret(id):
		return false
	mana = minf(mana_capacity(), mana + 10.0)
	SecretMarker.announce(self, "Maximum mana +10")
	return true


## Sword hits, parries and perfect dodges feed magic.
func gain_mana(amount: float) -> void:
	mana = minf(mana_capacity(), mana + maxf(amount, 0.0))


func restore_mana() -> void:
	mana = mana_capacity()
	_combat_left = 0.0


func reset_run() -> void:
	flags.clear()
	restore_mana()
	equipped_spell = 0
	max_health = 6
	health = max_health
	keys = 0
	spawn_area = START_AREA
	spawn_point = &"start"
	glimmers = 0
	max_glimmers = 99
	owned_items.clear()
	item_counts.clear()
	equipped_item = &""
	quests.clear()
	play_time = 0.0
	heart_pieces = 0
	clock_hour = 8.0
	visited_rooms.clear()
	health_changed.emit(health, max_health)
	keys_changed.emit(keys)
	glimmers_changed.emit(glimmers)
	items_changed.emit()
	item_equipped.emit(equipped_item)


func damage(amount: int) -> void:
	var arena := get_tree().get_first_node_in_group(&"element_arena")
	if arena and arena.infinite_player:
		return
	if health <= 0:
		return
	if arena and arena.damage_taken != 1.0:
		amount = maxi(1, roundi(amount * arena.damage_taken))
	health = maxi(health - amount, 0)
	health_changed.emit(health, max_health)
	if health == 0:
		player_died.emit()


func heal(amount: int) -> void:
	health = mini(health + amount, max_health)
	health_changed.emit(health, max_health)


func add_heart_container() -> void:
	max_health += 2
	health = max_health
	health_changed.emit(health, max_health)


func add_key(n: int = 1) -> void:
	keys += n
	keys_changed.emit(keys)


func use_key() -> bool:
	if keys <= 0:
		return false
	keys -= 1
	keys_changed.emit(keys)
	return true


func set_flag(flag: StringName, value: Variant = true) -> void:
	flags[flag] = value
	flag_changed.emit(flag, value)


func get_flag(flag: StringName, default: Variant = false) -> Variant:
	return flags.get(flag, default)


func say(text: String) -> void:
	message.emit(text)


## Serialisable snapshot for the save system.
func to_dict() -> Dictionary:
	return {
		"mana": mana, "equipped_spell": equipped_spell,
		"max_health": max_health, "health": health, "keys": keys,
		"flags": flags, "spawn_area": spawn_area, "spawn_point": String(spawn_point),
		"glimmers": glimmers, "max_glimmers": max_glimmers,
		"owned_items": owned_items.map(func(i): return String(i)),
		"item_counts": item_counts, "equipped_item": String(equipped_item),
		"quests": quests, "play_time": play_time, "heart_pieces": heart_pieces,
		"clock_hour": clock_hour,
		"visited_rooms": visited_rooms.duplicate(true),
	}


func from_dict(d: Dictionary) -> void:
	flags = d.get("flags", {})
	restore_mana()
	equipped_spell = 0
	var saved_mana: Variant = d.get("mana")
	if saved_mana is float or saved_mana is int:
		mana = clampf(saved_mana, 0.0, mana_capacity())
	var saved_spell: Variant = d.get("equipped_spell")
	if saved_spell is float or saved_spell is int:
		if saved_spell >= 0 and saved_spell <= 3 and saved_spell == int(saved_spell):
			equipped_spell = int(saved_spell)
	max_health = int(d.get("max_health", 6))
	health = int(d.get("health", max_health))
	keys = int(d.get("keys", 0))
	spawn_area = d.get("spawn_area", spawn_area)
	spawn_point = StringName(d.get("spawn_point", "start"))
	glimmers = int(d.get("glimmers", 0))
	max_glimmers = int(d.get("max_glimmers", 99))
	owned_items.clear()
	for id in d.get("owned_items", []):
		owned_items.append(StringName(id))
	item_counts.clear()
	for k in d.get("item_counts", {}):
		item_counts[String(k)] = int(d["item_counts"][k])   # JSON turns ints into floats
	equipped_item = StringName(d.get("equipped_item", ""))
	quests.clear()
	for q in d.get("quests", {}):
		var e: Dictionary = d["quests"][q]
		quests[String(q)] = {"stage": int(e.get("stage", 0)), "completed": bool(e.get("completed", false))}
	play_time = float(d.get("play_time", 0.0))
	heart_pieces = int(d.get("heart_pieces", 0))
	var saved_clock: Variant = d.get("clock_hour")
	clock_hour = fposmod(float(saved_clock), 24.0) if saved_clock is float or saved_clock is int else 8.0
	visited_rooms.clear()
	var visited: Variant = d.get("visited_rooms", {})
	if visited is Dictionary:
		for area in visited:
			if visited[area] is Array:
				visited_rooms[String(area)] = visited[area].map(func(r): return String(r))
	health_changed.emit(health, max_health)
	keys_changed.emit(keys)
	glimmers_changed.emit(glimmers)
	items_changed.emit()
	item_equipped.emit(equipped_item)


# --- Glimmers (currency) ------------------------------------------------------

func add_glimmers(amount: int) -> void:
	glimmers = clampi(glimmers + amount, 0, max_glimmers)
	glimmers_changed.emit(glimmers)


## Returns false (and changes nothing) when Kiana cannot afford it.
func spend_glimmers(amount: int) -> bool:
	if amount > glimmers:
		return false
	glimmers -= amount
	glimmers_changed.emit(glimmers)
	return true


# --- Items ----------------------------------------------------------------------
# Item data (name, icon, kind, price, stackable, max_count, ...) is in data/items.json,
# so shops and chests can refer to items by id.

func get_item(item_id: StringName) -> Dictionary:
	return item_db.get(String(item_id), {})


func has_item(item_id: StringName) -> bool:
	return owned_items.has(item_id)


func give_item(item_id: StringName, count: int = 1) -> void:
	var data := get_item(item_id)
	if data.is_empty():
		push_warning("GameState: unknown item '%s'" % item_id)
	if not owned_items.has(item_id):
		owned_items.append(item_id)
	if data.get("stackable", false):
		item_counts[String(item_id)] = mini(item_count(item_id) + count, max_count(item_id))
	items_changed.emit()
	if equipped_item == &"" and data.get("equippable", false):
		equip_item(item_id)


## Stack limit. The Big Quiver from the practice yard raises the arrow limit.
func max_count(item_id: StringName) -> int:
	var cap := int(get_item(item_id).get("max_count", 99))
	if item_id == &"arrows" and has_item(&"big_quiver"):
		cap += 20
	return cap


func item_count(item_id: StringName) -> int:
	return int(item_counts.get(String(item_id), 0))


## Uses up `count` of a stackable item. Returns false if there is not enough.
func consume_item(item_id: StringName, count: int = 1) -> bool:
	if item_count(item_id) < count:
		return false
	var arena := get_tree().get_first_node_in_group(&"element_arena")
	if arena and arena.infinite_ammo:
		return true
	item_counts[String(item_id)] = item_count(item_id) - count
	items_changed.emit()
	return true


func equip_item(item_id: StringName) -> void:
	if item_id != &"" and not owned_items.has(item_id):
		return
	equipped_item = item_id
	item_equipped.emit(item_id)


## Cycles the item button through owned equippable items (step +1 / -1).
func cycle_item(step: int = 1) -> void:
	var usable: Array[StringName] = []
	for id in owned_items:
		if get_item(id).get("equippable", false):
			usable.append(id)
	if not usable.is_empty():
		equip_item(usable[posmod(usable.find(equipped_item) + step, usable.size())])


# --- Quests ---------------------------------------------------------------------
# data/quests.json: {id: {title, giver, stages: [{text}], rewards: {glimmers, items}}}

func get_quest(quest_id: StringName) -> Dictionary:
	return quest_db.get(String(quest_id), {})


func start_quest(quest_id: StringName) -> void:
	if quests.has(String(quest_id)):
		return
	quests[String(quest_id)] = {"stage": 0, "completed": false}
	quest_updated.emit(quest_id, 0, false)


## Moves to the next stage (or `to_stage`); past the last stage completes the quest.
func advance_quest(quest_id: StringName, to_stage: int = -1) -> void:
	start_quest(quest_id)
	var q: Dictionary = quests[String(quest_id)]
	if q["completed"]:
		return
	q["stage"] = to_stage if to_stage >= 0 else int(q["stage"]) + 1
	var stage_count: int = get_quest(quest_id).get("stages", []).size()
	if stage_count > 0 and int(q["stage"]) >= stage_count:
		complete_quest(quest_id)
	else:
		quest_updated.emit(quest_id, int(q["stage"]), false)


func complete_quest(quest_id: StringName) -> void:
	start_quest(quest_id)
	var q: Dictionary = quests[String(quest_id)]
	if q["completed"]:
		return
	q["completed"] = true
	var rewards: Dictionary = get_quest(quest_id).get("rewards", {})
	add_glimmers(int(rewards.get("glimmers", 0)))
	for item_id in rewards.get("items", []):
		give_item(StringName(item_id))
	quest_updated.emit(quest_id, int(q["stage"]), true)


## -1 = not started.
func quest_stage(quest_id: StringName) -> int:
	return int(quests.get(String(quest_id), {}).get("stage", -1))


func is_quest_active(quest_id: StringName) -> bool:
	return quests.has(String(quest_id)) and not quests[String(quest_id)]["completed"]


func is_quest_completed(quest_id: StringName) -> bool:
	return quests.has(String(quest_id)) and quests[String(quest_id)]["completed"]


# --- Heart pieces and secrets -------------------------------------------------------
# data/secrets.json lists every Piece of Heart and secret by area. Found ones are flags
# ("heart_piece_<id>", "secret_<id>"), so they are in the save like everything else.

## Takes the piece `piece_id` (once). Returns the new total; every 4th piece adds a heart.
func collect_heart_piece(piece_id: StringName) -> int:
	var f := StringName("heart_piece_" + String(piece_id))
	if get_flag(f):
		return heart_pieces
	set_flag(f)
	heart_pieces += 1
	heart_piece_found.emit(heart_pieces)
	if heart_pieces % HEART_PIECES_PER_HEART == 0:
		add_heart_container()
	return heart_pieces


func has_heart_piece(piece_id: StringName) -> bool:
	return bool(get_flag(StringName("heart_piece_" + String(piece_id))))


## Quarters of the next heart already filled (0..3).
func heart_piece_progress() -> int:
	return heart_pieces % HEART_PIECES_PER_HEART


## Marks a secret as found (once). Returns false if it was already found.
func find_secret(secret_id: StringName) -> bool:
	var f := StringName("secret_" + String(secret_id))
	if secret_id == &"" or get_flag(f):
		return false
	set_flag(f)
	secret_found.emit(secret_id)
	return true


func is_secret_found(secret_id: StringName) -> bool:
	return bool(get_flag(StringName("secret_" + String(secret_id))))


## [found, total] for "heart_pieces" or "secrets" in data/secrets.json.
func collection_count(kind: String) -> Array:
	var found := 0
	var list: Array = secret_db.get(kind, [])
	for e in list:
		var id := StringName(e.get("id", ""))
		if (has_heart_piece(id) if kind == "heart_pieces" else is_secret_found(id)):
			found += 1
	return [found, list.size()]


func _load_json_dict(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if parsed is Dictionary:
		return parsed
	push_error("GameState: could not parse %s" % path)
	return {}


# --- World map: visited screens ------------------------------------------------

## Called by GameArea whenever Kiana settles in a screen (saved with the run).
func visit_room(area_path: String, room: Vector2i) -> void:
	if area_path == "":
		return
	var key := "%d,%d" % [room.x, room.y]
	var list: Array = visited_rooms.get(area_path, [])
	if not list.has(key):
		list.append(key)
		visited_rooms[area_path] = list


func has_visited(area_path: String, room: Variant = null) -> bool:
	if not visited_rooms.has(area_path):
		return false
	return room == null or (visited_rooms[area_path] as Array).has("%d,%d" % [room.x, room.y])


# --- Input --------------------------------------------------------------------
# Actions are registered in code so they exist on every platform without editing
# project.godot by hand. Touch controls fire the same actions (Input.action_press).

func _setup_input() -> void:
	_bind(&"move_up", [KEY_W, KEY_UP], [JOY_BUTTON_DPAD_UP], [[JOY_AXIS_LEFT_Y, -1.0]])
	_bind(&"move_down", [KEY_S, KEY_DOWN], [JOY_BUTTON_DPAD_DOWN], [[JOY_AXIS_LEFT_Y, 1.0]])
	_bind(&"move_left", [KEY_A, KEY_LEFT], [JOY_BUTTON_DPAD_LEFT], [[JOY_AXIS_LEFT_X, -1.0]])
	_bind(&"move_right", [KEY_D, KEY_RIGHT], [JOY_BUTTON_DPAD_RIGHT], [[JOY_AXIS_LEFT_X, 1.0]])
	_bind(&"attack", [KEY_J, KEY_SPACE, KEY_Z], [JOY_BUTTON_A], [])
	_bind(&"dash", [KEY_K, KEY_X], [JOY_BUTTON_B], [])
	_bind(&"run", [KEY_SHIFT], [JOY_BUTTON_B], [])
	_bind(&"interact", [KEY_E, KEY_ENTER, KEY_C], [JOY_BUTTON_Y], [])
	_bind(&"pause", [KEY_ESCAPE, KEY_P], [JOY_BUTTON_START], [])
	_bind(&"debug_hitboxes", [KEY_F3], [], [])
	_bind(&"use_item", [KEY_L, KEY_Q], [JOY_BUTTON_X], [])
	_bind(&"item_cycle", [KEY_TAB], [JOY_BUTTON_RIGHT_SHOULDER], [])
	_bind(&"magic", [KEY_F], [], [[JOY_AXIS_TRIGGER_RIGHT, 1.0]])
	_bind(&"spell_left", [], [], [[JOY_AXIS_RIGHT_X, -1.0]])
	_bind(&"spell_right", [], [], [[JOY_AXIS_RIGHT_X, 1.0]])
	_bind(&"spell_up", [], [], [[JOY_AXIS_RIGHT_Y, -1.0]])
	_bind(&"spell_down", [], [], [[JOY_AXIS_RIGHT_Y, 1.0]])
	# Hold to raise the shield (needs the Leaf Shield).
	_bind(&"shield", [KEY_U, KEY_V], [JOY_BUTTON_LEFT_SHOULDER], [[JOY_AXIS_TRIGGER_LEFT, 1.0]])
	# Element magic (scripts/player/element_magic.gd): hold Space / F / RT and
	# tap elements. These keys and buttons only mean elements while the hold is down.
	_bind(&"element_hold", [KEY_SPACE, KEY_F], [], [[JOY_AXIS_TRIGGER_RIGHT, 1.0]])
	_bind(&"element_earth", [KEY_K], [JOY_BUTTON_A], [])
	_bind(&"element_fire", [KEY_L], [JOY_BUTTON_B], [])
	_bind(&"element_water", [KEY_J], [JOY_BUTTON_X], [])
	_bind(&"element_lightning", [KEY_I], [JOY_BUTTON_Y], [])
	_bind(&"element_ice", [KEY_O], [JOY_BUTTON_RIGHT_SHOULDER], [])
	_bind(&"element_area", [KEY_U], [JOY_BUTTON_LEFT_SHOULDER], [])
	_bind(&"element_imbue", [KEY_H], [], [[JOY_AXIS_TRIGGER_LEFT, 1.0]])
	_bind(&"element_clear", [KEY_N], [JOY_BUTTON_RIGHT_STICK], [])
	# World map overlay (scenes/ui/world_map.gd): M or Select/Back/View.
	_bind(&"world_map", [KEY_M], [JOY_BUTTON_BACK], [])
	# Menus: A confirms and B goes back (Godot's defaults only map keys).
	_add_joy_button(&"ui_accept", JOY_BUTTON_A)
	_add_joy_button(&"ui_cancel", JOY_BUTTON_B)


func _add_joy_button(action: StringName, button: JoyButton) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action)
	for e in InputMap.action_get_events(action):
		if e is InputEventJoypadButton and e.button_index == button:
			return
	var ev := InputEventJoypadButton.new()
	ev.button_index = button
	InputMap.action_add_event(action, ev)


## Call when a menu closes (and the game resumes): menu buttons still held are ignored
## by gameplay until released. Use action_pressed / action_just_pressed in gameplay code.
func guard_menu_input() -> void:
	for a in MENU_GUARDED:
		if InputMap.has_action(a) and (Input.is_action_pressed(a) or Input.is_action_just_pressed(a)):
			_menu_held[a] = true


## Ignores these actions in gameplay until each is released (element buttons that are
## still down when the element hold ends).
func guard_actions(actions: Array[StringName]) -> void:
	for a in actions:
		if InputMap.has_action(a) and Input.is_action_pressed(a):
			_menu_held[a] = true


func is_menu_held(action: StringName) -> bool:
	return _menu_held.has(action)


func action_pressed(action: StringName) -> bool:
	return Input.is_action_pressed(action) and not _menu_held.has(action)


func action_just_pressed(action: StringName) -> bool:
	return Input.is_action_just_pressed(action) and not _menu_held.has(action)


func _bind(action: StringName, keys_: Array, buttons: Array, axes: Array) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action, 0.3)
	for k in keys_:
		var e := InputEventKey.new()
		e.physical_keycode = k
		InputMap.action_add_event(action, e)
	for b in buttons:
		var e := InputEventJoypadButton.new()
		e.button_index = b
		InputMap.action_add_event(action, e)
	for a in axes:
		var e := InputEventJoypadMotion.new()
		e.axis = a[0]
		e.axis_value = a[1]
		InputMap.action_add_event(action, e)
