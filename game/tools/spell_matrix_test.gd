extends SceneTree
## --fixed-fps 60. Optional renderer arguments: output directory, mode name.
var hero
var magic
var arena
var gs
var spells
var failed := false
var total := 0
var folder := ""
var only := ""
var subset := PackedStringArray()
const MODES := ["forward", "area", "sword", "bow", "sigil"]


func _initialize() -> void:
	_run.call_deferred()


func _wait(n: int) -> void:
	for i in n:
		await physics_frame


func _expect(ok: bool, label: String) -> void:
	if not ok:
		print("FAIL ", label)
		failed = true


func clip_heading(dir: Vector2) -> String:
	return ["E","SE","S","SW","W","NW","N","NE"][posmod(roundi(dir.angle() / (PI / 4)), 8)]


func _one(key: String, mode: int, i: int) -> void:
	arena.clear_practice()
	magic.reset_cooldowns()
	await _wait(2)
	hero.state = hero.State.MOVE
	hero.position = Vector2(240, 139)
	var dir := Vector2.RIGHT.rotated(i * PI / 4.0)
	hero.facing = dir
	hero.facing4 = dir if i % 2 == 0 else Vector2(0, signf(dir.y))
	magic.set_meta(&"lab_bow", mode == 3)
	hero.velocity = Vector2.ZERO
	var label := "%s_%s_%d" % [key, MODES[mode], i]
	magic.queue.assign(spells.elements_of(key))
	magic.queue_changed.emit()
	if hero.arsenal != null and mode in [2,3]:
		if mode == 2:
			label = label.replace("sword","self")
			_expect(magic.release(3), label)
			await _wait(8)
			for letter in key:
				_expect(magic.support.timers[letter] > 0, label + " support")
		else:
			label = label.replace("bow","conjure")
			var old: String = hero.arsenal.weapon
			if key == old:
				hero.arsenal.conjure("")
				await _wait(14)
			_expect(magic.release(2) == (key.length()==1), label)
			await _wait(14)
			_expect(hero.arsenal.weapon == (key if key.length()==1 else old), label + " weapon")
	elif mode == 4:
		await _wait(16)
		var ring = magic.get_node("MagicSigil")
		_expect(ring.visible and ring.key == key and ring.global_position.distance_to(hero.global_position) < 2, label)
	else:
		_expect(magic.release(mini(mode, 2)), label)
		var clip = get_first_node_in_group(&"spell_layers")
		_expect(clip != null and clip.key == key and clip.direction.is_equal_approx(dir), label)
		_expect(clip.get_script().resource_path.ends_with("/directional_cast.gd"), label + " runtime")
		if mode < 2:
			var cue: int = [13, 23, 45][key.length() - 1]
			if mode == 0 and clip.contact_frame > 0:
				cue = 19 if key.length() < 3 else 37
			if mode == 0:
				cue = {"FFL":13, "FL":13, "IIL":13, "LLL":61, "EEE":43, "WWW":31, "IEW":31, "IWW":31, "ILL":57}.get(key, cue)
			elif key in ["FFL", "IIL"]:
				cue = 22
			await _wait(cue)
			_expect(is_instance_valid(clip) and clip.frame > 0 and is_zero_approx(clip.rotation), label + " upright")
		elif mode == 2:
			hero._grace = 0.25
			hero.combo = 2
			hero._start_attack()
			await _wait(18)
			var swipe = magic.get_node("WeaponAura").active
			_expect(is_instance_valid(swipe) and swipe.data.spell_id == key and swipe.path.ends_with("/slash_3") and swipe.data.direction == clip_heading(dir), label + " blade art")
			_expect(hero.facing.is_equal_approx(dir) and hero._swung and hero.combo == 3, label + " sword")
		else:
			gs.give_item(&"arrows", 2)
			hero._start_bow()
			await _wait(21)
			var arrow = get_first_node_in_group(&"arrow")
			var shaft := false
			for part in get_nodes_in_group(&"directional_part"):
				if part.data.spell_id == key and part.data.mode == "bow" and part.data.phase in ["arrow_start", "arrow"] and part.data.direction == clip_heading(dir):
					shaft = true
			_expect(shaft, label + " arrow art")
			_expect(arrow != null and arrow.direction.is_equal_approx(dir) and arrow.infusion.key == key, label + " arrow")
	if folder != "":
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		_expect(img.save_png(folder.path_join(label + ".png")) == OK, label + " capture")
	total += 1


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0 and DisplayServer.get_name() != "headless":
		folder = args[0]
		DirAccess.make_dir_recursive_absolute(folder)
		if args.size() > 1:
			only = args[1]
		if args.size() > 2:
			subset = args[2].split(",")
	gs = root.get_node("GameState")
	root.get_node("SaveManager").autosave_enabled = false
	spells = load("res://scripts/items/element_spells.gd")
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _wait(85)
	hero = current_scene.player
	magic = hero.elements
	arena = get_first_node_in_group(&"element_arena")
	for mode in MODES.size():
		if only != "" and only != MODES[mode]:
			continue
		for key in spells.all_keys():
			if not subset.is_empty() and not subset.has(key):
				continue
			for i in (1 if mode in [1,4] else 8):
				await _one(key, mode, i)
		print((["forward","area","self","conjure","sigil"] if hero.arsenal != null else MODES)[mode], " cumulative cases ", total)
	arena.clear_practice()
	await _wait(40)
	_expect(total == 988 if only == "" else total > 0, "matrix count")
	if not failed:
		print("SPELL MATRIX TEST PASS" if only == "" else "CAPTURE PASS")
	quit(1 if failed else 0)
