extends SceneTree
## Element magic in the training ground: the combo table, queue rules, real input (hold, tap,
## release), every cast type, status reactions, boss freeze immunity, cooldowns, imbue, HUD
## and the practice tools. Run with an isolated HOME:
##   godot --path game --fixed-fps 60 --script res://tools/element_magic_test.gd [-- <capture dir>]
## Prints ELEMENT MAGIC TEST PASS.
const START := Vector2(188, 160)
var gs: Node
var hero: Node2D
var magic
var ES: GDScript
var EM: GDScript
var ST: GDScript
var EH: GDScript
var E: Dictionary
var hud: Control
var failed := false


func _initialize() -> void:
	_run.call_deferred()


func _frames(count: int) -> void:
	for i in count:
		await physics_frame


func _check(ok: bool, label: String) -> bool:
	print("ELEMENTS ", "ok " if ok else "FAIL ", label)
	failed = failed or not ok
	return ok


func _shot(label: String) -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(args[0].path_join(label + ".png"))


func _target(offset: Vector2, scene := "res://scenes/enemies/slime.tscn", hp := 60) -> Node2D:
	var foe: Node2D = load(scene).instantiate()
	foe.position = START + offset
	hero.get_parent().add_child(foe)
	foe.max_hp = hp
	foe.hp = hp
	foe.knockback_resist = 1.0
	if "hop_speed" in foe:
		foe.hop_speed = 0.0
	if "pounce_range" in foe:
		foe.pounce_range = 0.0
	return foe


func _clear() -> void:
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	magic.reset_cooldowns()
	magic.stop_spray()
	await _frames(30)
	hero.position = START
	hero.state = hero.State.MOVE
	hero.facing = Vector2.RIGHT
	hero.facing4 = Vector2.RIGHT
	gs.heal(99)


## Real input: hold, tap each element, optional cast-type button, release.
func _cast(elements: Array, extra: StringName = &"") -> void:
	Input.action_press(&"element_hold")
	await _frames(2)
	for e in elements:
		Input.action_press(EM.ACTIONS[e])
		await _frames(2)
		Input.action_release(EM.ACTIONS[e])
		await _frames(1)
	if extra != &"":
		Input.action_press(extra)
		await _frames(2)
		Input.action_release(extra)
	await _frames(1)
	Input.action_release(&"element_hold")
	await _frames(2)


func _table() -> void:
	var keys = ES.all_keys()
	_check(keys.size() == 38, "38 distinct combos (%d)" % keys.size())
	var names := {}
	for k in keys:
		names[ES.spell_name(k)] = true
		_check(ES.forward_damage(k) > 0 and ES.area_damage(k) > 0, "%s has damage" % k)
		var cd = ES.cooldown(k)
		var lo: float = [1.5, 2.5, 6.0][k.length() - 1]
		var hi: float = [2.5, 4.5, 9.0][k.length() - 1]
		_check(cd >= lo and cd <= hi, "%s cooldown %.1f s in its band" % [k, cd])
	_check(names.size() == 38, "every combo has its own name")
	_check(ES.key_of([E.WATER, E.FIRE, E.EARTH]) == ES.key_of([E.EARTH, E.WATER, E.FIRE]), "order never matters")
	_check(ES.kind("FEW") == ES.Kind.ROCK and ES.kind("FL") == ES.Kind.ARC
			and ES.kind("II") == ES.Kind.SHARDS and ES.kind("IW") == ES.Kind.SPRAY, "spell shapes")


func _queue_rules() -> void:
	await _clear()
	magic.add(E.FIRE)
	magic.add(E.ICE)
	_check(magic.queue.is_empty(), "Ice cancels a queued Fire")
	magic.add(E.EARTH)
	magic.add(E.LIGHTNING)
	_check(magic.queue.is_empty(), "Lightning cancels a queued Earth")
	magic.add(E.FIRE)
	magic.add(E.FIRE)
	magic.add(E.FIRE)
	magic.add(E.WATER)
	_check(magic.queue.size() == 3, "the queue holds three")
	magic.cancel()
	var hp: int = gs.health
	magic.add(E.WATER)
	magic.add(E.LIGHTNING)
	await _frames(2)
	_check(magic.queue.is_empty() and gs.health == hp - 1, "Water + Lightning zaps Kiana (%d -> %d)" % [hp, gs.health])
	await _frames(40)
	hero.state = hero.State.MOVE


