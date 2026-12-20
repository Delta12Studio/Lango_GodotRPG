extends SceneTree
## Capture the 38 live projections and their native-size contact sheet in an isolated profile.
## --fixed-fps 60 --script res://tools/sigil_gallery.gd -- <absolute output directory>


func _initialize() -> void:
	_run.call_deferred()


func _wait(n: int) -> void:
	for i in n:
		await physics_frame


func _run() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(folder)
	root.get_node("SaveManager").autosave_enabled = false
	var gs := root.get_node("GameState")
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _wait(65)
	var player = current_scene.player
	var magic = player.elements
	var sigil = magic.get_node("MagicSigil")
	player.global_position = Vector2(238, 130)
	player.facing = Vector2.RIGHT
	await _wait(6)
	var sheet := Image.create_empty(600, 744, false, Image.FORMAT_RGBA8)
	sheet.fill(Color("#16192a"))
	var index := 0
	var labels := ""
	var font := load("res://assets/fonts/KianaClean12.ttf") as Font
	var caption := Label.new()
	caption.add_theme_font_override(&"font", font)
	caption.add_theme_font_size_override(&"font_size", 12)
	caption.add_theme_constant_override(&"outline_size", 3)
	caption.add_theme_color_override(&"font_outline_color", Color("#16192a"))
	caption.position = Vector2(182, 76)
	root.add_child(caption)
	for key in ElementSpells.all_keys():
		caption.text = key
		labels += key + " " + ElementSpells.spell_name(key) + "\n"
		Input.action_press(&"element_hold")
		await _wait(2)
		for e in ElementSpells.elements_of(key):
			var action: StringName = magic.ACTIONS[e]
			Input.action_press(action)
			await _wait(2)
			Input.action_release(action)
			await _wait(2)
		await _wait(24)
		await RenderingServer.frame_post_draw
		if not sigil.visible or sigil.key != key or sigil.global_position.distance_to(player.global_position) > 2.0:
			push_error("Sigil mismatch " + key)
			quit(1)
			return
		var frame := root.get_texture().get_image()
		frame.convert(Image.FORMAT_RGBA8)
		frame.save_png(folder.path_join(key + ".png"))
		var slot := Vector2i(index % 5, floori(index / 5.0))
		sheet.blit_rect(frame, Rect2i(179, 75, 118, 91), slot * Vector2i(120, 93))
		index += 1
		Input.action_press(&"element_clear")
		await _wait(2)
		Input.action_release(&"element_clear")
		Input.action_release(&"element_hold")
		await _wait(18)
		if sigil.visible:
			push_error("Dissolve failed " + key)
			quit(1)
			return
	sheet.save_png(folder.path_join("Gallery.png"))
	FileAccess.open(folder.path_join("Legend.txt"), FileAccess.WRITE).store_string(labels)
	caption.queue_free()
	# Reverse an element while walking, refill the third slot and release.
	Input.action_press(&"element_hold")
	await _wait(2)
	Input.action_press(&"move_right")
	for e in ElementSpells.elements_of("FFE"):
		magic.add(e)
		await _wait(6)
	var first_position: Vector2 = sigil.global_position
	magic.add(ElementSpells.E.ICE)
	await _wait(10)
	Input.action_release(&"move_right")
	if sigil.key != "FE" or sigil.global_position.distance_to(first_position) < 3.0:
		push_error("Cancellation or follow failed")
		quit(1)
		return
	magic.add(ElementSpells.E.FIRE)
	await _wait(11)
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(folder.path_join("Resonance.png"))
	Input.action_release(&"element_hold")
	await _wait(4)
	if not sigil.visible or not sigil.releasing:
		push_error("Missing discharge")
		quit(1)
		return
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(folder.path_join("Release.png"))
	await _wait(99)
	if sigil.visible:
		push_error("Release cleanup failed")
		quit(1)
		return
	var reference := load("res://assets/vfx/pixelfx/magic-circle-cast/sheet.png") as Texture2D
	reference.get_image().get_region(Rect2i(0, 660, 200, 220)).save_png(folder.path_join("Reference.png"))
	print("SIGIL GALLERY COMPLETE ", index)
	quit()
