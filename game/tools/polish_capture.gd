extends SceneTree
## Checks the Dec 2026 polish pass in game and saves contact sheets:
##   xvfb-run godot --path game --script res://tools/polish_capture.gd -- /tmp/polish
## 1. shield_walk.png  Kiana walking with the shield raised, 4 directions (rows) x 4 moments
## 2. spin.png         charged spin with the hitbox view on, a slime, bat, boar and wolf on the ring
## 3. bomb.png         a placed bomb: lit, warning, explosion (hitbox view on), enemies around it
## 4. pickups.png      arrow and bomb drops on the ground
## Prints POLISH lines and "POLISH TEST PASS" when every check holds.

var out_dir := "/tmp/polish"
var gs: Node
var _fail := 0

const DIRS := [Vector2.DOWN, Vector2.RIGHT, Vector2.UP, Vector2.LEFT]
const MOVE := {Vector2.DOWN: &"move_down", Vector2.RIGHT: &"move_right", Vector2.UP: &"move_up", Vector2.LEFT: &"move_left"}
const ENEMIES := ["slime", "bat", "boar", "wolf"]


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	gs = root.get_node("GameState")
	gs.reset_run()
	change_scene_to_file("res://scenes/core/main.tscn")
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, what: String) -> void:
	print("POLISH ", "ok   " if ok else "FAIL ", what)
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
	e.position = parent.to_local(p.global_position + off)    # before _ready, which stores home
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


