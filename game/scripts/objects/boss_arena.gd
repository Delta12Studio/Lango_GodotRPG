class_name BossArena
extends Node2D
## Runs a boss fight in one room of an area (Mossroot Shrine's sanctum).
##
## When Kiana walks past `trigger_line` inside `room`: the gate slams shut behind
## her, the boss drops in, his health bar slides up and the fight starts. On victory
## the gate opens, the `reveal_on_victory` nodes appear (heart container, sign),
## Glimmers drop and the quest moves on. `flag` keeps him dead across saves.
## If Kiana falls, the area reloads and the fight starts fresh.

@export var room: Vector2i = Vector2i(1, 0)
@export var flag: StringName = &"shrine_boss_defeated"
@export var boss_scene: PackedScene
@export var spawn_marker: NodePath
@export var gate: NodePath
## Kiana must be above this world y (inside the room) to start the fight.
@export var trigger_line: float = 226.0
@export var reveal_on_victory: Array[NodePath] = []
@export var glimmer_reward: int = 30
@export var quest_id: StringName = &"goblin_king"
@export var quest_stage_after: int = 2
## Phase 2 calls these in (one each, from the marker positions).
@export var minion_scene: PackedScene
@export var minion_spots: Array[NodePath] = []
## Shown when the boss falls ("%d" = Glimmers).
@export_multiline var victory_text: String = "The goblin chief is beaten! The shrine's heart is safe again. (+%d Glimmers)"

var boss   ## an Enemy: GoblinBoss, SandScorpion: signals health_changed/phase_changed/defeated, awaken()
var bar: BossBar
var _started := false
var _over := false


func _ready() -> void:
	var g := _gate()
	if g:
		g.open(true)   # the gate only closes during the fight
	if GameState.get_flag(flag):
		_over = true
		return
	for p in reveal_on_victory:
		_set_present(get_node_or_null(p), false)


func _physics_process(_delta: float) -> void:
	if _started or _over:
		return
	var p := get_tree().get_first_node_in_group(&"player") as Node2D
	if p == null or GameArea.room_of(p.global_position) != room:
		return
	var area := get_parent() as GameArea
	if area and area.is_transitioning():
		return
	if p.global_position.y < trigger_line:
		_start_fight(p)


func _gate() -> Door:
	return get_node_or_null(gate) as Door


# ------------------------------------------------------------------ intro

func _start_fight(p: Node2D) -> void:
	_started = true
	if p.has_method(&"lock"):
		p.lock(true)
	var vfx := get_node_or_null(^"/root/VFX")
	# the gate slams down behind her
	var g := _gate()
	Audio.push_music(&"", 0.5)   # silence while the gate falls; the fight track starts with the roar
	if g:
		g.close()
		var spr := g.get_node_or_null(^"Sprite") as Node2D
		if spr:
			spr.position.y = -26.0
			var tw := create_tween()
			tw.tween_property(spr, "position:y", 0.0, 0.14).set_ease(Tween.EASE_IN)
			await tw.finished
		if vfx:
			vfx.spawn(&"poof", g.global_position, 0.0)
			vfx.shake(3.0, 0.2)
	await _wait(0.55)
	# the chief drops from the ceiling
	boss = boss_scene.instantiate()
	var spot := get_node_or_null(spawn_marker) as Node2D
	boss.position = spot.global_position if spot else Vector2(room) * Vector2(GameState.ROOM_SIZE) + Vector2(240, 120)
	boss.set(&"_air_height", 240.0)
	(get_parent() as GameArea).entities().add_child(boss)
	boss.health_changed.connect(_on_boss_health)
	boss.phase_changed.connect(_on_phase)
	boss.defeated.connect(_on_victory)
	boss._apply_air()
	var drop := create_tween()
	drop.tween_property(boss, "_air_height", 0.0, 0.45).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	drop.parallel().tween_method(func(_v): boss._apply_air(), 0.0, 1.0, 0.45)
	await drop.finished
	boss._apply_air()
	Audio.sfx(&"boss_smash")
	if vfx:
		vfx.spawn(&"dirt-explosion", boss.global_position + Vector2(0, 4), 0.0)
		vfx.shake(6.0, 0.4)
	await _wait(0.5)
	# roar + name plate
	bar = BossBar.new()
	add_child(bar)
	bar.show_for(boss.display_name, boss.hp, boss.max_hp)
	if vfx:
		vfx.spawn(&"exclamation", boss.global_position + Vector2(0, -66), 0.0)
	boss._play(&"attack", true)
	boss.sprite.speed_scale = 0.6
	Audio.sfx(&"boss_roar")
	Audio.push_music(&"boss", 0.2)
	await _wait(1.0)
	if not is_instance_valid(boss):
		return
	boss._play(&"idle", true)
	if is_instance_valid(p) and p.has_method(&"lock"):
		p.lock(false)
	boss.awaken()


