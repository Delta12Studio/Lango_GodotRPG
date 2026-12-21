class_name GameMode
extends RefCounted
## Which game runs. One project setting decides: `kiana/game_mode` in game/project.godot.
##
##   "arena"    The combat prototype (current direction): straight into the training ground,
##              nothing else is reachable. Rules: scripts/systems/arena_mode.gd.
##   "sandbox"  The earlier combat sandbox: Willowbrook and the training ground, all unlocked.
##              Rules: scripts/systems/sandbox.gd.
##   "full"     The original game: title screen, story, world, dungeons.
##
## Each mode saves into its own folder, so switching never touches another mode's saves.
## For one process, KIANA_MODE=arena|sandbox|full overrides the setting. The older
## KIANA_SANDBOX=0 (full) and =1 (sandbox) still work.

const SETTING := "kiana/game_mode"
const ARENA := &"arena"
const SANDBOX := &"sandbox"
const FULL := &"full"
const MODES: Array[StringName] = [ARENA, SANDBOX, FULL]

static var _mode := &""


static func current() -> StringName:
	if _mode == &"":
		_mode = _read()
	return _mode


static func is_arena() -> bool:
	return current() == ARENA


## Tests only: switch for the rest of the process.
static func set_mode(mode: StringName) -> void:
	_mode = mode


static func _read() -> StringName:
	var env := StringName(OS.get_environment("KIANA_MODE").to_lower())
	if env in MODES:
		return env
	var sandbox := OS.get_environment("KIANA_SANDBOX").to_lower()
	if sandbox in ["0", "false", "off"]:
		return FULL
	if sandbox in ["1", "true", "on"]:
		return SANDBOX
	var setting := StringName(String(ProjectSettings.get_setting(SETTING, FULL)).to_lower())
	if setting in MODES:
		return setting
	push_error("%s is '%s'. Use arena, sandbox or full." % [SETTING, setting])
	return FULL
