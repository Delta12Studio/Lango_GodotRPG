extends SceneTree
## Arena-only mode (scripts/systems/arena_mode.gd), played through real key and pad events:
## direct start, full loadout, no way out, no world UI, the five-tab menu, encounters, restart,
## death, saves and their isolation, and the other modes staying available.
##   KIANA_MODE=arena xvfb-run godot --path game --fixed-fps 60 --script res://tools/arena_mode_test.gd -- /tmp/arena
## Prints "ARENA MODE TEST PASS" / "ARENA MODE TEST FAIL: ...".

const ARENA := "res://scenes/levels/training_ground.tscn"
const TAB := {"Character": 0, "Enemies": 1, "Magic": 2, "Animation": 3, "Diagnostics": 4}
var out_dir := ""
var _fails: Array[String] = []
var gs: Node
var sm: Node
var main: Node
## Loaded at run time: autoloads are not registered yet when this script compiles.
var Mode: GDScript
var Arena: GDScript
var Diagnostics: GDScript
var Foe: GDScript


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
		DirAccess.make_dir_recursive_absolute(out_dir)
	_run.call_deferred()


func _check(ok: bool, what: String) -> bool:
	print(("  ok   " if ok else "  FAIL ") + what)
	if not ok:
		_fails.append(what)
	return ok


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _shot(label: String) -> void:
	if out_dir == "" or DisplayServer.get_name() == "headless":
		return
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out_dir.path_join(label + ".png"))


func _key(code: Key, frames := 4) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.pressed = down
		Input.parse_input_event(e)
		await _frames(frames)


func _pad(button: JoyButton, frames := 4) -> void:
	for down in [true, false]:
		var e := InputEventJoypadButton.new()
		e.button_index = button
		e.pressed = down
		Input.parse_input_event(e)
		await _frames(frames)


func _hero() -> Node2D:
	return main.player


func _trials() -> Node:
	return get_first_node_in_group(&"combat_trials")


func _menu() -> Node:
	return get_first_node_in_group(&"pause_menu")


func _foes() -> Array:
	return get_nodes_in_group(&"enemies").filter(func(e): return not e.is_queued_for_deletion())


func _focus() -> Control:
	return root.gui_get_focus_owner()


## Waits for a new Kiana (a restart always makes one). Returns the frames it took, or -1.
func _wait_restart(old: Variant, limit := 240) -> int:
	for i in limit:
		if main.player != null and main.player != old and not main._busy:
			await _frames(2)
			return i
		await physics_frame
	return -1


## Opens the Arena menu with the pad, goes to a tab with RB and to a row with the D-pad.
func _row(tab: String, label: String) -> Button:
	var menu := _menu()
	if not menu.is_open():
		await _pad(JOY_BUTTON_BACK)
	elif menu._current_page != "arena":
		menu._show_page("arena")
	for i in 5:
		if menu.arena_menu.tab == TAB[tab]:
			break
		await _pad(JOY_BUTTON_RIGHT_SHOULDER, 2)
	for i in 14:
		var f := _focus()
		if f is Button and f.text == label:
			return f
		await _pad(JOY_BUTTON_DPAD_DOWN, 2)
	_check(false, "%s has a row '%s'" % [tab, label])
	return null


func _use(tab: String, label: String) -> void:
	if await _row(tab, label):
		await _pad(JOY_BUTTON_A)


## Changes a value row with the D-pad until it reads `value`.
func _choose(tab: String, label: String, value: String) -> void:
	var row := await _row(tab, label)
	if row == null:
		return
	for i in 45:
		if row.value_text() == "< %s >" % value:
			return
		await _pad(JOY_BUTTON_DPAD_RIGHT, 1)
	_check(false, "%s / %s can be set to %s" % [tab, label, value])


func _close() -> void:
	if _menu().is_open():
		await _pad(JOY_BUTTON_START)
	await _frames(3)


