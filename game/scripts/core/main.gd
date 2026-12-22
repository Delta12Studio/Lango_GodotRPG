extends Node
## Root scene: owns the current area, the player, the camera and the UI layers.
## UI scenes are optional and plugged in by path (see STUDIO.md):
##   res://scenes/ui/hud.tscn, res://scenes/ui/touch_controls.tscn, res://scenes/ui/dialogue.tscn

const PLAYER_SCENE := preload("res://scenes/player/kiana.tscn")
const UI_SCENES := ["res://scenes/ui/hud.tscn", "res://scenes/ui/dialogue.tscn", "res://scenes/ui/touch_controls.tscn",
		"res://scenes/ui/pause_menu.tscn", "res://scenes/ui/shop.tscn", "res://scenes/ui/world_map.tscn"]

@onready var world: Node2D = $World
@onready var camera: RoomCamera = $Camera
@onready var fade: ColorRect = $Fade/Rect

var area: GameArea
var player: Kiana
var _busy := false


func _ready() -> void:
	add_to_group(&"main")
	world.add_sibling(HitboxDebug.new())
	if GameMode.is_arena():
		# Keep gameplay and UI layout in original units. The viewport samples two
		# art pixels per unit, even in a small browser or a resized window.
		var window := get_window()
		window.content_scale_size = ArenaMode.DISPLAY_SIZE
		window.content_scale_stretch = Window.CONTENT_SCALE_STRETCH_FRACTIONAL
		camera.zoom = ArenaMode.ART_SCALE
		$UI.scale = ArenaMode.ART_SCALE
		ArenaMode.begin_session()
	for p in ArenaMode.UI_SCENES if GameMode.is_arena() else UI_SCENES:
		if ResourceLoader.exists(p):
			var panel := load(p).instantiate() as Control
			if GameMode.is_arena():
				ArenaMode.fit_ui(panel)
			if GameMode.is_arena() and p.ends_with("/touch_controls.tscn"):
				# Keep touch hit targets in viewport space, including global_rect.
				var touch := CanvasLayer.new()
				touch.layer = $UI.layer + 1
				add_child(touch)
				panel.scale = ArenaMode.ART_SCALE
				touch.add_child(panel)
			else:
				$UI.add_child(panel)
	GameState.player_died.connect(_on_player_died)
	await change_area(GameState.spawn_area, GameState.spawn_point, false)


func change_area(path: String, spawn: StringName, with_fade := true) -> void:
	if _busy:
		return
	_busy = true
	if GameMode.is_arena():
		path = ArenaMode.AREA
		spawn = ArenaMode.SPAWN
	if player:
		player.lock(true)
		get_tree().call_group(&"mayhem_effect", &"queue_free")
	if with_fade:
		await _fade_to(1.0)
	if area:
		if player and player.get_parent():
			player.get_parent().remove_child(player)
		area.queue_free()
		await get_tree().process_frame
	area = load(path).instantiate()
	if GameMode.is_arena():
		ArenaMode.prepare_area(area)
	else:
		Sandbox.prepare_area(area, path)
	world.add_child(area)
	if player == null:
		player = PLAYER_SCENE.instantiate()
	area.entities().add_child(player)
	player.global_position = area.spawn_position(spawn)
	player.velocity = Vector2.ZERO
	GameState.spawn_area = path
	GameState.spawn_point = spawn
	area.begin(player, camera)
	Audio.enter_area(area)
	if GameMode.is_arena():
		await ArenaMode.warm_up(player)
	await _fade_to(0.0)
	player.lock(false)
	if GameMode.is_arena() and with_fade:
		player.cast_pose(&"respawn")
	_busy = false


func _fade_to(a: float) -> void:
	fade.show()
	var tw := create_tween()
	tw.tween_property(fade, "color:a", a, ArenaMode.FADE if GameMode.is_arena() else 0.3)
	await tw.finished
	fade.visible = a > 0.0   # a clear layer still costs a full screen of drawing every frame


## Arena mode: a fresh arena and a fresh Kiana, then the last encounter again.
func restart_arena() -> void:
	if _busy:
		return
	var menu := get_tree().get_first_node_in_group(&"pause_menu")
	if menu:
		menu.close()   # its rows belong to the arena that is about to go
	get_tree().paused = false
	Sandbox.refill()
	var old := player
	if old:
		old.lock(true)
	player = null
	get_tree().call_group(&"mayhem_effect", &"queue_free")
	await change_area(ArenaMode.AREA, ArenaMode.SPAWN)
	var trials := get_tree().get_first_node_in_group(&"combat_trials") as CombatTrials
	if trials:
		trials.replay(ArenaMode.encounter)


func _on_player_died() -> void:
	if GameMode.is_arena():
		# Waits while a menu is open. Real time, so slow motion does not stretch it.
		var fallen := player
		await get_tree().create_timer(ArenaMode.DEATH_PAUSE, false, false, true).timeout
		if is_instance_valid(fallen) and player == fallen:   # not restarted by hand in the meantime
			restart_arena()
		return
	await get_tree().create_timer(1.4).timeout
	GameState.say("Kiana takes a deep breath and gets back up...")
	GameState.heal(GameState.max_health)
	var old := player
	player = null
	if old:
		old.queue_free()
	_busy = false
	area = await _reload_keep_flags()


func _reload_keep_flags() -> GameArea:
	await change_area(GameState.spawn_area, GameState.spawn_point)
	return area



## Debug builds only: F9 warps straight to the combat arena (the training ground).
const ARENA := "res://scenes/levels/training_ground.tscn"


func _unhandled_key_input(event: InputEvent) -> void:
	if OS.is_debug_build() and event is InputEventKey and event.pressed and not event.echo \
			and event.keycode == KEY_F9 and not _busy and player:
		get_viewport().set_input_as_handled()
		if GameMode.is_arena():
			restart_arena()
		else:
			change_area(ARENA, &"start")
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_R \
			and GameMode.is_arena() and not get_tree().paused:
		get_viewport().set_input_as_handled()
		restart_arena()
