class_name CombatTrials
extends Node2D
## The guardians' training ground as a combat arena (scenes/levels/training_ground.tscn).
##
## Talk to the trial board (data/dialogue/trial_board.json) to pick one of six trials.
## The gate closes, the waves come in at the spawn markers, and the gate opens again
## once the last enemy falls. Won heart pieces stay available until collected.
## Falling in a trial reloads the arena at its entrance with full health (the
## normal fall in main.gd), so there is no other penalty.
##
## The six heart pieces reuse the ids of the overworld secrets removed on 2026-12-17,
## so a save that already found one cannot collect it twice.
##
## Also shows a small readout over Kiana while she is here: her combo count, and how
## many frames late a block was or how early a dodge was, so the parry and perfect
## dodge windows can be practised.

signal trial_started(index: int)
signal trial_won(index: int)

const SLIME := "res://scenes/enemies/slime.tscn"
const BAT := "res://scenes/enemies/bat.tscn"
const WOLF := "res://scenes/enemies/wolf.tscn"
const BOAR := "res://scenes/enemies/boar.tscn"
const SCARAB := "res://scenes/enemies/scarab.tscn"
const HEART_PIECE := "res://scenes/props/heart_piece.tscn"
## Monster folk adapted from fury-survivors (MIT, CREDITS.md): sparring only, no prizes.
const FURY := "res://scenes/enemies/fury/%s.tscn"

## name, heart piece id, waves (each wave: enemy scene paths)
const TRIALS := [
	{name = "Footwork", piece = &"mossy_hollow", waves = [[SLIME, SLIME, SLIME]]},
	{name = "Eyes Up", piece = &"guardian_trial", waves = [[BAT, BAT, SLIME, SLIME]]},
	{name = "The Pack", piece = &"grove_island", waves = [[WOLF, WOLF, WOLF]]},
	{name = "Stampede", piece = &"old_well", waves = [[BOAR, WOLF, WOLF]]},
	{name = "Shell Game", piece = &"hidden_garden", waves = [[SCARAB, SCARAB, SLIME, SLIME]]},
	{name = "Gauntlet", piece = &"bram_rams", waves = [[SLIME, SLIME, BAT], [WOLF, WOLF, BAT], [BOAR, SCARAB, WOLF]]},
	# 7-18: monster sparring (trial board -> "Monster sparring..."), one foe or pair, no heart piece
	{name = "Harpies", piece = &"", waves = [[FURY % "harpy", FURY % "harpy"]]},
	{name = "Slime Girl", piece = &"", waves = [[FURY % "slime_girl"]]},
	{name = "Cat Girl", piece = &"", waves = [[FURY % "cat_girl"]]},
	{name = "Ghost Girl", piece = &"", waves = [[FURY % "ghost_girl"]]},
	{name = "Fox Girl", piece = &"", waves = [[FURY % "fox_girl"]]},
	{name = "Dusk Imp", piece = &"", waves = [[FURY % "dusk_imp"]]},
	{name = "Bunny Girl", piece = &"", waves = [[FURY % "bunny_girl"]]},
	{name = "Lamia", piece = &"", waves = [[FURY % "lamia"]]},
	{name = "Kitsune Empress", piece = &"", waves = [[FURY % "kitsune_empress"]]},
	{name = "Harpy Queen", piece = &"", waves = [[FURY % "harpy_queen"]]},
	{name = "Dryad Queen", piece = &"", waves = [[FURY % "dryad_queen"]]},
	{name = "Banshee Reaper", piece = &"", waves = [[FURY % "banshee_reaper"]]},
]
## Bosses spar in the middle of the floor, under a health bar.
const RANKS := [100, 140, 60, 176]   ## y and x of the places foes can appear in
const FILES := [240, 196, 284, 152, 328, 108, 372, 64, 416]
const BOSS_SPOT := Vector2(240, 96)
## Element magic practice (pause menu "Arena tools"): any foe or boss on demand.
const PRACTICE := [
	["Slime", SLIME], ["Bat", BAT], ["Wolf", WOLF], ["Boar", BOAR], ["Scarab", SCARAB],
	["Harpy", FURY % "harpy"], ["Slime Girl", FURY % "slime_girl"], ["Cat Girl", FURY % "cat_girl"],
	["Ghost Girl", FURY % "ghost_girl"], ["Fox Girl", FURY % "fox_girl"], ["Dusk Imp", FURY % "dusk_imp"],
	["Bunny Girl", FURY % "bunny_girl"], ["Lamia", FURY % "lamia"],
	["Gorrak (boss)", "res://scenes/enemies/goblin_boss.tscn"],
	["Sand Scorpion (boss)", "res://scenes/enemies/sand_scorpion.tscn"],
	["Kitsune Empress (boss)", FURY % "kitsune_empress"], ["Harpy Queen (boss)", FURY % "harpy_queen"],
	["Dryad Queen (boss)", FURY % "dryad_queen"], ["Banshee Reaper (boss)", FURY % "banshee_reaper"],
]