func _run() -> void:
	await _frames(40)
	var p: Node2D = get_first_node_in_group(&"player")
	gs.give_item(&"shield")
	gs.give_item(&"bow")
	gs.give_item(&"bomb", 5)
	gs.give_item(&"arrows", 20)
	await _clear_enemies()
	var home := p.global_position
	await _frames(20)

	# 1. shield walk -------------------------------------------------------------
	var cell := Vector2i(56, 56)
	var sheet := Image.create(cell.x * 4 * 4, cell.y * 4 * 4, false, Image.FORMAT_RGBA8)
	for i in DIRS.size():
		var d: Vector2 = DIRS[i]
		p.global_position = home
		p.facing4 = d
		p.facing = d
		await _frames(3)
		Input.action_press(&"shield")
		await _frames(12)
		Input.action_press(MOVE[d])
		await _frames(6)
		var start: Vector2 = p.global_position
		var anims := {}
		for k in 4:
			await _frames(5)
			anims[p.sprite.animation] = true
			sheet.blit_rect(await _grab(_screen(p) + Vector2(0, -20), cell, 4), Rect2i(Vector2i.ZERO, cell * 4), Vector2i(k * cell.x * 4, i * cell.y * 4))
		var spd: float = (p.global_position - start).length() / (20.0 / 60.0)
		_check(anims.keys().all(func(a): return String(a).begins_with("shield_walk")), "shield walk %s plays %s" % [d, anims.keys()])
		_check(spd > 25.0 and spd < 50.0, "shield walk %s speed %.0f px/s (normal %.0f)" % [d, spd, p.speed])
		_check(p.is_shielding(), "still blocking while walking %s" % d)
		Input.action_release(MOVE[d])
		await _frames(4)
		_check(String(p.sprite.animation).begins_with("shield_") and not String(p.sprite.animation).begins_with("shield_walk"), "stops into the raised shield pose")
		Input.action_release(&"shield")
		await _frames(10)
	sheet.save_png(out_dir + "/shield_walk.png")

	# 2. spin vs slime, bat, boar, wolf ----------------------------------------------
	HitboxDebug.enabled = true
	p.global_position = home
	p.facing4 = Vector2.DOWN
	p.facing = Vector2.DOWN
	await _frames(4)
	# on the visible ring: east, west, south and north edges (outer half of the band)
	var spots := [Vector2(66, -10), Vector2(-66, -8), Vector2(0, 30), Vector2(16, -32)]
	var foes := []
	for i in ENEMIES.size():
		foes.append(_spawn(ENEMIES[i], p, spots[i]))
	await _frames(4)
	Input.action_press(&"attack")
	await _frames(80)          # swing 0.26 s, then 0.55 s of charge
	Input.action_release(&"attack")
	var spin := Image.create(220 * 2 * 3, 150 * 2 * 2, false, Image.FORMAT_RGBA8)
	var c0 := _screen(p) + Vector2(0, -14)
	for k in 6:
		await _frames(2)
		spin.blit_rect(await _grab(c0, Vector2i(220, 150), 2), Rect2i(0, 0, 440, 300), Vector2i((k % 3) * 440, (k / 3) * 300))
	await _frames(20)
	for i in foes.size():
		var e: Node2D = foes[i]
		_check(is_instance_valid(e) and e.hp <= 95, "spin hits %s at %s (hp 99 -> %d)" % [ENEMIES[i], spots[i], e.hp if is_instance_valid(e) else -1])
	spin.save_png(out_dir + "/spin.png")
	await _clear_enemies()
	await _frames(30)

	# 3. bomb ----------------------------------------------------------------------
	p.global_position = home
	p.facing4 = Vector2.RIGHT
	p.facing = Vector2.RIGHT
	gs.equip_item(&"bomb")
	await _frames(4)
	Input.action_press(&"use_item")
	await _frames(2)
	Input.action_release(&"use_item")
	await _frames(2)
	var bomb: Node2D = get_first_node_in_group(&"bomb")
	_check(bomb != null, "bomb placed")
	var bpos: Vector2 = bomb.global_position
	p.global_position = home + Vector2(-90, 0)     # out of the blast
	# just inside the ellipse edge: east, west, south-east, north
	var bspots := [Vector2(40, -6), Vector2(-40, -6), Vector2(28, 20), Vector2(0, -36)]
	foes = []
	for i in ENEMIES.size():
		var e := _spawn(ENEMIES[i], p, bpos + bspots[i] - p.global_position)
		foes.append(e)
	var far := _spawn("slime", p, bpos + Vector2(0, 60) - p.global_position)     # outside: must not be hit
	var bsheet := Image.create(160 * 2 * 3, 120 * 2 * 2, false, Image.FORMAT_RGBA8)
	var bc := Vector2.ZERO
	var shots := [20, 70, 92, 99, 104, 109]       # frames after placing (fuse 1.7 s = 102)
	var f := 4
	for k in shots.size():
		await _frames(shots[k] - f)
		f = shots[k]
		if is_instance_valid(bomb):
			bc = bomb.get_global_transform_with_canvas().origin
		HitboxDebug.enabled = k != 5          # last shot: the explosion as players see it
		await process_frame
		var g := await _grab(bc + Vector2(0, -10), Vector2i(160, 120), 2)
		bsheet.blit_rect(g, Rect2i(0, 0, 320, 240), Vector2i((k % 3) * 320, (k / 3) * 240))
	await _frames(20)
	for i in foes.size():
		var e: Node2D = foes[i]
		_check(is_instance_valid(e) and e.hp == 95, "bomb hits %s at %s (hp %d)" % [ENEMIES[i], bspots[i], e.hp if is_instance_valid(e) else -1])
	_check(is_instance_valid(far) and far.hp == 99, "bomb misses the slime 60 px away")
	bsheet.save_png(out_dir + "/bomb.png")
	HitboxDebug.enabled = false
	await _clear_enemies()

	# 4. pickups -------------------------------------------------------------------
	p.global_position = home
	await _frames(10)
	var items := [[&"arrows", Vector2(-24, 24)], [&"bomb", Vector2(24, 24)]]
	for it in items:
		var pk: Node2D = load("res://scripts/props/item_pickup.gd").new()
		pk.item_id = it[0]
		p.get_parent().add_child(pk)
		pk.global_position = home + it[1]
	await _frames(20)
	(await _grab(_screen(p) + Vector2(0, 6), Vector2i(96, 64), 4)).save_png(out_dir + "/pickups.png")

	print("POLISH TEST PASS" if _fail == 0 else "POLISH TEST FAIL (%d)" % _fail)
	quit()
