class_name RopeTarget
extends Area2D
## A rope tied up out of reach: a hanging cache, a hauled-up ladder, a hatch or a
## gate's counterweight. Only an arrow can cut it (Arrow calls arrow_hit()).
## Cutting calls open() on every node in `targets` and stays cut via `flag`.
## The rope hangs `length` px above this node; the node sits where the arrow meets it.

signal cut

@export var targets: Array[NodePath] = []
@export var flag: StringName = &""
@export var length := 22.0
@export var color := Color(0.62, 0.47, 0.27)
@export var cut_message := ""

var is_cut := false


func _ready() -> void:
	collision_layer = 64      # trigger: arrows look for arrow_hit() here
	collision_mask = 0
	monitoring = false
	var shape := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = Vector2(8, length + 6)
	shape.shape = box
	shape.position = Vector2(0, -length * 0.5)
	add_child(shape)
	z_index = 1
	if flag == &"":
		flag = StringName("rope_" + str(get_path()).md5_text().left(8))
	if GameState.get_flag(flag):
		is_cut = true
		_open_targets(true)


func arrow_hit(_arrow: Node) -> void:
	if is_cut:
		return
	is_cut = true
	GameState.set_flag(flag)
	Audio.sfx(&"switch_press")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"hit-spark", global_position + Vector2(0, -length * 0.5), 0.0)
	queue_redraw()
	cut.emit()
	if cut_message != "":
		SecretMarker.announce(self, cut_message)
	_open_targets(false)


func _open_targets(silent: bool) -> void:
	for t in targets:
		var n := get_node_or_null(t)
		if n and n.has_method(&"open"):
			n.open(silent)
	queue_redraw()


func _draw() -> void:
	var dark := color.darkened(0.45)
	if is_cut:
		# A frayed stub left on the knot.
		draw_line(Vector2(0, -length), Vector2(0, -length + 5), dark, 2.0)
		draw_line(Vector2(0, -length + 5), Vector2(-1, -length + 7), color, 1.0)
		draw_line(Vector2(0, -length + 5), Vector2(1, -length + 8), color, 1.0)
		return
	draw_line(Vector2(0, -length), Vector2(0, 0), dark, 3.0)
	draw_line(Vector2(0, -length), Vector2(0, 0), color, 1.0)
	for y in range(int(-length) + 3, 0, 4):   # twist marks
		draw_line(Vector2(-1, y), Vector2(1, y + 1), dark, 1.0)
	draw_circle(Vector2(0, -length), 2.0, dark)
