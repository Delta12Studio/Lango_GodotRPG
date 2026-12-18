extends SceneTree
## Combat contract test (2026-12-17 combat overhaul), run in the Guardian Training Ground:
## input buffer, no stamina (actions never run dry), recovery, perfect parry and its recharge,
## melee only stopped by a parry (a held shield blocks projectiles only), unblockable (red) attacks, perfect / late dodge, the counter hit,
## a spell linked out of a combo, wind-up before every enemy attack, the two-attacker
## token, an old save from a removed interior, and the arena trial board.
##   xvfb-run -a godot --path game --fixed-fps 60 --script res://tools/combat_test.gd -- out_dir
## With an output directory it also saves captures there.

const ARENA := "res://scenes/levels/training_ground.tscn"
const F := 1.0 / 60.0

var gs: Node
var sm: Node
var main: Node
var player: Node2D
var EnemyScript: GDScript
var out_dir := ""
var failed: Array[String] = []


func _initialize() -> void:
	_run.call_deferred()


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _check(ok: bool, label: String) -> bool:
	print("  ", "ok   " if ok else "FAIL ", label)
	if not ok:
		failed.append(label)
	return ok


func _shot(label: String) -> void:
	if out_dir == "":
		return
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.resize(480, 270, Image.INTERPOLATE_NEAREST)
	img.save_png(out_dir.path_join(label + ".png"))


func _tap(action: StringName) -> void:
	Input.action_press(action)
	await physics_frame
	Input.action_release(action)


func _settle() -> void:
	## Back to a calm stance: standing, healed, nothing buffered.
	for a in [&"attack", &"dash", &"shield", &"magic", &"move_left", &"move_right", &"move_up", &"move_down"]:
		Input.action_release(a)
	for i in 240:
		if player.state == player.State.MOVE:
			break
		await physics_frame
	await _frames(20)
	player.velocity = Vector2.ZERO
	player.global_position = _home()
	player.facing = Vector2.RIGHT
	player.facing4 = Vector2.RIGHT
	gs.heal(99)
	gs.restore_mana()
	player._buffer.clear()
	player._counter_t = 0.0
	player._parry_cd = 0.0
	player.hurtbox._invuln = 0.0  # set_invulnerable only extends protection
	await _frames(2)


func _home() -> Vector2:
	return main.area.get_node("Spawns/start").global_position + Vector2(0, -60)


func _clear_enemies() -> void:
	for e in get_nodes_in_group(&"enemies"):
		e.queue_free()
	await _frames(2)


## A practice dummy: a real slime that stands still (parries and counters need an Enemy).
func _dummy(offset: Vector2, hp := 40) -> Node2D:
	var foe: Node2D = load("res://scenes/enemies/slime.tscn").instantiate()
	main.area.entities().add_child(foe)
	foe.global_position = player.global_position + offset
	foe.hp = hp
	foe.set_physics_process(false)
	return foe


## An enemy attack hitbox (layer enemy_attack) on `parent`, alive for `frames`.
func _attack(parent: Node2D, source: Node2D, dmg := 2, unblockable := false, frames := 6) -> void:
	var hb := Hitbox.new()
	hb.collision_layer = 16
	hb.collision_mask = 0
	hb.damage = dmg
	hb.hit_once = true
	hb.unblockable = unblockable
	hb.source = source
	var cs := CollisionShape2D.new()
	var c := CircleShape2D.new()
	c.radius = 10.0
	cs.shape = c
	cs.position = Vector2(0, -8)
	hb.add_child(cs)
	parent.add_child(hb)
	if parent != player:
		hb.global_position = player.global_position
	await _frames(frames)
	hb.queue_free()
	await _frames(1)


