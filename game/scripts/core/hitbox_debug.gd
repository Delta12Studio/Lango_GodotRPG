class_name HitboxDebug
extends Node2D
## Draws every Hitbox (red) and Hurtbox (green) shape in the world when enabled.
## Toggle: F3 (action "debug_hitboxes"), or open the web build with ?hitboxes in the URL.

static var enabled := false


func _ready() -> void:
	z_index = 4000
	z_as_relative = false
	process_mode = Node.PROCESS_MODE_ALWAYS
	if OS.has_feature("web"):
		var q = JavaScriptBridge.eval("window.location.search", true)
		if typeof(q) == TYPE_STRING and String(q).contains("hitboxes"):
			enabled = true


func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed(&"debug_hitboxes"):
		enabled = not enabled
		queue_redraw()


func _process(_d: float) -> void:
	if enabled or _drew:
		queue_redraw()

var _drew := false


func _draw() -> void:
	_drew = enabled
	if not enabled:
		return
	for a in get_tree().get_nodes_in_group(&"debug_hurtbox"):
		_draw_area(a, Color(0.2, 1.0, 0.4, 0.35), false)
	for a in get_tree().get_nodes_in_group(&"debug_hitbox"):
		_draw_area(a, Color(1.0, 0.15, 0.2, 0.45), not (a as Hitbox).active)


func _draw_area(a: Area2D, col: Color, inactive: bool) -> void:
	if not a.is_visible_in_tree():
		return
	if inactive:
		col.a *= 0.25
	for c in a.get_children():
		if c is CollisionShape2D and not c.disabled and c.shape:
			draw_set_transform_matrix(c.global_transform)
			c.shape.draw(get_canvas_item(), col)
		elif c is CollisionPolygon2D and not c.disabled and c.polygon.size() >= 3:
			draw_set_transform_matrix(c.global_transform)
			draw_colored_polygon(c.polygon, col)
			var outline: PackedVector2Array = c.polygon.duplicate()
			outline.append(c.polygon[0])
			draw_polyline(outline, Color(col, 1.0), 1.0)
	draw_set_transform_matrix(Transform2D.IDENTITY)