func _input_and_cooldown() -> void:
	await _clear()
	var foe := _target(Vector2(30, 0))
	await _cast([E.EARTH])
	await _frames(40)
	_check(foe.hp < 60, "hold, tap Earth, release throws a rock (hp %d)" % foe.hp)
	_check(magic.cooldown_left("E") > 1.5, "Earth starts its 2.5 s cooldown")
	var hp = foe.hp
	await _cast([E.EARTH])
	await _frames(40)
	_check(foe.hp == hp and magic.queue == [E.EARTH], "a cooling combo does not cast and stays queued")
	magic.cancel()
	Input.action_press(&"attack")
	var guard: Array[StringName] = [&"attack"]
	gs.guard_actions(guard)
	_check(gs.is_menu_held(&"attack") and not gs.action_just_pressed(&"attack"),
			"a key still held after release is guarded")
	Input.action_release(&"attack")
	await _frames(3)
	magic.reset_cooldowns()
	_check(magic.cooldown_left("E") == 0.0, "reset clears cooldowns")
	# holding the element buttons never swings the sword or dodges
	Input.action_press(&"element_hold")
	await _frames(2)
	Input.action_press(&"attack")
	Input.action_press(&"dash")
	await _frames(3)
	_check(hero.state == hero.State.MOVE, "attack and dash are ignored while the hold is down")
	Input.action_release(&"attack")
	Input.action_release(&"dash")
	Input.action_release(&"element_hold")
	await _frames(3)
	magic.cancel()
	await _shot("rock")


func _shapes() -> void:
	# Arc jumps
	await _clear()
	var a := _target(Vector2(40, 0))
	var b := _target(Vector2(70, 10))
	var c := _target(Vector2(90, -20))
	var d := _target(Vector2(110, 10))
	await _cast([E.LIGHTNING, E.LIGHTNING])
	await _frames(10)
	_check(a.hp < 60 and b.hp < 60 and c.hp < 60 and d.hp < 60, "Lightning x2 arcs through four foes")
	await _shot("chain_lightning")
	# Ice fan
	await _clear()
	var mid := _target(Vector2(60, 0))
	await _cast([E.ICE, E.ICE])
	await _frames(30)
	_check(mid.frozen, "Ice x2 shards freeze on hit")
	await _shot("ice_fan")
	# Spray: Fire
	await _clear()
	var f := _target(Vector2(30, 0))
	await _cast([E.FIRE])
	await _frames(20)
	_check(magic.spraying(), "Fire sprays for a moment")
	await _frames(40)
	var st = ST.of(f)
	_check(f.hp < 60 and st.burning > 0.0, "flame spray burns (hp %d)" % f.hp)
	await _shot("fire_spray")
	# Area: Earth x3
	await _clear()
	var ring := [_target(Vector2(30, 0)), _target(Vector2(-30, 0)), _target(Vector2(0, 40)), _target(Vector2(0, -40))]
	await _cast([E.EARTH, E.EARTH, E.EARTH], &"element_area")
	await _frames(20)
	var all_hit := true
	for e in ring:
		all_hit = all_hit and e.hp <= 60 - 10
	_check(all_hit, "Earth x3 around Kiana hits all four foes for 10")
	await _shot("earth_area")


