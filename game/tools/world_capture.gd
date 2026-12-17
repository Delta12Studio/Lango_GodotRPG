extends SceneTree
## Screenshots of the reworked Willowbrook and Sunleaf Woods at 480x270 (run under xvfb):
##   xvfb-run godot --path game --script res://tools/world_capture.gd -- /tmp/world
## Each shot: area, spawn, Kiana's position, label, and optional flags / clock hour.

const SHOTS := [
	["overworld", "from_village", Vector2(1320, 430), "woods_camp", {}, 10.0],
	["overworld", "from_village", Vector2(1300, 324), "woods_camp_logs", {"camp_logs_rolled": true, "camp_log_rope": true}, 10.0],
	["overworld", "start", Vector2(780, 440), "woods_guardians_rest", {}, 10.0],
	["overworld", "start", Vector2(680, 210), "woods_old_grove", {}, 10.0],
	["overworld", "start", Vector2(600, 214), "woods_old_grove_bridge", {"grove_tree_felled": true}, 10.0],
	["overworld", "from_dungeon", Vector2(1110, 200), "woods_shrine_tower", {}, 10.0],
	["overworld", "from_dungeon", Vector2(1076, 190), "woods_tower_ladder_down", {"tower_ladder": true, "tower_ladder_rope": true}, 10.0],
	["overworld", "start", Vector2(330, 400), "woods_mirewater_hide", {}, 10.0],
	["overworld", "start", Vector2(250, 180), "woods_mirewater_bog", {}, 10.0],
	["overworld", "start", Vector2(200, 120), "woods_den_night", {}, 22.0],
	["training_ground", "start", Vector2(232, 210), "training_ground", {}, 10.0],
	["watchtower", "start", Vector2(232, 200), "watchtower", {}, 10.0],
	["mossy_hollow", "start", Vector2(232, 200), "mossy_hollow", {}, 10.0],
	["well_bottom", "start", Vector2(300, 200), "well_cistern", {}, 10.0],
	["village", "from_forest", Vector2(330, 450), "village_drills_pen", {}, 10.0],
	["village", "from_forest", Vector2(700, 160), "village_well_pond", {}, 10.0],
	["village", "from_forest", Vector2(900, 240), "village_hidden_garden", {}, 10.0],
	["village", "from_forest", Vector2(240, 330), "village_culvert", {}, 10.0],
	["village", "from_forest", Vector2(700, 430), "village_square_night", {}, 22.0],
	["desert_pass", "from_forest", Vector2(400, 170), "dunegate_nook", {}, 10.0],
]


func _initialize() -> void:
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _run() -> void:
	var out := "/tmp/world"
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		out = args[0]
	DirAccess.make_dir_recursive_absolute(out)
	var gs := root.get_node("GameState")
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/village.tscn"
	gs.spawn_point = &"from_forest"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(60)
	for s in SHOTS:
		for f in s[4]:
			gs.set_flag(StringName(f), s[4][f])
		gs.clock_hour = s[5]
		await current_scene.change_area("res://scenes/levels/%s.tscn" % s[0], StringName(s[1]), false)
		await _frames(20)
		var hero: Node2D = current_scene.player
		hero.hurtbox.set_invulnerable(30)
		hero.global_position = s[2]
		await _frames(50)
		hero.hurtbox.set("_invuln", 0.0)   # stop the damage blink so Kiana shows in the shot
		await _frames(2)
		for i in 6:
			await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		img.resize(480, 270, Image.INTERPOLATE_NEAREST)
		img.save_png(out.path_join(s[3] + ".png"))
		print("shot ", s[3])
		for f in s[4]:
			gs.flags.erase(StringName(f))
	print("WORLD CAPTURE DONE")
	quit(0)
