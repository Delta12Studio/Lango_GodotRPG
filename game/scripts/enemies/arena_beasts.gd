extends RefCounted
## Dress the three Arena sparring partners without mutating their original
## shared frames, playback clocks, movement or physical squash animations.
const ROOT := "res://assets/rebirth/beasts/"
static var pages := {}


static func install(sprite: AnimatedSprite2D) -> void:
	var source := sprite.sprite_frames
	if not source:
		return
	var key := source.resource_path.get_file().trim_suffix("_frames.tres")
	if key not in ["slime", "wolf", "boar"]:
		return
	# Honour replacements of the original art, including visual replay checks.
	var first := source.get_animation_names()[0]
	if source.get_frame_texture(first, 0).resource_path.is_empty():
		return
	if not pages.has(key):
		if not ResourceLoader.exists(ROOT + key + ".png"):
			return
		var library := source.duplicate() as SpriteFrames
		var page := load(ROOT + key + ".png") as Texture2D
		var slots: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ROOT + key + ".json"))
		for clip in source.get_animation_names():
			for column in source.get_frame_count(clip):
				var frame := source.get_frame_texture(clip, column)
				if not slots.has(frame.resource_path):
					return # The visual-swap test supplies flat, in-memory stand-ins.
				var rect: Array = slots[frame.resource_path]
				var tex := AtlasTexture.new()
				tex.atlas = page
				tex.region = Rect2(rect[0], rect[1], rect[2], rect[3])
				tex.filter_clip = true
				library.set_frame(clip, column, tex, source.get_frame_duration(clip, column))
		library.set_meta(&"arena_beast", true)
		pages[key] = library
	# Keep the size independent of material overrides such as damage flashes.
	sprite.material = null
	sprite.scale *= 0.5
	if key == "slime":
		sprite.position.y += 3.0
	sprite.sprite_frames = pages[key]
