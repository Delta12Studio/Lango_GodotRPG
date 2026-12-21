class_name CollisionDebug
extends Node2D
## Arena tool: outlines everything that blocks movement. Walls (the tiles' own collision
## polygons) in blue, bodies in yellow. Drawn by hand, so it also works in release builds.

static var enabled := false
const WALL := Color(0.35, 0.65, 1.0)
const BODY := Color(1.0, 0.85, 0.3)
const REFRESH := 0.25   ## seconds between searches for new bodies

var _walls: Array[PackedVector2Array] = []
var _bodies: Array[Node] = []
var _t := 0.0
var _drew := false


func _ready() -> void:
	z_index = 3998
	z_as_relative = false
	process_mode = Node.PROCESS_MODE_ALWAYS


func _process(delta: float) -> void:
	if not enabled:
		if _drew:
			queue_redraw()
		return
	_t -= delta
	if _t <= 0.0:
		_t = REFRESH
		var area := get_parent().get_parent()
		if _walls.is_empty():
			for layer in area.find_children("*", "TileMapLayer", true, false):
				_trace(layer)
		_bodies = area.find_children("*", "PhysicsBody2D", true, false)
	queue_redraw()


func _trace(layer: TileMapLayer) -> void:
	for cell in layer.get_used_cells():
		var data := layer.get_cell_tile_data(cell)
		if data == null:
			continue
		for physics in layer.tile_set.get_physics_layers_count():
			for i in data.get_collision_polygons_count(physics):
				var points := data.get_collision_polygon_points(physics, i)
				if points.size() < 3:
					continue
				points.append(points[0])
				_walls.append(layer.global_transform * (Transform2D(0.0, layer.map_to_local(cell)) * points))


func _draw() -> void:
	_drew = enabled
	if not enabled:
		return
	draw_set_transform_matrix(global_transform.affine_inverse())
	for wall in _walls:
		draw_polyline(wall, WALL, 1.0)
	for body in _bodies:
		if not is_instance_valid(body) or not body.is_visible_in_tree():
			continue
		for shape in body.get_children():
			if shape is CollisionShape2D and not shape.disabled and shape.shape:
				draw_set_transform_matrix(global_transform.affine_inverse() * shape.global_transform)
				shape.shape.draw(get_canvas_item(), Color(BODY, 0.45))
			elif shape is CollisionPolygon2D and not shape.disabled and shape.polygon.size() >= 3:
				draw_set_transform_matrix(global_transform.affine_inverse() * shape.global_transform)
				draw_colored_polygon(shape.polygon, Color(BODY, 0.45))
	draw_set_transform_matrix(Transform2D.IDENTITY)
