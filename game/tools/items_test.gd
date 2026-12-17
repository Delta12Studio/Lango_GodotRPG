extends SceneTree
## Dev test for the shield, bow and bombs (headless or under xvfb for screenshots):
##   xvfb-run godot --path game --script res://tools/items_test.gd -- /tmp/items
## Prints "ITEMS TEST PASS" / "ITEMS TEST FAIL: ..." and saves shots when a display exists.

var out_dir := "/tmp/items"
var _fails: Array[String] = []
var _shot := 0
var gs: Node
var main: Node
const WOODS := "res://scenes/levels/overworld.tscn"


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


func _press(action: StringName, frames := 2) -> void:
	Input.action_press(action)
	await _frames(frames)
	Input.action_release(action)
	await _frames(1)


func _shot_png(name: String) -> void:
	await process_frame
	var img := root.get_texture().get_image()
	if img and not img.is_empty():
		img.save_png("%s/%02d_%s.png" % [out_dir, _shot, name])
	_shot += 1


func _check(ok: bool, what: String) -> void:
	print(("  ok   " if ok else "  FAIL ") + what)
	if not ok:
		_fails.append(what)


func _player() -> Node2D:
	return get_first_node_in_group(&"player")


func _ent(name: String) -> Node:
	for n in main.area.get_node("Entities").get_children():
		if n.name.begins_with(name):
			return n
	return null


func _close_dialogue() -> void:
	for i in 8:
		var dm := root.get_node_or_null("DialogueManager")
		if not ((dm and dm.is_active()) or paused):
			return
		# the dialogue box reads input events, so send real ones
		var e := InputEventAction.new()
		e.action = &"interact"
		e.pressed = true
		Input.parse_input_event(e)
		await process_frame
		var r := InputEventAction.new()
		r.action = &"interact"
		Input.parse_input_event(r)
		await create_timer(0.2, true).timeout


## Teleport; waits out the room-slide (the player is locked while the camera slides).
func _tp(pos: Vector2) -> void:
	_player().global_position = pos
	await _frames(50)
	_player().global_position = pos
	await _frames(2)


func _face(dir: Vector2) -> void:
	var p := _player()
	p.facing4 = dir
	p.facing = dir


## A one-off enemy attack (enemy_attack layer) at `at`, live for a few frames.
func _attack_at(at: Vector2, dmg := 2, unblockable := false) -> void:
	var src := Node2D.new()
	main.area.entities().add_child(src)
	src.global_position = at
	var hb := Hitbox.new()
	hb.collision_layer = 16
	hb.collision_mask = 0
	hb.damage = dmg
	hb.hit_once = true
	hb.unblockable = unblockable
	hb.source = src
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 10.0
	cs.shape = c
	cs.position = Vector2(0, -8)
	hb.add_child(cs)
	src.add_child(hb)
	await _frames(6)
	src.queue_free()
	await _frames(2)