func _run() -> void:
	gs = root.get_node("GameState")
	sm = root.get_node("SaveManager")
	Mode = load("res://scripts/systems/game_mode.gd")
	Arena = load("res://scripts/systems/arena_mode.gd")
	Diagnostics = load("res://scenes/ui/arena_diagnostics.gd")
	Foe = load("res://scripts/enemies/enemy.gd")
	_check(Mode.is_arena(), "arena mode is on (KIANA_MODE=arena)")
	await _start()
	await _loadout()
	await _no_way_out()
	await _menus()
	await _character()
	await _encounters()
	await _death_and_restart()
	await _menu_during_a_fall()
	await _lab_and_tools()
	await _magic_tab()
	await _diagnostics()
	await _saves()
	await _other_modes()
	if _fails.is_empty():
		print("ARENA MODE TEST PASS")
	else:
		print("ARENA MODE TEST FAIL: " + "; ".join(_fails))
	quit(0 if _fails.is_empty() else 1)


func _start() -> void:
	# The real first scene, as a player starts the game.
	change_scene_to_file(ProjectSettings.get_setting("application/run/main_scene"))
	for i in 240:
		main = get_first_node_in_group(&"main")
		if main and main.player and not main._busy:
			break
		await physics_frame
	if not _check(main != null and main.area != null and main.area.scene_file_path == ARENA, "starts in the arena, no menu in between"):
		quit(1)
	await _frames(20)
	await _shot("01_start")
	# Nothing of the world is in memory.
	var world: Array[String] = []
	for dir in ["res://scenes/levels", "res://scenes/npcs", "res://assets/ui/map"]:
		for file in DirAccess.get_files_at(dir):
			var path: String = dir.path_join(file.trim_suffix(".import").trim_suffix(".remap"))
			if path != ARENA and ResourceLoader.has_cached(path):
				world.append(path)
	for path in ["res://scenes/ui/title_screen.tscn", "res://scenes/ui/dialogue.tscn", "res://scenes/ui/shop.tscn",
			"res://scenes/ui/world_map.tscn", "res://scenes/vfx/weather.tscn", "res://scenes/vfx/day_night.tscn"]:
		if ResourceLoader.has_cached(path):
			world.append(path)
	_check(world.is_empty(), "no other level, NPC, map or world screen is loaded %s" % [world])


func _loadout() -> void:
	var loadout: Array = load("res://scripts/systems/sandbox.gd").LOADOUT
	_check(loadout.all(func(id): return gs.has_item(id)), "every weapon, item and upgrade")
	var warm: Array = load("res://scripts/systems/arena_mode.gd").FIRST_HITS.filter(func(id): return not VfxParticles.has_preset(id))
	_check(warm.all(func(id): return SheetFrames._cache.has(id)) and not main.fade.visible,
			"common combat effects are loaded before play, and the clear fade is not drawn")
	_check(gs.health == 16 and gs.max_health == 16 and gs.item_count(&"arrows") == 50, "full hearts and arrows")
	_check(gs.quests.is_empty(), "no quests")


func _no_way_out() -> void:
	_check(main.area.find_children("*", "Area2D", true, false).filter(func(n): return "target_area" in n).is_empty(), "no exit")
	for x in [220, 232, 244]:
		_hero().global_position = Vector2(x, 226)
		Input.action_press(&"move_down")
		await _frames(70)
		Input.action_release(&"move_down")
		_check(_hero().global_position.y < 246.0, "the gate is solid (x %d, stopped at %d)" % [x, _hero().global_position.y])
	var old := _hero()
	main.change_area("res://scenes/levels/village.tscn", &"start")
	await _frames(40)
	_check(main.area.scene_file_path == ARENA and _hero() == old, "asking for Willowbrook gives the arena")
	# The board and the tablet would open dialogue: they open menu pages instead.
	for spot in [[Vector2(272, 238), "arena"], [Vector2(192, 238), "controls"]]:
		_hero().global_position = spot[0]
		_hero().facing4 = Vector2.UP
		_hero().facing = Vector2.UP
		await _frames(4)
		await _pad(JOY_BUTTON_Y)
		_check(_menu().is_open() and _menu()._current_page == spot[1], "interact opens the %s page" % spot[1])
		_check(_menu()._pages[spot[1]].size.y <= 266, "%s page fits (%s)" % [spot[1], _menu()._pages[spot[1]].size])
		await _shot("02_page_" + spot[1])
		await _close()
	root.get_node("DialogueManager").start("mira")
	root.get_node("DialogueManager").say(["Hello"])
	await _frames(3)
	_check(not paused and not root.get_node("DialogueManager").is_active(), "dialogue cannot start or pause the game")


