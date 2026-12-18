extends SceneTree
## Real casts, swings and arrow releases against stationary targets in the arena.
## Optional renderer argument after -- is a directory for native-size captures.
var gs: Node
var hero: Node2D
var failed := false
var hud: Control
const START := Vector2(188, 144)


func _initialize() -> void:
	_run.call_deferred()


func _frames(count: int) -> void:
	for i in count:
		await physics_frame


func _check(ok: bool, label: String) -> void:
	print("INFUSION ", "ok " if ok else "FAIL ", label)
	failed = failed or not ok


func _shot(label: String) -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(args[0].path_join(label + ".png"))


func _target(offset: Vector2) -> Node2D:
	var foe: Node2D = load("res://scenes/enemies/slime.tscn").instantiate()
	foe.position = START + offset
	hero.get_parent().add_child(foe)
	foe.hp = 24
	foe.knockback_resist = 1.0
	foe.hop_speed = 0.0
	foe.pounce_range = 0.0
	return foe


func _press(action: StringName) -> void:
	_check(hero.state == hero.State.MOVE, "ready for %s (state %d)" % [action, hero.state])
	Input.action_press(action)
	await _frames(2)
	Input.action_release(action)
	await _frames(1)


func _clear() -> void:
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(42)
	hero.position = START


func _cast(index: int) -> void:
	gs.equipped_spell = index
	hero.facing = Vector2.UP
	hero.facing4 = Vector2.UP
	await _press(&"magic")
	_check(hero.magic.infusion == index and hero.magic.infusion_left > 4.9, "cast %d starts five seconds" % index)
	await _frames(24)
	hero.facing = Vector2.RIGHT
	hero.facing4 = Vector2.RIGHT
	_check(hud._infusion_chip.visible, "meter visible")