func _reactions() -> void:
	await _clear()
	var foe := _target(Vector2(30, 0))
	var st = ST.of(foe)
	# wet + lightning = double
	var hit = EH.new("W")
	hit.strike(foe, 1, hero)
	_check(st.wet > 0.0, "water makes wet")
	var hp = foe.hp
	await _frames(20)
	EH.new("L").strike(foe, 3, hero)
	_check(hp - foe.hp == 6 and st.wet == 0.0, "lightning on a wet foe deals double and dries it (%d)" % (hp - foe.hp))
	# burning put out by water
	await _frames(40)
	EH.new("F").strike(foe, 1, hero)
	_check(st.burning > 0.0, "fire sets burning")
	await _frames(20)
	EH.new("W").strike(foe, 1, hero)
	_check(st.burning == 0.0, "water puts out burning")
	await _frames(20)
	# frost spray freezes, fire thaws
	await _clear()
	foe = _target(Vector2(30, 0))
	await _cast([E.ICE, E.WATER])
	await _frames(70)
	_check(foe.frozen, "frost spray (wet + chill) freezes")
	await _shot("frozen")
	EH.new("F").strike(foe, 1, hero)
	_check(not foe.frozen and ST.of(foe).burning > 0.0, "fire thaws ice and ignites")
	# chilled slows
	await _clear()
	foe = _target(Vector2(30, 0))
	EH.new("I").strike(foe, 1, hero)
	await _frames(2)
	_check(foe.speed_mult < 1.0 and not foe.frozen, "one chill slows")


func _boss_immunity() -> void:
	await _clear()
	var boss: Node2D = load("res://scenes/enemies/fury/harpy_queen.tscn").instantiate()
	boss.position = START + Vector2(60, 0)
	hero.get_parent().add_child(boss)
	await _frames(5)
	var st = ST.of(boss)
	EH.new("II").strike(boss, 1, hero)
	_check(boss.frozen, "a boss can be frozen")
	await _frames(int(ST.BOSS_FREEZE_TIME * 60) + 10)
	_check(not boss.frozen and st.immune > 4.0, "a boss thaws after 1.2 s and gains 5 s immunity")
	EH.new("II").strike(boss, 1, hero)
	_check(not boss.frozen and st.chilled > 0.0, "an immune boss is chilled, not frozen")
	await _frames(int(ST.FREEZE_IMMUNITY * 60) + 10)
	EH.new("II").strike(boss, 1, hero)
	_check(boss.frozen, "after the immunity it freezes again")
	boss.queue_free()


func _imbue() -> void:
	await _clear()
	var foe := _target(Vector2(22, 0))
	await _cast([E.FIRE, E.EARTH], &"element_imbue")
	_check(magic.imbue_key == "FE" and magic.imbue_left > 7.0, "imbue puts Fire rock on the weapons for 8 s")
	_check(magic.cooldown_left("FE") > 0.0, "imbue starts the combo cooldown")
	Input.action_press(&"attack")
	await _frames(2)
	Input.action_release(&"attack")
	await _frames(20)
	_check(foe.hp <= 60 - 4 and ST.of(foe).burning > 0.0, "an imbued slash deals +2 and burns (hp %d)" % foe.hp)
	await _shot("imbued_slash")
	# imbued Lightning arcs to a second foe close by
	await _clear()
	magic.reset_cooldowns()
	var a := _target(Vector2(22, 0), "res://scenes/enemies/slime.tscn", 80)
	var b := _target(Vector2(46, 0), "res://scenes/enemies/slime.tscn", 80)
	await _cast([E.LIGHTNING], &"element_imbue")
	Input.action_press(&"attack")
	await _frames(2)
	Input.action_release(&"attack")
	await _frames(20)
	_check(a.hp < 80 and b.hp == 78, "an imbued Lightning slash jumps to the next foe (a %d, b %d)" % [a.hp, b.hp])
	magic.cancel()
	magic.imbue_left = 0.0


## Real key and pad events (not only Input.action_press) for the hold, a tap and the release.
func _key(code: Key, down: bool) -> void:
	var ev := InputEventKey.new()
	ev.keycode = code
	ev.physical_keycode = code
	ev.pressed = down
	Input.parse_input_event(ev)


func _pad_button(button: JoyButton, down: bool) -> void:
	var ev := InputEventJoypadButton.new()
	ev.button_index = button
	ev.pressed = down
	Input.parse_input_event(ev)


func _pad_axis(axis: JoyAxis, value: float) -> void:
	var ev := InputEventJoypadMotion.new()
	ev.axis = axis
	ev.axis_value = value
	Input.parse_input_event(ev)


