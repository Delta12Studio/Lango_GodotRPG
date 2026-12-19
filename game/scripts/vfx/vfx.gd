extends Node
## VFX autoload ("VFX"). One place to spawn every visual effect in the game.
##
##   VFX.spawn(&"sword-slash", global_pos, facing.angle())   # one-shot sheet, frees itself
##   VFX.spawn_dir(&"sword-slash", global_pos, facing)        # same, mirrored so it never reads upside down
##   VFX.attach(&"stunned", enemy, Vector2(0, -14))           # follows a node; call .queue_free() to stop loops
##   VFX.spawn(&"dust", feet_pos)                             # particle presets live in the same namespace
##   VFX.flash(sprite)  VFX.shake(3.0)  VFX.hitstop(0.06)  VFX.afterimage(sprite)
##
## Sprite-sheet effects are the pixelfx.io MIT sheets in res://assets/vfx/pixelfx/<name>/sheet.png + sheet.json
## (Aseprite JSON, untouched). Frames are built into SpriteFrames on first use and cached.
## Credits: res://assets/vfx/pixelfx/LICENSE and NOTICE.md.

const SHEET_DIR := "res://assets/vfx/pixelfx/"
## Same layout, drawn for this game by tools/make_kiana_vfx.py (Kiana-sized sword effects).
## And the element magic sheets drawn at game scale by tools/vfx/element_fx.mjs (hit-F, area-FEW...).
const SHEET_DIRS := ["res://assets/vfx/pixelfx/", "res://assets/vfx/kiana/", "res://assets/vfx/pixelfx/element/"]
const PARTICLE_DIR := "res://assets/vfx/particles/"
const FLASH_SHADER := preload("res://assets/vfx/shaders/flash.gdshader")
const DEFAULT_Z := 50

## Per-effect tuning. Keys are sheet folder names. Anything not listed plays at 1x, 30 fps, z 50.
##   scale  only 1.0 or 0.5 (fractional nearest scaling makes pixel art shimmer)
##   speed  playback multiplier for long sheets
##   light  Color for a PointLight2D that glows at night (looping fire)
##   z      z_index override (negative = drawn under characters, e.g. ground decals)
const TUNING := {
	# combat
	&"sword-slash": {speed = 1.4},
	&"spin-slash": {speed = 1.3},
	&"double-slash": {speed = 1.3},
	&"hit-spark": {speed = 1.2},
	&"crit-hit": {speed = 1.2},
	&"blunt-hit": {speed = 1.2},
	&"parry": {speed = 1.2},
	&"shield-block": {speed = 1.2},
	&"poof": {speed = 1.3},
	# explosions are authored huge: half size, a bit faster
	&"small-explosion": {scale = 0.5, speed = 1.6},
	&"bomb-explosion": {speed = 1.6},   # small-explosion at 0.75, pre-scaled by tools/make_bomb_art.py
	&"dirt-explosion": {scale = 0.5, speed = 1.4},
	&"smoke-bomb": {scale = 0.5, speed = 1.4},
	&"lightning-strike": {speed = 1.2},
	# fire and light sources
	&"torch": {light = Color(1.0, 0.62, 0.3)},
	&"brazier": {light = Color(1.0, 0.6, 0.28)},
	&"campfire": {light = Color(1.0, 0.58, 0.25)},
	&"candle": {light = Color(1.0, 0.75, 0.45)},
	&"fireball": {light = Color(1.0, 0.5, 0.2)},
	&"spell-charge": {light = Color(0.8, 0.5, 1.0)},
	&"heart-pickup": {},
	&"key-glint": {},
	# ground decals
	&"ripples": {z = -1},
	&"poison-cloud": {z = -1},
	&"thorns": {z = 0},
}

var _frames_cache: Dictionary = {}   # StringName -> SpriteFrames
var _meta_cache: Dictionary = {}     # StringName -> Dictionary (meta.pixelfx)
var _light_texture: Texture2D
var _shake_tween: Tween
var _hitstop_active := false
var _normal_speed := 1.0
var _slowmo := 1.0
var _slowmo_id := 0