func _run() -> void:
	await _frames(40)
	main = get_first_node_in_group(&"main")
	if main.area.area_name != "Sunleaf Woods":
		await main.change_area(WOODS, &"start", false)
	var p := _player()
	# ---- shield chest, left at the guardians' memorial
	print("SHIELD")
	await _tp(Vector2(840, 394))
	_face(Vector2.UP)
	await _frames(5)
	await _press(&"interact")
	await _frames(70)
	await _shot_png("shield_chest")
	await _close_dialogue()
	_check(gs.has_item(&"shield"), "shield chest gives the shield")
	# ---- block an attack from the front; one from behind still hurts
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _tp(Vector2(700, 420))
	_face(Vector2.RIGHT)
	var hp0: int = gs.health
	Input.action_press(&"shield")
	await _frames(30)          # past the parry window: only projectiles are blocked
	var rock: Node2D = load("res://scripts/enemies/boss_rock.gd").create(p.global_position + Vector2(40, 0), Vector2(-160, 0), 2)
	p.get_parent().add_child(rock)
	await _frames(20)
	await _shot_png("shield_block")
	_check(p.is_shielding(), "holding shield puts Kiana in guard")
	_check(gs.health == hp0, "a frontal projectile is blocked (hp %d -> %d)" % [hp0, gs.health])
	await _frames(30)          # let the block's push-back settle
	await _attack_at(p.global_position + Vector2(16, 0))
	_check(gs.health < hp0, "a late frontal melee hit is not blocked (hp %d -> %d)" % [hp0, gs.health])
	Input.action_release(&"shield")
	gs.heal(99)
	await _frames(70)
	Input.action_press(&"shield")
	await _frames(30)
	hp0 = gs.health
	await _attack_at(p.global_position + Vector2(-16, 0))
	Input.action_release(&"shield")
	_check(gs.health < hp0, "an attack from behind is not blocked")
	gs.heal(99)
	await _frames(70)
	# ---- bow chest + arrow vs slime
	print("BOW")
	_check(_ent("BowChest") == null, "forest has no bow chest")
	await main.change_area("res://scenes/levels/dungeon.tscn", &"start", false)
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _tp(_ent("BowChest").global_position + Vector2(0, 20))
	_face(Vector2.UP)
	await _frames(5)
	await _press(&"interact")
	await _frames(70)
	await _close_dialogue()
	_check(gs.has_item(&"bow") and gs.item_count(&"arrows") == 15, "bow chest gives bow + 15 arrows (%d)" % gs.item_count(&"arrows"))
	_check(gs.equipped_item == &"bow", "bow is equipped")
	await main.change_area(WOODS, &"from_dungeon", false)
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(3)
	var s2: Node2D = load("res://scenes/enemies/slime.tscn").instantiate()
	main.area.entities().add_child(s2)
	await _tp(Vector2(1000, 420))
	s2.global_position = Vector2(1000 + 90, 420)
	s2.set_physics_process(false)
	_face(Vector2.RIGHT)
	var shp: int = s2.hp
	await _press(&"use_item")
	await _frames(12)
	await _shot_png("bow_shot")
	await _frames(30)
	_check(gs.item_count(&"arrows") == 14, "shooting uses one arrow")
	_check(not is_instance_valid(s2) or s2.hp < shp, "arrow hurts a slime 90 px away")
	if is_instance_valid(s2):
		s2.queue_free()
	# ---- bombs: the woodcutters' leftover powder sits in an open chest at the camp
	print("BOMB")
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	var chest: Node2D = _ent("BombChest")
	_check(chest != null, "the camp has the bomb chest")
	await _tp(chest.global_position + Vector2(0, 18))
	_face(Vector2.UP)
	await _frames(5)
	await _press(&"interact")
	await _frames(70)
	await _close_dialogue()
	_check(gs.item_count(&"bomb") == 5, "the camp chest gives 5 bombs (%d)" % gs.item_count(&"bomb"))
	gs.equip_item(&"bomb")
	await _tp(Vector2(1300, 420))
	_face(Vector2.UP)
	await _frames(5)
	await _press(&"use_item")
	await _frames(20)
	await _shot_png("bomb_lit")
	await _frames(100)
	await _shot_png("bomb_boom")
	_check(gs.item_count(&"bomb") == 4, "placing a bomb uses it (%d left)" % gs.item_count(&"bomb"))
	# ---- the rockslide is cleared: the short way north is open on foot
	await _tp(Vector2(1200, 320))
	for i in 60:
		Input.action_press(&"move_up")
		await physics_frame
	Input.action_release(&"move_up")
	_check(_player().global_position.y < 270, "the cleared rockslide lets Kiana through (y %d)" % _player().global_position.y)
	await _tp(Vector2(1200, 330))   # back into the south room (the walk north slid the camera up)
	await _frames(40)
	await _tp(Vector2(1400, 423))
	await _frames(20)
	for i in 50:
		Input.action_press(&"move_right")
		await physics_frame
	Input.action_release(&"move_right")
	await _frames(90)
	_check(main.area.area_name == "Willowbrook", "walking east enters Willowbrook (%s)" % main.area.area_name)
	if OS.get_cmdline_user_args().has("forest_only"):
		print("FOREST ITEMS TEST PASS" if _fails.is_empty() else "FOREST ITEMS TEST FAIL")
		quit(0 if _fails.is_empty() else 1)
		return
	# the village's east road leads on to the pass (tools/village_test.gd walks it)
	await main.change_area("res://scenes/levels/desert_pass.tscn", &"from_forest")
	await _frames(30)
	_check(main.area.area_name == "Dunegate Pass", "Dunegate Pass loads (%s)" % main.area.area_name)
	await _shot_png("dunegate")
	# ---- the toll post's nook is walled off by rockfall, not by an eye switch
	_check(_ent("NookEye") == null and _ent("NookShutter") == null, "no eye switch in the open pass")
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _tp(Vector2(420, 150))
	_face(Vector2.UP)
	await _frames(10)
	await _press(&"use_item")
	await _frames(130)
	_check(gs.get_flag(&"dunegate_nook_rock"), "a bomb clears the toll post's rockfall")
	await _shot_png("dunegate_open")
	# ---- save round trip
	var saved := JSON.stringify(gs.to_dict())
	gs.reset_run()
	gs.from_dict(JSON.parse_string(saved))
	_check(gs.has_item(&"shield") and gs.has_item(&"bow") and gs.item_count(&"bomb") == 3, "items survive a save round trip")
	if _fails.is_empty():
		print("ITEMS TEST PASS")
	else:
		print("ITEMS TEST FAIL: ", ", ".join(_fails))
	quit(0 if _fails.is_empty() else 1)
