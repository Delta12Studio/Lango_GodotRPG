extends SceneTree
## Dev tool: screenshots of the UI screens (title, HUD, dialogue, choices, pause, touch, save/load).
##   xvfb-run godot --path game --resolution 480x270 --script res://tools/ui_capture.gd -- /tmp/ui_shots
## Uses save slot 2 and deletes it at the end.

var out_dir := "/tmp/ui_shots"
var _frame := 0
var _shot := 0
var _ok := true


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	change_scene_to_file("res://scenes/ui/title_screen.tscn")


func _snap(name: String) -> void:
	root.get_texture().get_image().save_png("%s/%02d_%s.png" % [out_dir, _shot, name])
	_shot += 1


func _gs() -> Node: return root.get_node("GameState")
func _sm() -> Node: return root.get_node("SaveManager")
func _dm() -> Node: return root.get_node("DialogueManager")


func _check(cond: bool, what: String) -> void:
	print(("PASS " if cond else "FAIL ") + what)
	_ok = _ok and cond


func _press(action: StringName) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = true
	Input.parse_input_event(e)
	var r := InputEventAction.new()
	r.action = action
	r.pressed = false
	Input.parse_input_event(r)


func _process(_d: float) -> bool:
	_frame += 1
	match _frame:
		40: _snap("title")
		45:
			_sm().new_game(2)
			change_scene_to_file("res://scenes/core/main.tscn")
		140:
			_gs().add_glimmers(42)
			_gs().give_item(&"bow")
			_gs().give_item(&"arrows", 12)
			_gs().give_item(&"bomb", 3)
			_gs().add_key()
			_gs().add_heart_container()
			_gs().damage(5)
		200: _snap("hud")
		205: _dm().start("mira")
		260: _press(&"interact")   # finish typing
		265: _snap("dialogue")
		270: _press(&"interact")   # next page (has choices)
		330: _press(&"interact")   # finish typing -> choices
		340: _snap("choices")
		345: _press(&"ui_accept")  # "I'll find it!"
		400: _press(&"interact")
		405: _press(&"interact")
		440:
			_check(_gs().is_quest_active(&"lost_satchel"), "quest started from dialogue")
			_check(not _dm().is_active(), "dialogue closed")
			_gs().say("You found a small key!")
		480: _press(&"interact")
		485: _snap("message")
		490: _press(&"interact")
		530:
			_check(not _dm().is_active(), "message closed")
			_check(_sm().save_game(2), "save to slot 2")
			_press(&"pause")
		560: _snap("pause")
		565:
			var pm := get_first_node_in_group(&"pause_menu")
			pm._show_page("quests")
		580: _snap("pause_quests")
		585:
			get_first_node_in_group(&"pause_menu")._show_page("settings")
		600: _snap("pause_settings")
		605:
			get_first_node_in_group(&"pause_menu").close()
			_sm().set_setting("touch_controls", 1)
		640: _snap("touch_controls")
		645:
			_sm().set_setting("touch_controls", 0)
			_gs().reset_run()
			_check(_gs().glimmers == 0, "reset clears glimmers")
			_check(_sm().load_game(2), "load slot 2")
			_check(_gs().glimmers == 42, "glimmers restored")
			_check(_gs().keys == 1, "keys restored")
			_check(_gs().item_count(&"arrows") == 12, "arrows restored")
			_check(_gs().health == 3 and _gs().max_health == 8, "health restored (%d/%d)" % [_gs().health, _gs().max_health])
			_check(_gs().is_quest_active(&"lost_satchel"), "quest restored")
			var s: Dictionary = _sm().slot_summary(2)
			_check(s["exists"] and s["glimmers"] == 42, "slot summary")
			change_scene_to_file("res://scenes/ui/title_screen.tscn")
		700: _snap("title_continue")
		705:
			var t := current_scene
			t._open_slots(1)
		720: _snap("file_select")
		725:
			_sm().delete_save(2)
			print("ALL PASS" if _ok else "SOME FAILED")
			return true
	return false