func _real_input() -> void:
	await _clear()
	magic.reset_cooldowns()
	var foe := _target(Vector2(30, 0))
	_key(KEY_F, true)
	await _frames(2)
	_key(KEY_K, true)
	await _frames(2)
	_key(KEY_K, false)
	await _frames(1)
	_check(magic.queue == [E.EARTH], "F held + K key queues Earth")
	_key(KEY_F, false)
	await _frames(40)
	_check(foe.hp < 60, "releasing F throws the rock (hp %d)" % foe.hp)
	# gamepad: RT held, B is Fire, and B must not make her sprint
	magic.reset_cooldowns()
	_pad_axis(JOY_AXIS_TRIGGER_RIGHT, 1.0)
	_pad_axis(JOY_AXIS_LEFT_X, 1.0)
	await _frames(3)
	_pad_button(JOY_BUTTON_B, true)
	await _frames(6)
	_check(magic.queue == [E.FIRE] and not hero.running, "RT + B queues Fire without running (running=%s)" % hero.running)
	_pad_button(JOY_BUTTON_B, false)
	_pad_axis(JOY_AXIS_LEFT_X, 0.0)
	await _frames(1)
	magic.cancel()
	_pad_axis(JOY_AXIS_TRIGGER_RIGHT, 0.0)
	await _frames(4)
	# a dodge cuts a spray short
	magic.reset_cooldowns()
	await _cast([E.FIRE, E.FIRE, E.FIRE])
	await _frames(12)   # past the 6-frame cast pose
	_check(magic.spraying(), "Inferno sprays")
	Input.action_press(&"dash")
	await _frames(2)
	Input.action_release(&"dash")
	await _frames(2)
	_check(not magic.spraying() and hero.state == hero.State.DASH, "dodging cancels the spray")
	await _frames(30)


func _anim() -> String:
	return String(hero.sprite.animation)


## Kiana's casting animations: shown while she stands, never holding her in place.
func _cast_poses() -> void:
	await _clear()
	Input.action_press(&"element_hold")
	await _frames(2)
	_check(_anim().begins_with("cast_raise"), "holding the cast button raises her hand (%s)" % _anim())
	await _frames(15)
	_check(_anim() == "cast_charge_east", "then loops the charge pose (%s)" % _anim())
	Input.action_press(&"element_earth")
	await _frames(2)
	Input.action_release(&"element_earth")
	_check(_anim() == "cast_queue_east", "each element tap plays the queue gesture (%s)" % _anim())
	await _frames(14)
	_check(_anim() == "cast_charge_east", "and goes back to the charge loop (%s)" % _anim())
	var from: Vector2 = hero.position
	Input.action_press(&"move_down")
	await _frames(8)
	_check(_anim().begins_with("walk") and hero.position.y > from.y + 5.0,
			"she still walks while charging (%s, moved %.0f px)" % [_anim(), hero.position.y - from.y])
	Input.action_release(&"move_down")
	await _frames(2)
	hero.facing = Vector2.RIGHT
	Input.action_release(&"element_hold")
	await _frames(2)
	_check(_anim() == "cast_forward_east" and hero.state == hero.State.MOVE,
			"releasing thrusts her hand forward without locking her (%s)" % _anim())
	from = hero.position
	Input.action_press(&"move_left")
	await _frames(4)
	Input.action_release(&"move_left")
	_check(hero.position.x < from.x - 3.0, "she can walk away mid-cast (moved %.0f px)" % (hero.position.x - from.x))
	await _frames(20)
	_check(_anim().begins_with("idle"), "back to idle after the pose (%s)" % _anim())
	# spray: the thrust then a held palm while it channels
	magic.reset_cooldowns()
	hero.facing = Vector2.RIGHT
	await _cast([E.WATER])
	await _frames(14)
	_check(magic.spraying() and _anim().begins_with("cast_hold"), "a spray keeps her palm out (%s)" % _anim())
	magic.stop_spray()
	await _frames(4)
	# area, then a roll cancels the pose
	magic.reset_cooldowns()
	await _cast([E.FIRE], &"element_area")
	_check(_anim().begins_with("cast_area"), "the area cast slams both arms down (%s)" % _anim())
	Input.action_press(&"dash")
	await _frames(2)
	Input.action_release(&"dash")
	_check(hero.state == hero.State.DASH and _anim().begins_with("dash"), "a roll cancels the area pose")
	await _frames(40)
	# imbue: sword, or bow while the bow is equipped
	var item: StringName = gs.equipped_item
	gs.equipped_item = &"bomb"
	magic.reset_cooldowns()
	await _cast([E.ICE], &"element_imbue")
	_check(_anim().begins_with("imbue_sword"), "imbuing runs her hand along the sword (%s)" % _anim())
	await _frames(40)
	gs.equipped_item = &"bow"
	magic.reset_cooldowns()
	await _cast([E.ICE], &"element_imbue")
	_check(_anim().begins_with("imbue_bow"), "with the bow equipped she enchants the bow (%s)" % _anim())
	gs.equipped_item = item
	await _frames(40)
	# Water + Lightning
	magic.add(E.WATER)
	magic.add(E.LIGHTNING)
	await _frames(2)
	_check(_anim().begins_with("self_shock"), "Water + Lightning makes her stagger (%s)" % _anim())
	await _frames(30)
	_check(hero.state == hero.State.MOVE, "the stagger ends with the hurt time")
	# zapped while walking: the stagger still shows
	await _frames(40)
	gs.heal(99)
	Input.action_press(&"element_hold")
	await _frames(2)
	Input.action_press(&"element_water")
	await _frames(2)
	Input.action_release(&"element_water")
	Input.action_press(&"move_down")
	await _frames(4)
	Input.action_press(&"element_lightning")
	await _frames(3)
	Input.action_release(&"element_lightning")
	_check(_anim().begins_with("self_shock"), "the stagger also shows when zapped mid-walk (%s)" % _anim())
	Input.action_release(&"move_down")
	Input.action_release(&"element_hold")
	await _frames(30)
	await _shot("cast_poses")
	magic.imbue_key = ""
	magic.imbue_left = 0.0


