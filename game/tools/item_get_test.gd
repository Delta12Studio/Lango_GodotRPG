extends SceneTree
## Test + screenshots for the item-get moment (scripts/systems/item_get.gd):
##   xvfb-run godot --path game --script res://tools/item_get_test.gd -- /tmp/itemget
## Opens the Leaf Shield chest (lid, light burst, Kiana turns and holds it up, text box,
## lowers it), walks into a small key and a Piece of Heart, and checks the world is
## paused during each moment and Kiana can move again after. Prints ITEM GET TEST PASS.

var out_dir := "/tmp/itemget"
var _f := 0
var _t := 0
var _step := 0
var _fails: Array[String] = []
var main: Node
var p: Node2D
var gs: Node
var dm: Node


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	root.get_node("GameState").reset_run()
	change_scene_to_file("res://scenes/core/main.tscn")


func _shot(tag: String) -> void:
	var img := root.get_texture().get_image()
	img.save_png("%s/%s.png" % [out_dir, tag])


func check(ok: bool, what: String) -> void:
	print("ITEMGET ", "ok   " if ok else "FAIL ", what)
	if not ok:
		_fails.append(what)


func _active() -> bool:
	return get_first_node_in_group(&"item_get") != null


func _confirm() -> void:
	var ev := InputEventAction.new()
	ev.action = &"interact"
	ev.pressed = true
	Input.parse_input_event(ev)
	var ev2 := InputEventAction.new()
	ev2.action = &"interact"
	ev2.pressed = false
	Input.parse_input_event.call_deferred(ev2)


func _next() -> void:
	_step += 1
	_t = 0


func _spawn(scene: String, props: Dictionary, at: Vector2) -> Node:
	var n: Node2D = load(scene).instantiate()
	for k in props:
		n.set(k, props[k])
	n.position = at
	main.area.get_node("Entities").add_child(n)
	return n


func _physics_process(_d: float) -> bool:
	_f += 1
	_t += 1
	main = get_first_node_in_group(&"main")
	p = get_first_node_in_group(&"player") as Node2D
	gs = root.get_node("GameState")
	dm = root.get_node("DialogueManager")
	match _step:
		0:
			if _t == 60:
				p.global_position = Vector2(840, 394)   # below the Leaf Shield chest by the memorial
				p.facing = Vector2.UP
				p.facing4 = Vector2.UP
			if _t == 100:
				_shot("00_before_chest")
				Input.action_press(&"interact")
			if _t == 102:
				Input.action_release(&"interact")
			if _t == 110:
				_shot("01_lid_opening")
				check(paused, "the world is paused while the chest opens")
				check(p.state == p.State.LOCKED, "Kiana is locked while the chest opens")
			if _t == 136:
				_shot("02_light_burst")
			if _t == 175:
				_shot("03_raising")
			if _t == 215:
				_shot("04_holding_up")
				check(_active(), "item-get moment is running")
				check(p.sprite.animation == &"item_get_south", "Kiana plays the item_get pose")
				check(p.facing == Vector2.DOWN, "she turned to face the camera")
			if _t == 260:
				_shot("05_holding_text")
				check(dm.is_active(), "a text box names the item")
				check(gs.has_item(&"shield"), "got the Leaf Shield")
			if _t > 270 and _t % 25 == 0 and dm.is_active():
				_confirm()
			if _t > 270 and not _active() and not dm.is_active():
				_shot("06_lowered")
				_next()
		1:
			if _t == 20:
				check(not paused, "the game runs again after the moment")
				check(p.state == p.State.MOVE, "Kiana can move again")
				check(p.sprite.offset == Vector2.ZERO, "sprite offset restored")
				_spawn("res://scenes/props/small_key.tscn", {}, p.global_position + Vector2(0, 26))
				Input.action_press(&"move_down")
			if _t == 40:
				Input.action_release(&"move_down")
			if _t == 90:
				_shot("07_small_key")
				check(_active(), "a small key gets the item-get moment")
				check(gs.keys == 1, "the key is counted")
			if _t > 100 and _t % 25 == 0 and dm.is_active():
				_confirm()
			if _t > 100 and not _active():
				_next()
		2:
			if _t == 20:
				_spawn("res://scenes/props/heart_piece.tscn", {"piece_id": &"mossy_hollow"}, p.global_position + Vector2(0, -26))
				Input.action_press(&"move_up")
			if _t == 40:
				Input.action_release(&"move_up")
			if _t == 100:
				_shot("08_heart_piece")
				check(_active(), "a Piece of Heart gets the item-get moment")
				check(get_first_node_in_group(&"heart_piece_popup") != null, "the Piece of Heart card is its text box")
			if _t == 110:
				var pop := get_first_node_in_group(&"heart_piece_popup")
				if pop:
					pop.dismiss()
			if _t > 110 and not _active():
				check(not paused, "unpaused after the Piece of Heart")
				_next()
		3:
			if _t == 10:
				# small pickups skip it
				_spawn("res://scenes/props/item_pickup.tscn", {"item_id": &"arrows", "count": 5}, p.global_position + Vector2(0, 24))
				Input.action_press(&"move_down")
			if _t == 30:
				Input.action_release(&"move_down")
			if _t == 50:
				check(not _active() and not paused, "arrows are picked up without the moment")
				if _fails.is_empty():
					print("ITEM GET TEST PASS")
				else:
					print("ITEM GET TEST FAIL: ", _fails)
				quit(0 if _fails.is_empty() else 1)
	if _f > 3000:
		print("ITEM GET TEST FAIL: timeout at step ", _step)
		quit(1)
	return false
