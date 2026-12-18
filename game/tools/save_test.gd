extends SceneTree
## godot --headless --path game --script res://tools/save_test.gd
## A fresh OS temp directory holds all fixtures, independent of user:// and APPDATA.

var saves: Node
var state: Node
var failures: Array[String] = []
var saved_count := 0
var failed_count := 0
var restored_value := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(condition: bool, label: String) -> void:
	if not condition:
		failures.append(label)
		print("FAIL ", label)


func _write(path: String, contents: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	_check(file != null and file.store_string(contents), "write fixture " + path)
	if file:
		file.close()


func _run() -> void:
	var temp := DirAccess.create_temp("kiana-save-test-")
	if temp == null:
		print("SAVE TEST FAIL: cannot create isolated directory")
		quit(1)
		return
	saves = root.get_node("SaveManager")
	state = root.get_node("GameState")
	saves._save_dir = temp.get_current_dir()
	if saves.slot_path(0).get_base_dir() != temp.get_current_dir():
		print("SAVE TEST FAIL: save path is not isolated")
		quit(1)
		return
	saves.saved.connect(func(_slot): saved_count += 1)
	saves.save_failed.connect(func(_slot, _why): failed_count += 1)
	saves.autosave_enabled = true
	_check(not saves.has_any_save(), "empty slots")
	_test_writes()
	_test_recovery()
	_test_legacy()
	_test_delete()
	state.reset_run()
	_check(state.award_mana_secret(&"frost_isle") and not state.award_mana_secret(&"frost_isle"), "unique frost reward")
	_check(state.award_mana_secret(&"shrine_embers") and state.mana == 80, "both mana rewards")
	var upgraded: Dictionary = state.to_dict().duplicate(true)
	state.reset_run()
	_check(state.mana == 60 and state.mana_capacity() == 60, "new run clears upgrades")
	state.from_dict(upgraded)
	_check(state.mana == 80 and state.mana_capacity() == 80, "reload upgraded capacity before clamping")
	if failures.is_empty():
		print("SAVE TEST PASS")
	else:
		print("SAVE TEST FAIL: ", failures)
	quit(0 if failures.is_empty() else 1)


func _test_writes() -> void:
	saves.new_game(0)
	_check(state.mana == 60.0 and state.equipped_spell == 0, "new spellblade defaults")
	_check(state.spend_mana(10.0) and state.mana == 50.0, "cast")
	_check(not state.spend_mana(60.0) and state.mana == 50.0, "insufficient mana")
	state.mana = 47.25
	state.equipped_spell = 3
	state.spawn_area = "res://scenes/levels/village.tscn"
	state.spawn_point = &"well"
	state.glimmers = 13
	state.owned_items.append(&"bow")
	state.item_counts["arrows"] = 6
	state.quests["lost_satchel"] = {"stage": 1, "completed": false}
	state.set_flag(&"met_mira")
	saves.register_provider("test", func(): return {"value": 7},
			func(data): restored_value = int(data.value))
	saves.autosave()
	var path: String = saves.slot_path(0)
	_check(saved_count == 1 and saves.has_save(0), "initial autosave")
	var original := FileAccess.get_file_as_string(path)
	_check(saves.read_slot(0).get("version") == 1, "existing JSON format")
	state.glimmers = 32
	# A directory in place of each file forces deterministic failures even as admin.
	for suffix in [".tmp", ".bak"]:
		var blocked: String = path + suffix
		_check(DirAccess.make_dir_absolute(blocked) == OK, "block write")
		var count := failed_count
		_check(not saves.save_game(), "reject blocked " + suffix)
		_check(failed_count == count + 1 and saved_count == 1, "failure signal only")
		_check(DirAccess.remove_absolute(blocked) == OK, "unblock write")
		_check(FileAccess.get_file_as_string(path) == original, "preserve previous checkpoint")
		_check(not FileAccess.file_exists(path + ".tmp"), "failed write cleaned up")
	_check(saves.save_game(), "retry")
	_check(FileAccess.get_file_as_string(path + ".bak") == original, "backup exact bytes")
	_check(saves.slot_summary(0).get("glimmers") == 32, "primary preferred")
	var latest := FileAccess.get_file_as_string(path)
	state.spawn_area = "res://scenes/levels/missing.tscn"
	_check(not saves.save_game(), "invalid new checkpoint fails verification")
	_check(not FileAccess.file_exists(path + ".tmp"), "discard rejected temporary data")
	_check(FileAccess.get_file_as_string(path) == latest, "verification protects primary")
	_check(FileAccess.get_file_as_string(path + ".bak") == original, "verification protects backup")
	_check(saves.load_game(0) and state.glimmers == 32, "reload after verification failure")
	_check(not saves.save_game(-1) and not saves.save_game(3), "reject invalid slots")
	_check(saves.current_slot == 0, "failed writes retain active slot")


func _test_recovery() -> void:
	var path: String = saves.slot_path(0)
	state.reset_run()
	_write(path, '{"state":')
	_check(saves.slot_summary(0).get("recovered", false), "show recovery in picker")
	_check(saves.latest_slot() == 0 and saves.load_game(0), "recover truncated JSON")
	_check(state.mana == 47.25 and state.equipped_spell == 3, "recover mana and spell")
	_check(state.spawn_area.ends_with("village.tscn") and state.spawn_point == &"well", "checkpoint")
	_check(state.has_item(&"bow") and state.item_counts.get("arrows") == 6, "inventory")
	_check(state.get_flag(&"met_mira") and state.quests.get("lost_satchel", {}).get("stage") == 1, "quest")
	_check(restored_value == 7 and state.glimmers == 13, "provider and wallet")
	state.glimmers = 20
	saves.autosave()
	_check(saves.slot_summary(0).get("glimmers") == 20, "immediate autosave after load")
	_check(DirAccess.remove_absolute(path) == OK, "simulate interrupted rename")
	_write(path + ".tmp", '{"state":{"health":2}}')
	_check(saves.load_game(0) and state.glimmers == 13, "backup beats uncommitted temp")
	saves.new_game(1)
	_check(state.mana == 60.0 and state.equipped_spell == 0, "reset between slots")
	state.glimmers = 77
	saves.autosave()
	_check(saves.slot_summary(1).get("glimmers") == 77, "new run can immediately autosave")
	_check(saves.slot_summary(0).get("glimmers") == 13, "slots isolated")


func _test_legacy() -> void:
	var path: String = saves.slot_path(2)
	state.mana = 0.0
	state.equipped_spell = 2
	state.spawn_area = "res://scenes/levels/village.tscn"
	_write(path, '{"state":{"health":3,"keys":2}}')
	_check(saves.load_game(2) and state.health == 3 and state.keys == 2, "legacy checkpoint")
	_check(state.mana == 60.0 and state.equipped_spell == 0, "legacy magic defaults")
	_check(state.spawn_area == state.START_AREA, "legacy spawn defaults to start")
	_check(state.owned_items.is_empty() and state.quests.is_empty(), "legacy defaults")
	_write(path, '{"state":{"health":3,"spawn_area":"res://scenes/levels/overworld.tscn","spawn_point":"from_dunegate"}}')
	_check(saves.load_game(2) and state.spawn_area == "res://scenes/levels/overworld.tscn"
			and state.spawn_point == &"from_village", "legacy woods entrance follows village road")
	_write(path, '{"state":{"health":3,"spawn_area":"res://scenes/levels/village.tscn","spawn_point":"from_dunegate"}}')
	_check(saves.load_game(2) and state.spawn_area == "res://scenes/levels/village.tscn"
			and state.spawn_point == &"from_dunegate", "village keeps Dunegate entrance")
	for malformed in ['{}', '[]', '{"state":null}', '{"state":{"health":[]}}',
			'{"state":{"health":-1}}', '{"state":{"health":5,"max_health":0}}',
			'{"state":{"spawn_area":"res://scenes/levels/missing.tscn"}}',
			'{"state":{"spawn_area":"res://scenes/ui/title_screen.tscn"}}',
			'{"state":{"health":1,"quests":{"bad":false}}}', '{"state":{"health":1},"nodes":42}']:
		_write(path, malformed)
		_check(saves.has_slot_data(2) and not saves.has_save(2), "occupied and unreadable")
		_check(not saves.load_game(2) and state.health == 3, "invalid state cannot mutate run")
	var future := '{"version":99,"state":{"health":5}}'
	_write(path, future)
	_check(saves.is_slot_protected(2) and not saves.load_game(2) and not saves.save_game(2), "protect newer format")
	_check(FileAccess.get_file_as_string(path) == future, "future save unchanged")
	_write(path + ".bak", future)
	_write(path, '{"state":{"health":4},"saved_at":"2999-01-01 00:00:00"}')
	_check(saves.is_slot_protected(2) and not saves.save_game(2), "protect newer backup")
	_check(saves.latest_slot() != 2, "Continue skips a protected slot")
	_check(FileAccess.get_file_as_string(path + ".bak") == future, "future backup unchanged")


func _test_delete() -> void:
	for slot in saves.SLOT_COUNT:
		saves.delete_save(slot)
		for suffix in ["", ".bak", ".tmp"]:
			_check(not FileAccess.file_exists(saves.slot_path(slot) + suffix), "delete all copies")
	saves.autosave()
	_check(not saves.has_any_save() and saves.current_slot == -1, "deleted slots stay empty")
