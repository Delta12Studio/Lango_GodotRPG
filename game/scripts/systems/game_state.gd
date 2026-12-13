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

const ROOM_SIZE := Vector2i(480, 272)   ## one screen = 30 x 17 tiles of 16 px
const TILE := 16

var max_health: int = 6
var health: int = 6
var keys: int = 0                      ## small keys, per dungeon in later milestones
var flags: Dictionary = {}             ## persistent world state: chests opened, doors unlocked, ...

## Where to put the player when an area loads (set by warps / save system).
var spawn_area: String = "res://scenes/levels/overworld.tscn"
var spawn_point: StringName = &"start"


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_input()


func reset_run() -> void:
	max_health = 6
	health = max_health
	keys = 0
	flags.clear()
	health_changed.emit(health, max_health)
	keys_changed.emit(keys)


func damage(amount: int) -> void:
	if health <= 0:
		return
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
		"max_health": max_health, "health": health, "keys": keys,
		"flags": flags, "spawn_area": spawn_area, "spawn_point": String(spawn_point),
	}


func from_dict(d: Dictionary) -> void:
	max_health = int(d.get("max_health", 6))
	health = int(d.get("health", max_health))
	keys = int(d.get("keys", 0))
	flags = d.get("flags", {})
	spawn_area = d.get("spawn_area", spawn_area)
	spawn_point = StringName(d.get("spawn_point", "start"))
	health_changed.emit(health, max_health)
	keys_changed.emit(keys)


# --- Input --------------------------------------------------------------------
# Actions are registered in code so they exist on every platform without editing
# project.godot by hand. Touch controls fire the same actions (Input.action_press).

func _setup_input() -> void:
	_bind(&"move_up", [KEY_W, KEY_UP], [JOY_BUTTON_DPAD_UP], [[JOY_AXIS_LEFT_Y, -1.0]])
	_bind(&"move_down", [KEY_S, KEY_DOWN], [JOY_BUTTON_DPAD_DOWN], [[JOY_AXIS_LEFT_Y, 1.0]])
	_bind(&"move_left", [KEY_A, KEY_LEFT], [JOY_BUTTON_DPAD_LEFT], [[JOY_AXIS_LEFT_X, -1.0]])
	_bind(&"move_right", [KEY_D, KEY_RIGHT], [JOY_BUTTON_DPAD_RIGHT], [[JOY_AXIS_LEFT_X, 1.0]])
	_bind(&"attack", [KEY_J, KEY_SPACE, KEY_Z], [JOY_BUTTON_A], [])
	_bind(&"dash", [KEY_K, KEY_SHIFT, KEY_X], [JOY_BUTTON_B], [])
	_bind(&"interact", [KEY_E, KEY_ENTER, KEY_C], [JOY_BUTTON_Y], [])
	_bind(&"pause", [KEY_ESCAPE, KEY_P], [JOY_BUTTON_START], [])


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
