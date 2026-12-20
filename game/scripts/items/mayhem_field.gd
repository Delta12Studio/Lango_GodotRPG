extends Node2D
## Short-lived terrain. Reactions are queued as nodes so reset cancels them too.
const LIMIT := 14
## Pools are ellipses on the floor, like every other shape in the low top-down view.
const SQUASH := 0.7
const DRY_TIME := 0.45
const SHADER := preload("res://assets/vfx/shaders/mayhem_ground.gdshader")
const TILES := preload("res://assets/vfx/mayhem/ground.png")
## Tile in ground.png, rim colour, and how fast the surface drifts (px/s).
## Steam has no ground of its own, only vapour.
const GROUND := {
	"water": [0, Color("#12607f"), 3.0], "charge": [0, Color("#fff07a"), 10.0],
	"ice": [1, Color("#2f6f9c"), 0.0], "mud": [2, Color("#24140f"), 0.0],
	"fire": [3, Color("#0d0c20"), 0.0], "lava": [4, Color("#4a0f12"), 3.0],
}
var kind: String
var radius: float
var life := 2.6
var tick := 0.0
var burst := ""
var exclude := 0
var pulses := 0
var age := 0.0
## Radius as drawn right now. Hits use it too, so a pool only reaches as far as it looks.
var _size := 0.0
var _floor: Array[ShaderMaterial] = []


static func clear_path(source: Node2D, a: Vector2, b: Vector2) -> bool:
	if not is_instance_valid(source) or not source.is_inside_tree():
		return false
	var ray := PhysicsRayQueryParameters2D.create(a, b, 1 | 32)
	ray.hit_from_inside = true
	return source.get_world_2d().direct_space_state.intersect_ray(ray).is_empty()


static func react(source: Node2D, pos: Vector2, reach: float, key: String) -> void:
	for f in source.get_tree().get_nodes_in_group(&"mayhem_field"):
		if f.is_queued_for_deletion() or f.burst != "" or not f.covers(pos, reach):
			continue
		if not clear_path(source, pos, f.global_position):
			continue
		var next: String = f.kind
		if f.kind in ["water", "mud", "charge"]:
			if key.contains("I"):
				next = "ice"
			elif key.contains("L"):
				next = "charge"
			elif key.contains("F"):
				next = "fire" if f.kind == "mud" else "steam"
		elif f.kind in ["fire", "lava"] and (key.contains("W") or key.contains("I")):
			next = "steam"
		elif f.kind == "ice" and key.contains("F"):
			next = "water"
		if next != f.kind:
			f.kind = next
			f.life = 1.8
			f.tick = 0.0
			f.pulses = 0
			f._paint()


static func place(source: Node2D, pos: Vector2, type: String, size: float = 32.0) -> void:
	if not is_instance_valid(source) or not source.is_inside_tree() or not ElementMagic.world_active(source.get_tree()):
		return
	var arena := source.get_tree().get_first_node_in_group(&"element_arena") as CombatTrials
	var player := source.get_tree().get_first_node_in_group(&"player") as Node2D
	if GameArea.room_of(pos) != GameArea.room_of(player.global_position):
		return
	if arena and not arena.floor_rect.has_point(arena.to_local(pos)):
		return
	var fields := source.get_tree().get_nodes_in_group(&"mayhem_field")
	var live := 0
	var oldest: Node2D
	for f in fields:
		if f.is_queued_for_deletion():
			continue
		live += 1
		if oldest == null or f.life < oldest.life:
			oldest = f
		if f.kind == type and f.global_position.distance_to(pos) < size * 0.72:
			f.life = 2.6
			f._resize()
			return
	if live >= LIMIT:
		# The newest spell always leaves its mark; the pool closest to drying up makes room.
		oldest.remove_from_group(&"mayhem_field")
		oldest.queue_free()
	var node := new()
	node.kind = type
	node.radius = size
	# Room-local Entities is stable even if the source is a projectile or a dying foe.
	var parent: Node2D = arena if arena else player.get_parent()
	node.position = parent.to_local(pos)
	parent.add_child(node)


static func arm(foe: Enemy) -> void:
	if not foe.died.is_connected(_detonate):
		foe.died.connect(_detonate)


static func _detonate(foe: Enemy) -> void:
	if ElementStatus.of(foe).burning > 0.0:
		_burst(foe, "F")


static func shatter(foe: Enemy, thermal: bool) -> void:
	var st := ElementStatus.of(foe)
	st.thaw()
	st.number_tag = "MELT" if thermal else "BREAK"
	_burst(foe, "FW" if thermal else "I")


static func conduct(foe: Enemy) -> void:
	_burst(foe, "L")


static func _burst(foe: Enemy, key: String) -> void:
	var tree := foe.get_tree()
	if not ElementMagic.world_active(tree) or tree.get_node_count_in_group(&"mayhem_burst") >= 8:
		return
	var node := new()
	node.burst = key
	node.exclude = foe.get_instance_id()
	node.radius = 64.0 if key == "L" else 38.0
	tree.get_first_node_in_group(&"player").get_parent().add_child(node)
	node.global_position = foe.global_position


