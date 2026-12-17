extends SceneTree
## Dev tool: one screenshot of every UI screen, for UI audits and before/after comparisons.
##   xvfb-run -a godot --path game --resolution 480x270 --script res://tools/ui_audit_capture.gd -- /tmp/ui_audit
## Title, controls, file select, HUD outdoors, dialogue, choices, item-get banner, pause pages,
## shop, world map (overworld and a dungeon page). Uses save slot 2 and deletes it at the end.

const VILLAGE := "res://scenes/levels/village.tscn"

var out_dir := "/tmp/ui_audit"
var _frame := 0
var _shot := 0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	change_scene_to_file("res://scenes/ui/title_screen.tscn")


func _snap(name: String) -> void:
	root.get_texture().get_image().save_png("%s/%02d_%s.png" % [out_dir, _shot, name])
	print("SHOT ", name)
	_shot += 1


func _gs() -> Node: return root.get_node("GameState")
func _sm() -> Node: return root.get_node("SaveManager")
func _dm() -> Object: return root.get_node("DialogueManager")
func _grp(g: StringName) -> Node: return get_first_node_in_group(g)


func _press(action: StringName) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = true
	Input.parse_input_event(e)
	var r := InputEventAction.new()
	r.action = action
	r.pressed = false
	Input.parse_input_event(r)


var _ig: Script
var _ig_text_at := 0


func _busy() -> bool:
	return bool(_dm().call(&"is_active")) or bool(_ig.call(&"is_active"))


func _process(_d: float) -> bool:
	_frame += 1
	if _frame >= 540 and _frame < 1000:
		# let the item-get moment and its text box finish before the menus
		if _ig_text_at == 0 and _dm().call(&"is_active"):
			_ig_text_at = _frame
		if _ig_text_at > 0 and _frame == _ig_text_at + 40:
			_press(&"interact")   # finish typing the item-get text
		elif _ig_text_at > 0 and _frame == _ig_text_at + 55:
			_snap("item_get")
		elif _busy() and _frame > _ig_text_at + 55:
			if _frame % 15 == 0:
				_press(&"interact")
			return false
		if _ig_text_at > 0 and _frame > _ig_text_at + 55:
			_frame = 1000
		return false
	match _frame:
		40: _snap("title")
		42: current_scene._open_controls()
		60: _snap("controls")
		62:
			current_scene._show_menu()
			current_scene._open_slots(1)
		80: _snap("file_select")
		82:
			_ig = load("res://scripts/systems/item_get.gd")
			_sm().new_game(2)
			_gs().spawn_area = VILLAGE
			_gs().spawn_point = &"start"
			change_scene_to_file("res://scenes/core/main.tscn")
		170:
			_gs().add_glimmers(42)
			_gs().give_item(&"bow")
			_gs().give_item(&"arrows", 12)
			_gs().give_item(&"bomb", 3)
			_gs().add_key()
			_gs().add_heart_container()
			_gs().damage(5)
			for x in 3:
				for y in 2:
					_gs().visit_room("res://scenes/levels/overworld.tscn", Vector2i(x, y))
			_gs().visit_room(VILLAGE, Vector2i(0, 0))
			_gs().visit_room(VILLAGE, Vector2i(1, 0))
			_gs().visit_room(VILLAGE, Vector2i(0, 1))
		250: current_scene.get_node("UI").visible = false
		252: _snap("no_ui")
		254: current_scene.get_node("UI").visible = true
		260: _snap("hud")
		262: _dm().start("mira")
		330: _press(&"interact")
		335: _snap("dialogue")
		340: _press(&"interact")
		400: _press(&"interact")
		420: _snap("dialogue_page2")
		425: _dm().end()
		440:
			_ig.call(&"play", current_scene, _ig.call(&"icon_for", &"bow"), "You got the Hero's Bow! Press L to shoot.")
		1020: _grp(&"pause_menu").open()
		1040: _snap("pause")
		1042: _grp(&"pause_menu")._show_page("quests")
		1060: _snap("pause_quests")
		1062: _grp(&"pause_menu")._show_page("settings")
		1080: _snap("pause_settings")
		1082: _grp(&"pause_menu").close()
		1110: _grp(&"shop_menu").open("village_shop")
		1140: _snap("shop")
		1142: _grp(&"shop_menu").close()
		1170: _grp(&"world_map").open()
		1200: _snap("world_map")
		1222: _grp(&"world_map").close()
		1240:
			_sm().delete_save(2)
			print("UI AUDIT CAPTURE DONE")
			return true
	return false