func _run() -> void:
	# Guardian magic is tested in the arena with the training-ground element magic switched off.
	load("res://scripts/player/element_magic.gd").disabled = true
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		out_dir = args[0]
		DirAccess.make_dir_recursive_absolute(out_dir)
	var temp := DirAccess.create_temp("kiana-combat-")
	if temp == null:
		print("COMBAT TEST FAIL: no isolated storage")
		quit(1)
		return
	gs = root.get_node("GameState")
	sm = root.get_node("SaveManager")
	EnemyScript = load("res://scripts/enemies/enemy.gd")
	sm._save_dir = temp.get_current_dir()
	sm.autosave_enabled = false
	sm.current_slot = -1
	gs.reset_run()
	gs.give_item(&"shield")
	gs.max_health = 40
	gs.heal(99)
	gs.spawn_area = ARENA
	gs.spawn_point = &"start"
	change_scene_to_file("res://scenes/core/main.tscn")
	await _frames(80)
	main = get_first_node_in_group(&"main")
	player = get_first_node_in_group(&"player")
	if not _check(main != null and player != null and main.area.scene_file_path == ARENA, "the arena loads"):
		_finish()
		return
	await _clear_enemies()
	await _settle()
	await _shot("00_arena")

	await _buffer_and_recovery()
	await _shield()
	await _dodge()
	await _counter_and_link()
	await _telegraphs()
	await _token()
	await _fury_reset()
	await _old_save()
	await _trial_board()
	_finish()


func _finish() -> void:
	if failed.is_empty():
		print("COMBAT TEST PASS")
		quit(0)
	else:
		print("COMBAT TEST FAIL: ", ", ".join(failed))
		quit(1)


# --- buffer, recovery -------------------------------------------------------------------

func _buffer_and_recovery() -> void:
	# A press during the swing's startup is too early: it expires before the chain opens.
	await _tap(&"attack")
	await _frames(1)
	_check(player.state == player.State.ATTACK and player.combo == 1, "attack starts slash 1")
	await _frames(1)
	await _tap(&"attack")      # frame ~3 of 5 startup: mashing
	await _frames(30)
	_check(player.combo == 1, "a press in the startup is not buffered into slash 2 (combo %d)" % player.combo)
	await _settle()

	# A press a few frames before the chain window is buffered and comes out on time.
	await _tap(&"attack")
	await _frames(10)          # 5 startup + 4 active: recovery frame ~1, chain opens at 6
	_check(player.state == player.State.ATTACK and player.recovery_frame() < 6.0, "slash 1 is still recovering")
	await _tap(&"attack")
	await _frames(8)
	_check(player.combo == 2, "a press just before the chain window is buffered (combo %d)" % player.combo)
	await _until_recovery(2, 2)
	await _tap(&"attack")
	await _frames(8)
	_check(player.combo == 3, "slash 3 follows (combo %d)" % player.combo)
	# the finisher's recovery: 9 + 5 + 22 frames, she cannot walk away early
	await _until_recovery(3, 12)
	_check(player.state == player.State.ATTACK, "the finisher's recovery holds her in place")
	await _shot("01_finisher")
	await _settle()

	# No stamina: back-to-back combos and dodges never run dry.
	for i in 4:
		await _tap(&"attack")
		await _frames(2)
		_check(player.state == player.State.ATTACK, "swing %d starts (no stamina)" % (i + 1))
		await _settle()
		await _tap(&"dash")
		await _frames(2)
		_check(player.state == player.State.DASH, "dodge %d starts (no stamina)" % (i + 1))
		await _settle()


# --- shield ------------------------------------------------------------------------------