func _menus() -> void:
	_menu().arena_menu.tab = 0   # the board left it on Enemies
	await _key(KEY_ESCAPE)
	var menu := _menu()
	var texts := []
	for b in menu._pages["main"].find_children("*", "Button", true, false):
		texts.append(b.text)
	_check(menu.is_open() and paused, "Esc pauses")
	_check("Restart Encounter" in texts and "Arena Menu" in texts, "arena entries %s" % [texts])
	for gone in ["Quests", "Collection", "Travel", "To Town", "Title Screen"]:
		_check(gone not in texts, "no '%s'" % gone)
	await _shot("03_pause")
	await _key(KEY_ESCAPE)
	_check(not menu.is_open() and not paused, "Esc resumes")
	await _key(KEY_M)
	_check(menu.is_open() and menu._current_page == "arena", "M opens the Arena menu")
	await _key(KEY_M)
	_check(not menu.is_open(), "M closes it")
	await _pad(JOY_BUTTON_BACK)
	_check(menu.is_open() and menu._current_page == "arena", "pad Back opens it")
	for tab in 5:
		_check(menu.arena_menu.tab == tab, "RB reaches tab %d" % tab)
		var page: Control = menu._pages["arena"]
		_check(page.size.x <= 480 and page.size.y <= 266, "tab %d fits the screen (%s)" % [tab, page.size])
		var rows: Array = menu.arena_menu.rows
		for i in rows.size():   # the whole list, and round again
			_check(_focus() == rows[i], "tab %d row %d has the focus" % [tab, i])
			await _pad(JOY_BUTTON_DPAD_DOWN, 1)
		_check(_focus() == rows[0], "tab %d wraps" % tab)
		await _shot("04_tab_%d" % tab)
		await _pad(JOY_BUTTON_RIGHT_SHOULDER, 2)
	_check(menu.arena_menu.tab == 0, "and round to the first tab")
	await _pad(JOY_BUTTON_LEFT_SHOULDER, 2)
	_check(menu.arena_menu.tab == 4, "LB goes back")
	await _key(KEY_PAGEDOWN)
	_check(menu.arena_menu.tab == 0, "Page Down changes tab")
	for page in [["Spell Laboratory", "lab"], ["All 38 combos: pick one to cast", "combos"]]:
		await _use("Magic", page[0])
		_check(menu._current_page == page[1], "opens " + page[1])
		await _shot("05_" + page[1])
		await _pad(JOY_BUTTON_B)
		_check(menu._current_page == "arena" and menu.arena_menu.tab == 2, "B returns to the same tab")
	await _pad(JOY_BUTTON_B)
	_check(menu._current_page == "main", "B goes back a level")
	await _pad(JOY_BUTTON_B)
	_check(not menu.is_open(), "B closes the menu")
	await _frames(10)
	_check(_hero().state == _hero().State.MOVE, "closing it does not dodge")


