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
var slices: Array[Sprite2D] = []
var sliced := false
var projectile: Node2D
var landed := false
var impact := Vector2.ZERO
var contact_frame := 0
var _light_hidden := false
var _wall_origin := Vector2.INF
var _wall_frame := -20
const SKY := ["FFE", "FWW", "EWW", "LLL", "ILL", "FLL"]
# Frame where a travelling missile gives way to the authored impact.
const CONTACT := {"E":5, "I":5, "II":7, "EE":13, "FE":9, "IE":8, "EW":9,
	"EEE":21, "EEW":20, "FEE":14, "IEE":17, "IIE":14, "FEW":12}
const BANDS := 6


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
		if mode == "forward" and key in SKY and layer != "light":
			s.set_instance_shader_parameter(&"airborne", true)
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
	if mode != "area" and direction.x < -0.001:
		scale.x = -1
	scale *= magnification
	contact_frame = CONTACT.get(key, 0)
	if mode == "forward" and not key in SKY and contact_frame == 0:
		# Each band is upright in world space. Overlap the edges to preserve smoke
		# and let the far side pass behind Kiana when she casts north.
		sliced = absf(direction.y) > 0.1
		if sliced:
			for i in BANDS:
				for layer in layers:
					var part := layers[layer].duplicate() as Sprite2D
					part.material = fade
					part.set_instance_shader_parameter(&"band", float(i))
					part.set_meta(&"layer", layer)
					part.set_meta(&"section", i)
					add_child(part)
					slices.append(part)
	_pose(0)


## Move the landing point onto the actual target rather than the preview dummy.
func land(at: Vector2, reference_x: float) -> void:
	var feet: Array = data.hero_feet
	# Keep falling meteors, clouds and geysers upright even for vertical aim.
	if key in ["FFE", "FWW", "EWW", "LLL", "FLL", "ILL"]:
		shift = at - origin - global_transform.x * (reference_x - float(feet[0]))
	# These sheets contain two distinct islands during wind-up. Keep the rune
	# under the caster even when the target is very close or on another axis.
	split_until = {"LLL": stop_frame, "FFE": 16, "EWW": 13, "FWW": 13, "ILL": 9, "FLL": 5}.get(key, 0)
	if split_until:
		for layer in layers:
			var rune := layers[layer].duplicate() as Sprite2D
			if key == "LLL":
				fade.set_shader_parameter(&"storm", true)
				rune.set_instance_shader_parameter(&"caster_side", true)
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
	if is_instance_valid(projectile) and not landed:
		index = mini(index, contact_frame - 1)
		# Translate the painted missile with the same physics body that hits enemies.
		impact = projectile.global_position + Vector2.DOWN * 10
	if mode == "forward" and contact_frame > 0 and (landed or is_instance_valid(projectile)):
		_follow_missile(index)
	if _light_hidden != bool(get_tree().root.get_meta(&"hide_spell_light", false)):
		_update_light()
	if index >= stop_frame:
		queue_free()
	elif index != frame:
		_pose(index)


func strike(at: Vector2) -> void:
	landed = true
	impact = at
	elapsed = contact_frame * data.ms_per_frame * 0.001
	_follow_missile(contact_frame)
	_pose(contact_frame)


func _follow_missile(index: int) -> void:
	if index >= stop_frame:
		return
	var plane := "front" if data.layers.has("front") else "back"
	var r: Array = data.layers[plane][index]
	if r.is_empty():
		r = data.layers.light[index]
	if r.is_empty():
		return
	var center := float(r[4]) + float(r[2]) * 0.5
	if landed:
		center = {"EEE":315, "EEW":307, "IIE":348, "FEW":325, "FEE":307, "IEE":320,
				"II":303, "E":224, "I":249, "FE":326, "EW":335, "IE":320, "EE":300}.get(key, center)
	shift = impact - origin - global_transform.x * (center - data.hero_feet[0])
	global_position = origin + shift


func _update_light() -> void:
	var enabled := not bool(get_tree().root.get_meta(&"hide_spell_light", false))
	_light_hidden = not enabled
	if layers.has("light"):
		layers.light.modulate.a = float(enabled)
	if runes.has("light"):
		runes.light.modulate.a = float(enabled)
	for part in slices:
		if part.get_meta(&"layer") == "light":
			part.modulate.a = float(enabled)


func _walls() -> void:
	if origin == _wall_origin and frame - _wall_frame < 5:
		return
	_wall_origin = origin
	_wall_frame = frame
	var edges := PackedFloat32Array()
	var space := get_world_2d().direct_space_state
	for i in 48:
		var end := origin + Vector2.RIGHT.rotated(TAU * i / 48) * 240
		var wall := space.intersect_ray(PhysicsRayQueryParameters2D.create(origin, end, 1 | 32))
		edges.append(260.0 if wall.is_empty() else origin.distance_to(wall.position))
	fade.set_shader_parameter(&"limits", edges)
	fade.set_shader_parameter(&"origin", origin)
	fade.set_shader_parameter(&"mask_walls", true)