func _arena_menu_focus() -> void:
	var menu := get_first_node_in_group(&"pause_menu")
	menu.open()
	await process_frame
	for visit in 2:
		menu._show_page("arena")
		await process_frame
		var f := root.gui_get_focus_owner()
		_check(f != null and is_instance_valid(f) and not f.is_queued_for_deletion() and menu._pages["arena"].is_ancestor_of(f),
				"Arena Tools has focus on visit %d" % (visit + 1))
	# d-pad down walks every Arena Tools button, the foe picker and Spawn included
	var seen := []
	var at: Control = root.gui_get_focus_owner()
	for i in 10:
		seen.append(at.text)
		var nxt := at.find_valid_focus_neighbor(SIDE_BOTTOM)
		if nxt == null or not menu._pages["arena"].is_ancestor_of(nxt):
			break
		at = nxt
	var joined := " | ".join(seen)
	_check(joined.contains("< Slime >") and joined.contains("Spawn it") and joined.contains("Clear the arena"),
			"d-pad down reaches the foe picker and Spawn (%s)" % joined)
	menu._combo_group = 0
	menu._show_page("combos")
	await process_frame
	var g: Control = root.gui_get_focus_owner()
	g.pressed.emit()
	await process_frame
	var f2 := root.gui_get_focus_owner()
	_check(menu._combo_group == 1 and f2 != null and not f2.is_queued_for_deletion() and menu._pages["combos"].is_ancestor_of(f2),
			"combo page button keeps focus after flipping")
	menu.close()
	await _frames(3)
	# practice foes keep the gate shut until they are gone
	var trials := get_first_node_in_group(&"combat_trials")
	var gate := trials.get_node(trials.gate)
	trials.spawn_practice(0)
	await _frames(2)
	_check(not gate.is_open, "the gate shuts while practice foes are out")
	trials.clear_practice()
	await _frames(4)
	_check(gate.is_open, "the gate opens once the arena is clear")
	# Kiana in the doorway: the gate waits for her to step inside
	hero.global_position = gate.global_position + Vector2(0, 10)
	await _frames(2)
	trials.spawn_practice(0)
	await _frames(3)
	_check(gate.is_open, "the gate stays open while Kiana stands in the doorway")
	hero.global_position = gate.global_position + Vector2(0, -30)
	await _frames(3)
	_check(not gate.is_open, "the gate shuts once she is inside")
	# a trial starts on an empty arena
	trials.start_trial(0)
	await _frames(2)
	_check(get_nodes_in_group(&"practice_enemy").is_empty(), "starting a trial clears practice foes")
	for e in get_nodes_in_group(&"trial_enemy"):
		e.queue_free()
	trials.current = -1
	gate.open(true)
	hero.global_position = START
	await _frames(70)
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	trials.current = -1
	await _frames(3)


