class_name SandDrain
extends Node2D
## A quicksand pool in the Sunscar Temple that a sluice can empty: open() (from a
## floor switch or a sun crystal) pours the sand away through the floor. The
## pool's own `Quicksand` area goes, and every quicksand tile inside `rect`
## (local, pixels; one tile of border is included) becomes plain floor.
## `flag` keeps it drained.

@export var rect: Rect2 = Rect2(0, 0, 64, 64)
@export var quicksand: NodePath
@export var ground: NodePath = ^"../Ground"
## Atlas source/coords of the plain floor tile that replaces the sand.
@export var floor_source: int = 1
@export var floor_atlas: Vector2i = Vector2i.ZERO
## The TileSet source the quicksand tiles come from (only those are replaced).
@export var sand_source: int = 1
@export var flag: StringName = &""

var drained := false


func _ready() -> void:
	if flag == &"":
		flag = StringName("drain_" + str(get_path()).md5_text().left(8))
	if GameState.get_flag(flag):
		drained = true
		_swap_tiles()
		var q := get_node_or_null(quicksand)
		if q:
			q.queue_free()


func open(silent := false) -> void:
	if drained:
		return
	drained = true
	GameState.set_flag(flag)
	var q := get_node_or_null(quicksand)
	if q and q.has_method(&"drain"):
		q.drain()
	if silent:
		_swap_tiles()
		return
	Audio.sfx(&"sand_drain")
	var vfx := get_node_or_null(^"/root/VFX")
	# the sand sinks away from the middle outwards in three waves of dust
	var r := Rect2(global_position + rect.position, rect.size)
	for wave in 3:
		if vfx:
			for i in 6:
				var p := r.position + Vector2(randf() * r.size.x, randf() * r.size.y)
				vfx.spawn(&"dirt-explosion", p, 0.0)
			if wave == 0:
				vfx.shake(2.0, 0.6)
		await get_tree().create_timer(0.25, false).timeout
	_swap_tiles()
	if vfx:
		vfx.spawn(&"poof", r.get_center(), 0.0)
	Audio.jingle(&"secret")


func _swap_tiles() -> void:
	var layer := get_node_or_null(ground) as TileMapLayer
	if layer == null:
		return
	var r := Rect2(global_position + rect.position, rect.size).grow(16.0)
	var a := layer.local_to_map(layer.to_local(r.position))
	var b := layer.local_to_map(layer.to_local(r.end))
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			var c := Vector2i(x, y)
			if layer.get_cell_source_id(c) == sand_source and layer.get_cell_atlas_coords(c) != floor_atlas:
				layer.set_cell(c, floor_source, floor_atlas)