func _pose(index: int) -> void:
	frame = index
	global_position = origin + shift
	var feet: Array = data.hero_feet
	if feet[0] is Array:
		feet = feet[index]
	var pivot := Vector2(feet[0], feet[1])
	# All passes must use one anchor, including when a finisher grows or travels.
	var strike_x := 62.0
	if mode == "imbue" and index >= 15 and key.length() > 1:
		for plane in ["light", "front", "back"]:
			if not data.layers.has(plane):
				continue
			var tile: Array = data.layers[plane][index]
			if not tile.is_empty():
				strike_x = maxf(34, tile[4] + tile[2] * 0.5 - pivot.x)
				break
	_walls()
	_update_light()
	var span := 480.0 - pivot.x
	var reach := minf(160.0, span * magnification)
	if follows and mode == "forward":
		reach = [56.0, 86.0, 138.0][key.length() - 1]
	var mouth := Vector2.UP * 13.0 + direction * 5 if mode == "forward" and key in ["F","FF","FFF"] else Vector2.ZERO
	fade.set_shader_parameter(&"span", span)
	fade.set_shader_parameter(&"feet", pivot)
	fade.set_shader_parameter(&"start_x", 160.0 if index < split_until and key != "LLL" else 0.0)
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
				if key == "LLL":
					cut = 0.0
		sprite.visible = not sliced and not r.is_empty() and r[4] + cut < clip_edge and cut < r[2]
		if not sprite.visible:
			continue
		sprite.region_rect = Rect2(r[0] + cut, r[1], minf(r[2], clip_edge - r[4]) - cut, r[3])
		sprite.offset = Vector2(r[4] + cut, r[5]) - pivot
		if mode == "imbue":
			# Only the blade follows the swing angle. The finisher and its
			# ground illumination stay upright at the far end of the swing.
			var blade: bool = index < 15 and layer != "light"
			sprite.rotation = direction.angle() * signf(global_transform.x.x) + (PI if direction.x < -0.001 else 0.0) if blade else 0.0
			sprite.z_index = -1 if direction.y < -0.1 or layer != "front" else 3
			var grip := Vector2(0, -21)
			sprite.position = grip - grip.rotated(sprite.rotation)
			if index >= 15:
				sprite.position = to_local(origin + direction * strike_x * magnification) - Vector2(strike_x, 0)
		elif mode == "forward" and key in ["I", "II", "IIE"] and layer != "light":
			# Spin only the airborne lance about its own centre. Ground light and
			# the impact retain their authored vertical.
			sprite.rotation = 0.0
			sprite.position = Vector2.ZERO
			if not landed and index < contact_frame:
				var axis := Vector2(direction.x * signf(global_transform.x.x), direction.y)
				var hub := sprite.offset + sprite.region_rect.size * 0.5
				sprite.rotation = axis.angle()
				sprite.position = hub - hub.rotated(sprite.rotation)
		elif mode == "forward" and follows:
			sprite.position = to_local(origin + mouth) if layer != "light" else Vector2.ZERO
		if mode == "forward" and direction.y < -0.1 and layer == "front":
			sprite.z_index = -1
	if sliced:
		var step := span / BANDS
		for part in slices:
			var layer: String = part.get_meta(&"layer")
			var r: Array = data.layers[layer][index]
			var i: int = part.get_meta(&"section")
			var center := (i + 0.5) * step
			var start := 0.0 if i == 0 else pivot.x + center - step * 1.15
			var last := pivot.x + center + step * 1.15
			part.visible = not r.is_empty() and r[4] < last and r[4] + r[2] > start
			if not part.visible:
				continue
			var crop := maxf(start - r[4], 0)
			part.region_rect = Rect2(r[0] + crop, r[1], minf(r[2], last - r[4]) - crop, r[3])
			part.offset = Vector2(r[4] + crop, r[5]) - pivot
			var point := origin + direction * reach * center / span
			# Broaden the crest away from the caster and break up straight seams.
			if absf(direction.x) < 0.01:
				point.x += sin(i * 2.4) * 4.0
				part.scale.x = lerpf(0.52, 1.18, center / span)
			if layer != "light":
				point += mouth
			part.position = to_local(point) - Vector2(center * part.scale.x, 0)
			part.z_index = -2 if layer == "light" else (-1 if direction.y < 0 or layer == "back" else 3)
	var kick: Array = data.shake[index]
	var force := maxf(absf(kick[0]), absf(kick[1]))
	if force >= 2.0:
		VFX.shake(minf(force * magnification, 3.2), data.ms_per_frame * 0.001)