func _hud_and_tools() -> void:
	await _clear()
	_check(hud._element_hud.visible and not hud._mana_bar.visible and not hud._spell_chip.visible,
			"element queue replaces the mana bar and spell chip")
	magic.add(E.FIRE)
	magic.add(E.WATER)
	await _frames(4)
	await _shot("hud_queue")
	magic.cancel()
	var trials := get_first_node_in_group(&"combat_trials")
	_check(trials.PRACTICE.size() == 19, "19 practice foes and bosses")
	for i in trials.PRACTICE.size():
		var e = trials.spawn_practice(i)
		_check(e != null, "spawns %s" % trials.PRACTICE[i][0])
		await _frames(2)
		trials.clear_practice()
		await _frames(2)
	_check(load("res://scripts/vfx/damage_numbers.gd").enabled, "damage numbers on in the arena")
	var menu := get_first_node_in_group(&"pause_menu")
	menu.open()
	await process_frame
	_check(menu._arena_buttons[0].visible, "pause menu offers Combos in the arena")
	for page in 5:
		menu._combo_group = page
		menu._show_page("combos")
		await process_frame
		await process_frame
		var panel: Control = menu._pages["combos"]
		_check(panel.size.y <= 270 and panel.size.x <= 480, "combo page %d fits the screen (%s)" % [page + 1, panel.size])
		await _shot("pause_combos_%d" % (page + 1))
	menu._show_page("arena")
	await process_frame
	await _shot("pause_arena")
	menu.close()
	await _frames(3)


func _busy_fight() -> void:
	# Busy fight for the web performance check: many foes, all statuses, area casts.
	await _clear()
	EM.no_cooldowns = true
	for i in 10:
		_target(Vector2(-90 + 20 * i, -50 + (i % 2) * 100))
	var t0 := Time.get_ticks_usec()
	for combo in [[E.WATER, E.WATER], [E.LIGHTNING, E.LIGHTNING, E.LIGHTNING], [E.FIRE, E.FIRE, E.FIRE],
			[E.ICE, E.WATER, E.WATER], [E.EARTH, E.EARTH, E.EARTH]]:
		await _cast(combo, &"element_area")
		await _frames(25)
	var avg := float(Time.get_ticks_usec() - t0) / 1000.0 / (5 * 25 + 5 * 12)
	print("ELEMENTS busy fight: %.2f ms per frame (headless)" % avg)
	EM.no_cooldowns = false
	await _shot("busy_fight")


func _run() -> void:
	ES = load("res://scripts/items/element_spells.gd")
	EM = load("res://scripts/player/element_magic.gd")
	ST = load("res://scripts/enemies/element_status.gd")
	EH = load("res://scripts/items/element_hit.gd")
	E = ES.E
	gs = root.get_node("GameState")
	root.get_node("SaveManager").autosave_enabled = false
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(85)
	hero = current_scene.player
	magic = hero.elements
	hud = get_first_node_in_group(&"hud")
	gs.max_health = 20
	gs.heal(99)
	_check(magic.active(), "element magic is on in the training ground")
	_table()
	await _queue_rules()
	await _input_and_cooldown()
	await _shapes()
	await _reactions()
	await _boss_immunity()
	await _imbue()
	await _real_input()
	await _cast_poses()
	await _arena_menu_focus()
	await _hud_and_tools()
	await _busy_fight()
	if not failed:
		print("ELEMENT MAGIC TEST PASS")
	quit(1 if failed else 0)
