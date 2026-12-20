class_name GameArea
extends Node2D
## One area (the overworld, a dungeon...): a grid of screen-sized rooms.
##
## Layout contract (see STUDIO.md):
##   <Area> (this script)
##     Ground, Walls, ... : TileMapLayer(s)      - collision comes from the TileSet
##     Entities           : Node2D, y_sort_enabled - props, enemies; the player is put here
##     Spawns             : Marker2D children named like "start", "from_dungeon"
## Room (x, y) covers pixels [x*480, (x+1)*480) x [y*272, (y+1)*272).
## Anything in group "room_entity" is only active while its room is on screen.

signal room_changed(room: Vector2i)

@export var area_name: String = "Area"
@export var ambient: Color = Color.WHITE   ## tint (day/night/dungeon); VFX/weather may override
## Music track (file name in assets/audio/music). Empty: Audio picks one from the scene's file name.
@export var music: StringName = &""
## Per-room music, {Vector2i(room): &"track"}: e.g. a village inside the overworld.
@export var room_music: Dictionary = {}

var current_room := Vector2i.ZERO
var player: Node2D
var camera: RoomCamera
var _transitioning := false
var _slide: Tween


func entities() -> Node2D:
	return $Entities


func spawn_position(spawn: StringName) -> Vector2:
	var s := get_node_or_null(NodePath("Spawns/" + String(spawn)))
	if s == null:
		s = get_node_or_null(^"Spawns/start")
	return (s as Node2D).global_position if s else Vector2(240, 136)


static func room_of(pos: Vector2) -> Vector2i:
	var s := Vector2(GameState.ROOM_SIZE)
	return Vector2i(floori(pos.x / s.x), floori(pos.y / s.y))


func begin(p: Node2D, cam: RoomCamera) -> void:
	player = p
	camera = cam
	current_room = room_of(p.global_position)
	cam.snap_to(current_room)
	_apply_room_activity()
	GameState.visit_room(scene_file_path, current_room)
	room_changed.emit(current_room)


func _physics_process(_delta: float) -> void:
	if player == null or _transitioning or not is_instance_valid(player):
		return
	var r := room_of(player.global_position)
	if r != current_room:
		_transition(r)


func _transition(r: Vector2i) -> void:
	_transitioning = true
	get_tree().call_group(&"mayhem_effect", &"queue_free")
	var dir := Vector2(r - current_room)
	var old := current_room
	current_room = r
	if player.has_method(&"lock"):
		player.lock(true)
	# Show both rooms during the slide, freeze everything else.
	for e in get_tree().get_nodes_in_group(&"room_entity"):
		if _entity_room(e) == r and e.has_method(&"set_room_active"):
			e.set_room_active(false)
			e.visible = true
	var tw := camera.slide_to(r)
	_slide = tw
	var target: Vector2 = player.global_position + dir * 18.0
	tw.parallel().tween_property(player, "global_position", target, 0.55)
	await tw.finished
	if not is_inside_tree():
		return
	if player.has_method(&"lock"):
		player.lock(false)
	_reset_room(old)
	_apply_room_activity()
	_transitioning = false
	GameState.visit_room(scene_file_path, r)
	room_changed.emit(r)


func _reset_room(r: Vector2i) -> void:
	for e in get_tree().get_nodes_in_group(&"room_entity"):
		if e.has_method(&"reset_enemy") and _entity_room(e) == r:
			e.reset_enemy()


func is_transitioning() -> bool:
	return _transitioning


func _exit_tree() -> void:
	# a warp during a room slide must not keep dragging the player into the next area
	if _slide and _slide.is_valid():
		_slide.kill()


func _entity_room(e: Node2D) -> Vector2i:
	if "home" in e and e.get_parent() is Node2D:
		return room_of((e.get_parent() as Node2D).to_global(e.home))
	return room_of(e.global_position)


func _apply_room_activity() -> void:
	for e in get_tree().get_nodes_in_group(&"room_entity"):
		var on := _entity_room(e) == current_room
		if e.has_method(&"set_room_active"):
			e.set_room_active(on)
		e.visible = on