func _character() -> void:
	gs.damage(5)
	gs.consume_item(&"arrows", 9)
	await _use("Character", "Restore health and resources")
	_check(gs.health == gs.max_health and gs.item_count(&"arrows") == 50, "restore")
	await _choose("Character", "Invincible", "On")
	gs.damage(3)
	_check(gs.health == gs.max_health, "invincible")
	await _choose("Character", "Invincible", "Off")
	await _choose("Character", "Infinite ammunition", "On")
	_check(gs.consume_item(&"arrows", 3) and gs.item_count(&"arrows") == 50, "infinite arrows")
	await _choose("Character", "Infinite ammunition", "Off")
	_check(gs.consume_item(&"arrows", 3) and gs.item_count(&"arrows") == 47, "arrows count again")
	for weapon in [["Bombs", &"bomb"], ["Sunhook", &"hook"], ["Starwood Bow", &"bow"]]:
		await _choose("Character", "Item button weapon", weapon[0])
		_check(gs.equipped_item == weapon[1], "equips " + weapon[0])
	await _choose("Character", "Damage taken", "200%")
	gs.damage(2)
	_check(gs.health == gs.max_health - 4, "damage taken doubles")
	await _choose("Character", "Damage taken", "100%")
	await _choose("Character", "Maximum hearts", "3")
	_check(gs.max_health == 6 and gs.health == 6, "three hearts")
	await _choose("Character", "Maximum hearts", "8")
	await _choose("Character", "Leaf Shield", "Off")
	_check(not gs.has_item(&"shield"), "shield off")
	await _choose("Character", "Leaf Shield", "On")
	await _choose("Character", "Big Quiver", "Off")
	_check(gs.max_count(&"arrows") == 30, "small quiver")
	await _choose("Character", "Big Quiver", "On")
	await _use("Character", "Restore health and resources")
	await _close()


func _hit(foe: Node, damage := 2) -> void:
	var hit: Area2D = load("res://scripts/core/hitbox.gd").new()
	hit.damage = damage
	hit.source = _hero()
	foe._on_hurt(hit)
	hit.free()


func _encounters() -> void:
	var t := _trials()
	for size in ["1", "5", "10", "20"]:
		await _choose("Enemies", "How many", size)
		await _use("Enemies", "Spawn this enemy" if size in ["1", "10"] else "Spawn a mixed group")
		await _frames(3)
		_check(_foes().size() == int(size) and not paused, "%s enemies spawned (%d)" % [size, _foes().size()])
		if size == "20":
			await _shot("06_twenty")
		await _use("Enemies", "Remove all enemies")
		await _close()
		_check(_foes().is_empty(), "and removed")
	# Every kind of foe, bosses included, spawns, takes a hit and leaves nothing behind.
	t.infinite_player = true
	for i in t.PRACTICE.size():
		var foe: Node = t.spawn_practice(i, Vector2(240, 110))
		await _frames(4)
		_check(is_instance_valid(foe) and foe.is_inside_tree(), "spawns " + t.PRACTICE[i][0])
		_hit(foe)
		await _frames(20)
		_menu().arena_menu.remove_enemies()
		await _frames(3)
		_check(_foes().is_empty() and not is_instance_valid(t._bar), "cleans up " + t.PRACTICE[i][0])
	await _placement()
	t = _trials()
	t.infinite_player = true
	# Freeze: nobody moves or attacks for three seconds, but hits still count.
	await _choose("Enemies", "How many", "5")
	await _use("Enemies", "Spawn a mixed group")
	await _frames(90)   # let some of them start an attack first
	await _choose("Enemies", "Freeze enemy AI", "On")
	await _close()
	await _frames(20)
	var before := _foes().map(func(e): return e.position)
	var struck := false
	for i in 180:
		await physics_frame
		struck = struck or _foes().any(func(e): return e.contact.active)
	_check(_foes().map(func(e): return e.position) == before and not struck, "frozen enemies hold still")
	var target: Node = _foes()[1]
	var hp: int = target.hp
	_hit(target)
	_check(target.hp < hp or not is_instance_valid(target), "frozen enemies still take damage")
	await _choose("Enemies", "Freeze enemy AI", "Off")
	await _close()
	await _frames(120)
	_check(_foes().map(func(e): return e.position) != before, "and move again")
	await _choose("Enemies", "Infinite enemy health", "On")
	target = _foes()[-1]
	hp = target.hp
	_hit(target, 50)
	_check(target.hp == hp, "infinite enemy health")
	await _choose("Enemies", "Infinite enemy health", "Off")
	await _choose("Character", "Damage dealt", "25%")
	await _use("Enemies", "Remove all enemies")
	await _close()
	var boar: Node = t.spawn_practice(3)
	await _frames(2)
	_hit(boar, 4)
	_check(boar.hp == boar.max_hp - 1, "damage dealt scales (%d of %d)" % [boar.hp, boar.max_hp])
	await _choose("Character", "Damage dealt", "100%")
	# A set encounter: starts, can be dropped for another, and wins without a reward or dialogue.
	await _choose("Enemies", "Encounter", "The Pack")
	await _use("Enemies", "Start this encounter")
	await _frames(100)
	_check(t.is_running() and _foes().size() == 3, "The Pack runs (%d wolves)" % _foes().size())
	await _choose("Enemies", "Encounter", "Footwork")
	await _use("Enemies", "Start this encounter")
	await _frames(100)
	_check(t.current == 0 and _foes().size() == 3 and not _foes()[0].name.begins_with("Wolf"), "swapped for Footwork")
	for foe in _foes():
		_hit(foe, 50)
	await _frames(120)
	_check(not t.is_running() and not paused, "Footwork won")
	_check(main.area.get_node("Entities").get_children().filter(func(n): return "piece_id" in n).is_empty(), "no heart piece reward")
	t.infinite_player = false


