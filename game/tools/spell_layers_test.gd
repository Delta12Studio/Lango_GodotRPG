extends SceneTree
## Run at fixed 60 FPS. Optional argument: screenshot directory for a world tour.
var failed := false
var hero
var magic
var spells
var library
var folder := ""
var checked := 0


func _initialize() -> void:
	_run.call_deferred()


func _wait(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	if not ok:
		print("FAIL ", label)
		failed = true


func _cast(key: String, mode: int, dir: Vector2) -> void:
	hero.facing = dir
	magic.reset_cooldowns()
	for e in spells.elements_of(key):
		magic.add(e)
	_check(magic.release(mode), "cast " + key)


func _capture(label: String) -> void:
	if not folder.is_empty():
		await RenderingServer.frame_post_draw
		_check(root.get_texture().get_image().save_png(folder.path_join(label + ".png")) == OK, label)


func _tour() -> void:
	_check(magic.active() and not has_group(&"element_arena"), "queue active in Willowbrook")
	hero.facing = Vector2.RIGHT
	Input.action_press(&"element_hold")
	await _wait(3)
	for i in 3:
		Input.action_press(&"element_fire")
		await _wait(3)
		Input.action_release(&"element_fire")
		await _wait(2)
	Input.action_release(&"element_hold")
	await _wait(47)
	_check(magic.cooldown_left("FFF") > 0 and has_group(&"spell_layers"), "real input in Willowbrook")
	await _capture("Willowbrook-Inferno")
	await _wait(60)
	_cast("III", 2, Vector2.RIGHT)
	await _wait(44)
	_check(magic.imbue_key == "III", "imbued in village")
	await _capture("Willowbrook-Glacier")
	Input.action_press(&"attack")
	await _wait(2)
	Input.action_release(&"attack")
	await _wait(8)
	_check(has_group(&"spell_layers"), "elemental sword swipe")
	await _capture("Willowbrook-Slash")
	await _wait(22)
	await current_scene.change_area("res://scenes/levels/overworld.tscn", &"from_village", false)
	await _wait(5)
	_check(magic.active() and not has_group(&"mayhem_effect"), "transition cleanup")
	_check(magic.imbue_key == "III" and magic.cooldown_left("III") > 0, "carried imbue and cooldown")
	_cast("WWW", 0, Vector2.LEFT)
	await _wait(51)
	await _capture("Sunleaf-Tide")
	await _wait(58)
	_cast("LLL", 1, Vector2.LEFT)
	await _wait(45)
	await _capture("Sunleaf-Storm")
	await current_scene.change_area("res://scenes/levels/dungeon.tscn", &"start", false)
	await _wait(6)
	_cast("ILL", 1, Vector2.UP)
	await _wait(43)
	_check(has_group(&"spell_layers"), "dungeon cast")
	await _capture("Dungeon-Blizzard")
	await current_scene.change_area("res://scenes/levels/village.tscn", &"from_forest", false)
	await _wait(6)
	_check(magic.active() and not has_group(&"spell_layers"), "return to Willowbrook")


func _inventory() -> void:
	var catalog: Dictionary = library.catalog()
	_check(catalog.size() == 114, "38 x 3")
	for key in spells.all_keys():
		for mode in ["forward", "area", "imbue"]:
			var id := "T%d_%s_%s" % [key.length(), key, mode]
			var clip = library.play(hero, key, Vector2.RIGHT, mode)
			_check(clip.identifier == id and clip.data == catalog[id], id)
			for i in int(clip.data.frames):
				clip._pose(i)
				checked += 1
				for layer in clip.layers:
					var sprite: Sprite2D = clip.layers[layer]
					var tile: Array = clip.data.layers[layer][i]
					if tile.is_empty():
						_check(not sprite.visible, id + " blank frame")
					else:
						_check(Rect2(Vector2.ZERO, sprite.texture.get_size()).encloses(Rect2(tile[0], tile[1], tile[2], tile[3])), id + " bounds")
			clip.free()
			await _wait(1)
	print("Verified 114 atlas mappings and ", checked, " authored animation frames")


func _directions() -> void:
	await current_scene.change_area("res://scenes/levels/training_ground.tscn", &"start", false)
	await _wait(4)
	var arena = get_first_node_in_group(&"element_arena")
	if not folder.is_empty():
		hero.global_position = Vector2(188, 148)
		for key in spells.all_keys():
			for mode in 3:
				_cast(key, mode, Vector2.RIGHT)
				var clip = get_first_node_in_group(&"spell_layers")
				var id: String = clip.identifier
				var cue: int = [5, 8, 16][key.length() - 1] if mode != 2 else 17
				await _wait(roundi((cue + 0.5) * clip.data.ms_per_frame * 0.06))
				await _capture(id)
				arena.clear_practice()
				await _wait(3)
	hero.global_position = Vector2(225, 146)
	for i in 8:
		var dir := Vector2.RIGHT.rotated(i * PI / 4.0)
		for key in spells.all_keys():
			_cast(key, 0, dir)
			var clip = get_first_node_in_group(&"spell_layers")
			_check(clip != null and clip.direction.is_equal_approx(dir), "direction %s %d" % [key, i])
			if key == "FFF":
				await _wait(48)
				await _capture("direction-%d" % i)
			arena.clear_practice()
			await _wait(2)
	print("Checked 304 forward casts in eight directions")
	for key in ["W", "FF", "III"]:
		_cast(key, 1, Vector2.DOWN)
		var clip = get_first_node_in_group(&"spell_layers")
		var frames := ceili(clip.data.frames * clip.data.ms_per_frame * 0.06)
		await _wait(frames - 3)
		_check(is_instance_valid(clip), key + " full playback")
		await _wait(6)
		_check(not is_instance_valid(clip), key + " natural cleanup")
		arena.clear_practice()
		await _wait(2)


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty() and DisplayServer.get_name() != "headless":
		folder = args[0]
		DirAccess.make_dir_recursive_absolute(folder)
	spells = load("res://scripts/items/element_spells.gd")
	library = load("res://scripts/vfx/spell_layers.gd")
	root.get_node("SaveManager").autosave_enabled = false
	var gs := root.get_node("GameState")
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/village.tscn"
	gs.spawn_point = &"from_forest"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _wait(75)
	hero = current_scene.player
	magic = hero.elements
	await _tour()
	if not args.has("tour"):
		await _inventory()
		await _directions()
	if not failed:
		print("SPELL LAYERS TEST PASS" if not args.has("tour") else "WORLD TOUR COMPLETE")
	quit(1 if failed else 0)