func _run() -> void:
	# Guardian magic is tested in the arena with the training-ground element magic switched off.
	load("res://scripts/player/element_magic.gd").disabled = true
	gs = root.get_node("GameState")
	root.get_node("SaveManager").autosave_enabled = false
	gs.reset_run()
	gs.spawn_area = "res://scenes/levels/training_ground.tscn"
	gs.spawn_point = &"start"
	gs.give_item(&"bow")
	gs.give_item(&"arrows", 12)
	gs.equip_item(&"bow")
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(85)
	hero = current_scene.player
	hud = get_first_node_in_group(&"hud")
	hero.position = START
	_check(hero.magic.infusion == -1 and not hud._infusion_chip.visible, "uninfused start")
	gs.health = 1
	await _cast(0)
	var foe := _target(Vector2(24, 0))
	await _press(&"attack")
	await _frames(11)
	await _shot("verdant_sword")
	_check(gs.health == 4 and foe.hp < 24, "Bloom plus one half heart on contact")
	await _frames(25)
	await _press(&"attack")
	await _frames(20)
	_check(gs.health == 4 and foe.hp <= 20, "healing limited to once per cast")
	await _clear()
	foe = _target(Vector2(86, 0))
	await _press(&"use_item")
	await _frames(35)
	_check(foe.thorn_left > 0 and foe.hp == 21, "thorn arrow pins and adds one damage")
	await _frames(12)
	await _shot("verdant_bow")
	await _clear()
	await _cast(1)
	foe = _target(Vector2(24, 0))
	await _press(&"attack")
	await _frames(10)
	_check(not hero.magic.breathing() and foe.burn_left > 0, "sword cancels breath and ignites")
	await _shot("fire_sword")
	await _frames(18)
	await _shot("burn")
	await _frames(28)
	_check(foe.hp == 21 and foe.burn_left == 0, "one delayed burn tick")
	await _clear()
	await _cast(1)
	foe = _target(Vector2(94, 0))
	var other := _target(Vector2(102, 30))
	var far := _target(Vector2(116, -56))
	await _press(&"use_item")
	await _frames(21)
	await _shot("fire_flight")
	await _frames(21)
	_check(not hero.magic.breathing() and foe.hp == 21 and other.hp == 22 and far.hp == 24,
			"explosive arrow hits once and respects splash range")
	await _frames(6)
	await _shot("fire_bow")
	await _clear()
	await _cast(2)
	foe = _target(Vector2(24, 0))
	await _press(&"attack")
	await _frames(14)
	_check(foe.chill_left > 0 and not foe.frozen, "first cut chills")
	await _frames(22)
	await _press(&"attack")
	await _frames(13)
	_check(foe.frozen, "second cut freezes")
	await _shot("ice_sword")
	await _clear()
	foe = _target(Vector2(98, 0))
	await _press(&"use_item")
	await _frames(43)
	_check(foe.frozen and foe.bound_left > 1.5, "ice arrow freezes immediately (hp %d, ammo %d)" % [foe.hp, gs.item_count(&"arrows")])
	await _shot("ice_bow")
	await _clear()
	await _cast(3)
	foe = _target(Vector2(86, 0))
	await _press(&"attack")
	await _frames(15)
	await _shot("radiance_sword")
	await _frames(22)
	_check(foe.hp == 22 and gs.health < gs.max_health, "radiant first swing sends a wave below full health")
	await _clear()
	foe = _target(Vector2(90, 0))
	other = _target(Vector2(108, -55))
	far = _target(Vector2(132, 60))
	var ammo: int = gs.item_count(&"arrows")
	await _press(&"use_item")
	await _frames(39)
	await _shot("radiance_bow")
	await _frames(28)
	_check(foe.hp == 22 and other.hp == 22 and far.hp == 24 and gs.item_count(&"arrows") == ammo - 1,
			"one ricochet hits only the nearest additional target for one arrow")
	await _clear()
	Input.action_press(&"magic")
	await _frames(19)
	Input.action_press(&"move_down")
	await _frames(4)
	Input.action_release(&"move_down")
	Input.action_release(&"magic")
	await _frames(3)
	_check(gs.equipped_spell == 2 and hero.magic.infusion == 3, "wheel selection does not recast")
	await _shot("switch")
	gs.mana = 0.0
	var left: float = hero.magic.infusion_left
	await _press(&"magic")
	_check(hero.magic.infusion == 3 and hero.magic.infusion_left < left, "insufficient mana cannot refresh or replace")
	gs.restore_mana()
	await _cast(2)
	left = hero.magic.infusion_left
	paused = true
	await _frames(25)
	paused = false
	_check(is_equal_approx(left, hero.magic.infusion_left), "pause suspends timer")
	await _frames(256)
	foe = _target(Vector2(110, 0))
	await _press(&"use_item")
	await _frames(48)
	_check(hero.magic.infusion == -1 and not hud._infusion_chip.visible and foe.frozen,
			"in-flight arrow keeps ice after meter expires")
	await _clear()
	foe = _target(Vector2(90, 0))
	await _press(&"use_item")
	await _frames(40)
	_check(foe.hp == 22 and not foe.frozen, "ordinary arrows after expiry")
	await _clear()
	gs.restore_mana()
	gs.health = 1
	await _cast(0)
	foe = _target(Vector2(24, 0))
	foe._freeze(0.45)
	await _press(&"attack")
	await _frames(18)
	_check(foe.hp == 20 and not foe.frozen and gs.health == 4, "shattering also heals")
	await _clear()
	await _cast(1)
	foe = _target(Vector2(24, 0))
	await _press(&"attack")
	await _frames(17)
	_check(foe.burn_left > 0.0, "burn pending")
	foe.hurtbox.set_invulnerable(0.5)
	await _frames(27)
	_check(foe.hp == 22 and foe.burn_left > 0.0, "burn waits for damage immunity")
	await _frames(12)
	_check(foe.hp == 21 and foe.burn_left == 0.0, "pending damage lands once")
	await _clear()
	Input.action_press("attack")
	await _frames(80)
	foe = _target(Vector2(-18, 0))
	Input.action_release("attack")
	await _frames(16)
	_check(foe.hp == 20 and foe.burn_left > 0.0, "charged spin also ignites")
	await _shot("spin")
	foe.reset_enemy()
	_check(foe.burn_left == 0 and foe._ember == null, "room reset clears fire")
	await _clear()
	gs.equipped_spell = 2
	await _press(&"attack")
	await _frames(17)
	Input.action_press("attack")
	await _frames(2)
	Input.action_release("attack")
	for i in 32:
		if hero.spell_link_open():
			break
		await _frames(1)
	var links: int = hero.magic.links
	Input.action_press("magic")
	await _frames(2)
	Input.action_release("magic")
	_check(hero.magic.links == links + 1 and hero.magic.infusion == 2, "linked cast replaces infusion")
	await _frames(120)
	var shell: Node2D = load("res://scenes/enemies/scarab.tscn").instantiate()
	shell.walk_speed = 0
	shell.sight = 0
	shell.position = START + Vector2(70, 0)
	hero.get_parent().add_child(shell)
	var eye: Node2D = load("res://scenes/props/eye_target.tscn").instantiate()
	eye.flag = &"infusion_test_direct"
	eye.position = START + Vector2(112, 0)
	hero.get_parent().add_child(eye)
	await _press(&"use_item")
	await _frames(42)
	_check(shell.hp == shell.max_hp and not shell.frozen and not eye.triggered,
			"armour blocks infused arrow and protects switch behind it")
	shell.queue_free()
	await _frames(4)
	await _press(&"use_item")
	await _frames(50)
	_check(eye.triggered, "a direct infused shot still opens an eye")
	eye.queue_free()
	await _clear()
	await _cast(3)
	foe = _target(Vector2(70, 0))
	other = _target(Vector2(70, -68))
	eye = load("res://scenes/props/eye_target.tscn").instantiate()
	eye.flag = &"infusion_test_bounce"
	eye.position = START + Vector2(70, -29)
	hero.get_parent().add_child(eye)
	_check(not eye.triggered, "obstructing eye starts open")
	await _press(&"use_item")
	await _frames(65)
	_check(foe.hp == 22 and other.hp == 24 and not eye.triggered,
			"a ricochet cannot shoot through a switch or activate it")
	if not failed:
		print("INFUSION TEST PASS")
	quit(1 if failed else 0)
