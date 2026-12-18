extends SceneTree
## Exercise the file picker with isolated fixtures and autosave disabled.
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, message: String) -> void:
	if not ok:
		print("FAIL ", message)
		failed = true


func _write(path: String, text: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	_check(file != null and file.store_string(text), "write fixture")
	if file:
		file.close()


func _run() -> void:
	var temp := DirAccess.create_temp("kiana-picker-")
	if temp == null:
		print("PICKER TEST FAIL: cannot create isolated directory")
		quit(1)
		return
	var sm := root.get_node("SaveManager")
	var gs := root.get_node("GameState")
	sm._save_dir = temp.get_current_dir()
	sm.new_game(0)
	gs.glimmers = 47
	_check(sm.save_game(), "initial save")
	gs.glimmers = 80
	_check(sm.save_game(), "second save")
	_write(sm.slot_path(0), "{")
	_write(sm.slot_path(1), "{}")
	_write(sm.slot_path(2), JSON.stringify({"version": 999, "state": gs.to_dict()}))
	change_scene_to_file("res://scenes/ui/title_screen.tscn")
	for i in 8:
		await process_frame
	var title := current_scene
	title._open_slots(title.PickMode.LOAD)
	var box: VBoxContainer = title._slots_box
	_check("backup" in box.get_child(0).text, "backup marked")
	_check(box.get_child(1).disabled and "unreadable" in box.get_child(1).text, "unreadable disabled")
	_check(box.get_child(2).disabled, "future file cannot load")
	title._open_slots(title.PickMode.NEW)
	_check(box.get_child(2).disabled, "future file cannot overwrite")
	title._on_slot_pressed(1)
	_check("Overwrite" in box.get_child(1).text, "damaged save requires confirmation")
	title._on_slot_pressed(0)
	_check("Overwrite" in box.get_child(0).text, "backup requires confirmation")
	# B on the prompt cancels only the prompt: the picker stays open on that file.
	var cancel := InputEventAction.new()
	cancel.action = &"ui_cancel"
	cancel.pressed = true
	root.push_input(cancel)
	await process_frame
	_check(title._slots_panel.visible and not "Overwrite" in box.get_child(0).text, "B cancels the overwrite prompt")
	_check(root.gui_get_focus_owner() == box.get_child(0), "B keeps the cursor on the file")
	root.push_input(cancel)
	await process_frame
	_check(not title._slots_panel.visible and title._menu.visible, "B again goes back to the title menu")
	title._open_slots(title.PickMode.NEW)
	title._on_slot_pressed(0)
	_check("Overwrite" in box.get_child(0).text, "prompt shows again")
	sm.autosave_enabled = false
	title._on_slot_pressed(0)
	_check(sm.read_slot(0).state.glimmers == 47, "confirmation preserves backup")
	await create_timer(0.9).timeout
	_check(current_scene.scene_file_path.ends_with("main.tscn"), "new game started")
	_check(sm.read_slot(0).state.glimmers == 47, "autosave disabled keeps previous file")
	sm.autosave_enabled = true
	sm.autosave()
	_check(sm.read_slot(0).state.glimmers == 0, "autosave commits new run")
	print("PICKER TEST FAIL" if failed else "PICKER TEST PASS")
	quit(1 if failed else 0)
