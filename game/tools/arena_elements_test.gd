extends SceneTree
## Exercise contacts and support through live Arena nodes. Never boot a world map.
var failures: Array[String] = []


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	print(("ok   " if ok else "FAIL ") + label)
	if not ok:
		failures.append(label)


func _wait(n: int) -> void:
	for i in n:
		await physics_frame


func _key(k: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = k
	event.keycode = k
	event.pressed = down
	Input.parse_input_event(event)
	await _wait(3)


func _run() -> void:
	if not load("res://scripts/systems/game_mode.gd").is_arena():
		quit(1)
		return
	change_scene_to_file(ProjectSettings.get_setting("application/run/main_scene"))
	var main: Node
	for i in 240:
		await physics_frame
		main = get_first_node_in_group(&"main")
		if main and main.player and not main._busy:
			break
	await _wait(5)
	var hero: Node2D = main.player
	var support: Node = hero.elements.support
	var gs := root.get_node("GameState")
	var Status: GDScript = load("res://scripts/enemies/element_status.gd")
	var Hit: GDScript = load("res://scripts/items/element_hit.gd")
	var Spells: GDScript = load("res://scripts/items/element_spells.gd")
	_check(Spells.all_keys().size() == 38 and Spells.ARSENAL.size() == 38, "38 legal recipes")
	for combo in Spells.all_keys():
		_check(Spells.ARSENAL.has(combo) and Spells.forward_damage(combo) > 0 and Spells.area_damage(combo) > 0 and Spells.cooldown(combo) > 0, "Arena budgets " + combo)
	gs.health = gs.max_health - 2
	await _key(KEY_SPACE, true)
	for k in [KEY_J, KEY_U, KEY_U]:
		await _key(k, true)
		await _key(k, false)
	await _key(KEY_SPACE, false)
	_check(support.timers.W > 0.0 and gs.health == gs.max_health - 1, "double Area selects self and restores half a heart")
	await _wait(95)
	_check(gs.health == gs.max_health, "regeneration restores the next half")
	support.cast_buff("L")
	_check(support.speed_scale() > 1, "haste")
	support.cast_buff("E")
	var contact: Node = load("res://scripts/core/hitbox.gd").new()
	contact.source = hero
	contact.damage = 2
	_check(support.absorb(contact) and not support.absorb(contact), "single stone charge")
	contact.set_meta(&"queue_shock", true)
	_check(support.absorb(contact) and not support.absorb(contact), "cleanse prevents one self-shock")
	contact.free()
	for combo in Spells.all_keys():
		support.clear()
		support.cast_buff(combo)
		var matches := true
		for letter in Spells.LETTERS:
			if combo.contains(letter) != (support.timers[letter] > 0):
				matches = false
		_check(matches, "self cast " + combo)
	support.clear()
	var foe: Node2D = load("res://scenes/enemies/slime.tscn").instantiate()
	hero.get_parent().add_child(foe)
	foe.global_position = hero.global_position + Vector2.RIGHT * 45
	foe.hp = 500
	foe.set_physics_process(false)
	var status: Node = Status.of(foe)
	_check(status.profile == "conductive", "slime profile")
	for row in [
		["W","L","Electrocution"], ["W","I","Flash Freeze"],
		["II","E","Shatter"], ["II","F","Thermal Shock"],
		["F","W","Steam Burst"], ["F","L","Plasma Burst"],
		["F","F","Combustion"], ["W","E","Mud"],
		["E","E","Armor Break"], ["L","W","Conductive Surge"]
	]:
		foe.reset_enemy()
		foe.hp = 500
		await _wait(2)
		status = Status.of(foe)
		status.apply_lab(row[0], hero)
		var hit: RefCounted = Hit.new(row[1], true)
		hit.heavy = true
		hit.strike(foe, 2, hero)
		_check(status.reaction == row[2], row[2])
		var secondary: RefCounted = Hit.new("F")
		secondary.secondary = true
		secondary.strike(foe, 1, hero)
		_check(status.reaction == row[2], "no recursive reaction")
	_check(support.metrics.reactions == 10, "one reaction per primary")
	foe.reset_enemy()
	foe.hp = 500
	await _wait(2)
	status = Status.of(foe)
	Hit.new("F").strike(foe, 2, hero)
	await _wait(68)
	_check(status.burning > 0 and support.metrics.dot == 1, "one burn tick after one second")
	await _wait(125)
	_check(status.burning == 0 and status.heat == 0, "burn and heat expire")
	_check(support.metrics.dot == 3, "three ticks including expiry")
	status.soak(6.0)
	Hit.new("I", true).strike(foe, 1, hero)
	_check(foe.frozen, "flash freeze")
	Hit.new("E", true).strike(foe, 1, hero)
	_check(not foe.frozen and status.reaction == "Shatter", "immediate weapon swap shatters")
	status.chill(2)
	_check(not foe.frozen and status.immune > 0, "hard control cannot loop")
	status.set_profile("armored")
	_check(status.armor > 0, "armor profile")
	await _wait(56)
	var heavy: RefCounted = Hit.new("E", true)
	heavy.heavy = true
	heavy.strike(foe, 2, hero)
	_check(status.armor == 0 and status.fractured > 0.0, "heavy Earth fractures armor")
	foe.queue_free()
	await _wait(10)
	if failures.is_empty():
		print("ARENA ELEMENTS TEST PASS")
	else:
		print("ARENA ELEMENTS TEST FAIL " + ", ".join(failures))
	quit(0 if failures.is_empty() else 1)
