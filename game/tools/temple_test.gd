extends SceneTree
## Dev tool: walks the Sunscar Temple's puzzles in order with a bot and saves screenshots.
##   xvfb-run godot --path game --script res://tools/temple_test.gd -- <out_dir> [hitboxes]
## Each step puts Kiana next to a puzzle and uses the real inputs (sword, shield,
## Sunhook) where they matter; the boss fight is played by a bot (health kept full).
## Prints "TEMPLE ..." lines and "TEMPLE TEST PASS" when every check holds.

var out_dir := "/tmp/temple"
var _f := 0
var _shot := 0
var _step := 0
var _t := 0
var _fails: Array[String] = []
var main: Node
var p: Node2D
var gs: Node
var _boss: Node2D
var _seen := {}
var _hold: Array[StringName] = []
var _aim := 0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	if args.has("hitboxes"):
		HitboxDebug.enabled = true
	DirAccess.make_dir_recursive_absolute(out_dir)
	change_scene_to_file("res://scenes/core/main.tscn")


func _shoot(tag: String) -> void:
	var img := root.get_texture().get_image()
	img.save_png("%s/%02d_%s.png" % [out_dir, _shot, tag])
	_shot += 1


func check(ok: bool, what: String) -> void:
	print("TEMPLE ", "ok   " if ok else "FAIL ", what)
	if not ok:
		_fails.append(what)


func W(rx: int, ry: int, x: float, y: float) -> Vector2:
	return Vector2(rx * 480 + x, ry * 272 + y)


func node(path: String) -> Node:
	return main.area.get_node_or_null(path)


func place(pos: Vector2, face: Vector2) -> void:
	for m in [&"move_up", &"move_down", &"move_left", &"move_right"]:
		Input.action_release(m)
	var a = main.area
	if a._slide and a._slide.is_valid():
		a._slide.kill()
	a._transitioning = false
	p.lock(false)
	p.global_position = pos
	var r: Vector2i = a.room_of(pos)
	if r != a.current_room:
		a.current_room = r
		a.camera.snap_to(r)
		a._apply_room_activity()
	p.facing4 = face
	p.facing = face
	p.velocity = Vector2.ZERO


func tap(action: StringName) -> void:
	Input.action_press(action)
	_hold.append(action)


func _close_boxes() -> void:
	if paused and _f % 20 == 10:
		var ev := InputEventAction.new()
		ev.action = &"interact"
		ev.pressed = true
		Input.parse_input_event(ev)
		var ev2 := InputEventAction.new()
		ev2.action = &"interact"
		ev2.pressed = false
		Input.parse_input_event.call_deferred(ev2)


func next(wait := 0) -> void:
	_step += 1
	_t = -wait


func _process(_d: float) -> bool:
	_close_boxes()
	return false