@export var gate: NodePath
## Where enemies appear (local positions, cycled through).
@export var spawn_points: PackedVector2Array = PackedVector2Array([Vector2(120, 110), Vector2(360, 110), Vector2(240, 80), Vector2(110, 190), Vector2(370, 190)])
@export var reward_spot := Vector2(240, 140)
## The sand inside the walls (local): ground pools are cut off at its edge.
@export var floor_rect := Rect2(26, 33, 428, 202)

var current := -1
var wave := -1
var _alive := 0
var _readout: Label
var _readout_t := 0.0
var _combo := 0
var _combo_t := 0.0
var _bar: BossBar
var infinite_player := false
var infinite_enemy := false
var infinite_ammo := false
var damage_dealt := 1.0      ## multiplies damage foes take
var damage_taken := 1.0      ## multiplies damage Kiana takes
var shake_scale := 1.0
## Slow motion for ordinary play. The Spell Laboratory has its own speed while it runs.
var game_speed := 1.0:
	set(v):
		game_speed = v
		if not lab.active:
			lab._set_speed(v)
var show_frames := false     ## FPS and frame timing (ArenaDiagnostics)
var show_counts := false     ## live enemies and effects (ArenaDiagnostics)
## Developer tools a restart keeps in arena mode (ArenaMode.tools).
const TOOLS: Array[StringName] = [&"infinite_player", &"infinite_enemy", &"infinite_ammo", &"damage_dealt",
		&"damage_taken", &"shake_scale", &"game_speed", &"show_dps", &"show_frames", &"show_counts"]
var _run := 0                ## grows with every trial started or stopped: late timers check it
var lab := preload("res://scripts/systems/spell_lab.gd").new()
var show_dps := true
var dps := 0
var last_hit := 0
var max_hit := 0
var _elapsed := 0.0
var _hits: Array[Vector2] = []


func record_damage(amount: int) -> void:
	if amount > 0:
		last_hit = amount
		max_hit = maxi(amount,max_hit)
		_hits.append(Vector2(_elapsed, amount))
		dps += amount


func record_zone(at: Vector2, radius: float, dir := Vector2.ZERO, cone := -1.0) -> void:
	lab.record_zone(at, radius, dir, cone)


static func won_flag(index: int) -> StringName:
	return StringName("trial_%d_won" % (index + 1))


func _ready() -> void:
	add_child(lab)
	add_to_group(&"combat_trials")
	# Element magic replaces Guardian magic here, with damage numbers on (ElementMagic).
	add_to_group(&"element_arena")
	DamageNumbers.enabled = SaveManager.settings.get("arena_damage_numbers", true)
	add_child(ArenaDiagnostics.new())
	add_child(CollisionDebug.new())
	if GameMode.is_arena():
		for tool in ArenaMode.tools:
			if tool in TOOLS:
				set(tool, ArenaMode.tools[tool])
		ElementMagic.no_cooldowns = ArenaMode.tools.get(&"no_cooldowns", false)
		Enemy.ai_frozen = ArenaMode.tools.get(&"ai_frozen", false)
	DialogueManager.dialogue_event.connect(_on_dialogue_event)
	_readout = Label.new()
	_readout.add_theme_font_size_override("font_size", 8)
	_readout.add_theme_color_override("font_outline_color", Color("#0d0c20"))
	_readout.add_theme_constant_override("outline_size", 3)
	_readout.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_readout.size = Vector2(120, 12)
	_readout.z_index = 60
	_readout.visible = false
	add_child(_readout)
	_hook_player.call_deferred()
	_restore_rewards.call_deferred()
	var g := get_node_or_null(gate)
	if g and g.has_method(&"open"):
		g.open.call_deferred(true)


func _hook_player() -> void:
	var k := get_tree().get_first_node_in_group(&"player")
	if k and k.has_signal(&"attacked") and not k.attacked.is_connected(_on_kiana):
		k.attacked.connect(_on_kiana)


