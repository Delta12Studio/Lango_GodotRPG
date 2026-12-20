extends Node2D
## A single clock for the designer's back, light and front passes. Frame rectangles
## preserve the original 480 x 270 offsets, including the moving Water pivot.
const ROOT := "res://assets/vfx/mayhem/"
const BUDGET := 12_000_000 # RGBA texels kept between casts, excluding live sprites
static var _catalog := {}
static var _recent := {}
static var _pixels := 0

var fade := ShaderMaterial.new()
var data: Dictionary
var layers := {}
var runes := {}
var split_until := 0
var elapsed := 0.0
var frame := -1
var stop_frame := 0
var source: Node2D
var follows := false
var direction := Vector2.RIGHT
var key: String
var mode: String
var origin: Vector2
var shift := Vector2.ZERO
var clip_edge := INF
var magnification := 1.0
var identifier: String


static func catalog() -> Dictionary:
	if _catalog.is_empty():
		_catalog = JSON.parse_string(FileAccess.get_file_as_string(ROOT + "spells.json"))
	return _catalog


static func _texture(id: String) -> Texture2D:
	var texture: Texture2D = _recent.get(id)
	if texture:
		_recent.erase(id)
	else:
		texture = load(ROOT + id + ".png")
		_pixels += texture.get_width() * texture.get_height()
		while _pixels > BUDGET and not _recent.is_empty():
			var first: String = _recent.keys()[0]
			_pixels -= _recent[first].get_width() * _recent[first].get_height()
			_recent.erase(first)
	_recent[id] = texture
	return texture


static func play(hero: Node2D, combo: String, aim: Vector2, style: String) -> Node2D:
	var id := "T%d_%s_%s" % [combo.length(), combo, style]
	var node := new()
	node.source = hero
	node.key = combo
	node.mode = style
	node.direction = aim.normalized()
	node.identifier = id
	node.data = catalog()[id]
	node.stop_frame = int(node.data.frames)
	node.origin = hero.global_position
	node.follows = style == "imbue" or (style == "forward" and ElementSpells.kind(combo) == ElementSpells.Kind.SPRAY and combo not in ["WWW", "FWW", "IWW"])
	hero.get_parent().add_child(node)
	return node


## Replay the corresponding part of the authored three-stroke sequence when
## Kiana actually swings. A fast follow-up replaces the preceding swipe.
static func slash(hero: Node2D, combo: String, aim: Vector2, finisher: bool) -> void:
	for active in hero.get_tree().get_nodes_in_group(&"spell_layers"):
		if active.source == hero and active.mode == "imbue":
			active.queue_free()
	var clip = play(hero, combo, aim, "imbue")
	var start := 15 if finisher else (7 if hero.combo == 2 else 1)
	if not finisher:
		clip.stop_frame = start + 6
	clip.elapsed = start * clip.data.ms_per_frame * 0.001
	clip._pose(start)


func _ready() -> void:
	add_to_group(&"mayhem_effect")
	add_to_group(&"spell_layers")
	fade.shader = preload("res://assets/vfx/shaders/spell_edge.gdshader")
	fade.set_shader_parameter(&"clouds", key.contains("LL") and mode != "imbue")
	var arena := get_tree().get_first_node_in_group(&"element_arena") as CombatTrials
	if arena:
		var a := arena.to_global(arena.floor_rect.position)
		var b := arena.to_global(arena.floor_rect.end)
		fade.set_shader_parameter(&"bounds", Vector4(a.x, a.y, b.x, b.y))
	var atlas := _texture(identifier)
	for layer in data.layers:
		var s := Sprite2D.new()
		s.name = layer
		s.texture = atlas
		s.material = fade
		s.centered = false
		s.region_enabled = true
		s.region_filter_clip_enabled = true
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		s.z_index = {"light": -2, "back": -1, "front": 3}[layer]
		add_child(s)
		layers[layer] = s
	magnification = 0.64 if mode == "imbue" else 0.55
	if mode == "area":
		magnification = [0.66, 0.59, 0.55][key.length() - 1]
	elif mode == "forward":
		magnification = [0.76, 0.53, 0.52][key.length() - 1]
	if mode != "area":
		var left := direction.x < -0.001
		rotation = direction.angle() - (PI if left else 0.0)
		scale.x = -1 if left else 1
	scale *= magnification
	_pose(0)


