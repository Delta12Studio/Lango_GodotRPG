extends RefCounted
## Assemble pre-lit 16-heading lightning segments between live endpoints.
const PART := preload("res://scripts/vfx/directional_part.gd")


static func link(parent: Node, key: String, dir: Vector2, start: Vector2, end: Vector2, first: bool, number: int, miss := false, area := false) -> void:
	var mode := "area" if area else "forward"
	var from := start + Vector2.UP * 11
	if first:
		var cast: Dictionary = PART.catalog(key, mode).get(PART.resolve(key, mode, dir, "cast"), {})
		if not cast.is_empty() and cast.anchors.has("emission"):
			var a: Array = cast.anchors.emission
			var b: Array = cast.anchors.caster_feet
			from = start + Vector2(a[0] - b[0], a[1] - b[1])
	var tip := end + Vector2.UP * 11
	if first and dir.y > 0 and Geometry2D.get_closest_point_to_segment(start + Vector2.UP * 12, from, tip).distance_to(start + Vector2.UP * 12) < 12:
		var corner := start + Vector2(18 if from.x >= start.x else -18, 0)
		_pieces(parent, key, from, corner, true)
		from = corner
		first = false
	_pieces(parent, key, from, tip, first)
	var suffix := "final" if number >= 4 else str(mini(number, 2 if key != "LL" else 3))
	var phase := "hit_" + suffix
	if miss:
		phase = "miss"
	elif area and key in ["FFL", "IIL"]:
		phase = "erupt_" + (("1" if end.x < start.x else "2") if key == "IIL" else str(clampi(number, 1, 4)))
	var hit = PART.play(parent, end, key, mode, PART.resolve(key, mode, dir, phase))
	if hit and key == "FFL" and not area and not miss:
		PART.play(parent, end, key, mode, PART.resolve(key, mode, dir, "blast_" + suffix))


static func _pieces(parent: Node, key: String, start: Vector2, end: Vector2, lead: bool) -> void:
	for i in roundi(start.distance_to(end) / 24.0):
		var angle := posmod(roundi((end - start).angle() * 16.0 / TAU), 16)
		var prefix := "lead" if lead and i == 0 and key in ["FFL", "IIL"] else "bolt"
		var path := "any/%s_%02d%s" % [prefix, angle, "a" if i % 2 == 0 else "b"]
		var piece = PART.play(parent, start, key, "forward", path)
		if not piece:
			return
		start += piece.anchor("bolt_end") - piece.anchor("bolt_start")