func _shield() -> void:
	var foe: Node2D = _dummy(Vector2(22, 0))
	Input.action_press(&"shield")
	await _frames(3)
	_check(player.state == player.State.SHIELD, "the shield goes up")
	var parries: int = player.parries
	var health: int = gs.health
	await _attack(main.area.entities(), foe)
	_check(player.parries == parries + 1, "a hit in the first 8 frames is parried")
	_check(gs.health == health, "a parry costs nothing")
	_check(foe.staggered > 0.0, "the parried attacker reels")
	await _shot("03_parry")
	# held: a late melee hit is not parried and is not blocked either
	await _frames(30)
	await _attack(main.area.entities(), foe, 2)
	_check(player.parries == parries + 1, "a late hit is not parried (%d frames)" % player.last_guard_frame)
	_check(gs.health < health, "a late melee hit goes through the shield (hp %d -> %d)" % [health, gs.health])
	await _settle()
	# held: projectiles are blocked hit after hit, at any time
	Input.action_press(&"shield")
	await _frames(30)
	health = gs.health
	for i in 3:
		var rock: Node2D = load("res://scripts/enemies/boss_rock.gd").create(player.global_position + Vector2(40, 0), Vector2(-160, 0), 2)
		main.area.entities().add_child(rock)
		await _frames(40)
	_check(gs.health == health and player.state == player.State.SHIELD, "a held shield blocks projectiles, hit after hit")
	await _shot("04_projectiles_blocked")
	# lower and raise at once: the parry has not recharged, the melee hit lands
	Input.action_release(&"shield")
	await _frames(2)
	Input.action_press(&"shield")
	await _frames(2)
	await _attack(main.area.entities(), foe)
	_check(player.parries == parries + 1 and player.last_guard_frame == -1 and gs.health < health, "re-raising at once cannot parry")
	Input.action_release(&"shield")
	await _settle()
	# red: unblockable, even a fresh raise does not stop it
	Input.action_press(&"shield")
	await _frames(3)
	health = gs.health
	parries = player.parries
	await _attack(main.area.entities(), foe, 2, true)
	_check(gs.health < health and player.parries == parries, "a red (unblockable) attack goes through the shield")
	Input.action_release(&"shield")
	foe.queue_free()
	await _settle()


# --- dodge -------------------------------------------------------------------------------

## Waits until slash `combo` reaches recovery frame `r`.
func _until_recovery(combo: int, r: float) -> void:
	for i in 90:
		if player.state == player.State.ATTACK and player.combo == combo and player.recovery_frame() >= r:
			return
		await physics_frame


func _dodge_at(frame: int, live := 4) -> void:
	Input.action_press(&"move_right")
	await _tap(&"dash")
	for i in 10:
		if player.state == player.State.DASH:
			break
		await physics_frame
	while player._t / F < frame:
		await physics_frame
	await _attack(player, player, 2, true, live)
	Input.action_release(&"move_right")


func _dodge() -> void:
	var health: int = gs.health
	var perfect: int = player.perfect_dodges
	await _tap(&"dash")
	for i in 10:
		if player.state == player.State.DASH:
			break
		await physics_frame
	_check(player.state == player.State.DASH and is_zero_approx(player._t), "roll starts on frame one")
	for frame in range(1, 14):
		var protected_now: bool = player.hurtbox.is_invulnerable()
		_check(protected_now == (frame >= 3 and frame <= 12), "roll protection on frame %d is %s" % [frame, protected_now])
		await physics_frame
	await _settle()
	# The hitbox overlaps two physics ticks after spawning, and _t starts at zero.
	await _dodge_at(4)
	_check(player.perfect_dodges == perfect + 1 and player.last_evade_frame == 7, "the fifth invulnerable frame is perfect (frame %d)" % player.last_evade_frame)
	_check(gs.health == health, "a dodged attack does no damage")
	_check(Engine.time_scale < 1.0, "a perfect dodge slows time")
	_check(player.counter_open(), "a perfect dodge opens a counter")
	await _shot("05_perfect_dodge")
	await _settle()
	perfect = player.perfect_dodges
	await _dodge_at(5, 2)
	_check(player.last_evade_frame == 8 and player.perfect_dodges == perfect and gs.health == health, "the sixth invulnerable frame evades without the reward (frame %d)" % player.last_evade_frame)
	await _settle()
	# after the i-frames the roll's recovery can be hit
	await _dodge_at(14)
	_check(gs.health < health, "the roll's recovery is not invulnerable")
	await _settle()


# --- counter hit and linked spell --------------------------------------------------------