## Move the landing point onto the actual target rather than the preview dummy.
func land(at: Vector2, reference_x: float) -> void:
	var feet: Array = data.hero_feet
	shift = at - origin - direction * (reference_x - float(feet[0])) * magnification
	# Keep falling meteors, clouds and geysers upright even for vertical aim.
	if key in ["FFE", "FWW", "EWW", "LLL", "FLL", "ILL"]:
		rotation = 0
		shift = at - origin - Vector2.RIGHT * (reference_x - float(feet[0])) * scale.x
	# These sheets contain two distinct islands during wind-up. Keep the rune
	# under the caster even when the target is very close or on another axis.
	split_until = {"FFE": 16, "EWW": 13, "FWW": 13, "ILL": 9, "FLL": 5}.get(key, 0)
	if split_until:
		for layer in layers:
			var rune := layers[layer].duplicate() as Sprite2D
			rune.material = fade.duplicate()
			rune.material.set_shader_parameter(&"edge", 160.0)
			add_child(rune)
			runes[layer] = rune
	_pose(frame)


func _physics_process(delta: float) -> void:
	if not is_instance_valid(source) or not source.is_inside_tree() or not ElementMagic.world_active(get_tree()):
		queue_free()
		return
	if follows:
		origin = source.global_position
	global_position = origin + shift
	elapsed += delta
	var index := floori(elapsed * 1000.0 / data.ms_per_frame + 0.0001)
	if index >= stop_frame:
		queue_free()
	elif index != frame:
		_pose(index)


func _pose(index: int) -> void:
	frame = index
	global_position = origin + shift
	var feet: Array = data.hero_feet
	if feet[0] is Array:
		feet = feet[index]
	var pivot := Vector2(feet[0], feet[1])
	# Clip forward sheets at the same solid layers used by the damage ray.
	if mode != "area":
		var ray := PhysicsRayQueryParameters2D.create(origin, origin + direction * 260, 1 | 32)
		var wall := get_world_2d().direct_space_state.intersect_ray(ray)
		clip_edge = INF
		if not wall.is_empty() and absf(transform.x.normalized().dot(direction)) > 0.99:
			clip_edge = pivot.x + (origin.distance_to(wall.position) - shift.dot(direction)) / magnification
	fade.set_shader_parameter(&"feet", pivot)
	fade.set_shader_parameter(&"start_x", 160.0 if index < split_until else 0.0)
	fade.set_shader_parameter(&"edge", minf(480, clip_edge))
	for layer in layers:
		var sprite: Sprite2D = layers[layer]
		var r: Array = data.layers[layer][index]
		var cut := 0.0
		if runes.has(layer):
			var rune: Sprite2D = runes[layer]
			rune.visible = index < split_until and not r.is_empty() and r[4] < 160
			if rune.visible:
				cut = minf(160 - r[4], r[2])
				rune.position = to_local(origin)
				rune.region_rect = Rect2(r[0], r[1], cut, r[3])
				rune.offset = Vector2(r[4], r[5]) - pivot
		sprite.visible = not r.is_empty() and r[4] + cut < clip_edge and cut < r[2]
		if not sprite.visible:
			continue
		sprite.region_rect = Rect2(r[0] + cut, r[1], minf(r[2], clip_edge - r[4]) - cut, r[3])
		sprite.offset = Vector2(r[4] + cut, r[5]) - pivot
	var kick: Array = data.shake[index]
	var force := maxf(absf(kick[0]), absf(kick[1]))
	if force >= 2.0:
		VFX.shake(minf(force * magnification, 3.2), data.ms_per_frame * 0.001)
