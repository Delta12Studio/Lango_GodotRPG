extends SceneTree
## Records a short showcase of element combos in the training ground as numbered PNG frames
## (every 3rd physics frame) for a gif. Needs a renderer:
##   xvfb-run godot --path game --fixed-fps 60 --script res://tools/element_capture.gd -- <out dir>
const START := Vector2(150, 160)
var gs: Node
var hero: Node2D
var magic
var E: Dictionary
var out := ""
var frame := 0
var tick := 0


func _initialize() -> void:
	_run.call_deferred()


func _frames(count: int) -> void:
	for i in count:
		await physics_frame
		tick += 1
		if tick % 3 == 0 and out != "":
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png(out.path_join("f%04d.png" % frame))
			frame += 1


func _foe(offset: Vector2, scene := "res://scenes/enemies/wolf.tscn") -> Node2D:
	var foe: Node2D = load(scene).instantiate()
	foe.position = START + offset
	hero.get_parent().add_child(foe)
	foe.max_hp = 80
	foe.hp = 80
	return foe


func _cast(elements: Array, extra: StringName = &"", wait := 50) -> void:
	Input.action_press(&"element_hold")
	await _frames(3)
	for e in elements:
		Input.action_press(magic.ACTIONS[e])
		await _frames(3)
		Input.action_release(magic.ACTIONS[e])
		await _frames(3)
	if extra != &"":
		Input.action_press(extra)
		await _frames(3)
		Input.action_release(extra)
	await _frames(4)
	Input.action_release(&"element_hold")
	await _frames(wait)


func _reset() -> void:
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(1)
	hero.position = START
	hero.facing = Vector2.RIGHT
	hero.facing4 = Vector2.RIGHT


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0] if not args.is_empty() else ""
	var em: GDScript = load("res://scripts/player/element_magic.gd")
	em.no_cooldowns = true
	E = load("res://scripts/items/element_spells.gd").E
	gs = root.get_node("GameState")
	root.get_node("SaveManager").autosave_enabled = false
	gs.reset_run()
	gs.max_health = 20
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	var o := out
	out = ""
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(80)
	out = o
	hero = current_scene.player
	magic = hero.elements
	gs.heal(99)
	# 1 Water then Lightning on a wet pack: double damage
	await _reset()
	for p in [Vector2(46, -14), Vector2(66, 12), Vector2(90, -4)]:
		_foe(p)
	await _cast([E.WATER, E.WATER], &"", 40)
	await _cast([E.LIGHTNING, E.LIGHTNING], &"", 50)
	# 2 Fire spray, 3 Frost spray freezes, then an Ice rock shatters
	await _reset()
	_foe(Vector2(40, 0))
	await _cast([E.FIRE, E.FIRE], &"", 60)
	await _cast([E.ICE, E.WATER], &"", 60)
	await _cast([E.EARTH, E.ICE], &"", 40)
	# 4 Steam
	await _reset()
	_foe(Vector2(40, 0))
	await _cast([E.FIRE, E.WATER], &"", 60)
	# 5 Earth x3 and Lightning x3 around Kiana
	await _reset()
	for p in [Vector2(36, 0), Vector2(-36, 0), Vector2(0, 40), Vector2(20, -40), Vector2(-24, -34)]:
		_foe(p)
	await _cast([E.EARTH, E.EARTH, E.EARTH], &"element_area", 50)
	await _cast([E.LIGHTNING, E.LIGHTNING, E.LIGHTNING], &"element_area", 60)
	await _cast([E.FIRE, E.FIRE, E.FIRE], &"element_area", 60)
	print("ELEMENT CAPTURE DONE %d frames" % frame)
	quit(0)