func _exit_tree() -> void:
	if GameMode.is_arena():
		for tool in TOOLS:
			ArenaMode.tools[tool] = get(tool)
		ArenaMode.tools[&"no_cooldowns"] = ElementMagic.no_cooldowns
		ArenaMode.tools[&"ai_frozen"] = Enemy.ai_frozen
	if game_speed != 1.0:
		lab._set_speed(1.0)
	Enemy.ai_frozen = false
	ElementMagic.no_cooldowns = false
	DamageNumbers.enabled = false
	if DialogueManager.dialogue_event.is_connected(_on_dialogue_event):
		DialogueManager.dialogue_event.disconnect(_on_dialogue_event)


func _on_dialogue_event(event_name: String, args: Dictionary) -> void:
	if event_name == "start_trial":
		start_trial(int(args.get("trial", 1)) - 1)


func is_running() -> bool:
	return current >= 0


func start_trial(index: int) -> void:
	if is_running() or index < 0 or index >= TRIALS.size():
		return
	lab.finish()
	clear_practice()   # a trial starts on an empty arena, so no practice foe outlives it
	if not GameMode.is_arena():   # trials pay heart pieces there, so practice tools are off
		infinite_enemy = false
		ElementMagic.no_cooldowns = false
		infinite_player = false
	_run += 1
	var run := _run
	ArenaMode.encounter = {"trial": index}
	_close_for_practice = false
	_hook_player()
	current = index
	wave = -1
	var g := get_node_or_null(gate)
	if g and g.has_method(&"close"):
		g.close()
	GameState.heal(GameState.max_health)
	_toast("Trial %d: %s" % [index + 1, TRIALS[index].name])
	trial_started.emit(index)
	await get_tree().create_timer(1.0, false).timeout
	if run == _run:
		_next_wave()


## Ends a trial without a result (arena mode: "Remove all enemies", another encounter).
func stop_trial() -> void:
	if not is_running():
		return
	_run += 1
	current = -1
	for e in get_tree().get_nodes_in_group(&"trial_enemy"):
		e.queue_free()
	remove_foes()   # what a boss summoned is not a trial enemy
	var g := get_node_or_null(gate)
	if g and g.has_method(&"open"):
		g.open()


## Brings an encounter back after a restart (ArenaMode.encounter).
func replay(encounter: Dictionary) -> void:
	if encounter.has("trial"):
		start_trial(encounter.trial)
	for foe: Array in encounter.get("foes", []).duplicate():
		spawn_practice(foe[0], _free_spot(foe[1], 40.0), foe[2])


func _next_wave() -> void:
	wave += 1
	var waves: Array = TRIALS[current].waves
	if wave >= waves.size():
		_win()
		return
	if wave > 0:
		_toast("Wave %d" % (wave + 1))
	var entities := get_parent().get_node_or_null(^"Entities")
	var parent: Node = entities if entities else get_parent()
	_alive = 0
	var list: Array = waves[wave]
	for i in list.size():
		var e: Node2D = load(list[i]).instantiate()
		var boss := e.has_signal(&"defeated")
		e.position = position + _free_spot(BOSS_SPOT if boss else spawn_points[i % spawn_points.size()])
		parent.add_child(e)
		_track_enemy(e)
		if boss:
			_show_boss_bar(e)
		VFX.spawn(&"poof", e.global_position + Vector2(0, -6))
	Audio.sfx(&"alert")


## Spawns PRACTICE[index] in the arena (outside any trial). Bosses get the boss bar.
func spawn_practice(index: int, spot := Vector2.ZERO, dummy := false) -> Node2D:
	if index < 0 or index >= PRACTICE.size() or is_running():
		return null
	if get_tree().get_nodes_in_group(&"practice_enemy").all(func(foe): return foe.is_queued_for_deletion()):
		ArenaMode.encounter = {"foes": []}   # the floor is empty: this is a new encounter
	var entities := get_parent().get_node_or_null(^"Entities")
	var parent: Node = entities if entities else get_parent()
	var e: Node2D = load(PRACTICE[index][1]).instantiate()
	if dummy:
		e.set_script(preload("res://scripts/objects/practice_dummy.gd"))
		e.name = "PracticeDummy"
		e.add_to_group(&"practice_dummy")
	var boss := e.has_signal(&"defeated")
	var n := get_tree().get_nodes_in_group(&"practice_enemy").size()
	if spot != Vector2.ZERO:
		e.position = position + spot
	else:
		e.position = position + _free_spot(BOSS_SPOT if boss else spawn_points[n % spawn_points.size()])
	e.add_to_group(&"practice_enemy")
	if ArenaMode.encounter.has("foes"):
		ArenaMode.encounter.foes.append([index, e.position - position, dummy])
	parent.add_child(e)
	# Keep practice foes (and Kiana) in the arena: the gate stays shut while any are left.
	# It waits for Kiana to be inside, so it never shuts her out.
	_close_for_practice = true
	_practice_gate()
	e.tree_exited.connect(_practice_left)
	if boss:
		_show_boss_bar(e)
		var bar := _bar
		e.died.connect(func(_x): if is_instance_valid(bar): bar.queue_free(), CONNECT_ONE_SHOT)
	# A simultaneous burst over every slot obscures attack cues for the first half-second.
	if spot == Vector2.ZERO:
		VFX.spawn(&"poof", e.global_position + Vector2(0, -6)).add_to_group(&"mayhem_effect")
	return e