## Nothing appears on Kiana, on another foe or in a wall; bosses come alone.
func _placement() -> void:
	var t := _trials()
	var floor_ := Rect2(t.to_global(t.floor_rect.position), t.floor_rect.size)
	for i in 9:   # more than there are preferred places, with Kiana standing on the first
		_hero().global_position = t.to_global(t.spawn_points[0])
		t.spawn_practice(0)
	_check(_apart(34.0) and _nearest() >= 70.0, "single spawns keep their distance (%d px from Kiana)" % _nearest())
	var old := _hero()
	main.restart_arena()
	await _wait_restart(old)
	t = _trials()
	t.infinite_player = true
	_check(_foes().size() == 9 and _apart(20.0) and _nearest() >= 38.0, "and after a restart")
	_menu().arena_menu.remove_enemies()
	await _frames(3)
	var bosses: Array = range(t.PRACTICE.size()).filter(func(i): return t.PRACTICE[i][0].ends_with("(boss)"))
	for i in bosses:   # each menu spawn replaces the boss before it
		_menu().arena_menu.foe = i
		_menu().arena_menu.group = 0
		_menu().arena_menu._spawn(false, false)
		await _frames(3)
		_check(_foes().size() == 1 and is_instance_valid(t._bar), "%s comes alone" % t.PRACTICE[i][0])
		var boss: Node2D = _foes()[0]
		if not boss.has_method(&"summon"):
			continue
		for corner in [floor_.position + Vector2(24, 30), floor_.end - Vector2(24, 24)]:
			boss.global_position = corner
			await _frames(2)
			boss._minions.clear()
			boss.summon("res://scenes/enemies/slime.tscn", 4, 60.0, 4)
			_check(boss._minions.size() == 4 and boss._minions.all(func(m): return floor_.has_point(m.global_position)),
					"its summons stay in the arena")
	_menu().arena_menu.remove_enemies()
	await _frames(3)
	Foe.freeze_ai(self, true)
	var ghost: int = range(t.PRACTICE.size()).filter(func(i): return t.PRACTICE[i][0] == "Ghost Girl")[0]
	var girl: Node = t.spawn_practice(ghost)
	await _frames(5)
	_check(girl.hurtbox.monitoring, "a frozen Ghost Girl can be hit")
	Foe.freeze_ai(self, false)
	_menu().arena_menu.remove_enemies()
	await _frames(3)


func _nearest() -> float:
	return _foes().map(func(e): return e.global_position.distance_to(_hero().global_position)).min()


func _apart(least: float) -> bool:
	var foes := _foes()
	for i in foes.size():
		for j in i:
			if foes[i].global_position.distance_to(foes[j].global_position) < least:
				return false
	return true