# ------------------------------------------------------------------ during the fight

func _on_boss_health(hp: int, max_hp: int) -> void:
	if bar:
		bar.set_health(hp, max_hp)


func _on_phase(_phase: int) -> void:
	if bar:
		bar.set_rage(true)
	if minion_scene == null:
		return
	await _wait(0.6)
	var vfx := get_node_or_null(^"/root/VFX")
	for path in minion_spots:
		var m := get_node_or_null(path) as Node2D
		if m == null or _over:
			continue
		var e: Node2D = minion_scene.instantiate()
		e.position = m.global_position
		e.add_to_group(&"boss_minion")
		(get_parent() as GameArea).entities().add_child(e)
		Audio.sfx(&"bat_screech")
		if vfx:
			vfx.spawn(&"poof", m.global_position, 0.0)


# ------------------------------------------------------------------ victory

func _on_victory() -> void:
	_over = true
	GameState.set_flag(flag)
	Audio.push_music(&"", 0.3)
	if bar:
		bar.hide_bar()
	var vfx := get_node_or_null(^"/root/VFX")
	for e in get_tree().get_nodes_in_group(&"boss_minion"):
		if is_instance_valid(e):
			if vfx:
				vfx.spawn(&"poof", e.global_position, 0.0)
			e.queue_free()
	await _wait(0.6)
	Audio.jingle(&"victory")
	var g := _gate()
	if g:
		g.open()
	# the shrine's treasure appears where it waited
	var first := true
	for p in reveal_on_victory:
		var n := get_node_or_null(p) as Node2D
		if n == null:
			continue
		_set_present(n, true)
		if vfx:
			vfx.spawn(&"mana-burst" if first else &"collect-burst", n.global_position, 0.0)
		first = false
		var tw := n.create_tween()
		var y := n.position.y
		n.position.y = y - 40.0
		n.modulate.a = 0.0
		tw.tween_property(n, "position:y", y, 0.5).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(n, "modulate:a", 1.0, 0.25)
	if glimmer_reward > 0:
		GameState.add_glimmers(glimmer_reward)
	if quest_id != &"" and GameState.is_quest_active(quest_id) and GameState.quest_stage(quest_id) < quest_stage_after:
		GameState.advance_quest(quest_id, quest_stage_after)
	await _wait(0.9)
	Audio.clear_music_stack()
	Audio.pop_music(1.5)
	GameState.say(victory_text % glimmer_reward if victory_text.contains("%d") else victory_text)
	var sm := get_node_or_null(^"/root/SaveManager")
	if sm and sm.has_method(&"autosave"):
		sm.autosave()


func _spot_pos() -> Vector2:
	var spot := get_node_or_null(spawn_marker) as Node2D
	return spot.global_position if spot else global_position


## Hides a node completely (no drawing, no collision, no pickups) or brings it back.
func _set_present(n: Node, on: bool) -> void:
	if n == null:
		return
	if n is CanvasItem:
		(n as CanvasItem).visible = on
	n.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED


func _wait(t: float) -> void:
	await get_tree().create_timer(t, false).timeout
