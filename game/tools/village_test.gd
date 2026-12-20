extends SceneTree
## Dev test for Willowbrook (the first village): warps, villagers, shop and both side quests.
##   xvfb-run godot --path game --script res://tools/village_test.gd -- /tmp/village
## Prints "VILLAGE TEST PASS" / "VILLAGE TEST FAIL: ..." and saves screenshots when a display exists.

const VILLAGE := "res://scenes/levels/village.tscn"

var out_dir := "/tmp/village"
var _fails: Array[String] = []
var _shot := 0
var gs: Node
var dm: Node
var main: Node


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	gs = root.get_node("GameState")
	dm = root.get_node("DialogueManager")
	gs.reset_run()
	gs.spawn_area = VILLAGE
	gs.spawn_point = &"from_forest"
	change_scene_to_file("res://scenes/core/main.tscn")
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _shot_png(name: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
	await process_frame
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
	return main.area.get_node_or_null("Entities/" + name)


func _tp(pos: Vector2) -> void:
	_player().global_position = pos
	await _frames(50)
	_player().global_position = pos
	await _frames(4)


## Talks to a villager and picks choices in order (by visible index); pages through the rest.
func _talk(npc_name: String, picks: Array = [], shot := "") -> void:
	var npc := _ent(npc_name)
	npc.interact(_player())
	await _frames(3)
	var shot_done := shot == ""
	for i in 30:
		if not dm.is_active():
			break
		if not shot_done:
			await create_timer(0.8, true).timeout
			await _shot_png(shot)
			shot_done = true
		if not dm._visible_choices.is_empty():
			var pick: int = picks.pop_front() if not picks.is_empty() else dm._visible_choices.size() - 1
			dm.choose(pick)
		else:
			dm.advance()
		await _frames(2)
	# a reward ("item_get" action) has Kiana hold it up after the box closes: close that box too
	for i in 200:
		if not (get_first_node_in_group(&"item_get") != null):
			break
		if dm.is_active():
			dm.advance()
		await _frames(2)
	await create_timer(0.3, true).timeout


## B on a dialogue choice list: the first press moves the cursor to the choice marked
## "cancel" ("Nothing, thanks."), the second picks it and the talk ends.
func _cancel_choice_check() -> void:
	var box: Node = null
	for n in root.find_children("*", "Control", true, false):
		if n.get(&"_choices_box") != null:
			box = n
			break
	_check(box != null, "dialogue box found")
	if box == null:
		return
	_ent("Hilda").interact(_player())
	await create_timer(0.3, true).timeout
	for i in 20:
		if box._choices_panel.visible:
			break
		_push(&"ui_accept")
		await create_timer(0.2, true).timeout
	_check(box._choices_panel.visible, "Hilda offers choices")
	_push(&"ui_cancel")
	await _frames(2)
	var choices: Node = box._choices_box
	var last: Node = choices.get_child(choices.get_child_count() - 1)
	_check(dm.is_active() and root.gui_get_focus_owner() == last, "B moves the cursor to \"Nothing, thanks.\"")
	_push(&"ui_cancel")
	await _frames(4)
	_check(not dm.is_active(), "B again picks it and the talk ends")
	await create_timer(0.3, true).timeout


func _push(action: StringName) -> void:
	for pressed in [true, false]:
		var e := InputEventAction.new()
		e.action = action
		e.pressed = pressed
		root.push_input(e)


func _run() -> void:
	await _frames(60)
	main = get_first_node_in_group(&"main")
	_check(main.area.area_name == "Willowbrook", "the village loads")
	for n in ["Pip", "Mira", "Elder", "Bram", "Tobi", "Hilda"]:
		_check(_ent(n) != null, "villager %s is there" % n)
	await _shot_png("west_gate")
	_check(not gs.get_flag(&"rock_east_pass") and not gs.has_item(&"bomb"), "fresh arrival without bombs")
	Input.action_press("move_left")
	await _frames(29)
	Input.action_release("move_left")
	await _frames(60)
	_check(main.area.area_name == "Sunleaf Woods", "walk west from village to forest")
	Input.action_press("move_right")
	await _frames(32)
	Input.action_release("move_right")
	await _frames(60)
	_check(main.area.area_name == "Willowbrook", "walk straight home before collecting equipment")
	if main.area.area_name != "Willowbrook":
		await main.change_area(VILLAGE, &"from_forest", false)
	await _tp(Vector2(131, 477))
	_player().facing = Vector2.RIGHT
	_player().facing4 = Vector2.RIGHT
	Input.action_press("attack")
	await _frames(3)
	Input.action_release("attack")
	await _frames(32)
	_check(_ent("PracticePost0").hits > 0, "sword strikes straw post")
	var prior_hits: int = _ent("PracticePost1").hits
	Input.action_press("element_hold")
	await _frames(2)
	Input.action_press("element_ice")
	await _frames(3)
	Input.action_release("element_ice")
	Input.action_release("element_hold")
	await _frames(44)
	_check(_ent("PracticePost1").hits > prior_hits, "ice reaches second practice post")
	await _frames(95)

	# ---- shop
	print("SHOP")
	await _tp(Vector2(646, 412))
	gs.add_glimmers(90)
	gs.damage(4)
	await _talk("Pip", [0], "pip_talk")
	var shop := get_first_node_in_group(&"shop_menu")
	_check(shop != null and shop.is_open(), "Pip opens the shop")
	await create_timer(0.4, true).timeout
	await _shot_png("shop")
	var stock: Array = shop.visible_stock()
	_check(stock.size() == 1, "no bombs or bow yet: the shop shows only hearts (%d)" % stock.size())
	var hp: int = gs.health
	_check(shop.buy(stock[0]) == "" and gs.health == mini(hp + 6, gs.max_health), "Recovery Hearts heal")
	_check(gs.glimmers == 80, "hearts cost 10 Glimmers (%d left)" % gs.glimmers)
	_check(shop.buy(stock[0]) == "Your hearts are already full.", "no hearts sold at full health")
	gs.give_item(&"bomb", 1)   # the camp chest's blasting powder
	shop._fill()
	stock = shop.visible_stock()
	_check(stock.size() == 2, "once Kiana carries bombs, Pip sells them")
	_check(shop.buy(stock[1]) == "" and gs.item_count(&"bomb") == 6, "bombs: 30 Glimmers for 5")
	gs.give_item(&"bow")
	shop._fill()
	stock = shop.visible_stock()
	_check(stock.size() == 3, "with the bow, arrows are on sale too")
	_check(shop.buy(stock[1]) == "" and gs.item_count(&"arrows") == 10, "arrows: 15 Glimmers for 10")
	_check(gs.glimmers == 35, "Glimmers left: 35 (%d)" % gs.glimmers)
	gs.spend_glimmers(10)
	_check(shop.buy(stock[2]) == "Not enough Glimmers." and gs.glimmers == 25, "can't buy without enough Glimmers")
	await _shot_png("shop_after")
	shop.close()
	await create_timer(0.5, true).timeout
	_check(not paused, "closing the shop unpauses the game")

	# ---- Mira's satchel
	print("SATCHEL")
	await _tp(Vector2(600, 440))
	await _talk("Mira", [0], "mira_talk")
	_check(gs.is_quest_active(&"lost_satchel"), "Mira gives the satchel quest")
	var sat := _ent("Satchel")
	_check(sat != null and sat.visible, "the satchel lies in the hens' nest")
	await _tp(sat.global_position + Vector2(0, 30))
	await _shot_png("hens_nest")
	await _tp(sat.global_position)
	await _frames(10)
	await create_timer(0.5, true).timeout
	await _talk_close()
	_check(gs.quest_stage(&"lost_satchel") == 1 and gs.has_item(&"satchel"), "picking it up moves the quest on")
	await _tp(Vector2(600, 440))
	var g0: int = gs.glimmers
	await _talk("Mira")
	_check(gs.is_quest_completed(&"lost_satchel"), "returning it completes the quest")
	_check(gs.max_glimmers == 250 and gs.glimmers == g0 + 30, "reward: Big Wallet (250) + 30 Glimmers")
	_check(not gs.has_item(&"satchel"), "the satchel is handed over")

	# ---- Bram's cabbage field
	print("CABBAGES")
	_check(_ent("FieldSlime1") == null, "no slimes in the field before Bram asks")
	await _tp(Vector2(236, 400))
	await _talk("Bram", [0], "bram_talk")
	_check(gs.is_quest_active(&"cabbage_slimes"), "Bram gives the slime quest")
	await _frames(3)
	await _tp(Vector2(130, 240))
	await _frames(30)
	await _shot_png("cabbage_field")
	var slimes := []
	for i in range(1, 5):
		var s := _ent("FieldSlime%d" % i)
		if s:
			slimes.append(s)
	_check(slimes.size() == 4, "four slimes appear in the field")
	for s in slimes:
		s.heart_drop_chance = 0.0
		s._die()
		await _frames(2)
	await create_timer(0.5, true).timeout
	await _talk_close()
	_check(gs.quest_stage(&"cabbage_slimes") == 1, "clearing the field moves the quest on")
	await _tp(Vector2(236, 400))
	var mh: int = gs.max_health
	await _talk("Bram")
	_check(gs.is_quest_completed(&"cabbage_slimes"), "telling Bram completes the quest")
	_check(gs.max_health == mh + 2, "reward: a Heart Container")

	# ---- other villagers + the elder
	print("TALK")
	await _talk("Tobi", [], "tobi_talk")
	await _tp(Vector2(300, 428))
	await _talk("Elder", [], "elder_talk")
	_check(gs.is_quest_active(&"goblin_king"), "the elder gives the shrine quest")
	gs.set_flag(&"shrine_boss_defeated")
	await _talk("Elder")
	_check(gs.is_quest_completed(&"goblin_king"), "after the boss, the elder pays out")
	await _tp(Vector2(880, 452))
	await _talk("Hilda", [0], "hilda_talk")
	await _shot_png("square")
	await _cancel_choice_check()

	# ---- warps
	print("WARPS")
	if not OS.get_cmdline_user_args().has("--village-only"):
		await _tp(Vector2(930, 422))
		_player().global_position = Vector2(957, 422)
		await create_timer(1.5, true).timeout
		_check(main.area.area_name == "Dunegate Pass", "east road leads to Dunegate Pass (%s)" % main.area.area_name)
		_player().global_position = Vector2(4, 152)
		await create_timer(1.5, true).timeout
		_check(main.area.area_name == "Willowbrook", "Dunegate Pass leads back to the village")
	await _tp(Vector2(40, 422))
	_player().global_position = Vector2(3, 422)
	await create_timer(1.5, true).timeout
	_check(main.area.area_name == "Sunleaf Woods", "west road leads to Sunleaf Woods")
	await _tp(Vector2(1410, 423))
	_player().global_position = Vector2(1437, 423)
	await create_timer(1.5, true).timeout
	_check(main.area.area_name == "Willowbrook", "the forest's east exit leads to the village")

	print("VILLAGE TEST PASS" if _fails.is_empty() else "VILLAGE TEST FAIL: " + ", ".join(_fails))
	quit(0 if _fails.is_empty() else 1)


func _talk_close() -> void:
	for i in 10:
		if not dm.is_active():
			return
		dm.advance()
		await _frames(2)
