extends Node2D
## Short-lived terrain. Reactions are queued as nodes so reset cancels them too.
const REACTION := preload("res://scripts/vfx/directional_reactions.gd")
const PATCHES := {
	"lava": ["molten_ground", "form", "cool", 0.96],
	"charge": ["charged_water", "charge", "end", 0.48],
	"mud": ["mud_formation", "form", "dry", 0.70],
}
const LIMIT := 14
## Pools are ellipses on the floor, like every other shape in the low top-down view.
const SQUASH := 0.7
const DRY_TIME := 0.45
const SHADER := preload("res://assets/vfx/shaders/mayhem_ground.gdshader")
const TILES := preload("res://assets/vfx/mayhem/ground.png")
## Tile in ground.png, rim colour, and how fast the surface drifts (px/s).
## Steam uses only a rim and animated wisps.
const GROUND := {
	"steam": [0, Color("#abd2e3"), 0.0],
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
var _overlay: Node2D
var _drying := false
var _reaction := ""
var _floor: Array[ShaderMaterial] = []
var _clipped := PackedVector2Array()
var _bounds: Rect2
var _frost_hits := {}
const SOLIDS := 1 | 32


static func clear_path(source: Node2D, a: Vector2, b: Vector2) -> bool:
	if not is_instance_valid(source) or not source.is_inside_tree():
		return false
	var ray := PhysicsRayQueryParameters2D.create(a, b, SOLIDS)
	ray.hit_from_inside = true
	return source.get_world_2d().direct_space_state.intersect_ray(ray).is_empty()


static func react(source: Node2D, pos: Vector2, reach: float, key: String) -> void:
	for f in source.get_tree().get_nodes_in_group(&"mayhem_field"):
		if f.is_queued_for_deletion() or f.burst != "" or not f.covers(pos, reach):
			continue
		if not clear_path(source, pos, f.global_position):
			continue
		var next: String = f.kind
		if f.kind == "fire" and key.contains("E") and not key.contains("W"):
			next = "lava"
		elif f.kind in ["water", "mud", "charge"]:
			if key.contains("I"):
				next = "ice"
			elif key.contains("L"):
				next = "charge"
			elif key.contains("F"):
				next = "fire" if f.kind == "mud" else "steam"
			elif key.contains("E"):
				next = "mud"
		elif f.kind in ["fire", "lava"] and (key.contains("W") or key.contains("I")):
			next = "steam"
		elif f.kind == "ice" and key.contains("F"):
			next = "water"
		if next != f.kind:
			f.kind = next
			f.life = 1.8
			f.tick = 0.0
			f.pulses = 0
			f._frost_hits.clear()
			f._paint()
			f._reaction_cue()


static func _blocked(source: Node2D, pos: Vector2) -> bool:
	var query := PhysicsPointQueryParameters2D.new()
	query.position = pos
	query.collision_mask = SOLIDS
	return not source.get_world_2d().direct_space_state.intersect_point(query, 1).is_empty()


static func place(source: Node2D, pos: Vector2, type: String, size: float = 32.0) -> void:
	if not is_instance_valid(source) or not source.is_inside_tree() or not ElementMagic.world_active(source.get_tree()):
		return
	var arena := source.get_tree().get_first_node_in_group(&"element_arena") as CombatTrials
	var player := source.get_tree().get_first_node_in_group(&"player") as Node2D
	if GameArea.room_of(pos) != GameArea.room_of(player.global_position):
		return
	if arena and not arena.floor_rect.has_point(arena.to_local(pos)):
		return
	if _blocked(source, pos):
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
		if f.kind == type and f.global_position.distance_to(pos) < size * 0.72 and clear_path(source, pos, f.global_position):
			f.life = 2.6
			if f._drying:
				f._paint()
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
	var status := ElementStatus.of(foe)
	if status.burning > 0.0 and (not GameMode.is_arena() or status.can_spread):
		status.can_spread = false
		_burst(foe, "F")


static func shatter(foe: Enemy, thermal: bool, electric := false) -> void:
	var st := ElementStatus.of(foe)
	st.thaw()
	st.number_tag = "MELT" if thermal else ("ARC" if electric else "BREAK")
	_burst(foe, "FW" if thermal else ("IL" if electric else "I"), "thermal_shock" if thermal else "")


static func conduct(foe: Enemy) -> void:
	_burst(foe, "L")


static func steam(foe: Enemy) -> void:
	ElementStatus.of(foe).number_tag = "STEAM"
	_burst(foe, "FW")


static func _burst(foe: Enemy, key: String, recipe := "") -> void:
	var tree := foe.get_tree()
	if not ElementMagic.world_active(tree) or tree.get_node_count_in_group(&"mayhem_burst") >= 8:
		return
	var node := new()
	node.burst = key
	node._reaction = recipe if recipe != "" else {
		"I":"crystal_shatter", "IL":"electric_shatter", "F":"combustion", "L":"conductive_chain", "FW":"steam_explosion"
	}[key]
	node.exclude = foe.get_instance_id()
	node.radius = 64.0 if key == "L" else 38.0
	tree.get_first_node_in_group(&"player").get_parent().add_child(node)
	node.global_position = foe.global_position


func _ready() -> void:
	add_to_group(&"mayhem_effect")
	add_to_group(&"mayhem_burst" if burst != "" else &"mayhem_field")
	if burst == "":
		var arena := get_parent() as CombatTrials
		var room := Vector2(GameState.ROOM_SIZE)
		_bounds = Rect2(Vector2(GameArea.room_of(global_position)) * room, room)
		if arena:
			_bounds = arena.get_global_transform() * arena.floor_rect
		for rim in [true, false]:
			var patch := Polygon2D.new()
			patch.z_as_relative = false
			patch.z_index = -7 if rim else -6   # above the tiles, under boss telegraphs and everyone's feet
			var mat := ShaderMaterial.new()
			mat.shader = SHADER
			mat.set_shader_parameter(&"tiles", TILES)
			mat.set_shader_parameter(&"squash", SQUASH)
			mat.set_shader_parameter(&"rim", rim)
			mat.set_shader_parameter(&"sand_min", _bounds.position)
			mat.set_shader_parameter(&"sand_max", _bounds.end)
			patch.material = mat
			add_child(patch)
			_floor.append(mat)
		_paint()
		_clip_floor()


## Ray fan trims the two shader passes together. Refresh on each pulse for moving blocks.
func _clip_floor() -> void:
	var space := get_world_2d().direct_space_state
	var ray := PhysicsRayQueryParameters2D.create(global_position, global_position, SOLIDS)
	var points := PackedVector2Array()
	for i in 48:
		var dir := Vector2.RIGHT.rotated(TAU * i / 48.0)
		var offset := dir * Vector2(1.0, SQUASH) * (radius + 6.0)
		ray.to = global_position + offset
		var hit := space.intersect_ray(ray)
		if not hit.is_empty():
			offset = hit.position - global_position
		points.append(offset)
	if _clipped != points:
		_clipped = points
		for patch in get_children():
			if patch is Polygon2D:
				patch.polygon = points
		if is_instance_valid(_overlay):
			_overlay.refresh()


func _reaction_cue() -> void:
	if kind in PATCHES:
		return
	if kind == "steam":
		REACTION.play(get_parent(), global_position, "steam_explosion", "burst", false, true)
		return
	var effect: StringName = {"ice":&"frost-nova", "fire":&"small-explosion", "water":&"splash"}[kind]
	var fx := VfxPlus.spawn(effect, global_position, clampf(radius / 100, 0.14, 0.38), 0.12, 0, get_parent())
	if fx:
		fx.z_index = -1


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
			mat.set_shader_parameter(&"charged", kind == "charge")
			mat.set_shader_parameter(&"steam", kind == "steam")
	for patch in get_children():
		if not patch is Polygon2D:
			continue
		patch.visible = not look.is_empty() and (kind != "steam" or patch.z_index == -6)
	if is_instance_valid(_overlay):
		_overlay.stop()
	_overlay = null
	_drying = false
	_resize()
	if kind in PATCHES:
		# Keep the dynamic shader footprint where the pool extends beyond
		# the 32-pixel authored core. Never stretch the painted frames.
		var spec: Array = PATCHES[kind]
		_overlay = REACTION.play(self, global_position, spec[0], spec[1], true)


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
	if kind in PATCHES and not _drying and life <= PATCHES[kind][3]:
		_drying = true
		if is_instance_valid(_overlay):
			_overlay.stop(PATCHES[kind][2])
	if life <= 0.0:
		queue_free()
		return
	if is_instance_valid(_overlay) and (age < 0.2 or life < DRY_TIME) and Engine.get_physics_frames() % 3 == 0:
		_overlay.refresh()
	if tick > 0.0:
		return
	tick = 0.55
	var at := global_position
	if burst == "" and pulses > 0:
		if _blocked(self, at):
			queue_free()
			return
		_clip_floor()
	var arena := get_tree().get_first_node_in_group(&"element_arena")
	if arena and arena.has_method(&"record_zone"):
		arena.record_zone(at, radius if burst != "" else _size)
	if burst != "":
		# Damage is immediate. Begin with the impact frame instead of an
		# anticipatory crack that would delay the visible contact.
		var phase := "shatter" if burst in ["I", "IL"] else ("surge" if burst == "L" else "burst")
		REACTION.play(get_parent(), at, _reaction, phase, false, true)
	elif pulses == 2 and kind in ["fire", "ice", "water"]:
		var effect: StringName = {"fire": &"fire-ring", "ice": &"ice-spikes", "water": &"splash"}[kind]
		var accent := VfxPlus.spawn(effect, at, 0.22, 0.08, 0, get_parent())
		if accent:
			accent.z_index = -1
	pulses += 1
	var remaining := 3 if burst == "L" else 6
	for e in ElementCaster.foes(get_tree()):
		if e.get_instance_id() == exclude or not _reaches(e.global_position) or not clear_path(self, at, e.global_position):
			continue
		var st := ElementStatus.of(e)
		if burst == "L":
			if st.wet <= 0.0:
				continue
		if burst in ["L", "IL"]:
			REACTION.conduct(get_parent(), at, e.global_position)
		elif kind == "charge":
			REACTION.play(e, e.global_position, "charged_water", "zap")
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
		elif kind == "ice" and not _frost_hits.has(e.get_instance_id()):
			_frost_hits[e.get_instance_id()] = true
			st.put_out()
			st.chill(2)
		elif kind in ["ice", "mud"]:
			st.bogged = 0.8
			if kind == "mud":
				st.show_mud()
	if burst != "":
		queue_free()


func _reaches(point: Vector2) -> bool:
	if burst != "":
		return global_position.distance_to(point) <= radius
	if not _bounds.has_point(point) or not Geometry2D.is_point_in_polygon(point - global_position, _clipped):
		return false
	# Match the pixel contour in mayhem_ground.gdshader, excluding the decorative rim.
	var p := point.floor()
	var edge := sin(p.x * 0.43 + p.y * 0.19) + sin(p.y * 0.57 - p.x * 0.23) + sin(p.x * 0.11)
	return covers(p, -edge * 1.1)