func _physics_process(_d: float) -> bool:
	_f += 1
	if not (paused or (get_first_node_in_group(&"item_get") != null)):   # chests and keys stop the world for the item-get moment
		_t += 1
	for a in _hold:
		Input.action_release(a)
	_hold.clear()
	for a in [&"move_up", &"move_down", &"move_left", &"move_right", &"attack", &"shield"]:
		Input.action_release(a)
	main = get_first_node_in_group(&"main")
	p = get_first_node_in_group(&"player") as Node2D
	gs = root.get_node("GameState")
	if gs and _step < 40:
		gs.health = gs.max_health
	match _step:
		0:
			if _f == 20:
				gs.give_item(&"shield")
			if _f == 30:
				main.change_area("res://scenes/levels/sunscar_temple.tscn", &"start", false)
			if _f == 90:
				_shoot("foyer")
				var crystal = node("Entities/FoyerCrystal")
				check(not crystal.awake, "foyer crystal starts asleep")
				place(W(1, 3, 120, 156), Vector2.LEFT)
				next()
		1:   # sword the mirror: "/" -> "\" sends the light east to the crystal
			if _t == 5:
				tap(&"attack")
			if _t == 70:
				_shoot("foyer_mirror_turned")
				check(node("Entities/FoyerMirror").slash == false, "foyer mirror turned by the sword")
				check(node("Entities/FoyerCrystal").awake, "foyer crystal woke up")
				check(node("Entities/SealedDoor").is_open, "foyer shutter opened")
				place(W(1, 3, 232, 70), Vector2.UP)
				next()
		2:
			Input.action_press(&"move_up")
			if _t == 70:
				check(main.area.current_room == Vector2i(1, 2), "walked into the Sun Court")
				_shoot("sun_court")
				place(W(1, 2, 140, 136), Vector2.LEFT)
				next()
		3:
			Input.action_press(&"move_left")
			if _t == 120:
				check(main.area.current_room == Vector2i(0, 2), "walked into the Sand Hall")
				_shoot("sand_hall")
				# the deep sand: a dash doesn't carry her over
				place(W(0, 2, 230, 136), Vector2.LEFT)
				gs.health = gs.max_health
				next()
		4:
			if _t < 30:
				Input.action_press(&"move_left")
			if _t == 4:
				tap(&"dash")
			if _t == 60:
				var x: float = p.global_position.x
				check(x > W(0, 2, 200, 0).x, "deep sand swallowed the dash (kiana x=%d)" % int(x - 0))
				# push the sluice block: 5 down, 4 right (the hall's beasts sent away first)
				for e in get_nodes_in_group(&"enemies"):
					if main.area._entity_room(e) == Vector2i(0, 2):
						e.queue_free()
				place(W(0, 2, 280, 70), Vector2.DOWN)
				next()
		5:
			var blk = node("Entities/SluiceBlock")
			var goal := W(0, 2, 280, 176)
			if blk.global_position.y < goal.y - 1:
				Input.action_press(&"move_down")
				if _t > 400:
					check(false, "pushing the block down")
					next()
			else:
				place(W(0, 2, 256, 176), Vector2.RIGHT)
				next()
		6:
			var blk = node("Entities/SluiceBlock")
			if blk.global_position.x < W(0, 2, 344, 0).x - 1:
				Input.action_press(&"move_right")
				if _t > 400:
					print("TEMPLE dbg block=", blk.global_position - W(0, 2, 0, 0), " kiana=", p.global_position - W(0, 2, 0, 0))
					_shoot("block_stuck")
					check(false, "pushing the block right")
					next()
			elif _t > 30:
				next(60)
		7:
			if _t == 1:
				_shoot("sand_hall_drained")
				check(node("Drains/SandHallDrain").drained, "the sluice drained the sand pool")
				check(node("SandHallPool") == null, "the pool's quicksand is gone")
				place(W(0, 2, 120, 136), Vector2.LEFT)
			if _t == 10:
				Input.action_press(&"move_left")
			if _t == 20:
				node("Entities/SandKeyChest").interact(p)
			if _t == 120:
				check(gs.keys == 1, "small key 1 from the Sand Hall (keys=%d)" % gs.keys)
				place(W(2, 2, 240, 210), Vector2.UP)
				next()
		8:   # Scarab Hall: catch a rush on the shield
			if _t == 40:
				for e in get_nodes_in_group(&"enemies"):
					if e != node("Entities/Scarab1") and main.area._entity_room(e) == Vector2i(2, 2):
						e.queue_free()
				var s = node("Entities/Scarab1")
				s.global_position = W(2, 2, 240, 120)
				place(W(2, 2, 240, 200), Vector2.UP)
			var s = node("Entities/Scarab1")
			# a held shield only blocks (and breaks); raise it as the rush arrives to parry
			if _t > 40 and s and gs.has_item(&"shield"):
				if s.state == 2 and s.global_position.distance_to(p.global_position) < 30.0:
					Input.action_press(&"shield")
				elif s.state != 2:
					Input.action_release(&"shield")
			if _t % 60 == 0 and s:
				print("TEMPLE dbg scarab state=", s.state, " pos=", s.global_position - W(2, 2, 0, 0), " active=", s.active, " kiana=", p.global_position - W(2, 2, 0, 0), " kstate=", p.state)
			if s and s.is_flipped():
				_shoot("scarab_flipped")
				check(true, "a scarab parried mid-rush goes over")
				Input.action_release(&"shield")
				next()
			elif _t > 400:
				_shoot("scarab_not_flipped")
				check(false, "a scarab parried mid-rush goes over (shield=%s)" % gs.has_item(&"shield"))
				next()
		9:
			if _t == 1 and node("Entities/Scarab1"):
				place(node("Entities/Scarab1").global_position + Vector2(0, -24), Vector2.DOWN)   # the parry knocked it to the wall
			if _t > 2 and _t < 24 and _t % 10 < 2:
				Input.action_press(&"attack")
			if _t == 60:
				check(not is_instance_valid(node("Entities/Scarab1")) or node("Entities/Scarab1").hp < node("Entities/Scarab1").max_hp, "sword hurts a flipped scarab")
				place(W(2, 2, 232, 70), Vector2.UP)
				next()
		10:
			Input.action_press(&"move_up")
			if _t == 90:
				check(node("Entities/ScarabLockedDoor").is_open, "locked door opened with key 1")
				check(main.area.current_room == Vector2i(2, 1), "walked into the Mirror Gallery")
				_shoot("gallery")
				place(W(2, 1, 104, 186), Vector2.LEFT)
				next()
		11:
			if _t == 5:
				tap(&"attack")
			if _t == 40:
				place(W(2, 1, 392, 186), Vector2.LEFT)
			if _t == 45:
				tap(&"attack")
			if _t == 120:
				_shoot("gallery_lit")
				check(node("Entities/GalleryCrystal").awake, "gallery crystal woke up (two mirrors)")
				check(node("Entities/HookChest").visible, "Sunhook chest appeared")
				place(W(2, 1, 280, 240), Vector2.UP)
				node("Entities/HookChest").interact(p)
				next()
		12:
			if _t == 120:
				check(gs.has_item(&"hook"), "got the Sunhook")
				gs.equip_item(&"hook")
				place(W(2, 1, 240, 170), Vector2.UP)
				next()
		13:
			if _t == 5:
				tap(&"use_item")
			if _t == 14:
				_shoot("hook_fired")
			if _t == 26:
				_shoot("hook_pull")
			if _t == 80:
				_shoot("hook_landed")
				var y := p.global_position.y - 272
				check(y < 96 and y > 70, "Sunhook pulled Kiana across the trench (y=%d)" % int(y))
				node("Entities/GalleryKeyChest").interact(p)
				next()
		14:
			if _t == 120:
				check(gs.keys == 1, "small key 2 from the gallery ledge (keys=%d)" % gs.keys)
				place(W(2, 1, 120, 86), Vector2.DOWN)
			if _t == 125:
				tap(&"use_item")
			if _t == 200:
				var y := p.global_position.y - 272
				check(y > 150, "hooked back across to the south (y=%d)" % int(y))
				# to the Sun Well through the Sand Hall's locked door
				place(W(0, 2, 232, 70), Vector2.UP)
				next()
		15:
			Input.action_press(&"move_up")
			if _t == 90:
				check(node("Entities/SandHallLockedDoor").is_open, "Sand Hall locked door opened with key 2")
				check(main.area.current_room == Vector2i(0, 1), "walked into the Sun Well")
				_shoot("sun_well")
				place(W(0, 1, 116, 120), Vector2.RIGHT)
				next()
		16:
			if _t == 5 or _t == 70:
				p.facing4 = Vector2.RIGHT
				tap(&"use_item")
			if _t == 60:
				_shoot("well_pull_1")
			if _t == 160:
				var m = node("Entities/WellMirror")
				_shoot("well_lit")
				check(absf(m.global_position.x - W(0, 1, 240, 0).x) < 1.0, "hooked the mirror into the beam (x=%d)" % int(m.global_position.x))
				check(node("Entities/WellCrystal").awake, "sun well crystal woke up")
				place(W(0, 1, 400, 230), Vector2.UP)
				node("Entities/BigKeyChest").interact(p)
				next()
		17:
			if _t == 120:
				check(gs.has_item(&"sunscar_big_key"), "got the Big Key")
				_shoot("big_key_hud")
				place(W(1, 2, 232, 70), Vector2.UP)
				next()
		18:
			Input.action_press(&"move_up")
			if _t == 120:
				check(node("Entities/BigKeyDoor").is_open, "Big Key door opened")
				check(main.area.current_room == Vector2i(1, 1), "walked into the antechamber")
				_shoot("antechamber")
				place(W(1, 0, 232, 262), Vector2.UP)
				next()
		19:
			Input.action_press(&"move_up")
			var arena = node("BossArena")
			if arena and arena.boss:
				_boss = arena.boss
				next()
		20:
			if _t in [30, 80]:
				_shoot("boss_intro")
			if _boss.state != 0:
				_step = 30
				_t = 0
		30:
			_fight()
		31:
			if _t in [60, 150]:
				_shoot("victory")
			if _t == 160:
				var hc = node("Entities/HeartContainer")
				check(gs.get_flag(&"sunscar_boss_defeated"), "boss flag set")
				check(node("Entities/BossGate").is_open, "boss gate open again")
				check(hc != null and hc.visible, "heart container revealed")
				print("TEMPLE glimmers=", gs.glimmers)
				_finish()
				return true
	if _f > 60 * 400:
		check(false, "timeout at step %d" % _step)
		_finish()
		return true
	return false