func _counter_and_link() -> void:
	var foe: Node2D = _dummy(Vector2(24, 0), 40)
	Input.action_press(&"shield")
	await _frames(3)
	await _attack(main.area.entities(), foe)
	Input.action_release(&"shield")
	await _frames(2)
	var counters: int = player.counters
	var hp: int = foe.hp
	await _tap(&"attack")
	await _frames(14)
	_check(player.counters == counters + 1 and foe.hp == hp - 4, "the hit after a parry counters for double (%d -> %d)" % [hp, foe.hp])
	await _settle()
	foe.queue_free()
	# a spell out of slash 2's recovery: linked, cheaper, no standing cast
	gs.equipped_spell = 0
	var links: int = player.magic.links
	await _tap(&"attack")
	await _until_recovery(1, 2)
	await _tap(&"attack")
	await _until_recovery(2, 7)   # slash 2's link opens at recovery frame 6
	await _tap(&"magic")
	await _frames(2)
	_check(player.magic.links == links + 1, "a spell cast in slash 2's link window is linked")
	_check(player.state != player.State.CAST, "a linked spell skips the standing cast")
	await _shot("06_linked_spell")
	await _settle()


# --- enemies -----------------------------------------------------------------------------

## Every attack the enemy makes must come after at least `min_frames` of wind-up tint.
func _telegraph(scene: String, label: String, min_frames: int) -> void:
	await _settle()
	var foe: Node2D = load(scene).instantiate()
	main.area.entities().add_child(foe)
	foe.global_position = player.global_position + Vector2(56, 0)
	var run := 0          # frames of the current wind-up
	var last_run := 0     # length of the last finished wind-up
	var since := 999      # frames since it finished
	var attacks := 0
	var bad := 0
	var was_on := false
	for f in 600:
		player.hurtbox.set_invulnerable(1.0)
		gs.heal(99)
		if not is_instance_valid(foe):
			break
		if _winding(foe):
			run += 1
			since = 0
		else:
			if run > 0:
				last_run = run
			run = 0
			since += 1
		var on: bool = foe.contact.active
		if on and not was_on:
			attacks += 1
			var wound := maxi(run, last_run if since <= 10 else 0)
			if wound < min_frames:
				bad += 1
				print("    %s attack %d came after %d wind-up frames" % [label, attacks, wound])
			last_run = 0
		was_on = on
		if attacks >= 2:
			break
		await physics_frame
	if attacks == 1 or attacks == 2:
		await _shot("07_telegraph_" + label)
	_check(attacks > 0 and bad == 0, "%s winds up before every attack (%d attacks, %d without)" % [label, attacks, bad])
	if is_instance_valid(foe):
		foe.queue_free()
	await _frames(2)


func _winding(foe: Node) -> bool:
	return foe._tele != null and foe._tele.is_valid()


func _telegraphs() -> void:
	await _telegraph("res://scenes/enemies/slime.tscn", "slime", 12)
	await _telegraph("res://scenes/enemies/bat.tscn", "bat", 12)
	await _telegraph("res://scenes/enemies/wolf.tscn", "wolf", 12)
	await _telegraph("res://scenes/enemies/boar.tscn", "boar", 12)
	await _telegraph("res://scenes/enemies/scarab.tscn", "scarab", 12)


func _token() -> void:
	await _settle()
	var wolves: Array[Node2D] = []
	for i in 4:
		var w: Node2D = load("res://scenes/enemies/wolf.tscn").instantiate()
		main.area.entities().add_child(w)
		w.global_position = player.global_position + Vector2.from_angle(i * TAU / 4.0) * 70.0
		wolves.append(w)
	var most := 0
	var swings := 0
	var seen := {}
	for f in 480:
		player.hurtbox.set_invulnerable(1.0)
		gs.heal(99)
		most = maxi(most, EnemyScript.attackers())
		for w in wolves:
			if is_instance_valid(w) and w.contact.active and not seen.get(w, false):
				swings += 1
			if is_instance_valid(w):
				seen[w] = w.contact.active
		if f == 120:
			await _shot("08_pack")
		await physics_frame
	_check(swings > 0, "the pack attacks (%d lunges)" % swings)
	_check(most <= 2, "never more than two attack at once (most %d)" % most)
	for w in wolves:
		if is_instance_valid(w):
			w.queue_free()
	await _settle()