func _ready() -> void:
	add_to_group(&"mayhem_effect")
	add_to_group(&"mayhem_burst" if burst != "" else &"mayhem_field")
	if burst == "":
		for rim in [true, false]:
			var patch := ColorRect.new()
			patch.mouse_filter = Control.MOUSE_FILTER_IGNORE
			patch.size = Vector2.ONE * ceilf(radius * 2.0 + 12.0)
			patch.position = -(patch.size * 0.5).floor()
			patch.z_as_relative = false
			patch.z_index = -7 if rim else -6   # above the tiles, under boss telegraphs and everyone's feet
			var mat := ShaderMaterial.new()
			mat.shader = SHADER
			mat.set_shader_parameter(&"tiles", TILES)
			mat.set_shader_parameter(&"squash", SQUASH)
			mat.set_shader_parameter(&"rim", rim)
			var arena := get_parent() as CombatTrials
			if arena:
				var sand := arena.get_global_transform() * arena.floor_rect
				mat.set_shader_parameter(&"sand_min", sand.position)
				mat.set_shader_parameter(&"sand_max", sand.end)
			else:
				var corner := Vector2(GameArea.room_of(global_position)) * Vector2(GameState.ROOM_SIZE)
				mat.set_shader_parameter(&"sand_min", corner)
				mat.set_shader_parameter(&"sand_max", corner + Vector2(GameState.ROOM_SIZE))
			patch.material = mat
			add_child(patch)
			_floor.append(mat)
		_paint()


## True if `point` is on this pool, give or take `slack` pixels.
func covers(point: Vector2, slack := 0.0) -> bool:
	return ((point - global_position) * Vector2(1.0, 1.0 / SQUASH)).length() <= _size + slack


func _paint() -> void:
	var look: Array = GROUND.get(kind, [])
	for mat in _floor:
		if not look.is_empty():
			mat.set_shader_parameter(&"tile", float(look[0]))
			mat.set_shader_parameter(&"rim_color", look[1])
			mat.set_shader_parameter(&"flow", look[2])
	for patch in get_children():
		patch.visible = not look.is_empty()
	_resize()


## Pools spread out when they land and shrink as they dry: no see-through pixels.
func _resize() -> void:
	_size = radius * minf(minf(0.5 + age * 5.0, 1.0), life / DRY_TIME)
	for mat in _floor:
		mat.set_shader_parameter(&"centre", global_position)
		mat.set_shader_parameter(&"radius", _size)


func _physics_process(delta: float) -> void:
	if not ElementMagic.world_active(get_tree()):
		queue_free()
		return
	life -= delta
	tick -= delta
	age += delta
	if burst == "" and (age < 0.2 or life < DRY_TIME):
		_resize()
	if life <= 0.0:
		queue_free()
		return
	if tick > 0.0:
		return
	tick = 0.55
	var at := global_position
	var effect: StringName = {"I": &"ice-shatter", "F": &"fire-ring", "FW": &"geyser", "L": &"zap-hit"}.get(burst,
			{"steam": &"poof", "lava": &"fire-ring", "charge": &"zap-hit", "fire": &"fire-ring",
			"ice": &"ice-spikes", "water": &"splash", "mud": &"dirt-explosion"}.get(kind, &""))
	if burst != "" or pulses == 2:
		var accent := VfxPlus.spawn(effect, at, 0.33 if burst != "" else 0.22, 0.08, 0, get_parent())
		if accent:
			accent.z_index = -1
	if kind == "steam":
		for i in 2:
			var puff := Vector2.RIGHT.rotated((pulses * 2 + i) * 2.4) * radius * 0.6
			VfxPlus.spawn(&"poof", at + puff * Vector2(1.0, SQUASH), 0.5, 0.0, 0, get_parent())
	pulses += 1
	var remaining := 3 if burst == "L" else 6
	for e in ElementCaster.foes(get_tree()):
		if e.get_instance_id() == exclude or not _reaches(e.global_position) or not clear_path(self, at, e.global_position):
			continue
		var st := ElementStatus.of(e)
		if burst == "L":
			if st.wet <= 0.0:
				continue
			ElementCaster.draw_arc(at, e.global_position, get_parent())
		var key: String = burst if burst != "" else {"fire":"F","lava":"F","charge":"L","steam":"FW"}.get(kind, "")
		if key != "":
			var hit := ElementHit.new(key)
			hit.secondary = true
			hit.strike(e, 2 if burst != "" or kind == "lava" else 1, self)
			remaining -= 1
			if remaining <= 0:
				break
		elif kind == "water":
			st.soak(3.0)
		elif kind == "ice" and pulses == 1:
			st.chill(2)
		elif kind in ["ice", "mud"]:
			st.bogged = 0.8
	if burst != "":
		queue_free()


func _reaches(point: Vector2) -> bool:
	return global_position.distance_to(point) <= radius if burst != "" else covers(point, 3.0)
