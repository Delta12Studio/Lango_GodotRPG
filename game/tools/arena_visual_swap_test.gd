extends SceneTree
## Art can be replaced without touching combat (docs/arena-visual-swap.md): plays the same seeded
## fight twice, once with the real art and once with every arena tile, Kiana frame, enemy frame and
## prop painted flat magenta in memory, and compares positions, hits and health tick by tick.
## Spell effects are left alone: their sheets are the damage area on purpose.
##   KIANA_MODE=arena xvfb-run godot --path game --fixed-fps 60 --script res://tools/arena_visual_swap_test.gd -- /tmp/swap
## Prints "ARENA VISUAL SWAP TEST PASS" / "ARENA VISUAL SWAP TEST FAIL: ...".

var out_dir := ""
var _fails: Array[String] = []
var main: Node
var _kept := []        ## painted resources, held so a restart does not load them fresh


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
		DirAccess.make_dir_recursive_absolute(out_dir)
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	print(("  ok   " if ok else "  FAIL ") + what)
	if not ok:
		_fails.append(what)


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _shot(label: String) -> void:
	if out_dir == "" or DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out_dir.path_join(label + ".png"))


func _run() -> void:
	change_scene_to_file("res://scenes/core/boot.tscn")
	for i in 240:
		main = get_first_node_in_group(&"main")
		if main and main.player and not main._busy:
			break
		await physics_frame
	var real := await _fight("real")
	var again := await _fight("again")
	_check(real == again, "the fight repeats exactly with the same seed")
	var painted := _paint()
	_check(painted[0] > 0 and painted[1] > 20, "painted %d tile sheets and %d sprite sheets" % painted)
	var swapped := await _fight("swapped")
	var first := -1
	for i in real.size():
		if i >= swapped.size() or real[i] != swapped[i]:
			first = i
			break
	_check(first < 0 and real.size() == swapped.size(), "same fight with other art (%d ticks)%s" % [real.size(),
			"" if first < 0 else ", differs at tick %d: %s / %s" % [first, real[first], swapped[first]]])
	if _fails.is_empty():
		print("ARENA VISUAL SWAP TEST PASS")
	else:
		print("ARENA VISUAL SWAP TEST FAIL: " + "; ".join(_fails))
	quit(0 if _fails.is_empty() else 1)


## Walk into a wall, then sword, dash, bow and shield against a wolf, a boar and a slime.
func _fight(label: String) -> Array:
	var old: Node = main.player
	load("res://scripts/systems/arena_mode.gd").encounter = {}
	main.restart_arena()
	while main.player == old or main._busy:
		await physics_frame
	await _frames(20)
	var hero: Node2D = main.player
	var arena: Node = get_first_node_in_group(&"combat_trials")
	arena.infinite_player = true
	if not _kept.is_empty():
		_paint()   # Kiana builds her frames when she enters: paint the new ones too
	seed(7)
	for spot in [[2, Vector2(200, 110)], [3, Vector2(330, 120)], [0, Vector2(130, 150)]]:
		arena.spawn_practice(spot[0], spot[1])
	hero.arsenal.conjure("F")
	hero.global_position = Vector2(60, 150)
	var script := {5: "move_left", 40: "-move_left", 45: "move_right", 90: "-move_right", 92: "attack", 104: "attack",
			116: "attack", 150: "dash", 180: "attack", 220: "attack", 260: "attack", 330: "-attack",
			340: "move_up", 400: "-move_up", 410: "attack", 440: "attack"}
	var log := []
	for t in 480:
		if t in [163,230,390]:
			hero.arsenal.conjure({163:"W",230:"E",390:"L"}[t])
		if script.has(t):
			var act: String = script[t]
			if act.begins_with("-"):
				Input.action_release(act.substr(1))
			else:
				Input.action_press(act)
				if act in ["attack", "dash", "use_item"] and t != 260:
					(func():
						await _frames(2)
						Input.action_release(act)).call()
		await physics_frame
		var row := [hero.global_position.snapped(Vector2(0.01, 0.01)), hero.state]
		for e in get_nodes_in_group(&"enemies"):
			row.append([e.global_position.snapped(Vector2(0.01, 0.01)), e.hp])
		log.append(row)
		if t == 110:
			await _shot(label)
	arena.clear_practice()
	await _frames(40)
	return log


## Same size, one colour, in memory only. Returns [tile sheets, sprite sheets].
func _paint() -> Array:
	var done := {}
	_kept.append(load("res://scenes/levels/training_ground.tscn"))
	var tiles := 0
	for layer in main.area.find_children("*", "TileMapLayer", true, false):
		var set_: TileSet = layer.tile_set
		_kept.append(set_)
		for i in set_.get_source_count():
			var source := set_.get_source(set_.get_source_id(i)) as TileSetAtlasSource
			if source and source.texture and not done.has(source):
				done[source] = true
				source.texture = _flat(source.texture)
				tiles += 1
	var sprites := 0
	var sheets: Array = main.find_children("*", "AnimatedSprite2D", true, false).map(func(s): return s.sprite_frames)
	for path in ["wolf", "boar", "slime"]:
		var foe: Node = load("res://scenes/enemies/%s.tscn" % path).instantiate()
		sheets.append(foe.get_node(^"Sprite").sprite_frames)
		foe.free()
	for frames in sheets:
		if frames == null or done.has(frames) or not (frames.resource_path.contains("characters") or frames.resource_path.contains("enem")
				or frames.resource_path == "" or frames.resource_path.contains("::")):
			continue
		done[frames] = true
		_kept.append(frames)
		for clip in frames.get_animation_names():
			for f in frames.get_frame_count(clip):
				var art: Texture2D = frames.get_frame_texture(clip, f)
				if art == null:
					continue
				frames.set_frame(clip, f, _flat(art), frames.get_frame_duration(clip, f))
				sprites += 1
	return [tiles, sprites]


func _flat(art: Texture2D) -> ImageTexture:
	var image := Image.create_empty(art.get_width(), art.get_height(), false, Image.FORMAT_RGBA8)
	image.fill(Color.MAGENTA)
	return ImageTexture.create_from_image(image)