func _fury_reset() -> void:
	for kind in ["bunny_girl", "cat_girl", "dusk_imp", "fox_girl", "ghost_girl", "harpy", "lamia", "slime_girl"]:
		var foe: Node2D = load("res://scenes/enemies/fury/%s.tscn" % kind).instantiate()
		main.area.entities().add_child(foe)
		foe.state = foe.S.SWEEP if kind == "lamia" else (foe.S.FIRE_WINDUP if kind == "fox_girl" else foe.S.WINDUP)
		if kind == "lamia":
			foe._sweep.active = true
		foe.request_attack()
		foe.begin_windup(Vector2.LEFT, false, 0.5)
		foe.reset_enemy()
		_check(foe.state == foe.S.IDLE and not _winding(foe) and not foe.contact.active
				and (kind != "lamia" or not foe._sweep.active) and EnemyScript.attackers() == 0,
				"%s cancels pending attacks on room exit" % kind)
		foe.queue_free()
	await _frames(2)
	var a := _dummy(Vector2.LEFT * 40)
	var b := _dummy(Vector2.RIGHT * 40)
	var boss: Node2D = load("res://scenes/enemies/fury/harpy_queen.tscn").instantiate()
	main.area.entities().add_child(boss)
	boss.global_position = player.global_position + Vector2.UP * 60
	a.request_attack()
	b.request_attack()
	boss._run("flock")
	_check(not boss.busy, "a Fury boss waits while both slots are taken")
	a.release_attack()
	boss._run("flock")
	_check(boss.busy and not a.request_attack(), "the boss reserves the open slot during wind-up")
	boss.reset_enemy()
	boss.set_room_active(false)
	await _frames(40)
	_check(not boss.busy and boss._minions.is_empty() and a.request_attack(), "room exit cancels summons and frees the boss slot")
	await _clear_enemies()


# --- old save, trial board ---------------------------------------------------------------

func _old_save() -> void:
	var state: Dictionary = gs.to_dict()
	state.spawn_area = "res://scenes/levels/well_bottom.tscn"
	state.spawn_point = "start"
	var data := {"version": sm.SAVE_VERSION, "saved_at": "2026-11-30 12:00:00", "state": state, "providers": {}, "nodes": {}}
	var f := FileAccess.open(sm.slot_path(2), FileAccess.WRITE)
	f.store_string(JSON.stringify(data, "\t"))
	f.close()
	_check(sm.has_save(2), "a save made in the removed well cistern still counts as a save")
	_check(sm.load_game(2), "and loads")
	_check(gs.spawn_area == "res://scenes/levels/village.tscn" and gs.spawn_point == &"from_well",
			"in Willowbrook by the old well (%s, %s)" % [gs.spawn_area, gs.spawn_point])
	sm.current_slot = -1
	gs.spawn_area = ARENA
	gs.spawn_point = &"start"


func _trial_board() -> void:
	var board: Node = main.area.get_node_or_null("Entities/TrialBoard")
	_check(board != null and board.has_method(&"interact"), "the arena has a trial board")
	var trials: Node = main.area.get_node("Trials")
	var prized: Array = trials.TRIALS.filter(func(t): return t.piece != &"")
	_check(prized.size() == 6, "six heart-piece trials")
	_check(trials.TRIALS.size() == 18, "plus twelve monster sparring fights (tools/fury_test.gd)")
	trials.start_trial(2)
	await _frames(90)
	_check(not main.area.get_node("Entities/Gate").is_open, "a trial shuts the gate")
	_check(get_nodes_in_group(&"trial_enemy").size() == 3, "trial 3 sends in a pack of three")
	player.hurtbox.set_invulnerable(1.0)
	await _shot("09_trial")