## `want` when nobody stands there, else the first free place in the ranks. Nothing appears on
## Kiana (`clear` px) or on another foe.
func _free_spot(want: Vector2, clear := 70.0) -> Vector2:
	if _is_free(want, clear):
		return want
	for y in RANKS:
		for x in FILES:
			if _is_free(Vector2(x, y), clear):
				return Vector2(x, y)
	return want


func has_room() -> bool:
	return RANKS.any(func(y): return FILES.any(func(x): return _is_free(Vector2(x, y))))


func _is_free(spot: Vector2, clear := 70.0) -> bool:
	var world := to_global(spot)
	var player := get_tree().get_first_node_in_group(&"player") as Node2D
	if player and player.global_position.distance_to(world) < clear:
		return false
	return not get_tree().get_nodes_in_group(&"enemies").any(func(foe):
		return not foe.is_queued_for_deletion() and foe.global_position.distance_to(world) < 34.0)


## Fill the middle ranks first, leaving the gate, signposts and an escape lane clear.
func spawn_group(index: int, count: int, mixed := false, dummy := false) -> int:
	if is_running() or count not in [1, 5, 10, 20] or index < 0 or index >= PRACTICE.size():
		return 0
	if not mixed and not dummy and PRACTICE[index][0].ends_with("(boss)"):
		return 0
	var spots: Array[Vector2] = []
	for y in RANKS:
		for x in FILES:
			var spot := Vector2(x, y)
			if not _is_free(spot):
				continue
			spots.append(spot)
			if spots.size() == count:
				for i in count:
					# Slime, Bat, Wolf, Boar and Scarab repeat in even ranks.
					spawn_practice(i % 5 if mixed else index, spots[i], dummy)
				return count
	return 0


## Removes every practice foe (and their summons) from the arena.
func clear_practice() -> void:
	if is_running():
		return
	lab.clear()
	var player := get_tree().get_first_node_in_group(&"player")
	var magic := player.get(&"elements") as ElementMagic if player else null
	if magic:
		magic.cancel()
		magic.stop_spray()
		if GameMode.is_arena():
			magic.support.clear()
		magic.imbue_left = 0.0
		magic.imbue_key = ""
	get_tree().call_group(&"mayhem_effect", &"queue_free")
	if GameMode.is_arena():
		preload("res://scripts/vfx/directional_part.gd").reset_encounter()
	_hits.clear()
	last_hit = 0
	max_hit = 0
	dps = 0
	remove_foes()


## Frees every foe outside a trial, their summons, shots and boss bar.
func remove_foes() -> void:
	get_tree().call_group(&"enemy_projectile", &"queue_free")
	for e in get_tree().get_nodes_in_group(&"enemies"):
		if e is Enemy and not e.is_in_group(&"trial_enemy"):
			e.queue_free()
	if is_instance_valid(_bar):
		_bar.queue_free()


var _close_for_practice := false


## Shuts the gate for practice foes once Kiana is inside the arena (north of the gate).
func _practice_gate() -> void:
	if not _close_for_practice or is_running():
		return
	var g := get_node_or_null(gate) as Node2D
	var k := get_tree().get_first_node_in_group(&"player") as Node2D
	if g == null or k == null or not g.has_method(&"close"):
		return
	if k.global_position.y <= g.global_position.y - 6.0:
		_close_for_practice = false
		g.close()


func _practice_left() -> void:
	if not is_inside_tree() or is_running():
		return
	await get_tree().process_frame
	if get_tree().get_nodes_in_group(&"practice_enemy").is_empty() and not is_running():
		_close_for_practice = false
		var g := get_node_or_null(gate)
		if g and g.has_method(&"open"):
			g.open()


