extends SceneTree
## Checks the filled spin area and running, and saves contact sheets:
##   xvfb-run godot --path game --script res://tools/spin_run_test.gd -- /tmp/spinrun
## 1. controls.png      the title screen's Controls panel
## 2. spin_<range>.png  charged spin with the hitbox view on (F3 / ?hitboxes), a slime, bat, boar and
##                      wolf around Kiana at close, mid and edge range; a far slime must stay untouched
## 3. run.png           Kiana running in 4 directions (rows) x 4 moments, with dust puffs
## Prints SPINRUN lines and "SPINRUN TEST PASS" when every check holds.

var out_dir := "/tmp/spinrun"
var gs: Node
var _fail := 0

const DIRS := [Vector2.DOWN, Vector2.RIGHT, Vector2.UP, Vector2.LEFT]
const MOVE := {Vector2.DOWN: &"move_down", Vector2.RIGHT: &"move_right", Vector2.UP: &"move_up", Vector2.LEFT: &"move_left"}
const ENEMIES := ["slime", "bat", "boar", "wolf"]
## Offsets from Kiana's feet: east, west, south, north. Close = touching her.
const RANGES := {
	"close": [Vector2(13, 0), Vector2(-13, 0), Vector2(0, 10), Vector2(0, -10)],
	"mid": [Vector2(34, -6), Vector2(-34, -6), Vector2(0, 18), Vector2(0, -26)],
	"edge": [Vector2(62, -10), Vector2(-62, -8), Vector2(0, 28), Vector2(16, -34)],
}


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	gs = root.get_node("GameState")
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, what: String) -> void:
	print("SPINRUN ", "ok   " if ok else "FAIL ", what)
	if not ok:
		_fail += 1


func _grab(center: Vector2, size: Vector2i, zoom: int) -> Image:
	await process_frame
	var img := root.get_texture().get_image()
	var vp := root.get_visible_rect().size
	var s := img.get_width() / vp.x
	var at := Vector2i((center - Vector2(size) / 2) * s)
	var cut := img.get_region(Rect2i(at, Vector2i(Vector2(size) * s)))
	cut.resize(size.x * zoom, size.y * zoom, Image.INTERPOLATE_NEAREST)
	return cut


func _screen(n: Node2D) -> Vector2:
	return n.get_global_transform_with_canvas().origin


func _spawn(kind: String, p: Node2D, off: Vector2) -> Node2D:
	var e: Node2D = load("res://scenes/enemies/%s.tscn" % kind).instantiate()
	var parent: Node2D = p.get_parent()
	e.position = parent.to_local(p.global_position + off)
	parent.add_child(e)
	e.set_physics_process(false)        # hold still: only the hurtbox matters here
	e.max_hp = 99
	e.hp = 99
	e.contact.monitorable = false
	return e


func _clear_enemies() -> void:
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(2)


func _has_key(action: StringName, key: Key) -> bool:
	for e in InputMap.action_get_events(action):
		if e is InputEventKey and e.physical_keycode == key:
			return true
	return false