func _death_and_restart() -> void:
	var t := _trials()
	await _use("Enemies", "Remove all enemies")
	await _choose("Enemies", "Enemy", "Wolf")
	await _choose("Enemies", "How many", "5")
	await _use("Enemies", "Spawn this enemy")
	await _frames(5)
	t.show_counts = true
	t.shake_scale = 0.5
	var old := _hero()
	gs.damage(99)
	_check(old.state == old.State.DEAD, "Kiana falls")
	var took := await _wait_restart(old)
	_check(took >= 0 and took <= 90, "back on her feet in %d frames" % took)
	_check(main.area.scene_file_path == ARENA and gs.health == gs.max_health and not paused, "in the arena at full health")
	_check(_foes().size() == 5 and _foes().all(func(e): return e.scene_file_path.ends_with("wolf.tscn")), "the same five wolves are back")
	_check(_trials().show_counts and _trials().shake_scale == 0.5, "tool settings survive")
	_trials().show_counts = false
	_trials().shake_scale = 1.0
	# By key, by menu, and straight after a fall.
	for how in ["R", "menu", "falling"]:
		old = _hero()
		match how:
			"R": await _key(KEY_R)
			"menu":
				await _pad(JOY_BUTTON_START)
				await _pad(JOY_BUTTON_DPAD_DOWN)
				await _pad(JOY_BUTTON_A)
			"falling":
				gs.damage(99)
				await _frames(10)
				await _key(KEY_R)
		took = await _wait_restart(old)
		_check(took >= 0 and took <= 30, "restart by %s in %d frames" % [how, took])
		_check(_foes().size() == 5, "with the encounter")
		var now := _hero()
		await _frames(60)
		_check(_hero() == now, "and only once")
	# Many restarts in the middle of a fight leave nothing behind.
	await _frames(30)
	var nodes := Performance.get_monitor(Performance.OBJECT_NODE_COUNT)
	var orphans := Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)
	for i in 15:
		old = _hero()
		_hero().elements.queue.assign([0, 3, 0])
		_hero().elements.reset_cooldowns()
		_hero().elements.release(i % 3)
		await _frames(12)
		main.restart_arena()
		await _wait_restart(old)
	await _frames(90)
	var grown := Performance.get_monitor(Performance.OBJECT_NODE_COUNT) - nodes
	_check(absf(grown) < 60, "15 restarts: %+d nodes" % grown)
	_check(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT) <= orphans, "no orphan nodes")
	_check(get_nodes_in_group(&"player").size() == 1 and get_nodes_in_group(&"combat_trials").size() == 1, "one Kiana, one arena")
	_check(is_equal_approx(Engine.time_scale, 1.0), "normal speed")
	await _use("Enemies", "Remove all enemies")
	await _close()
	old = _hero()
	await _key(KEY_R)
	await _wait_restart(old)
	_check(_foes().is_empty(), "after Remove all, a restart gives an empty arena")


## Opening the menu while Kiana falls: the restart waits, and always comes.
func _menu_during_a_fall() -> void:
	for what in ["wait", "heal", "encounter", "slow"]:
		await _close()
		if what == "slow":
			_trials().game_speed = 0.1
		var old := _hero()
		gs.damage(99)
		await _frames(5)
		if what != "slow":
			await _pad(JOY_BUTTON_BACK)
			await _frames(80)
			_check(_hero() == old and paused, "%s: the restart waits for the menu" % what)
			_trials().show_counts = false   # the rows still belong to this arena
		if what == "heal":
			await _use("Character", "Restore health and resources")
		if what == "encounter":
			await _use("Enemies", "Start this encounter")
		await _close()
		var took := await _wait_restart(old, 900 if what == "slow" else 120)
		_check(took >= 0 and _hero().state == _hero().State.MOVE and _hero().modulate.a > 0.9 and gs.health > 0,
				"%s: then she is back (%d frames)" % [what, took])
		if what == "encounter":
			await _frames(100)
			_check(_trials().is_running() and _foes().size() > 0, "with the encounter just chosen")
			_menu().arena_menu.remove_enemies()
		_trials().game_speed = 1.0
	# A restart from anywhere closes the menu first.
	await _row("Diagnostics", "Collision")
	var before := _hero()
	main.restart_arena()
	await _wait_restart(before)
	_check(not _menu().is_open() and not paused, "a restart closes the menu")


