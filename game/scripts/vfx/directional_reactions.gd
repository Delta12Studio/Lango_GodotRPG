extends Node2D
## Presentation only. Damage and status clocks belong to the hit, field and enemy.
const PART := preload("res://scripts/vfx/directional_part.gd")
var family: String
var current: Node2D
var _next := ""
var _loop_time := 0.0
var _pool: Node2D
var _clip := false


static func play(parent: Node2D, at: Vector2, recipe: String, phase: String, floor_patch := false, clip := false) -> Node2D:
	var effect := new()
	effect.family = recipe
	effect._pool = parent if floor_patch else null
	effect._clip = clip
	effect.position = parent.to_local(at.round())
	parent.add_child(effect)
	effect.add_to_group(&"mayhem_effect")
	effect._start(phase)
	return effect


func _start(phase: String) -> void:
	if is_instance_valid(current):
		current.hide()
		current.queue_free()
	current = PART.play(self, global_position, "reactions", "", family + "/" + phase)
	if not current:
		queue_free()
		return
	var meta: Dictionary = current.data
	_next = str(meta.next_phase) if meta.get("next_phase") else ""
	# Frost left by a heavy hit is cosmetic. Play one cycle, then let it melt.
	_loop_time = float(meta.total_ms) * 0.001 if meta.loop.enabled and not _next.is_empty() else 0.0
	if _pool:
		# Terrain tiles occlude z <= -10. Keep the patch above its shader
		# footprint (-6), and below attack indicators and combatants.
		for sprite in current.sprites:
			if sprite.z_index <= -7:
				sprite.z_index += 5
		refresh()
	elif _clip:
		current.clip_from(global_position)


func refresh() -> void:
	if is_instance_valid(current) and _pool:
		current.clip_from(global_position, _pool._size, _pool.SQUASH, _pool._bounds)


func stop(ending := "") -> void:
	if ending.is_empty():
		hide()
		queue_free()
	else:
		_start(ending)


func _physics_process(delta: float) -> void:
	if _loop_time > 0.0:
		_loop_time -= delta
	if is_instance_valid(current) and not current.is_queued_for_deletion():
		if not current.data.loop.enabled or _next.is_empty() or _loop_time > 0.0:
			return
	if _next.is_empty():
		queue_free()
	else:
		_start(_next)


## Authored segments span 24 pixels in sixteen headings. Adjacent ends meet at
## their painted anchors; any short remainder falls within the target spark.
static func conduct(parent: Node2D, from: Vector2, to: Vector2) -> void:
	var start := (from + Vector2.UP * 11).round()
	var end := (to + Vector2.UP * 11).round()
	for i in roundi(start.distance_to(end) / 24.0):
		var heading := posmod(roundi((end - start).angle() * 16.0 / TAU), 16)
		var shape := "a" if i % 2 == 0 else "b"
		var piece: Node2D = PART.play(parent, start, "reactions", "", "conductive_chain/bolt_%02d%s" % [heading, shape])
		if not piece:
			break
		var anchors: Dictionary = piece.data.anchors
		start += Vector2(anchors.bolt_end[0] - anchors.bolt_start[0], anchors.bolt_end[1] - anchors.bolt_start[1])
	play(parent, to, "conductive_chain", "hit")