func spell_focus(on: bool) -> void:
	# A hit may start or finish while the spell wheel is open.
	_normal_speed = 0.18 if on else 1.0
	if not _hitstop_active:
		Engine.time_scale = _speed()


func _speed() -> float:
	return minf(_normal_speed, _slowmo)


## Slow motion for `time` real seconds (Kiana's perfect dodge). Hitstop still works inside it.
func slowmo(scale := 0.4, time := 0.5) -> void:
	_slowmo_id += 1
	var id := _slowmo_id
	_slowmo = scale
	if not _hitstop_active:
		Engine.time_scale = _speed()
	await get_tree().create_timer(time, true, false, true).timeout
	if id != _slowmo_id:
		return
	_slowmo = 1.0
	if not _hitstop_active:
		Engine.time_scale = _speed()


# ---------------------------------------------------------------- spawning

## Spawns an effect at a global position. Returns the effect node (AnimatedSprite2D for sheets,
## CPUParticles2D for particle presets). One-shot effects free themselves; looping ones stay until freed.
func spawn(effect: StringName, pos: Vector2, rotation := 0.0, parent: Node = null, lit := true) -> Node2D:
	var node := make(effect, lit)
	if node == null:
		return null
	if parent == null:
		parent = _default_parent()
	parent.add_child(node)
	node.global_position = pos
	node.global_rotation = rotation
	return node


## Like spawn(), but takes a facing vector and mirrors the sprite when facing left,
## so right-facing slashes never play upside down.
func spawn_dir(effect: StringName, pos: Vector2, dir: Vector2, parent: Node = null) -> Node2D:
	var node := spawn(effect, pos, dir.angle(), parent)
	if node is AnimatedSprite2D and dir.x < -0.01:
		node.scale.y = -node.scale.y  # mirror around the pivot
	return node


## Spawns an effect as a child of `target` so it follows it (status icons, shields, burning...).
## `lit` false leaves out the night light (see make()).
func attach(effect: StringName, target: Node2D, offset := Vector2.ZERO, lit := true) -> Node2D:
	var node := make(effect, lit)
	if node == null:
		return null
	target.add_child(node)
	node.position = offset
	return node


## Builds an effect node without adding it to the tree (used by FxLoop and the gallery).
## `lit` false leaves out the TUNING light. Use it for short-lived effects spawned often:
## on the web every PointLight2D that enters the tree stalls the frame for about 0.6 s.
func make(effect: StringName, lit := true) -> Node2D:
	if VfxParticles.has_preset(effect):
		return VfxParticles.make(effect)
	var frames := get_frames(effect)
	if frames == null:
		push_warning("VFX: unknown effect '%s'" % effect)
		return null
	var tune: Dictionary = TUNING.get(effect, {})
	var spr := AnimatedSprite2D.new()
	spr.name = String(effect)
	spr.sprite_frames = frames
	spr.centered = false
	spr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	spr.z_index = tune.get("z", DEFAULT_Z)
	spr.speed_scale = tune.get("speed", 1.0)
	var s: float = tune.get("scale", 1.0)
	spr.scale = Vector2(s, s)
	spr.offset = -_pivot(effect)  # sheet pivot (meta.pixelfx.pivot) lands on the node origin
	if not frames.get_animation_loop(&"default"):
		spr.animation_finished.connect(spr.queue_free)
	if lit and tune.has("light"):
		spr.add_child(make_light(tune["light"]))
	spr.play(&"default")
	return spr


## Names of every available effect (sheets found on disk + particle presets).
func list_effects() -> PackedStringArray:
	var out := PackedStringArray()
	for root in SHEET_DIRS:
		for d in DirAccess.get_directories_at(root):
			if FileAccess.file_exists(root + d + "/sheet.json"):
				out.append(d)
	out.append_array(VfxParticles.preset_names())
	return out


func has_effect(effect: StringName) -> bool:
	return VfxParticles.has_preset(effect) or sheet_dir(effect) != ""