func _lab_and_tools() -> void:
	await _choose("Magic", "Magic sigils", "Off")
	await _use("Magic", "Spell Laboratory")
	await _close()
	_check(_trials().lab.active, "the lab runs on after the menu closes")
	await _choose("Animation", "Game speed", "25%")
	await _choose("Diagnostics", "Camera shake", "Off")
	await _close()
	_check(not _trials().lab.active and is_equal_approx(Engine.time_scale, 0.25) and _trials().shake_scale == 0.0,
			"tools set over a running lab hold")
	_check(root.get_meta(&"hide_sigils", false), "and the lab gives the sigil switch back as it was")
	await _choose("Magic", "Magic sigils", "On")
	await _choose("Animation", "Game speed", "100%")
	await _choose("Diagnostics", "Camera shake", "100%")
	# Overlapping puddles: the full speed comes back whichever goes first.
	var speed: float = _hero().speed
	for i in 2:
		var puddle: Node2D = load("res://scripts/enemies/fury/slime_puddle.gd").new()
		puddle.position = _hero().position
		main.area.entities().add_child(puddle)
	await _close()
	await _frames(4)
	_check(is_equal_approx(_hero().speed, speed * 0.55), "two puddles slow her once")
	_menu().arena_menu.remove_enemies()
	await _frames(4)
	_check(is_equal_approx(_hero().speed, speed), "and she is herself again")
	# A full floor says so instead of stacking.
	for i in 60:
		if _trials().has_room():
			_trials().spawn_practice(0)
	var full := _foes().size()
	await _choose("Enemies", "How many", "1")
	await _use("Enemies", "Spawn this enemy")
	_check(_foes().size() == full and _menu().is_open(), "a full floor (%d) refuses more" % full)
	await _use("Enemies", "Remove all enemies")
	await _close()


func _magic_tab() -> void:
	var magic: Node = _hero().elements
	await _choose("Magic", "Weapon infusion", _spell_name("F"))
	_check(magic.imbue_key == "F" and magic.imbue_left > 0.0, "fire infusion from the menu")
	await _close()
	await _frames(5)
	await _shot("07_infused")
	await _choose("Magic", "Weapon infusion", "None")
	_check(magic.imbue_key == "", "infusion off")
	magic.cooldowns["F"] = 9.0
	await _use("Magic", "Reset all cooldowns")
	_check(magic.cooldowns.is_empty(), "cooldowns reset")
	await _choose("Magic", "No cooldowns", "On")
	_check(magic.no_cooldowns, "no cooldowns")
	await _choose("Magic", "No cooldowns", "Off")
	magic.queue.assign([0])
	await _use("Magic", "Clear the spell queue")
	_check(magic.queue.is_empty(), "queue cleared")
	await _choose("Magic", "Magic sigils", "Off")
	_check(root.get_meta(&"hide_sigils", false), "sigils off")
	await _choose("Magic", "Magic sigils", "On")
	await _choose("Animation", "Game speed", "25%")
	await _close()
	_check(is_equal_approx(Engine.time_scale, 0.25), "slow motion")
	await _choose("Animation", "Game speed", "100%")
	await _close()
	_check(is_equal_approx(Engine.time_scale, 1.0), "full speed")


func _spell_name(key: String) -> String:
	return load("res://scripts/items/element_spells.gd").spell_name(key)