func _run() -> void:
	# 1. controls on the title screen ----------------------------------------------------
	change_scene_to_file("res://scenes/ui/title_screen.tscn")
	await _frames(20)
	current_scene._open_controls()
	await _frames(5)
	var vp := root.get_visible_rect().size
	(await _grab(vp / 2, Vector2i(vp), 2)).save_png(out_dir + "/controls.png")
	_check(_has_key(&"run", KEY_SHIFT) and not _has_key(&"dash", KEY_SHIFT), "Shift runs, no longer dashes")

	gs.reset_run()
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(40)
	var p: Node2D = get_first_node_in_group(&"player")
	gs.give_item(&"shield")
	await _clear_enemies()
	var home := p.global_position
	await _frames(20)

	# 2. spin at close, mid and edge range ----------------------------------------------
	HitboxDebug.enabled = true
	var shift := 0
	for range_name in RANGES:
		var spots: Array = RANGES[range_name]
		p.global_position = home
		gs.stamina = gs.MAX_STAMINA       # each range starts rested (a slash + spin is 42 stamina)
		p.facing4 = Vector2.DOWN
		p.facing = Vector2.DOWN
		await _frames(4)
		var foes := []
		var kinds := []
		for i in 4:
			var kind: String = ENEMIES[(i + shift) % 4]    # every enemy gets every side over the 3 runs
			kinds.append(kind)
			foes.append(_spawn(kind, p, spots[i]))
		var far := _spawn("slime", p, Vector2(110, 0))
		await _frames(4)
		Input.action_press(&"attack")
		await _frames(80)          # swing 0.26 s, then 0.55 s of charge
		Input.action_release(&"attack")
		var sheet := Image.create(220 * 2 * 3, 150 * 2 * 2, false, Image.FORMAT_RGBA8)
		var c0 := _screen(p) + Vector2(0, -14)
		for k in 6:
			await _frames(2)
			sheet.blit_rect(await _grab(c0, Vector2i(220, 150), 2), Rect2i(0, 0, 440, 300), Vector2i((k % 3) * 440, (k / 3) * 300))
		await _frames(20)
		for i in 4:
			var e: Node2D = foes[i]
			_check(is_instance_valid(e) and e.hp <= 95, "%s spin hits %s at %s (hp 99 -> %d)" % [range_name, kinds[i], spots[i], e.hp if is_instance_valid(e) else -1])
		_check(is_instance_valid(far) and far.hp == 99, "%s spin misses the slime 110 px away" % range_name)
		sheet.save_png(out_dir + "/spin_%s.png" % range_name)
		await _clear_enemies()
		await _frames(30)
		shift += 1
	HitboxDebug.enabled = false

	# 3. running ----------------------------------------------------------------------
	var cell := Vector2i(56, 56)
	var run_sheet := Image.create(cell.x * 4 * 4, cell.y * 4 * 4, false, Image.FORMAT_RGBA8)
	for i in DIRS.size():
		var d: Vector2 = DIRS[i]
		# walk speed first, then run speed, same direction
		p.global_position = home - d * 30.0
		await _frames(3)
		Input.action_press(MOVE[d])
		await _frames(6)
		var s0: Vector2 = p.global_position
		await _frames(12)
		var walk_spd: float = p.get_real_velocity().length()
		Input.action_release(MOVE[d])
		p.global_position = home - d * 30.0
		await _frames(3)
		Input.action_press(&"run")
		Input.action_press(MOVE[d])
		await _frames(6)
		var start: Vector2 = p.global_position
		var anims := {}
		var dust := 0
		for k in 4:
			await _frames(3)
			anims[p.sprite.animation] = true
			dust += root.find_children("*", "CPUParticles2D", true, false).size()
			run_sheet.blit_rect(await _grab(_screen(p) + Vector2(0, -20), cell, 4), Rect2i(Vector2i.ZERO, cell * 4), Vector2i(k * cell.x * 4, i * cell.y * 4))
		var run_spd: float = p.get_real_velocity().length()
		_check((p.global_position - start).dot(d) > 25.0, "run %s moves %.0f px" % [d, (p.global_position - start).dot(d)])
		_check(anims.keys().all(func(a): return String(a).begins_with("run_")), "run %s plays %s" % [d, anims.keys()])
		_check(run_spd > walk_spd * 1.45 and run_spd < walk_spd * 1.75, "run %s speed %.0f px/s vs walk %.0f (x%.2f)" % [d, run_spd, walk_spd, run_spd / maxf(walk_spd, 1.0)])
		_check(dust > 0, "dust puffs while running %s (%d seen)" % [d, dust])
		Input.action_release(MOVE[d])
		Input.action_release(&"run")
		await _frames(10)
	run_sheet.save_png(out_dir + "/run.png")

	# no running while blocking or charging
	p.global_position = home
	p.facing4 = Vector2.RIGHT
	await _frames(3)
	Input.action_press(&"shield")
	Input.action_press(&"run")
	await _frames(8)
	Input.action_press(&"move_right")
	await _frames(6)
	var a: Vector2 = p.global_position
	await _frames(12)
	var spd: float = p.get_real_velocity().length()
	_check(p.is_shielding() and spd < p.speed * 0.6, "shield + run stays a slow guard walk (%.0f px/s)" % spd)
	Input.action_release(&"move_right")
	Input.action_release(&"shield")
	await _frames(10)
	p.global_position = home
	Input.action_press(&"attack")
	await _frames(30)
	Input.action_press(&"move_left")
	await _frames(6)
	a = p.global_position
	await _frames(12)
	spd = p.get_real_velocity().length()
	_check(p.state == p.State.CHARGE_SPIN and spd < p.speed * 0.6, "charge + run stays a slow charge walk (%.0f px/s)" % spd)
	Input.action_release(&"move_left")
	Input.action_release(&"attack")
	Input.action_release(&"run")
	await _frames(30)

	print("SPINRUN TEST PASS" if _fail == 0 else "SPINRUN TEST FAIL (%d)" % _fail)
	quit(0 if _fail == 0 else 1)