func _fight() -> void:
	gs.health = gs.max_health
	if not is_instance_valid(_boss):
		check(true, "Skarrak beaten (t=%ds)" % int(_t / 60))
		_step = 31
		_t = 0
		_shoot("boss_gone")
		return
	var st: String = _boss.S.keys()[_boss.state]
	if not _seen.has(st):
		_seen[st] = true
		print("TEMPLE boss state ", st, " hp=", _boss.hp, " t=", _t)
		_shoot("boss_" + st.to_lower())
	if _t % 120 == 0:
		print("TEMPLE boss hp=", _boss.hp, "/", _boss.max_hp, " state=", st)
	var to: Vector2 = _boss.global_position - p.global_position
	if st == "STUCK" and int(p.state) != 10:
		# line up beside it and fire the hook
		var side := -1.0 if to.x > 0.0 else 1.0
		var goal: Vector2 = _boss.global_position + Vector2(side * 60.0, 0)
		var g := goal - p.global_position
		if g.length() > 6.0 and _aim == 0:
			_steer(g)
		else:
			# stand still a frame so the hook goes where she faces
			_aim += 1
			p.facing4 = Vector2(-side, 0)
			if _aim >= 2:
				tap(&"use_item")
				_aim = 0
		return
	if st == "FLIPPED":
		if to.length() > 30.0:
			_steer(to)
		elif _t % 14 < 2:
			p.facing4 = Vector2(signf(to.x), 0) if absf(to.x) > absf(to.y) else Vector2(0, signf(to.y))
			tap(&"attack")
		return
	# otherwise stay at mid range so it tail-strikes
	var want: Vector2 = _boss.global_position + Vector2(-70.0 if to.x < 0 else 70.0, 20.0)
	var g2 := want - p.global_position
	if g2.length() > 10.0:
		_steer(g2)
	if _t > 60 * 200:
		check(false, "boss fight timeout hp=%d" % _boss.hp)
		_finish()


func _steer(v: Vector2) -> void:
	if v.x > 4: Input.action_press(&"move_right")
	if v.x < -4: Input.action_press(&"move_left")
	if v.y > 4: Input.action_press(&"move_down")
	if v.y < -4: Input.action_press(&"move_up")


func _finish() -> void:
	if _fails.is_empty():
		print("TEMPLE TEST PASS")
	else:
		print("TEMPLE TEST FAIL: ", _fails)
	quit(0 if _fails.is_empty() else 1)