func _diagnostics() -> void:
	for row in ["FPS and frame timing", "Enemy and effect count", "Damage numbers", "Damage per second",
			"Hitboxes and hurtboxes", "Collision"]:
		await _choose("Diagnostics", row, "On")
	await _close()
	for i in 5:
		_trials().spawn_practice(i, Vector2(90 + 75 * i, 100))
	_hero().elements.queue.assign([0, 0])
	_hero().elements.release(1)
	await _frames(20)
	_check(Diagnostics.enemy_count(self) == 5, "counts enemies")
	_check(Diagnostics.effect_count(self) > 0, "counts effects")
	var panel: Node = _trials().find_children("*", "ArenaDiagnostics", false, false)[0]
	# The readout refreshes in real time, and 20 frames can pass sooner than that on a fast machine.
	var asked := Time.get_ticks_usec()
	while Time.get_ticks_usec() - asked <= Diagnostics.REFRESH_USEC * 2:
		await _frames(1)
	_check(panel._panel.visible and panel._label.text.contains("FPS") and panel._label.text.contains("Enemies 5"), "readout: " + panel._label.text.replace("\n", ", "))
	var lines: Node = _trials().find_children("*", "CollisionDebug", false, false)[0]
	_check(lines._walls.size() > 20 and lines._bodies.size() >= 6, "collision: %d walls, %d bodies" % [lines._walls.size(), lines._bodies.size()])
	await _shot("08_diagnostics")
	for row in ["FPS and frame timing", "Enemy and effect count", "Hitboxes and hurtboxes", "Collision"]:
		await _choose("Diagnostics", row, "Off")
	await _use("Enemies", "Remove all enemies")
	await _close()
	_check(not panel._panel.visible, "readout off")


func _saves() -> void:
	_check(sm.slot_path(0).begins_with("user://saves_arena/"), "arena saves have their own folder")
	_check(not FileAccess.file_exists("user://saves_arena/slot_0.json"), "restarts and fights write nothing")
	await _choose("Character", "Maximum hearts", "4")
	await _close()
	gs.equip_item(&"hook")
	await _key(KEY_ESCAPE)
	for b in _menu()._pages["main"].find_children("*", "Button", true, false):
		if b.text == "Save":
			b.pressed.emit()
	await _key(KEY_ESCAPE)
	_check(FileAccess.file_exists("user://saves_arena/slot_0.json"), "Save writes")
	for other in ["user://saves", "user://saves_sandbox"]:
		_check(not DirAccess.dir_exists_absolute(other), "nothing in " + other)
	# Next start: the save loads and Kiana still has everything.
	gs.reset_run()
	Arena.started = false
	change_scene_to_file("res://scenes/core/boot.tscn")
	await _frames(10)
	for i in 240:
		main = get_first_node_in_group(&"main")
		if main and main.player and not main._busy:
			break
		await physics_frame
	_check(gs.equipped_item == &"hook" and gs.has_item(&"shield") and gs.max_health == 8 and gs.health == 8, "the save comes back complete, hearts included")
	# A save that points elsewhere still lands in the arena.
	gs.spawn_area = "res://scenes/levels/dungeon.tscn"
	sm.save_game(0)
	sm.load_game(0)
	var old := _hero()
	main.restart_arena()
	await _wait_restart(old)
	_check(main.area.scene_file_path == ARENA, "a save from another place loads in the arena")


func _other_modes() -> void:
	# The one setting gives the original game back.
	for mode in [[&"full", "title_screen"], [&"sandbox", "title_screen"]]:
		Mode.set_mode(mode[0])
		change_scene_to_file("res://scenes/core/boot.tscn")
		await _frames(20)
		_check(current_scene.scene_file_path.contains(mode[1]), "%s mode opens the title screen" % mode[0])
	Mode.set_mode(&"full")
	sm.new_game(1)
	_check(gs.spawn_area.ends_with("kiana_home.tscn") and gs.owned_items.is_empty() and gs.max_health == 6, "full mode: the original New Game")
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(60)
	main = get_first_node_in_group(&"main")
	_check(main.area.scene_file_path.ends_with("kiana_home.tscn"), "full mode: Kiana's home loads")
	_check(get_first_node_in_group(&"world_map") != null, "full mode: the world map is there")
	var texts := []
	for b in _menu()._pages["main"].find_children("*", "Button", true, false):
		texts.append(b.text)
	_check("Quests" in texts and "Title Screen" in texts and "Restart Encounter" not in texts, "full mode: the original pause menu")
	Mode.set_mode(&"arena")