## Seconds a one-shot effect lasts (0 for loops). Handy for timing hitboxes to a slash.
func duration(effect: StringName) -> float:
	var frames := get_frames(effect)
	if frames == null or frames.get_animation_loop(&"default"):
		return 0.0
	var total := 0.0
	for i in frames.get_frame_count(&"default"):
		total += frames.get_frame_duration(&"default", i)
	var speed: float = TUNING.get(effect, {}).get("speed", 1.0)
	return total / frames.get_animation_speed(&"default") / speed


# ---------------------------------------------------------------- game feel

## White (or any colour) flash on a sprite, e.g. when something takes damage.
func flash(target: CanvasItem, color := Color.WHITE, time := 0.12) -> void:
	if not is_instance_valid(target):
		return
	var mat := target.material as ShaderMaterial
	if mat == null or mat.shader != FLASH_SHADER:
		if target.material != null and not target.has_meta(&"vfx_prev_material"):
			target.set_meta(&"vfx_prev_material", target.material)
		mat = ShaderMaterial.new()
		mat.shader = FLASH_SHADER
		target.material = mat
	mat.set_shader_parameter(&"flash_color", color)
	mat.set_shader_parameter(&"flash_amount", 1.0)
	var tw := target.create_tween()
	tw.tween_method(func(v: float): mat.set_shader_parameter(&"flash_amount", v), 1.0, 0.0, time)
	tw.tween_callback(func():
		if is_instance_valid(target) and target.material == mat:
			target.material = target.get_meta(&"vfx_prev_material") if target.has_meta(&"vfx_prev_material") else null
			if target.has_meta(&"vfx_prev_material"):
				target.remove_meta(&"vfx_prev_material"))


## Shakes the active Camera2D. strength in pixels. Uses RoomCamera.shake() when available.
func shake(strength := 3.0, time := 0.2) -> void:
	var arena := get_tree().get_first_node_in_group(&"combat_trials")
	if arena:
		strength *= arena.shake_scale
		if strength <= 0.0:
			return
	var cam := get_viewport().get_camera_2d()
	if cam == null:
		return
	if cam.has_method(&"shake"):
		cam.shake(strength, time)
		return
	if _shake_tween and _shake_tween.is_valid():
		_shake_tween.kill()
	_shake_tween = cam.create_tween()
	var steps := maxi(2, int(time / 0.03))
	for i in steps:
		var falloff := 1.0 - float(i) / steps
		var off := Vector2(randf_range(-1, 1), randf_range(-1, 1)).round() * strength * falloff
		_shake_tween.tween_property(cam, "offset", off.round(), time / steps)
	_shake_tween.tween_property(cam, "offset", Vector2.ZERO, 0.03)


## Freezes the game for a few frames on big hits. Real time, unaffected by time_scale.
func hitstop(time := 0.06, slow := 0.02) -> void:
	if _hitstop_active:
		return
	_hitstop_active = true
	Engine.time_scale = slow
	await get_tree().create_timer(time, true, false, true).timeout
	Engine.time_scale = _speed()
	_hitstop_active = false


var _ghost_material: CanvasItemMaterial

