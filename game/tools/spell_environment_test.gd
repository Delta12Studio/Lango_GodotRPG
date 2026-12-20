extends SceneTree
## Verify the visible hazard boundary and the combat boundary together.
const AT := Vector2(225, 133)
var field
var arena
var hero
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _wait(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	print("ENV ", "ok " if ok else "FAIL ", label)
	failed = failed or not ok


func _shot(label: String) -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty() and DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		_check(root.get_texture().get_image().save_png(args[0].path_join(label + ".png")) == OK, label)


func _target(pos: Vector2):
	var foe = arena.spawn_practice(0, pos)
	foe.hp = 150
	foe.max_hp = 150
	foe.knockback_resist = 1.0
	foe.hop_speed = 0.0
	return foe


func _run() -> void:
	field = load("res://scripts/items/mayhem_field.gd")
	var hits = load("res://scripts/items/element_hit.gd")
	var status = load("res://scripts/enemies/element_status.gd")
	root.get_node("SaveManager").autosave_enabled = false
	var gs := root.get_node("GameState")
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _wait(85)
	hero = current_scene.player
	hero.position = AT - Vector2(80, 0)
	arena = get_first_node_in_group(&"element_arena")
	arena.infinite_player = true
	var wall := StaticBody2D.new()
	wall.collision_layer = 32
	var shape := CollisionShape2D.new()
	shape.shape = RectangleShape2D.new()
	shape.shape.size = Vector2(6, 90)
	wall.add_child(shape)
	hero.get_parent().add_child(wall)
	wall.global_position = AT + Vector2(14, 0)
	var behind = _target(AT + Vector2(28, 0))
	await _wait(3)
	field.place(hero, wall.global_position, "fire", 40)
	_check(not has_group(&"mayhem_field"), "no pool centre in a pushable")
	field.place(hero, AT, "water", 40)
	var pool = get_first_node_in_group(&"mayhem_field")
	await _wait(15)
	_check(pool.covers(behind.global_position) and not pool._reaches(behind.global_position), "pool clipped at near wall face")
	field.react(hero, behind.global_position, 5, "L")
	_check(pool.kind == "water", "wall stops reactions")
	field.react(hero, AT, 5, "L")
	await _wait(8)
	_check(pool.kind == "charge" and behind.hp == 150, "wall stops shock")
	await _shot("clipped")
	wall.queue_free()
	await _wait(35)
	_check(behind.hp < 150 and pool._reaches(behind.global_position), "pool expands when wall moves")
	var hp: int = behind.hp
	await _wait(35)
	_check(behind.hp < hp, "persistent charge")
	await _shot("charge")
	arena.clear_practice()
	await _wait(3)
	var point := Vector2(110, 110)
	for pair in [["fire", "E", "lava"], ["water", "E", "mud"], ["water", "I", "ice"], ["lava", "W", "steam"]]:
		field.place(hero, point, pair[0], 38)
		field.react(hero, point, 0, pair[1])
		var latest = get_nodes_in_group(&"mayhem_field").back()
		_check(latest.kind == pair[2], "ground " + pair[2])
		point.x += 80
	await _wait(17)
	await _shot("reactions")
	var late = _target(Vector2(270, 110))
	await _wait(22)
	_check(late.frozen, "late arrival freezes on ice")
	arena.clear_practice()
	await _wait(4)
	var a = _target(AT)
	var b = _target(AT + Vector2(25, 0))
	status.of(a).chill(2)
	hits.new("L").strike(a, 2, hero)
	await _wait(3)
	_check(not a.frozen and b.hp == 148 and status.of(b).shocked > 0, "electrical fragments hit nearby foe once")
	await _wait(20)
	hits.new("F").strike(a, 1, hero)
	hits.new("W").strike(a, 1, hero)
	await _wait(3)
	_check(status.of(a).burning == 0 and b.hp == 146, "dousing burning enemy creates a steam blast")
	arena.clear_practice()
	await _wait(45)
	_check(not has_group(&"mayhem_field") and not has_group(&"mayhem_burst"), "reset clears hazards")
	if not failed:
		print("SPELL ENVIRONMENT TEST PASS")
	quit(1 if failed else 0)