func _track_enemy(e: Node) -> void:
	e.add_to_group(&"trial_enemy")
	_alive += 1
	e.died.connect(_on_enemy_died, CONNECT_ONE_SHOT)
	if e.has_signal(&"split_spawned"):
		e.split_spawned.connect(_track_enemy)


func _on_enemy_died(_e: Node) -> void:
	_alive -= 1
	if _alive <= 0 and is_running():
		var run := _run
		await get_tree().create_timer(0.8, false).timeout
		if is_running() and run == _run:
			_next_wave()


func _show_boss_bar(boss: Node) -> void:
	if is_instance_valid(_bar):
		_bar.queue_free()
	_bar = BossBar.new()
	add_child(_bar)
	_bar.show_for(boss.display_name, boss.hp, boss.max_hp)
	var bar := _bar   # a later boss gets its own
	boss.health_changed.connect(func(hp, mx): if is_instance_valid(bar): bar.set_health(hp, mx))
	boss.phase_changed.connect(func(_p): if is_instance_valid(bar): bar.set_rage(true))
	boss.awaken()


func _win() -> void:
	if is_instance_valid(_bar):
		_bar.queue_free()
	var index := current
	current = -1
	var g := get_node_or_null(gate)
	if g and g.has_method(&"open"):
		g.open()
	GameState.set_flag(won_flag(index))
	Audio.sfx(&"secret")
	_toast("Trial %d cleared!" % (index + 1))
	_restore_rewards()
	trial_won.emit(index)


func _restore_rewards() -> void:
	# Arena heart capacity is chosen in Combat Lab. Campaign prizes stay in their saves.
	if GameMode.is_arena():
		return
	# Older saves can have the win flag without the pickup. Keep live drops
	# separate too, in case the player starts another trial before collecting.
	var entities := get_parent().get_node(^"Entities")
	var placed := {}
	var occupied := []
	for child in entities.get_children():
		if child is HeartPiece and not child.is_queued_for_deletion():
			placed[child.piece_id] = true
			occupied.append(child.position)
	for index in TRIALS.size():
		var piece: StringName = TRIALS[index].piece
		if piece == &"" or placed.has(piece) or GameState.has_heart_piece(piece):
			continue
		if not GameState.get_flag(won_flag(index)):
			continue
		var hp: HeartPiece = load(HEART_PIECE).instantiate()
		hp.piece_id = piece
		for offset in [0, -24, 24, -48, 48, 72]:
			hp.position = position + reward_spot + Vector2(offset, 0)
			if not occupied.has(hp.position):
				break
		occupied.append(hp.position)
		entities.add_child(hp)


func _toast(text: String) -> void:
	var hud := get_tree().get_first_node_in_group(&"hud")
	if hud and hud.has_method(&"toast"):
		hud.toast(text)


# --- readout over Kiana -------------------------------------------------------------

func _process(delta: float) -> void:
	_elapsed += delta
	while not _hits.is_empty() and _hits[0].x <= _elapsed - 1.0:
		dps -= int(_hits.pop_front().y)
	_practice_gate()
	_combo_t -= delta
	if _combo_t <= 0.0:
		_combo = 0
	_readout_t -= delta
	var k := get_tree().get_first_node_in_group(&"player") as Node2D
	_readout.visible = _readout_t > 0.0 and k != null
	if k:
		_readout.global_position = k.global_position + Vector2(-60, -64)


func _show(text: String, color: Color) -> void:
	_readout.text = text
	_readout.add_theme_color_override("font_color", color)
	_readout_t = 1.0


func _on_kiana(kind: StringName) -> void:
	var k := get_tree().get_first_node_in_group(&"player")
	match kind:
		&"slash", &"spin", &"conjured":
			_combo = _combo + 1 if _combo_t > 0.0 else 1
			_combo_t = 0.9
			if _combo >= 2:
				_show("%d-hit chain" % _combo, Color("#ffd65c"))
		&"parry":
			_show("PARRY!", Color("#fff1b0"))
		&"perfect_dodge":
			_show("PERFECT DODGE!", Color("#84eeff"))
		&"block":
			_show("Blocked", Color("#aea8bd"))
		&"late_parry":
			var g: int = k.last_guard_frame if k else -1
			_show("Parry not ready" if g < 0 else "Parry: %d frames late" % (g - 8), Color("#ff4d6d"))
		&"evade":
			var e: int = k.last_evade_frame if k else 0
			_show("Dodge: %d frames early" % (e - 7), Color("#aea8bd"))