## Leaves a fading ghost copy of a sprite (dash trail). Call every ~0.03 s while dashing.
func afterimage(source: Node2D, color := Color(0.55, 0.85, 1.0, 0.7), fade := 0.25) -> void:
	var tex: Texture2D
	var ghost := Sprite2D.new()
	if source is AnimatedSprite2D:
		var a := source as AnimatedSprite2D
		tex = a.sprite_frames.get_frame_texture(a.animation, a.frame)
		ghost.centered = a.centered
		ghost.offset = a.offset
		ghost.flip_h = a.flip_h
		ghost.flip_v = a.flip_v
	elif source is Sprite2D:
		var s := source as Sprite2D
		tex = s.texture
		ghost.centered = s.centered
		ghost.offset = s.offset
		ghost.flip_h = s.flip_h
		ghost.flip_v = s.flip_v
		ghost.hframes = s.hframes
		ghost.vframes = s.vframes
		ghost.frame = s.frame
		ghost.region_enabled = s.region_enabled
		ghost.region_rect = s.region_rect
	if tex == null:
		ghost.free()
		return
	ghost.texture = tex
	ghost.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	ghost.modulate = color
	# One shared additive material for every ghost: a new material per ghost broke 2D
	# batching and caused frame spikes on dash in the web build.
	if _ghost_material == null:
		_ghost_material = CanvasItemMaterial.new()
		_ghost_material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	ghost.material = _ghost_material
	ghost.z_index = source.z_index - 1
	_default_parent().add_child(ghost)
	ghost.global_transform = source.global_transform
	var tw := ghost.create_tween()
	tw.tween_property(ghost, "modulate:a", 0.0, fade)
	tw.tween_callback(ghost.queue_free)


## A soft PointLight2D in group "vfx_lights". DayNight scales its energy with darkness.
func make_light(color: Color, radius_px := 64.0) -> PointLight2D:
	if _light_texture == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.set_color(1, Color(1, 1, 1, 0))
		var gt := GradientTexture2D.new()
		gt.gradient = g
		gt.fill = GradientTexture2D.FILL_RADIAL
		gt.fill_from = Vector2(0.5, 0.5)
		gt.fill_to = Vector2(1.0, 0.5)
		gt.width = 128
		gt.height = 128
		_light_texture = gt
	var light := PointLight2D.new()
	light.texture = _light_texture
	light.texture_scale = radius_px * 2.0 / 128.0
	light.color = color
	light.energy = 0.0
	light.set_meta(&"base_energy", 0.9)
	light.add_to_group(&"vfx_lights")
	var dn := get_tree().get_first_node_in_group(&"day_night") if is_inside_tree() else null
	if dn and dn.has_method(&"darkness"):
		light.energy = 0.9 * dn.darkness()
	return light


# ---------------------------------------------------------------- sheet loading

func get_frames(effect: StringName) -> SpriteFrames:
	if _frames_cache.has(effect):
		return _frames_cache[effect]
	var root := sheet_dir(effect)
	if root == "":
		return null
	var base := root + String(effect) + "/"
	var frames := SheetFrames.get_frames(effect, root)  # shared loader/cache with props
	if frames == null:
		return null
	var data = JSON.parse_string(FileAccess.get_file_as_string(base + "sheet.json"))
	_meta_cache[effect] = data.get("meta", {}).get("pixelfx", {}) if data is Dictionary else {}
	_frames_cache[effect] = frames
	return frames


## Loads every sheet in `dir` (a SHEET_DIRS folder) a couple per frame, so the first cast of
## each spell doesn't hitch while its sheet loads. Safe to call more than once.
func warm(dir: String, per_frame := 2) -> void:
	var names := DirAccess.get_directories_at(dir)
	var loaded := 0
	for n in names:
		var effect := StringName(n)
		if _frames_cache.has(effect) or not FileAccess.file_exists(dir + n + "/sheet.json"):
			continue
		get_frames(effect)
		loaded += 1
		if loaded % per_frame == 0:
			if not is_inside_tree():
				return
			await get_tree().process_frame


## Folder (one of SHEET_DIRS) holding <effect>/sheet.json, or "" if none.
func sheet_dir(effect: StringName) -> String:
	for root in SHEET_DIRS:
		if FileAccess.file_exists(root + String(effect) + "/sheet.json"):
			return root
	return ""


func _pivot(effect: StringName) -> Vector2:
	var meta: Dictionary = _meta_cache.get(effect, {})
	var p = meta.get("pivot", null)
	if p is Array and p.size() == 2:
		return Vector2(p[0], p[1])
	var sz = meta.get("frameSize", [0, 0])
	return Vector2(sz[0], sz[1]) * 0.5


func _default_parent() -> Node:
	var tree := get_tree()
	return tree.current_scene if tree.current_scene else tree.root
